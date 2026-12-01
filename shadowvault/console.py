import getpass
from .core import unlock,items,verify,audit_lines,VaultError,ROOT
def run():
    print("\nSHADOWVAULT // AUTHENTICATED SECURITY CONSOLE")
    try: key=unlock(getpass.getpass("Vault password: "))
    except Exception as e: print("Access denied:",e); return 1
    print("Authenticated. Type help.")
    while True:
        try: a=input("svx-console> ").strip().split()
        except (EOFError,KeyboardInterrupt): print(); break
        if not a: continue
        try:
            if a[0] in ("exit","quit"): break
            elif a[0]=="help": print("status | list | verify OBJECT_ID | audit | exit")
            elif a[0]=="status": print(f"Unlocked | {len(items())} objects | {ROOT}")
            elif a[0]=="list":
                for x in items(): print(x["id"],x["name"],x["size"],"bytes")
            elif a[0]=="verify" and len(a)==2: verify(a[1],key); print("PASS — authenticated integrity check")
            elif a[0]=="audit": print("\n".join(audit_lines()))
            else: print("Unknown command; type help.")
        except Exception as e: print("Error:",e)
    print("Console locked."); return 0
