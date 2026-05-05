import os
from base64 import b64decode, b64encode

from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305


class VaultService:
    KEY_SIZE = 32
    NONCE_SIZE = 12

    @staticmethod
    def generate_key() -> bytes:
        return ChaCha20Poly1305.generate_key()

    @classmethod
    def encrypt(
        cls,
        *,
        plaintext: bytes,
        key: bytes,
        associated_data: bytes | None = None,
    ) -> tuple[bytes, bytes]:
        if len(key) != cls.KEY_SIZE:
            raise ValueError("invalid_chacha20_poly1305_key_length")
        nonce = os.urandom(cls.NONCE_SIZE)
        cipher = ChaCha20Poly1305(key)
        ciphertext = cipher.encrypt(nonce, plaintext, associated_data)
        return nonce, ciphertext

    @classmethod
    def decrypt(
        cls,
        *,
        nonce: bytes,
        ciphertext: bytes,
        key: bytes,
        associated_data: bytes | None = None,
    ) -> bytes:
        if len(key) != cls.KEY_SIZE:
            raise ValueError("invalid_chacha20_poly1305_key_length")
        if len(nonce) != cls.NONCE_SIZE:
            raise ValueError("invalid_chacha20_poly1305_nonce_length")
        cipher = ChaCha20Poly1305(key)
        return cipher.decrypt(nonce, ciphertext, associated_data)

    @staticmethod
    def to_b64(value: bytes) -> str:
        return b64encode(value).decode("utf-8")

    @staticmethod
    def from_b64(value: str) -> bytes:
        return b64decode(value.encode("utf-8"))
