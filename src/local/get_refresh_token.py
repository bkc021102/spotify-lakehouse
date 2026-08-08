"""One-time: run the Spotify Authorization Code flow and save the refresh token to .env."""
import base64
import http.server
import os
import socketserver
import threading
import urllib.parse
import webbrowser

import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
REDIRECT_URI = os.environ["SPOTIFY_REDIRECT_URI"]

print(f"Using CLIENT_ID starting: {CLIENT_ID[:8]}...")
print(f"Using CLIENT_SECRET starting: {CLIENT_SECRET[:8]}...")

SCOPES = " ".join([
    "user-read-recently-played",
    "user-top-read",
    "user-library-read",
    "playlist-read-private",
])

auth_code = {}


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "code" in params:
            auth_code["code"] = params["code"][0]
            body = b"<h2>Got it. Go back to your Terminal.</h2>"
        else:
            body = b"<h2>Failed. Check the Terminal.</h2>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def save_to_env(token: str) -> None:
    """Append or replace SPOTIFY_REFRESH_TOKEN in .env."""
    lines = []
    if os.path.exists(".env"):
        with open(".env") as f:
            lines = [l for l in f.read().splitlines()
                     if not l.startswith("SPOTIFY_REFRESH_TOKEN=")]
    lines.append(f"SPOTIFY_REFRESH_TOKEN={token}")
    with open(".env", "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    params = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "show_dialog": "true",
    })
    url = f"https://accounts.spotify.com/authorize?{params}"

    with socketserver.TCPServer(("127.0.0.1", 8888), CallbackHandler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        print("\nOpening browser. Click Agree, then come back here.\n")
        webbrowser.open(url)
        while "code" not in auth_code:
            pass

    print("Got authorization code. Exchanging it for tokens...\n")

    basic = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    resp = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data={
            "grant_type": "authorization_code",
            "code": auth_code["code"],
            "redirect_uri": REDIRECT_URI,
        },
        timeout=15,
    )

    if resp.status_code != 200:
        print("=" * 60)
        print("FAILED. Spotify said:")
        print(resp.status_code, resp.text)
        print("=" * 60)
        print("\nIf it says 'Invalid client secret':")
        print("  developer.spotify.com/dashboard -> your app -> Settings")
        print("  -> View client secret -> copy -> paste into .env")
        print("  Do NOT rotate. Just view and copy.")
        return

    tokens = resp.json()
    save_to_env(tokens["refresh_token"])

    print("=" * 60)
    print("SUCCESS - refresh token written to .env automatically.")
    print(f"Token starts with: {tokens['refresh_token'][:12]}...")
    print(f"Granted scopes: {tokens.get('scope')}")
    print("=" * 60)
    print("\nNow run:  python src/local/explore_api.py")


if __name__ == "__main__":
    main()