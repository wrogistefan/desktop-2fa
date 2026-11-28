"""Run copied helpers outside the checkout with a wheel-installed interpreter."""

import argparse
import importlib.metadata
import runpy
import sys
from pathlib import Path


def require(condition) -> None:
    if not condition:
        raise RuntimeError("Installed wheel isolation/coexistence gate failed")


def openssl_check() -> None:
    import ssl

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    require(
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).minimum_version
        >= ssl.TLSVersion.TLSv1_2
    )
    # Synthetic-only key/nonce/data, no vault, socket or persisted ciphertext.
    cipher = AESGCM(bytes(range(32)))
    encrypted = cipher.encrypt(bytes(range(12)), b"synthetic-coexistence", b"test")
    require(
        cipher.decrypt(bytes(range(12)), encrypted, b"test") == b"synthetic-coexistence"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--order", choices=("native-first", "openssl-first"), required=True
    )
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    import desktop_2fa
    from desktop_2fa.transfer.availability import load_installed

    prefix = Path(sys.prefix).resolve()
    require(sys.prefix != sys.base_prefix)
    require(Path(desktop_2fa.__file__).resolve().is_relative_to(prefix))
    wheel = importlib.metadata.distribution("desktop-2fa").read_text("WHEEL")
    require(wheel is not None and "Root-Is-Purelib: false" in wheel)
    require(wheel is not None and "Tag: py3-none-" in wheel and "-any" not in wheel)
    if args.order == "openssl-first":
        openssl_check()
    library = load_installed()
    openssl_check()
    require(library is not None)
    # Only the copied synthetic peer helpers are added, never package sources.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.argv = ["check_textual.py", "--installed", "--count", str(args.count)]
    runpy.run_path(
        str(Path(__file__).with_name("check_textual.py")), run_name="__main__"
    )
    openssl_check()
    print(f"Installed host wheel and OpenSSL coexistence passed: {args.order}")


if __name__ == "__main__":
    main()
