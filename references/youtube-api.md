# YouTube Data API で MP4 を送る

YouTube Studio を開かずに、Muse が書き出した MP4 をアップロード・予約する。Python 3.10 以上と ffprobe を使う。短い縦長・正方形の動画を Shorts として分類する処理は YouTube が行う。

## 初回セットアップ

1. ユーザーの Google Cloud プロジェクトで [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) を有効化する。
2. Google Auth Platform で OAuth の同意画面を設定し、必要に応じて対象の Google アカウントをテストユーザーに登録する。デスクトップアプリ型の OAuth クライアントを作成し、クライアント JSON はリポジトリ外に保存する。
3. スキルのディレクトリで依存関係をインストールする。初回認証はコマンドを実行する PC のブラウザで行う。

```sh
python3 -m pip install -r scripts/requirements-youtube.txt
python3 scripts/upload_youtube.py auth --client-secrets "/path/outside/repo/client.json"
```

認証が通るとチャンネル名と ID が表示される。意図したチャンネルを選び、そこで表示された ID を指定する。更新可能な認証情報は既定でホーム配下の `.config/publish-muse-videos/youtube/oauth-token.json` に保存する。認証情報のある実行環境で投稿を実行し、クライアント JSON やトークンは共有しない。OAuth 同意画面が外部ユーザー向けでテスト中なら更新トークンは通常7日で期限切れになる。

## 投稿する

初回は非公開で送る。下のチャンネル ID、動画パス、タイトル、子ども向け指定を実物に合わせる。`--dry-run` を付けると、ファイルの検査とリクエストの表示だけを行う。

```sh
python3 scripts/upload_youtube.py upload "/path/to/muse.mp4" \
  --channel-id UCxxxxxxxxxxxxxxxxxxxxxx --title "動画のタイトル" \
  --description "動画の概要" --made-for-kids no --privacy private
```

限定公開は `--privacy unlisted`、即時公開は `--privacy public` を使う。公開予約は `--privacy private --publish-at "2026-12-10T19:00:00+09:00"` のように、未来のタイムゾーン付き日時を指定する。Muse 素材の AI 生成開示は常に付く。登録者への通知は `--notify-subscribers` を指定した場合に有効にする。

出力には動画 ID、Studio のリンク、API が返した公開範囲とアップロード状態が含まれる。アップロード受付直後は YouTube 側で処理中の場合がある。既存投稿の公開範囲変更は Studio で行う。同じチャンネル・同じファイルは記録済みの動画 ID を返す。通信が途切れた動画は同じ状態ディレクトリからの再送を保留し、Studio の一覧と照合する。保存先は認証情報と履歴を保持できるディレクトリを使う。

Muse 完了後に自動で送る場合は、Muse の生成完了フローでこのコマンドを呼び出し、完成済み MP4 と承認済みの投稿設定を渡す。公開範囲と日時が明示されていない場合、公開・予約は行わない。YouTube API の設定・認証が利用できない環境では [Studio の手順](publishing.md) を使う。

- [公式アップロード API](https://developers.google.com/youtube/v3/docs/videos/insert)
- [公開範囲と予約時刻](https://developers.google.com/youtube/v3/docs/videos#status)
- [2026年11月2日の API 公開範囲変更](https://developers.google.com/youtube/v3/revision_history)
- [Google OAuth の更新トークン](https://developers.google.com/identity/protocols/oauth2#expiration)
