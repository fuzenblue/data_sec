#pip install cryptography
import os

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization

# --- Key pair generation ---
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)
public_key = private_key.public_key()

# Serialize keys to PEM (for storage / sharing)
priv_pem = private_key.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption()
)
pub_pem = public_key.public_bytes(
    serialization.Encoding.PEM,
    serialization.PublicFormat.SubjectPublicKeyInfo
)

# --- Encryption (sender uses public key) ---
def rsa_encrypt(message: bytes, pub_key) -> bytes:
    return pub_key.encrypt(
        message,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

# --- Decryption (recipient uses private key) ---
def rsa_decrypt(ciphertext: bytes, priv_key) -> bytes:
    return priv_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

# --- Usage: encrypt an AES key for safe transmission ---
aes_key = os.urandom(32)
enc_key  = rsa_encrypt(aes_key, public_key)
dec_key  = rsa_decrypt(enc_key, private_key)

print("AES Key:", aes_key.hex())              # ค่า plaintext
print("\n Encrypted Key:", enc_key.hex())        # ค่า ciphertext
print("\n Decrypted Key:", dec_key.hex())        # ค่าหลังถอดรหัส
print("\n Private Key:", priv_pem)               # private key (PEM)
print("\n Public Key:", pub_pem)                 # public key (PEM)

print("\n Keys match:", aes_key == dec_key)   # → True
print("Ciphertext length:", len(enc_key), "bytes")