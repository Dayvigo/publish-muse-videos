#!/usr/bin/env python3
"""Authenticate a YouTube channel and upload a Muse MP4 using YouTube Data API v3."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import NamedTemporaryFile

from inspect_video import video_metadata

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
DEFAULT_STATE = Path.home() / ".config" / "publish-muse-videos" / "youtube"


def load_credentials(args):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    token_path = args.state_dir / "oauth-token.json"
    if args.command == "auth":
        from google_auth_oauthlib.flow import InstalledAppFlow

        flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secrets), SCOPES)
        return flow.run_local_server(host="127.0.0.1", port=0)

    if not token_path.is_file():
        raise ValueError("先に auth で YouTube チャンネルを接続してください。")
    credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not credentials.valid:
        try:
            credentials.refresh(Request())
        except RefreshError as error:
            raise ValueError("YouTube の認証を更新できません。auth を再実行してください。") from error
        save_credentials(args.state_dir, credentials)
    return credentials


def save_credentials(state_dir, credentials):
    state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=state_dir, delete=False) as token:
            temporary_path = Path(token.name)
            token.write(credentials.to_json())
        temporary_path.replace(state_dir / "oauth-token.json")
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def connect_channel(credentials):
    import httplib2
    from google_auth_httplib2 import AuthorizedHttp
    from googleapiclient.discovery import build

    http = AuthorizedHttp(credentials, http=httplib2.Http(timeout=120))
    api = build("youtube", "v3", http=http, cache_discovery=False)
    response = api.channels().list(part="id,snippet", mine=True, maxResults=2).execute(num_retries=3)
    channels = response.get("items", [])
    if len(channels) != 1 or response.get("nextPageToken"):
        raise ValueError("投稿先チャンネルを一つに特定できません。auth で対象を選択してください。")
    channel = channels[0]
    return api, {"id": channel["id"], "title": channel["snippet"]["title"]}


def upload_body(args):
    title = args.title.strip()
    if not title or len(title) > 100 or any(character in title for character in "<>"):
        raise ValueError("タイトルは1〜100文字で < と > を含めずに指定してください。")
    if len(args.description.encode("utf-8")) > 5000 or any(
        character in args.description for character in "<>"
    ):
        raise ValueError("概要欄は UTF-8 で5000バイト以内で < と > を含めずに指定してください。")

    status = {
        "privacyStatus": args.privacy,
        "selfDeclaredMadeForKids": args.made_for_kids == "yes",
        "containsSyntheticMedia": True,
    }
    if args.publish_at:
        try:
            publish_at = datetime.fromisoformat(args.publish_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("予約日時は 2026-12-10T19:00:00+09:00 の形式で指定してください。") from error
        if publish_at.utcoffset() is None or publish_at <= datetime.now(timezone.utc):
            raise ValueError("予約にはタイムゾーン付きの未来の日時を指定してください。")
        if args.privacy != "private":
            raise ValueError("予約する場合は --privacy private を指定してください。")
        status["publishAt"] = publish_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    return {
        "snippet": {"title": title, "description": args.description, "categoryId": args.category_id},
        "status": status,
    }


def upload_video(api, args, body, sha256):
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(args.video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = api.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
        notifySubscribers=args.notify_subscribers,
    )
    key = (args.channel_id, sha256)
    with closing(sqlite3.connect(args.state_dir / "uploads.sqlite3", timeout=15)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS uploads (
            channel_id TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            result TEXT,
            PRIMARY KEY (channel_id, sha256)
        )""")
        with db:
            inserted = db.execute(
                "INSERT OR IGNORE INTO uploads (channel_id, sha256) VALUES (?, ?)", key
            ).rowcount
            prior = db.execute(
                "SELECT result FROM uploads WHERE channel_id = ? AND sha256 = ?", key
            ).fetchone()[0]
        if not inserted:
            if prior is None:
                raise ValueError("同じ動画が送信中か結果未確認です。YouTube Studio で照合してください。")
            return {**json.loads(prior), "already_uploaded": True}

        response = None
        while response is None:
            _, response = request.next_chunk(num_retries=4)
        video_id = response["id"]
        result = {
            "video_id": video_id,
            "channel_id": args.channel_id,
            "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
            "watch_url": f"https://www.youtube.com/watch?v={video_id}",
            "upload_status": response.get("status", {}).get("uploadStatus"),
            "privacy": response.get("status", {}).get("privacyStatus"),
            "publish_at": response.get("status", {}).get("publishAt"),
        }
        with db:
            db.execute(
                "UPDATE uploads SET result = ? WHERE channel_id = ? AND sha256 = ?",
                (json.dumps(result), *key),
            )
        return result


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    commands = parser.add_subparsers(dest="command", required=True)

    auth = commands.add_parser("auth", help="Authorize a channel on this computer")
    auth.add_argument("--client-secrets", type=Path, required=True)

    upload = commands.add_parser("upload", help="Upload a local MP4")
    upload.add_argument("video", type=Path)
    upload.add_argument("--channel-id", required=True)
    upload.add_argument("--title", required=True)
    upload.add_argument("--description", default="")
    upload.add_argument("--category-id", default="22")
    upload.add_argument("--made-for-kids", choices=["yes", "no"], required=True)
    upload.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    upload.add_argument("--publish-at", help="Future ISO 8601 timestamp with a timezone")
    upload.add_argument("--notify-subscribers", action="store_true")
    upload.add_argument("--dry-run", action="store_true", help="Inspect payload without contacting Google")
    return parser.parse_args()


def run(args):
    if args.command == "auth":
        credentials = load_credentials(args)
        _, channel = connect_channel(credentials)
        if not credentials.refresh_token or not credentials.has_scopes(SCOPES):
            raise ValueError("継続利用に必要な権限を取得できません。Google の認証画面を確認してください。")
        save_credentials(args.state_dir, credentials)
        return {"channel": channel}

    body = upload_body(args)
    metadata = video_metadata(args.video)
    if args.dry_run:
        return {"channel_id": args.channel_id, "metadata": metadata, "body": body}
    credentials = load_credentials(args)
    api, channel = connect_channel(credentials)
    if channel["id"] != args.channel_id:
        raise ValueError(f"認証先は {channel['title']} ({channel['id']}) です。指定チャンネルを確認してください。")
    return upload_video(api, args, body, metadata["sha256"])


def main():
    try:
        result = run(parse_args())
    except ImportError:
        sys.exit("YouTube API 用の依存ライブラリをインストールしてください。")
    except (ValueError, OSError, sqlite3.Error) as error:
        sys.exit(str(error))
    except Exception as error:
        from googleapiclient.errors import HttpError

        if not isinstance(error, HttpError):
            raise
        sys.exit(f"YouTube API エラー (HTTP {error.resp.status})。送信開始後なら Studio で結果を照合してください。")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
