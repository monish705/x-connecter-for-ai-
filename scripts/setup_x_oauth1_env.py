"""Prompt for X OAuth 1.0a credentials and store them in Windows user env vars."""

from __future__ import annotations

import getpass
import os
import subprocess
import sys
import unicodedata
from pathlib import Path


VARS = [
    ("X_API_KEY", "Consumer/API Key"),
    ("X_API_KEY_SECRET", "Consumer/API Key Secret"),
    ("X_ACCESS_TOKEN", "Access Token"),
    ("X_ACCESS_TOKEN_SECRET", "Access Token Secret"),
]
PLUGIN_DIR = Path(__file__).resolve().parents[1]
LOCAL_ENV_FILE = PLUGIN_DIR / ".env"


def _set_user_env(name: str, value: str) -> None:
    if os.name == "nt":
        completed = subprocess.run(
            ["setx", name, value],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or completed.stdout.strip())
        os.environ[name] = value
        return

    raise RuntimeError("This helper currently stores env vars only on Windows.")


def _write_local_env(values: dict[str, str]) -> None:
    lines = [
        "# Local X connector credentials. Do not commit this file.",
        *(f"{name}={value}" for name, value in values.items()),
        "",
    ]
    LOCAL_ENV_FILE.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    print("Paste your X credentials. Input is hidden where your terminal supports it.")
    print("These values are stored in plugins/x/.env and as Windows user environment variables.")
    values: dict[str, str] = {}
    for name, label in VARS:
        value = getpass.getpass(f"{label} ({name}): ").strip()
        if not value:
            print(f"Missing value for {name}. Nothing was changed.", file=sys.stderr)
            return 1
        if not value.isascii():
            bad = [
                f"position {idx + 1}: U+{ord(char):04X} {unicodedata.name(char, 'UNKNOWN')}"
                for idx, char in enumerate(value)
                if not char.isascii()
            ]
            print(f"{name} contains non-ASCII characters:", file=sys.stderr)
            for item in bad:
                print(f"- {item}", file=sys.stderr)
            print("Use the X Developer Console Copy button instead of OCR/screenshots.", file=sys.stderr)
            print("Nothing was changed.", file=sys.stderr)
            return 1
        values[name] = value

    for name, value in values.items():
        _set_user_env(name, value)
    _write_local_env(values)

    print("Stored X OAuth 1.0a credentials.")
    print("Saved fingerprints:")
    for name, value in values.items():
        print(f"- {name}: length={len(value)} starts={value[:4]!r} ends={value[-4:]!r}")
    print(f"The connector will read {LOCAL_ENV_FILE} immediately; restarting Codex is still useful for env vars.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
