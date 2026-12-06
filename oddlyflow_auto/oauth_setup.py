"""Run locally once to authorize the OddlyFlow YouTube channel.

Requires a Google Cloud OAuth Desktop client JSON stored ONLY on the local machine.
Prints authorized-user JSON for insertion into GitHub Actions Secrets.
NEVER commit either file or the printed refresh token.
"""
import argparse
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-secret", required=True, type=Path)
    args = parser.parse_args()
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secret), SCOPES)
    credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not credentials.refresh_token:
        raise RuntimeError("Missing refresh token; revoke app access and re-authorize with consent")
    print("\nPaste the ENTIRE following JSON in GitHub Actions secret YOUTUBE_OAUTH_TOKEN_JSON.")
    print("Do not paste it into ChatGPT, commit it to GitHub, or share screenshots.\n")
    print(credentials.to_json())


if __name__ == "__main__":
    main()
