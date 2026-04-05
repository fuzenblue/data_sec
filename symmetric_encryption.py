#pip install cryptography

import os
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# --- Key generation (do this once; store the key securely) ---
key = os.urandom(32)           # 256-bit AES key

# --- Sample dataset (e.g. sensitive user records) ---
dataset = [
    {"id": 1, "name": "Alice", "salary": 95000},
    {"id": 2, "name": "Bob",   "salary": 82000},
]

# --- Encryption ---
def encrypt_dataset(data: list, key: bytes) -> dict:
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)           # 96-bit nonce, unique per encryption
    plaintext = json.dumps(data).encode()
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)
    return {"nonce": nonce.hex(), "ciphertext": ciphertext.hex()}

# --- Decryption ---
def decrypt_dataset(payload: dict, key: bytes) -> list:
    aesgcm = AESGCM(key)
    nonce      = bytes.fromhex(payload["nonce"])
    ciphertext = bytes.fromhex(payload["ciphertext"])
    plaintext  = aesgcm.decrypt(nonce, ciphertext, None)
    return json.loads(plaintext)

# --- Usage ---
encrypted = encrypt_dataset(dataset, key)
print("Encrypted:", encrypted["ciphertext"][:32], "...")

recovered = decrypt_dataset(encrypted, key)
print("Decrypted:", recovered)
# → [{'id': 1, 'name': 'Alice', 'salary': 95000}, ...]