# tui_app.py
import asyncio
import os
from typing import Optional
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Log, Button, DataTable, Static
from textual.containers import Container
from textual.screen import Screen

from network_transport import UDPTransport
from state_contacts import ContactBook
from state_session import SecureSession
from network_protocol import encode_frame, decode_frame, TYPE_MSG, TYPE_FILE, TYPE_HELLO, TYPE_HELLO_ACK
from user_profile import save_user_profile, delete_user_profile
from dnie_auth import sign_bytes_with_dnie

# =========================================================
#  PANTALLA PARA UN SOLO PROMPT
# =========================================================
class PromptScreen(Screen):
    def __init__(self, title: str, placeholder: str, callback):
        super().__init__()
        self.title = title
        self.placeholder = placeholder
        self.callback = callback
        self.field = Input(placeholder=placeholder)

    def compose(self) -> ComposeResult:
        yield Static(self.title)
        yield self.field
        yield Button("OK", id="prompt_ok")

    async def on_mount(self):
        self.set_focus(self.field)

    async def on_input_submitted(self, event: Input.Submitted):
        value = self.field.value.strip()
        asyncio.create_task(self.callback(value))
        await self.app.pop_screen()

    async def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "prompt_ok":
            value = self.field.value.strip()
            asyncio.create_task(self.callback(value))
            await self.app.pop_screen()

# =========================================================
#  APLICACIÓN PRINCIPAL
# =========================================================
class MessengerApp(App):

    selected_fp: Optional[str] = None
    logged_in: bool = False

    def __init__(self, transport: UDPTransport, contacts: ContactBook, recv_queue: asyncio.Queue,
                 session: SecureSession, profile: dict):
        super().__init__()
        self.transport = transport
        self.contacts = contacts
        self.recv_queue = recv_queue
        self.session = session
        self.profile = profile
        self._recv_task = None

        self.login_container: Optional[Container] = None
        self.main_container: Optional[Container] = None
        self.add_contact_container: Optional[Container] = None

    # =========================================================
    # 🔥 SISTEMA ANTI-BLOQUEOS
    # =========================================================
    def safe_task(self, coro):
        asyncio.create_task(self._safe_wrapper(coro))

    async def _safe_wrapper(self, coro):
        try:
            await coro
        except Exception as e:
            try:
                self.query_one("#chat_log", Log).write(f"[ERROR] {e}")
            except:
                print("ERROR:", e)

    # =========================================================
    #  INTERFAZ
    # =========================================================
    def compose(self) -> ComposeResult:
        yield Header()
        yield Footer()

        # Login
        self.login_container = Container(
            Static("Inicia sesión con DNIe", id="login_title"),
            Input(placeholder="Nombre de usuario", id="username_input"),
            Input(placeholder="IP local", id="ip_input"),
            Input(placeholder="Puerto", id="port_input"),
            Input(placeholder="PIN DNIe", password=True, id="pin_input"),
            Button("Iniciar sesión", id="btn_login"),
            id="login_area",
            classes="vertical"
        )
        yield self.login_container

        # Contenedor principal
        self.main_container = Container(id="main_area", classes="horizontal")
        yield self.main_container

    async def on_mount(self):
        # Tabla de contactos
        table = DataTable(id="contacts_table")
        table.add_columns("Nombre", "Fingerprint", "Addr")
        table.cursor_type = "row"

        sidebar = Container(
            Static("CONTACTOS", id="sidebar_title"),
            table,
            Button("Añadir contacto", id="btn_add"),
            Button("Borrar contacto", id="btn_del"),
            Button("Ver contactos", id="btn_list"),
            Button("Logout", id="btn_logout"),
            classes="vertical box",
            id="sidebar"
        )
        self.main_container.mount(sidebar)

        chat_area = Container(
            Static("CHAT", id="chat_title"),
            Log(id="chat_log", highlight=True),
            classes="vertical",
            id="chat_area"
        )
        self.main_container.mount(chat_area)

        input_row = Container(
            Input(placeholder="Escribe tu mensaje...", id="msg_input"),
            Button("Enviar", id="btn_send"),
            Button("Archivo", id="btn_file"),
            classes="horizontal"
        )
        chat_area.mount(input_row)

        self.main_container.display = False
        self._recv_task = asyncio.create_task(self._recv_loop())

    # =========================================================
    #  LOGIN
    # =========================================================
    async def action_login(self):
        username = self.query_one("#username_input", Input).value.strip()
        ip = self.query_one("#ip_input", Input).value.strip()
        port_text = self.query_one("#port_input", Input).value.strip()
        pin = self.query_one("#pin_input", Input).value.strip()
        log = self.query_one("#chat_log", Log)

        if not username or not ip or not port_text or not pin:
            log.write("[ERROR] Todos los campos son requeridos")
            return

        try:
            port = int(port_text)
        except ValueError:
            log.write("[ERROR] Puerto inválido")
            return

        try:
            signature, cert = sign_bytes_with_dnie(pin, b"login challenge")
        except Exception as e:
            log.write(f"[ERROR] Fallo autenticación DNIe: {e}")
            return

        self.profile.update({"username": username, "local_ip": ip, "local_port": port})
        save_user_profile(self.profile)

        self.transport.bind_addr = ip
        self.transport.port = port

        try:
            await self.transport.start()
        except Exception as e:
            log.write(f"[ERROR] No se pudo iniciar UDP: {e}")
            return

        self.logged_in = True
        log.write(f"[✓] Sesión iniciada como {username}")

        self.login_container.display = False
        self.main_container.display = True
        self._refresh_contacts_table()

    # =========================================================
    #  CONTACTOS
    # =========================================================
    def _refresh_contacts_table(self):
        table = self.query_one("#contacts_table", DataTable)
        table.clear()
        for fp, info in self.contacts.list_contacts():
            name = info.get("name", "?")
            addr_tuple = info.get("addr", ("?", "?"))
            addr = f"{addr_tuple[0]}:{addr_tuple[1]}"
            table.add_row(name, fp, addr)

    async def action_add_contact(self, name: str, ip: str, port: int):
        """Agrega contacto, refresca la tabla y luego hace handshake."""
        fp = f"{name}@{ip}:{port}"

        # 1️⃣ Guardar contacto en ContactBook
        self.contacts.add_contact(fp, name, ip, port, self.session.get_public_key_bytes())

        # 2️⃣ Refrescar tabla
        self._refresh_contacts_table()

        # 3️⃣ Hacer handshake HELLO
        payload = name.encode() + b"\x00" + self.session.get_public_key_bytes()
        frame = encode_frame(TYPE_HELLO, payload)
        self.transport.send(frame, (ip, port))
        self.query_one("#chat_log", Log).write(f"[INFO] HELLO enviado a {name} {ip}:{port}")

    async def action_delete_contact_by_name(self, name: str):
        table = self.query_one("#contacts_table", DataTable)
        if table.row_count == 0:
            self.query_one("#chat_log", Log).write("[WARN] No hay contactos que eliminar")
            return
        try:
            self.contacts.remove_contact_by_name(name)
            self._refresh_contacts_table()
            self.query_one("#chat_log", Log).write(f"[INFO] Contacto '{name}' eliminado")
        except ValueError as e:
            self.query_one("#chat_log", Log).write(f"[ERROR] {e}")

    # =========================================================
    #  ENVÍO DE MENSAJES Y ARCHIVOS
    # =========================================================
    async def _send_text_to_fp(self, contact_fp: str, text: str):
        if contact_fp not in self.contacts._contacts:
            self.query_one("#chat_log", Log).write("[ERROR] Contacto desconocido")
            return
        try:
            ciphertext = self.session.encrypt_for_contact(contact_fp, text.encode())
        except Exception as e:
            self.query_one("#chat_log", Log).write(f"[ERROR] No se puede cifrar: {e}")
            return
        ip, port = contact_fp.split('@')[1].split(":")
        frame = encode_frame(TYPE_MSG, ciphertext)
        self.transport.send(frame, (ip, int(port)))
        self.query_one("#chat_log", Log).write(f"[TX] {self.contacts.get_contact_by_fp(contact_fp)['name']}: {text}")

    async def _send_file_to_fp(self, contact_fp: str, path: str):
        if not os.path.exists(path):
            self.query_one("#chat_log", Log).write("[ERROR] Archivo no encontrado")
            return
        name = os.path.basename(path)
        with open(path, "rb") as f:
            data = f.read()
        payload = name.encode() + b"\x00" + data
        try:
            ciphertext = self.session.encrypt_for_contact(contact_fp, payload)
        except Exception as e:
            self.query_one("#chat_log", Log).write(f"[ERROR] No se puede cifrar archivo: {e}")
            return
        ip, port = contact_fp.split('@')[1].split(":")
        frame = encode_frame(TYPE_FILE, ciphertext)
        self.transport.send(frame, (ip, int(port)))
        self.query_one("#chat_log", Log).write(f"[TX FILE] {name}")

    # =========================================================
    #  RECEPCIÓN
    # =========================================================
    async def _recv_loop(self):
        while True:
            item = await self.recv_queue.get()
            addr = item.get("from")
            payload = item.get("payload", b"")
            try:
                ftype, pl = decode_frame(payload)
            except Exception:
                self.query_one("#chat_log", Log).write(f"[RX RAW] {addr}: {payload[:80]!r}")
                continue
            log = self.query_one("#chat_log", Log)
            if ftype == TYPE_HELLO:
                log.write(f"[HELLO RX] {addr}")
            elif ftype == TYPE_HELLO_ACK:
                log.write(f"[HELLO_ACK RX] {addr}")
            elif ftype == TYPE_MSG:
                log.write(f"[MSG RX] {addr}")
            elif ftype == TYPE_FILE:
                log.write(f"[FILE RX] {addr}")
            else:
                log.write(f"[??] Tipo {ftype} desde {addr}")

    # =========================================================
    #  BOTONES
    # =========================================================
    async def on_button_pressed(self, event: Button.Pressed):
        btn = event.button.id
        log = self.query_one("#chat_log", Log)

        if not self.logged_in and btn != "btn_login":
            log.write("[WARN] Debes iniciar sesión primero")
            return

        if btn == "btn_login":
            self.safe_task(self.action_login())

        # ----------------- AÑADIR CONTACTO -----------------
        elif btn == "btn_add":
            if self.add_contact_container:
                self.add_contact_container.remove()

            self.add_contact_container = Container(id="add_contact_inline", classes="vertical")
            self.main_container.mount(self.add_contact_container)

            name_input = Input(placeholder="Nombre", id="add_name")
            ip_input = Input(placeholder="IP", id="add_ip")
            port_input = Input(placeholder="Puerto", id="add_port")
            ok_btn = Button("OK", id="add_ok")

            self.add_contact_container.mount(Static("Añadir contacto"))
            self.add_contact_container.mount(name_input)
            self.add_contact_container.mount(ip_input)
            self.add_contact_container.mount(port_input)
            self.add_contact_container.mount(ok_btn)

            self.set_focus(name_input)

        # ----------------- BOTÓN OK DEL ADD / BORRAR -----------------
        elif btn == "add_ok" or btn == "btn_del":
            if btn == "add_ok" and self.add_contact_container:
                name = self.query_one("#add_name", Input).value.strip()
                ip = self.query_one("#add_ip", Input).value.strip()
                port_text = self.query_one("#add_port", Input).value.strip()

                if not name or not ip or not port_text:
                    log.write("[ERROR] Todos los campos son requeridos")
                    return
                try:
                    port = int(port_text)
                except ValueError:
                    log.write("[ERROR] Puerto inválido")
                    return

                self.safe_task(self.action_add_contact(name, ip, port))
                self.add_contact_container.remove()
                self.add_contact_container = None

            if btn == "btn_del":
                table = self.query_one("#contacts_table", DataTable)
                if table.row_count == 0:
                    log.write("[WARN] No hay contactos para eliminar")
                    return

                async def confirm_delete(name_val: str):
                    await self.action_delete_contact_by_name(name_val.strip())

                await self.push_screen(PromptScreen("Eliminar contacto", "Nombre", confirm_delete))

        # ----------------- LISTAR CONTACTOS -----------------
        elif btn == "btn_list":
            self._refresh_contacts_table()
            log.write("[CONTACTOS]")
            for fp, info in self.contacts.list_contacts():
                log.write(f"- {info.get('name')} → {fp}")

        # ----------------- LOGOUT -----------------
        elif btn == "btn_logout":
            delete_user_profile()
            log.write("[INFO] Sesión borrada. Saliendo...")
            self.safe_task(self.action_quit())

        # ----------------- ENVIAR MENSAJE -----------------
        elif btn == "btn_send":
            inp = self.query_one("#msg_input", Input)
            text = inp.value.strip()
            inp.value = ""
            table = self.query_one("#contacts_table", DataTable)
            if table.row_count == 0:
                log.write("[WARN] No hay contactos")
                return
            row = table.cursor_row
            if row is None:
                row = 0
            fp = table.get_row(row)[1]
            self.safe_task(self._send_text_to_fp(fp, text))

        # ----------------- ENVIAR ARCHIVO -----------------
        elif btn == "btn_file":
            table = self.query_one("#contacts_table", DataTable)
            if table.row_count == 0:
                log.write("[WARN] No hay contactos")
                return
            row = table.cursor_row
            if row is None:
                row = 0
            fp = table.get_row(row)[1]

            async def choose_file(path):
                await self._send_file_to_fp(fp, path)

            await self.push_screen(PromptScreen("Enviar archivo", "Ruta del archivo", choose_file))

    async def on_unmount(self):
        if self._recv_task:
            self._recv_task.cancel()