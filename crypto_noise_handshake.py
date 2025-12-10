# crypto_noise_handshake.py
"""
Handshake simplificado estilo Noise IK.
- El iniciador genera una efímera y envía su pub efímero + su static_pub firmada (si aplica)
- El receptor computa DHs y ambos derivan una clave compartida con HKDF.
NOTA: Esto es una implementación didáctica. Para seguridad fuerte usa una librería Noise completa.
"""

import nacl.utils
from nacl.bindings import crypto_scalarmult
from nacl.hash import blake2b
import hmac
import hashlib


def hkdf(chaining_key: bytes, input_key_material: bytes, info: bytes = b"", length: int = 32):
    """
    HKDF simplificado usando HMAC-SHA256
    Return: key of 'length' bytes
    """
    # Extract
    prk = hmac.new(chaining_key, input_key_material, hashlib.sha256).digest()
    # Expand
    t = b""
    okm = b""
    counter = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha256).digest()
        okm += t
        counter += 1
    return okm[:length]


def derive_shared_key_from_dh(sk_local, pk_remote):
    """
    ECDH X25519 scalar mult -> derive key via HKDF(blake2b) for symmetric use.
    sk_local: PrivateKey (PyNaCl)
    pk_remote: PublicKey (PyNaCl)
    """
    dh = crypto_scalarmult(bytes(sk_local), bytes(pk_remote))
    # Usa blake2b para mezclar la DH y obtener chaining key inicial
    ck = blake2b(dh, digest_size=32)
    # Deriva 32 bytes para usar como clave simétrica
    sym = hkdf(ck, dh, info=b"noise-derived-key", length=32)
    return sym  # 32 bytes
