🔐 MESSENGER SEGURO CON DNI ELECTRÓNICO (DNIe)
📘 DESCRIPCIÓN DEL PROYECTO

Este proyecto implementa un chat seguro en Python que utiliza criptografía de clave pública (X25519) y cifrado simétrico ChaCha20Poly1305 para proteger la comunicación entre usuarios.

Cada usuario se identifica mediante un DNI electrónico (DNIe) y la clave pública del DNI se puede usar para autenticar y proteger el intercambio de claves. El sistema garantiza que los mensajes solo puedan ser descifrados por el destinatario correcto, implementando cifrado extremo a extremo (E2EE).

El objetivo del proyecto es combinar criptografía simétrica/asimétrica, comunicación segura y gestión de contactos, todo integrado en un entorno TUI (Textual) para la interacción.

🧩 FUNCIONALIDADES PRINCIPALES

✅ Registro de contactos mediante nombre, IP y puerto
✅ Intercambio seguro de claves públicas (handshake HELLO / HELLO_ACK)
✅ Cifrado de mensajes y archivos con ChaCha20Poly1305 derivado de X25519
✅ Recepción y descifrado seguro de mensajes y archivos
✅ Gestión de contactos persistente con huella (fingerprint)
✅ Interfaz TUI amigable con log de mensajes RX/TX
✅ Autenticación opcional mediante DNIe (dnie_auth.py)
✅ Compatible con Windows y Linux

🗂️ ESTRUCTURA DEL PROYECTO
Messenger_DNIe/
│
├── main.py                  → Programa principal (inicia TUI y transporte)
├── tui_app.py               → Interfaz TUI principal y lógica de eventos
├── network_protocol.py      → Funciones de codificación/decodificación de frames UDP
├── network_transport.py     → Gestión de transporte UDP/Socket
├── state_session.py         → Estado de sesión segura (X25519 + ChaCha20Poly1305)
├── state_contacts.py        → Gestión de contactos persistente
├── crypto_keys.py           → Generación y gestión de pares de claves (locales y contactos)
├── dnie_auth.py             → Funciones para autenticación y uso de DNIe
├── user_profile.py          → Funciones de creación y borrado de perfil de usuario
├── received_files/          → Carpeta para almacenar archivos recibidos
└── profiles/                → Carpeta con datos de perfil local de cada usuario

⚙️ INSTALACIÓN Y CONFIGURACIÓN
1️⃣ REQUISITOS

Python 3.10 o superior

Lector de DNIe funcional (opcional para autenticación de clave pública)

2️⃣ INSTALAR DEPENDENCIAS PYTHON

Desde CMD o PowerShell, dentro de la carpeta del proyecto:

pip install cryptography textual

🧠 FUNCIONAMIENTO GENERAL

El programa se ejecuta desde línea de comandos, y la interfaz permite agregar contactos, enviar y recibir mensajes cifrados, y transferir archivos de forma segura.
Cada usuario genera un par de claves X25519 al iniciar la aplicación, y el intercambio de claves públicas se realiza automáticamente mediante el handshake HELLO / HELLO_ACK.

Si se dispone de un DNIe, el módulo dnie_auth.py permite autenticar al usuario y proteger el intercambio de claves mediante la clave pública del chip.

💻 COMANDOS PRINCIPALES EN TUI

🔹 AGREGAR CONTACTO

:add nombre ip puerto


Ejemplo:

:add Bob 127.0.0.1 5001


Envía un HELLO automáticamente para obtener la clave pública del contacto.

🔹 LISTAR CONTACTOS

:list


Muestra todos los contactos registrados con su fingerprint.

🔹 ENVIAR MENSAJE

:msg nombre mensaje


Ejemplo:

:msg Bob Hola Bob, ¿cómo estás?


Cifra el mensaje con la clave derivada X25519/ChaCha20Poly1305 y lo envía al contacto.

🔹 ENVIAR ARCHIVO

:file nombre ruta


Ejemplo:

:file Bob C:\Users\Edgar\Documents\archivo.pdf


El archivo se cifra y se envía al contacto.

🔹 ELIMINAR CONTACTO

:del nombre


Borra un contacto de la lista persistente.

🔹 CERRAR SESIÓN

:logout


Borra el perfil local y cierra la aplicación.

🧪 FLUJO DE PRUEBA COMPLETO

Abrir dos CMD (Alice y Bob) en el mismo ordenador o distintos.

Iniciar python main.py en cada CMD.

Agregar el contacto correspondiente en cada instancia:

Alice → :add Bob 127.0.0.1 5001
Bob   → :add Alice 127.0.0.1 5000


Comprobar handshake automático (HELLO / HELLO_ACK).

Enviar mensaje:

Alice → :msg Bob Hola Bob!
Bob   → :msg Alice Hola Alice!


Enviar archivo:

Alice → :file Bob ruta/al/archivo.txt


Listar contactos y eliminar si es necesario:

:list
:del Bob

🧠 SEGURIDAD IMPLEMENTADA

Cifrado simétrico: ChaCha20Poly1305

Intercambio de claves E2EE: X25519

Handshake automático: HELLO / HELLO_ACK

Mensajes y archivos cifrados antes de enviarse por UDP

Claves públicas de contactos registradas en ContactBook

Autenticación opcional mediante DNIe usando dnie_auth.py

⚠️ LIMITACIONES / KNOWN ISSUES

Solo soporta un puerto por usuario; si Alice y Bob corren en el mismo puerto, falla.

No hay detección de IP duplicada o ataques MITM.

Manejo de errores en descifrado limitado: si falla, solo se registra un error en log.

💡 RECOMENDACIÓN

Ejecuta cada instancia de usuario en puertos distintos.

Mantén el código principal estable en la rama main.

Para pruebas locales, usar localhost y puertos separados para cada usuario.

👩‍💻 AUTORES Y CRÉDITOS

Proyecto desarrollado para la asignatura SEGURIDAD EN REDES Y SERVICIOS (2025).
Desarrollado por: Edgar González y Jorge Martín

Lenguaje: Python 3.10
Dependencias:

cryptography

textual

📄 LICENCIA

Uso académico y educativo.
Código abierto para fines formativos y demostrativos.
