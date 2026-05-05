"""Check X connector credentials without posting anything."""

from __future__ import annotations

import importlib.util
from pathlib import Path


SERVER_PATH = Path(__file__).with_name("x_mcp_server.py")


def _load_server_module():
    spec = importlib.util.spec_from_file_location("x_mcp_server", SERVER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {SERVER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    server = _load_server_module()
    result = server.get_authenticated_user()
    user = result.get("user", {})
    print("Connected to X.")
    print(f"Username: {user.get('username')}")
    print(f"User ID: {user.get('id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
