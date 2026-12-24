"""Start one API worker. LAN mode requires an explicit private IPv4 address."""

from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import argparse
import os
import uvicorn
from backend.api import create_app


def certificate(base, ip):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    directory = Path(base)
    keyfile = directory / f"{ip}.key"
    certfile = directory / f"{ip}.pem"
    now = datetime.now(timezone.utc)
    if (
        certfile.is_file()
        and keyfile.is_file()
        and x509.load_pem_x509_certificate(certfile.read_bytes()).not_valid_after_utc
        > now
    ):
        cert = x509.load_pem_x509_certificate(certfile.read_bytes())
    else:
        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Video.ai LAN")])
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=90))
            .add_extension(
                x509.SubjectAlternativeName([x509.IPAddress(ip)]), critical=False
            )
            .sign(key, hashes.SHA256())
        )
        keyfile.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        keyfile.chmod(0o600)
        certfile.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    print("Certificate SHA256:", cert.fingerprint(hashes.SHA256()).hex(), flush=True)
    return {"ssl_keyfile": str(keyfile), "ssl_certfile": str(certfile)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", default=os.getenv("VIDEOAI_HOME", "state"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--lan", type=IPv4Address)
    args = parser.parse_args()
    app = create_app(args.home)
    options = {}
    host = "127.0.0.1"
    if args.lan:
        if not any(
            args.lan in IPv4Network(n)
            for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        ):
            parser.error("Supply a private LAN IPv4 address only")
        host = str(args.lan)
        options = certificate(args.home, args.lan)
        print("Single-use pairing code (120 s):", app.state.access.issue(), flush=True)
    tokenfile = Path(args.home) / "host.token"
    tokenfile.write_text(app.state.access.local, encoding="ascii")
    tokenfile.chmod(0o600)
    try:
        uvicorn.run(
            app,
            host=host,
            port=args.port,
            access_log=False,
            proxy_headers=False,
            **options,
        )
    finally:
        tokenfile.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
