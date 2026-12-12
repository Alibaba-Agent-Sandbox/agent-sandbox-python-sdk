"""Carry a resolved template identity when resuming a named sandbox query."""
import base64
from binascii import Error as Base64Error
import json


_TOKEN_PREFIX = "asbx-name-v1."


def _cursor(team, name, anchor, mode, token):
    payload = json.dumps([team, name, anchor, mode, token], ensure_ascii=False, separators=(",", ":")).encode()
    return _TOKEN_PREFIX + base64.urlsafe_b64encode(payload).decode().rstrip("=")


def _read_cursor(token, team, name, mode):
    try:
        data = token.removeprefix(_TOKEN_PREFIX)
        decoded = json.loads(base64.b64decode(data + "=" * (-len(data) % 4), altchars=b"-_", validate=True))
        if isinstance(decoded, list) and len(decoded) == 5 and all(isinstance(s, str) and s for s in decoded):
            saved_team, saved_name, anchor, route, cursor = decoded
            if saved_team == team and saved_name == name and route == mode:
                return anchor, cursor
    except (ValueError, UnicodeError, Base64Error):
        pass
    raise ValueError("next_token does not match this template-name query")
