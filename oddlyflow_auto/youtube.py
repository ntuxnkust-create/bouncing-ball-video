"""OAuth-authorized upload, fail closed on missing API credentials.

YouTube API projects created after July 28, 2020 and not verified can have
video uploads restricted to private mode; approval/audit may be required.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys

TAIPEI = dt.timezone(dt.timedelta(hours=8))


def schedule_for(day: dt.date) -> str:
    publish_time = dt.datetime.combine(day, dt.time(19, 0), tzinfo=TAIPEI)
    return publish_time.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def upload(manifest_file: Path, *, dry_run: bool = False) -> dict:
    data = json.loads(manifest_file.read_text(encoding="utf-8"))
    if data.get("status") != "validated" or not data.get("validation", {}).get("decoded"):
        raise RuntimeError("Upload blocked: full video validation has not passed")
    video = Path(data["video"]).resolve()
    if not video.is_file():
        raise FileNotFoundError(video)
    day = dt.date.fromisoformat(data["day"])
    timestamp = schedule_for(day)
    if dt.datetime.now(dt.timezone.utc) >= dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00")):
        raise RuntimeError("Upload blocked: scheduled public time already passed")
    payload = {
        "snippet": {"title": data["title"], "description": data["description"],
                    "categoryId": "24", "defaultLanguage": "en"},
        "status": {"privacyStatus": "private", "publishAt": timestamp,
                   "selfDeclaredMadeForKids": False, "embeddable": True},
    }
    if dry_run:
        return {"dry_run": True, "scheduled_public_utc": timestamp, "metadata": payload}
    import google.auth.transport.requests
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    raw = os.environ.get("YOUTUBE_OAUTH_TOKEN_JSON")
    if not raw:
        raise RuntimeError("Missing YOUTUBE_OAUTH_TOKEN_JSON GitHub secret")
    info = json.loads(raw)
    if not info.get("refresh_token"):
        raise RuntimeError("OAuth refresh token is required")
    creds = Credentials.from_authorized_user_info(info,
        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    if not creds.valid:
        creds.refresh(google.auth.transport.requests.Request())
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    request = youtube.videos().insert(part="snippet,status", body=payload,
                     media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True, chunksize=8*1024*1024))
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = response["id"]
    privacy = response.get("status", {}).get("privacyStatus")
    # Scheduled upload is initially private; it is only public at publishAt if
    # Google allows this API project to publish publicly.
    return {"video_id": video_id, "url": f"https://youtu.be/{video_id}",
            "privacy_now": privacy, "publish_at": timestamp,
            "note": "Scheduled public availability is subject to YouTube policy and API project verification."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("outputs/daily/manifest.json"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    record = upload(args.manifest, dry_run=args.dry_run)
    path = args.manifest.with_name("upload-result.json")
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"YouTube upload blocked: {exc}", file=sys.stderr)
        sys.exit(1)
