# main.py
import asyncio
from tui_app import MessengerApp
from network_transport import UDPTransport
from state_contacts import ContactBook
from state_session import SecureSession


async def main():
    # Cola de recepción
    recv_queue = asyncio.Queue()

    # Estados
    contacts = ContactBook()
    session = SecureSession()

    # Transporte UDP (bind se hace en login)
    transport = UDPTransport(recv_queue=recv_queue)

    # Perfil inicial
    profile = {"registered": False}

    # Crear la App TUI con tus parámetros
    app = MessengerApp(
        transport=transport,
        contacts=contacts,
        recv_queue=recv_queue,
        session=session,
        profile=profile
    )

    await app.run_async()


if __name__ == "__main__":
    asyncio.run(main())