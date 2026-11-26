#!/usr/bin/env python3
"""Függőség nélküli első konfiguráció; meglévő .env fájlt nem ír felül."""

import argparse
import os
from pathlib import Path
import re
import secrets

parser = argparse.ArgumentParser(description="Első konfiguráció")
group = parser.add_mutually_exclusive_group(required=True)
group.add_argument(
    "--dev", action="store_true", help="Helyi fejlesztés http://127.0.0.1:8000 címen"
)
group.add_argument(
    "--domain", help="Éles domain, protokoll és útvonal nélkül, pl. iskola.example.hu"
)
args = parser.parse_args()
if args.domain and not re.fullmatch(
    r"(?=.{1,253}$)[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?", args.domain
):
    parser.error(
        "Csak domainnév adható meg; ékezetes domainhez punycode alakot használj."
    )
path = Path(__file__).resolve().parent.parent / ".env"
if path.exists():
    parser.error("A .env már létezik. Kézzel módosítsd; nem írjuk felül.")
admin = "szerkesztoseg-" + secrets.token_hex(10) + "/"
domain = args.domain or "localhost"
body = "\n".join(
    [
        "# Titkos konfiguráció. Ne commitold / ne oszd meg!",
        f"DEBUG={1 if args.dev else 0}",
        f"SECRET_KEY={secrets.token_urlsafe(64)}",
        "ALLOWED_HOSTS=localhost,127.0.0.1" if args.dev else f"ALLOWED_HOSTS={domain}",
        (
            "CSRF_TRUSTED_ORIGINS="
            if args.dev
            else f"CSRF_TRUSTED_ORIGINS=https://{domain}"
        ),
        f"ADMIN_PATH={admin}",
        f"DOMAIN={domain}",
        "TRUST_PROXY=0" if args.dev else "TRUST_PROXY=1",
        "",
    ]
)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as f:
    f.write(body)
print("A konfiguráció elkészült. Az adminhoz tartozó cím:")
print(("http://127.0.0.1:8000/" if args.dev else f"https://{domain}/") + admin)
print(
    "Nincs alapértelmezett jelszó. Következő lépés: migrate, createsuperuser, enroll_totp."
)
