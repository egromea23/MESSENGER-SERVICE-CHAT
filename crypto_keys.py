# crypto_keys.py
"""
Generación y serialización de claves Noise (X25519) usando PyNaCl.
Proporciona funciones para crear par (sk,pk), exportar/importar en base64 y fingerprint.
"""

from nacl.public import PrivateKey, PublicKey
import base64
import hashlib


def generate_noise_keypair():
    sk = PrivateKey.generate()
    pk = sk.public_key
    return sk, pk


def export_private_key_b64(sk: PrivateKey):
    return base64.b64encode(bytes(sk)).decode()


def export_public_key_b64(pk: PublicKey):
    return base64.b64encode(bytes(pk)).decode()


def import_private_key_b64(b64: str) -> PrivateKey:
    raw = base64.b64decode(b64)
    return PrivateKey(raw)


def import_public_key_b64(b64: str) -> PublicKey:
    raw = base64.b64decode(b64)
    return PublicKey(raw)


def fingerprint_public_key(pk: PublicKey):
    """
    Huella SHA256 en hex de la clave pública (útil para mostrar en ContactBook).
    """
    h = hashlib.sha256(bytes(pk)).hexdigest()
    return h