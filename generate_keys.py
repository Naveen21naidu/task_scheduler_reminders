
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
import base64

# Generate a VAPID private key using the P-256 curve
private_key = ec.generate_private_key(ec.SECP256R1())

# Generate the public key in uncompressed X9.62 format
public_bytes = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.X962,
    format=serialization.PublicFormat.UncompressedPoint
)

# Export private key as DER (not PEM)
private_der = private_key.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)

# Encode both keys using URL-safe Base64 without padding
public_key_b64 = base64.urlsafe_b64encode(
    public_bytes
).rstrip(b"=").decode("ascii")

private_key_b64 = base64.urlsafe_b64encode(
    private_der
).rstrip(b"=").decode("ascii")

print("VAPID_PUBLIC_KEY=" + public_key_b64)
print("VAPID_PRIVATE_KEY=" + private_key_b64)
