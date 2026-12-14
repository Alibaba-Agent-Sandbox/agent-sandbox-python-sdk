"""Template prefix and named sandbox continuations."""
import base64
from binascii import Error as Base64Error
import json


_TOKEN_PREFIX = "asbx-name-v1."


def _prefix_parts(token):
    # A native cursor resumes the ordinary range. Only managed has a phase-start marker.
    if token.startswith("tpl:managed:"):
        return "managed", token.removeprefix("tpl:managed:")
    if token.startswith("tpl:ordinary:") and token != "tpl:ordinary:":
        return "ordinary", token.removeprefix("tpl:ordinary:")
    return "ordinary", token


def _cursor(team, name, anchor, token):
    payload = json.dumps([team, name, anchor, "pop", token], ensure_ascii=False, separators=(",", ":")).encode()
    return _TOKEN_PREFIX + base64.urlsafe_b64encode(payload).decode().rstrip("=")


def _read_cursor(token, team, name):
    try:
        data = token.removeprefix(_TOKEN_PREFIX)
        decoded = json.loads(base64.b64decode(data + "=" * (-len(data) % 4), altchars=b"-_", validate=True))
    except (ValueError, UnicodeError, Base64Error):
        return None, token
    # A service cursor can share the prefix without carrying a template identity.
    if not (isinstance(decoded, list) and len(decoded) == 5 and decoded[3] == "pop"
            and all(isinstance(s, str) and s for s in decoded)):
        return None, token
    if decoded[:2] != [team, name]:
        raise ValueError("next_token does not match this template-name query")
    return decoded[2], decoded[4]
