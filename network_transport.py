# network_transport.py
import asyncio
import os
from config import UDP_PORT, CID_BYTES, LOCAL_BIND

class UDPProtocol(asyncio.DatagramProtocol):
    def __init__(self, recv_queue: asyncio.Queue, cid: bytes):
        self.transport = None
        self.recv_queue = recv_queue
        self.cid = cid

    def connection_made(self, transport):
        self.transport = transport
        addr = transport.get_extra_info("sockname")
        print(f"[*] UDP escuchando en {addr}")

    def datagram_received(self, data: bytes, addr):
        # Si el paquete tiene al inicio un CID (len == CID_BYTES) lo extraemos
        payload = data
        if len(data) >= len(self.cid) and data[:len(self.cid)] != b"\x00" * len(self.cid):
            payload = data[len(self.cid):]
            recv_info = {"from": addr, "cid": data[:len(self.cid)], "payload": payload}
        else:
            recv_info = {"from": addr, "cid": None, "payload": payload}

        try:
            self.recv_queue.put_nowait(recv_info)
        except asyncio.QueueFull:
            print("[!] recv_queue llena, descartando paquete")

    def error_received(self, exc):
        print("[!] Error UDP:", exc)

    def sendto(self, payload: bytes, addr, cid: bytes = None):
        if cid is None:
            cid = self.cid
        packet = cid + payload
        if self.transport:
            self.transport.sendto(packet, addr)
        else:
            raise RuntimeError("Transporte UDP no inicializado")


class UDPTransport:
    def __init__(self, recv_queue: asyncio.Queue, port: int = UDP_PORT, bind_addr: str = LOCAL_BIND):
        self.recv_queue = recv_queue
        self.port = port
        self.bind_addr = bind_addr
        self.cid = os.urandom(CID_BYTES)
        self.protocol = None
        self._transport = None

    @property
    def local_cid(self):
        return self.cid

    async def start(self):
        loop = asyncio.get_running_loop()
        self.protocol = UDPProtocol(self.recv_queue, self.cid)
        self._transport, _ = await loop.create_datagram_endpoint(
            lambda: self.protocol,
            local_addr=(self.bind_addr, self.port)
        )
        print(f"[*] UDPTransport iniciado en {self.bind_addr}:{self.port} CID={self.cid.hex()}")

    def send(self, payload: bytes, addr, cid: bytes = None):
        if not self.protocol:
            raise RuntimeError("Transporte no iniciado")
        self.protocol.sendto(payload, addr, cid)

    def send_to_contact(self, contact_info, frame: bytes):
        ip = contact_info.get("ip")
        port = contact_info.get("port")
        if not ip or not port:
            raise RuntimeError("IP/puerto del contacto no definido")
        self.send(frame, (ip, port))
