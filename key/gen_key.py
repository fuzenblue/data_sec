import os

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

private_key_path = "key/private_key.pem"
public_key_path = "key/public_key.pem"
key_size = 2048

private_dir = os.path.dirname(private_key_path)
public_dir = os.path.dirname(public_key_path)

private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
public_key = private_key.public_key()

private_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)
public_pem = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
)

with open(private_key_path, "wb") as private_file:
    private_file.write(private_pem)

with open(public_key_path, "wb") as public_file:
    public_file.write(public_pem)
