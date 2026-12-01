import os,json,base64,hashlib,secrets,time,uuid
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
ROOT=Path.home()/".shadowvault"; OBJECTS=ROOT/"objects"; CONFIG=ROOT/"config.json"; AUDIT=ROOT/"audit.log"
MAGIC=b"SVXOBJ1\n"
class VaultError(Exception): pass
def dirs(): OBJECTS.mkdir(parents=True,exist_ok=True)
def derive(pw,salt): return hashlib.scrypt(pw.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32)
def log(event,detail=""):
    dirs()
    with AUDIT.open("a") as f: f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{event}\t{detail[:180].replace(chr(10),' ')}\n")
    os.chmod(AUDIT,0o600)
def setup(pw):
    dirs()
    if len(pw)<8: raise VaultError("Password must contain at least 8 characters.")
    if CONFIG.exists(): raise VaultError("Vault already exists.")
    salt=secrets.token_bytes(16); key=derive(pw,salt)
    v=hashlib.sha256(b"ShadowVault verifier"+key).hexdigest()
    CONFIG.write_text(json.dumps({"version":1,"salt":base64.b64encode(salt).decode(),"verifier":v},indent=2)); os.chmod(CONFIG,0o600)
    log("vault_created"); return key
def unlock(pw):
    dirs()
    if not CONFIG.exists(): raise VaultError("No vault exists. Create one first.")
    c=json.loads(CONFIG.read_text()); key=derive(pw,base64.b64decode(c["salt"]))
    if not secrets.compare_digest(hashlib.sha256(b"ShadowVault verifier"+key).hexdigest(),c["verifier"]): raise VaultError("Incorrect password.")
    log("vault_unlocked"); return key
def items():
    dirs(); out=[]
    for p in sorted(OBJECTS.glob("*.svxobj"),key=lambda p:p.stat().st_mtime,reverse=True):
        try:
            h=json.loads(p.read_bytes()[len(MAGIC):].split(b"\n",1)[0])
            out.append({"id":p.stem,"name":h["name"],"size":h["size"],"created":h["created"]})
        except Exception: out.append({"id":p.stem,"name":"Damaged object header","size":0,"created":"—"})
    return out
def encrypt_file(source,key):
    from pathlib import Path
    p=Path(source)
    if not p.is_file(): raise VaultError("Select a regular file.")
    data=p.read_bytes(); oid=uuid.uuid4().hex; nonce=secrets.token_bytes(12)
    h={"id":oid,"name":p.name,"size":len(data),"created":time.strftime("%Y-%m-%d %H:%M:%S")}
    aad=json.dumps(h,sort_keys=True,separators=(",",":")).encode()
    blob=MAGIC+json.dumps(h,sort_keys=True).encode()+b"\n"+nonce+AESGCM(key).encrypt(nonce,data,aad)
    dest=OBJECTS/(oid+".svxobj"); dest.write_bytes(blob); os.chmod(dest,0o600); log("file_encrypted",p.name); return oid
def decrypt(oid,key,dest):
    p=OBJECTS/(oid+".svxobj"); raw=p.read_bytes()
    if not raw.startswith(MAGIC): raise VaultError("Unknown object format.")
    try: hb,rest=raw[len(MAGIC):].split(b"\n",1); h=json.loads(hb)
    except Exception as e: raise VaultError("Object header is damaged.") from e
    if len(rest)<28: raise VaultError("Object is truncated.")
    aad=json.dumps(h,sort_keys=True,separators=(",",":")).encode()
    try: plain=AESGCM(key).decrypt(rest[:12],rest[12:],aad)
    except InvalidTag as e: raise VaultError("Authentication failed: wrong key or modified ciphertext.") from e
    Path(dest).write_bytes(plain); log("file_decrypted",h["name"])
def verify(oid,key):
    import tempfile
    p=OBJECTS/(oid+".svxobj"); raw=p.read_bytes()
    if not raw.startswith(MAGIC): raise VaultError("Unknown object format.")
    hb,rest=raw[len(MAGIC):].split(b"\n",1); h=json.loads(hb)
    aad=json.dumps(h,sort_keys=True,separators=(",",":")).encode()
    try: AESGCM(key).decrypt(rest[:12],rest[12:],aad)
    except InvalidTag as e: raise VaultError("Integrity check FAILED — ciphertext modified or key invalid.") from e
    return True
def audit_lines(): return AUDIT.read_text(errors="replace").splitlines()[-500:] if AUDIT.exists() else []
