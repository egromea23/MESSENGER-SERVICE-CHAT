# state_session.py
"""
Estado de sesión para cada peer:
Almacena la clave simétrica compartida y métodos para cifrar/descifrar.
Usa libsodium SecretBox (XSalsa20-Poly1305) o ChaCha20-Poly1305 si se prefiere.
Aquí usamos SecretBox (PyNaCl) para simplicidad.
"""
# state_session.py
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
import os
from cryptography.hazmat.primitives import serialization

class SecureSession:
    """
    Sesión segura basada en X25519 y ChaCha20Poly1305.
    Genera claves locales y permite cifrar/descifrar mensajes con claves de contacto.
    """

    def __init__(self):
        # Genera par de claves X25519 local si no existe
        self.private_key = x25519.X25519PrivateKey.generate()
        self.public_key_bytes = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        # Diccionario de claves públicas de contactos {fingerprint: bytes}
        self.contacts_pubkeys = {}

    def register_contact_pubkey(self, fingerprint: str, pubkey_bytes: bytes):
        """Guarda la clave pública de un contacto"""
        self.contacts_pubkeys[fingerprint] = pubkey_bytes

    def get_public_key_bytes(self) -> bytes:
        """Devuelve la clave pública local en bytes"""
        return self.public_key_bytes

    def encrypt_for_contact(self, fingerprint: str, plaintext: bytes) -> bytes:
        """Cifra el mensaje para el contacto usando ChaCha20Poly1305 derivado de X25519"""
        if fingerprint not in self.contacts_pubkeys:
            raise ValueError(f"Clave pública de contacto {fingerprint} desconocida")
        shared_key = self.private_key.exchange(x25519.X25519PublicKey.from_public_bytes(
            self.contacts_pubkeys[fingerprint]
        ))
        aead = ChaCha20Poly1305(shared_key[:32])
        nonce = os.urandom(12)
        return nonce + aead.encrypt(nonce, plaintext, None)

    def decrypt_from_contact(self, fingerprint: str, ciphertext: bytes) -> bytes:
        """Descifra mensaje recibido del contacto"""
        if fingerprint not in self.contacts_pubkeys:
            raise ValueError(f"Clave pública de contacto {fingerprint} desconocida")
        shared_key = self.private_key.exchange(x25519.X25519PublicKey.from_public_bytes(
            self.contacts_pubkeys[fingerprint]
        ))
        aead = ChaCha20Poly1305(shared_key[:32])
        nonce = ciphertext[:12]
        data = ciphertext[12:]
        return aead.decrypt(nonce, data, None)
