"""Probe Spotify endpoints and dump sample payloads so you know the real schema."""
import base64
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()


def get_access_token() -> str:
    """Swap the permanent refresh token for a 1-hour access token."""
    basic = base64.b64encode(
        f"{os.environ['SPOTIFY_CLIENT_ID']}:{os.environ['SPOTIFY_CLIENT_SECRET']}".encode()
    ).decode()
    resp = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {basic}"},
        data={
            "grant_type": "refresh_token",
            "refresh_token": os.environ["SPOTIFY_REFRESH_TOKEN"],
        },
        timeout=15,
    )
    if resp.status_code != 200:
        print("--- TOKEN REFRESH FAILED ---")
        print(resp.status_code, resp.text)
    resp.raise_for_status()
    return resp.json()["access_token"]


def main():
    token = get_access_token()
    headers = {"Authorization": f"Bearer {token}"}

    resp = requests.get(
        "https://api.spotify.com/v1/me/player/recently-played",
        headers=headers,
        params={"limit": 50},
        timeout=15,
    )
    print("status:", resp.status_code)
    if resp.status_code != 200:
        print(resp.text)
        return

    data = resp.json()

    os.makedirs("data", exist_ok=True)
    with open("data/sample_recently_played.json", "w") as f:
        json.dump(data, f, indent=2)

    items = data.get("items", [])
    print("items returned:", len(items))
    print("cursors:", data.get("cursors"))

    if items:
        print("\n--- your recent plays ---")
        for i, item in enumerate(items[:10], 1):
            track = item["track"]
            artists = ", ".join(a["name"] for a in track["artists"])
            print(f"{i:2}. {track['name']} - {artists}  @ {item['played_at']}")
    else:
        print("\nNo plays found. Play music on Spotify for 15 min and rerun.")


if __name__ == "__main__":
    main()