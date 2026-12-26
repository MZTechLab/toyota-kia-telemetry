"""Interaktywna konfiguracja w wolumenie kontenera."""
import getpass
import json
import os
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

if not sys.stdin.isatty():
    sys.exit("Uruchom w terminalu interaktywnym.")
os.umask(0o077)
dest = Path("/data/settings.json")
if dest.exists() and input("Zastąpić ustawienia dla tego samego auta? [tak/N] ") != "tak":
    sys.exit("Anulowano.")
username = input("E-mail konta producenta: ").strip()
password = getpass.getpass("Hasło konta producenta: ")
login = input("Nowy login do panelu WWW (litery ASCII i cyfry): ").strip()
secret = getpass.getpass("Osobne hasło do panelu WWW (min. 12 znaków): ")
if not username or not password or not login.isascii() or not login.isalnum():
    sys.exit("Sprawdź dane i login panelu.")
if len(secret) < 12 or secret == password or secret != getpass.getpass("Powtórz hasło WWW: "):
    sys.exit("Hasło WWW musi być inne, wystarczająco długie i powtórzone bez błędu.")
settings = {"account": {"username": username, "password": password},
            "users": {login: generate_password_hash(secret)}}
temp = dest.with_suffix(".tmp")
temp.write_text(json.dumps(settings))
temp.replace(dest)
print("Zapisano ustawienia w wolumenie. Uruchom ponownie usługę.")
