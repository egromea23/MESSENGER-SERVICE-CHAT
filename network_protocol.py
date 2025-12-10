# network_protocol.py
"""
Codificación/decodificación de frames del mini-protocolo.
Formato simplificado (binario):
- 1 byte: tipo
- 8 bytes: CID (opcional, el transporte ya lo adjunta)
- payload: variable

Tipos:
1 = HELLO
2 = HELLO_ACK
3 = MSG (mensaje cifrado)
4 = FILE (archivo)
"""

import struct

TYPE_HELLO = 1
TYPE_HELLO_ACK = 2
TYPE_MSG = 3
TYPE_FILE = 4

def encode_frame(frame_type: int, payload: bytes) -> bytes:
    # 1 byte tipo + payload
    return bytes([frame_type]) + payload

def decode_frame(data: bytes):
    if len(data) < 1:
        raise ValueError("Frame demasiado corto")
    frame_type = data[0]
    payload = data[1:]
    return frame_type, payload
