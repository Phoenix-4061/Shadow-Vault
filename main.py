import sys
if __name__=="__main__":
    if "--server" in sys.argv:
        from shadowvault.server import main
        raise SystemExit(main() or 0)
    elif "--vault-console" in sys.argv:
        from shadowvault.console import run
        raise SystemExit(run())
    from shadowvault.gui import launch
    raise SystemExit(launch())
