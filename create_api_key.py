"""Create a new API key: prints the raw key ONCE and the registry entry (hash only) to paste into config/api_keys.json.

    python create_api_key.py <hr|finance|general> <key_id>
"""
import hashlib
import json
import secrets
import sys

from security import TEAM_ACCESS

if len(sys.argv) != 3 or sys.argv[1] not in TEAM_ACCESS:
    sys.exit(f"Usage: python create_api_key.py <{'|'.join(TEAM_ACCESS)}> <key_id>")

team, key_id = sys.argv[1:]
raw = f"sk_{team}_{secrets.token_urlsafe(24)}"
print("Raw key (shown once, store it safely):", raw)
print(json.dumps({"key_id": key_id, "sha256": hashlib.sha256(raw.encode()).hexdigest(), "team": team, "revoked": False}, indent=2))
