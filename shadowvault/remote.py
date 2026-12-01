"""Small authenticated HTTP client for the ShadowVault backup server."""
import json, os, re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from . import core

ID_RE = re.compile(r"^[a-f0-9]{32}$")

def settings():
    base = os.environ.get("SHADOWVAULT_SERVER_URL", "http://127.0.0.1:8765").rstrip("/")
    token = os.environ.get("SHADOWVAULT_SERVER_TOKEN", "")
    if len(token) < 24:
        raise core.VaultError("Set SHADOWVAULT_SERVER_TOKEN in the terminal before launching ShadowVault.")
    return base, token

def request(path, method="GET", data=None):
    base, token = settings()
    req = Request(base + path, data=data, method=method, headers={"Authorization":"Bearer " + token, "Content-Type":"application/octet-stream"})
    try:
        with urlopen(req, timeout=20) as response: return response.read()
    except HTTPError as e:
        detail = e.read(500).decode(errors="replace")
        raise core.VaultError(f"Backup server returned HTTP {e.code}: {detail}") from e
    except (URLError, TimeoutError) as e:
        raise core.VaultError(f"Could not reach backup server: {e}") from e

def upload(oid):
    if not ID_RE.fullmatch(oid): raise core.VaultError("Invalid object ID.")
    path = core.OBJECTS / (oid + ".svxobj")
    if not path.is_file(): raise core.VaultError("Local encrypted object not found.")
    result = json.loads(request("/objects/" + oid, "PUT", path.read_bytes()))
    core.log("remote_upload", oid)
    return result

def list_objects():
    return json.loads(request("/objects"))

def fetch(oid):
    if not ID_RE.fullmatch(oid): raise core.VaultError("Invalid object ID.")
    data = request("/objects/" + oid)
    if not data.startswith(core.MAGIC): raise core.VaultError("Server returned an invalid encrypted object.")
    core.dirs()
    target = core.OBJECTS / (oid + ".svxobj")
    temp = target.with_suffix(".download")
    temp.write_bytes(data); temp.replace(target)
    core.log("remote_fetch", oid)
    return len(data)

