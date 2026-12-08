"""Marke vor dem Bauen in tauri.conf.json einsetzen (README „Marke“). Aufruf im Release-Workflow:

    APP_NAME=… APP_IDENTIFIER=… UPDATER_PUBKEY=… GITHUB_REPOSITORY=konto/repo python werkzeuge/marke_einsetzen.py

Im Repo steht die Konfiguration neutral und ohne Update-Schlüssel. Ohne UPDATER_PUBKEY bricht der Release ab: Eine App ohne
Schlüssel könnte sich nie aktualisieren. Schreibt den Namen zusätzlich nach $GITHUB_ENV (APP_NAME), für den Release-Titel.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
from pathlib import Path

KONF = Path(__file__).resolve().parent.parent / "src-tauri" / "tauri.conf.json"


def einsetzen(konf: dict, env: dict) -> dict:
    wert = lambda n, std="": (env.get(n) or "").strip() or std  # noqa: E731
    name = wert("APP_NAME", "Kassenplatz")
    if not re.fullmatch(r"[0-9A-Za-zÄÖÜäöüß][0-9A-Za-zÄÖÜäöüß .+_-]{0,39}", name):
        raise ValueError(f"APP_NAME ungültig: {name!r}")
    kennung = wert("APP_IDENTIFIER", "app.kassenplatz")
    if not re.fullmatch(r"[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)+", kennung):
        raise ValueError(f"APP_IDENTIFIER ungültig: {kennung!r} (umgekehrte Domain, z. B. de.beispiel.kassenplatz)")
    schluessel = wert("UPDATER_PUBKEY")
    try:
        ok = schluessel and "minisign public key" in base64.b64decode(schluessel, validate=True).decode()
    except ValueError:
        ok = False
    if not ok:
        raise ValueError("UPDATER_PUBKEY fehlt oder ist kein öffentlicher Minisign-Schlüssel (Base64 wie von `tauri signer generate`)")
    repo = wert("GITHUB_REPOSITORY")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}", repo):
        raise ValueError(f"GITHUB_REPOSITORY ungültig: {repo!r}")
    k = json.loads(json.dumps(konf))
    k["productName"] = name
    k["identifier"] = kennung
    k["bundle"]["publisher"] = name
    k["bundle"]["shortDescription"] = name
    k["plugins"]["updater"]["pubkey"] = schluessel
    k["plugins"]["updater"]["endpoints"] = [f"https://github.com/{repo}/releases/latest/download/latest.json"]
    return k


def main() -> int:
    try:
        neu = einsetzen(json.loads(KONF.read_text(encoding="utf-8")), dict(os.environ))
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    KONF.write_text(json.dumps(neu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_ENV"):
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
            f.write(f"APP_NAME={neu['productName']}\n")
    print(f"Marke: {neu['productName']} · {neu['identifier']} · {neu['plugins']['updater']['endpoints'][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
