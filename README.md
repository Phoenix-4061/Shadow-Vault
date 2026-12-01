# ShadowVault — encrypted desktop vault and backup server

## 1. Install (Ubuntu/Debian Linux)
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
cd ShadowVault
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Start the backup server (Terminal 1)
Create a long random demo token and export it in this terminal:
```bash
export SHADOWVAULT_SERVER_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python main.py --server
```
Keep this terminal open. The server listens on `127.0.0.1:8765` and stores encrypted objects under `~/.shadowvault-server/`. In this terminal, run `echo "$SHADOWVAULT_SERVER_TOKEN"` and copy the displayed token for Terminal 2.

## 3. Start the desktop client (Terminal 2)
Open another terminal in the same project folder, activate the environment, then set the exact same token value:
```bash
source .venv/bin/activate
export SHADOWVAULT_SERVER_TOKEN='paste-the-same-token-here'
export SHADOWVAULT_SERVER_URL='http://127.0.0.1:8765'
python main.py
```

## 4. Back up and restore
- In the GUI, choose **Encrypt & send**.
- The client encrypts the selected file locally using AES-256-GCM, then sends the encrypted object over authenticated HTTP.
- The server stores the encrypted object and metadata; it does not have the vault key and cannot decrypt file contents.
- Choose **Fetch from server** to retrieve an encrypted object.
- Select it and use **Verify selected**, then **Decrypt & save**. Decryption happens locally.

## Terminal security console
```bash
python main.py --vault-console
```

## Security notes / limitations
- This is a local-network learning prototype. It binds to `127.0.0.1` by default. Do not expose the plain-HTTP server to the internet. Remote deployment requires HTTPS/TLS, firewalling, stronger account management, and operational hardening.
- The bearer token is a demo shared secret, not a complete user identity system. Keep it private and use a different random value for your own test.
- The current encrypted-object format exposes limited header metadata (original filename, size, timestamp, and random object ID) to the server, but not file contents or the AES key. Do not upload files if even that metadata must remain private.
- The server does not receive the vault password or decryption key. It cannot decrypt stored objects.
- AES-256-GCM is the protection path. Any custom SVX cipher remains experimental and must not replace vetted cryptography.
- Losing the vault password means data cannot be decrypted; maintain a secure recovery plan.
