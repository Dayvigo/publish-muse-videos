# YouTube Studio と TikTok Studio から直接投稿する

## ブラウザとファイルの受け渡し

- 投稿先にログインしているブラウザを選び、実行環境で利用できるブラウザ連携から公式投稿画面を開く。ログイン済みと仮定せず、対象チャンネル名・ユーザー名を画面で確認する。サインインや二段階認証が必要なら、その操作だけユーザーに引き継ぐ。パスワードやセッション情報をチャットで受け取らない。
- Muse の直リンクは MP4 を取得するために使い、Studio のファイル選択にはダウンロードした動画を渡す。ブラウザが動画ファイルを読み取れるかを確認し、未対応なら公式のファイル選択だけをユーザーに引き継ぐ。共有ファイルの権限を変更せず、署名付き URL の認証部分は投稿文やログに記録しない。
- 画面に表示されるラベルから操作する。必要な設定を確認できない場合は、利用可能な下書き・プレビューまで進める。問い合わせへの返答が途切れたり完了表示が出なかったりしたときは、一覧を確認してから再試行する。
- 継続投稿では、Muse の完了後に同一フローで Studio に渡す方法を優先する。定期実行へ移す場合は、実行環境から同じ動画とログイン済みブラウザを利用できるか確認する。ログイン切れやアップロード機能の制約で止まった側を記録し、動く側の処理は続ける。

## YouTube Studio

1. [YouTube Studio](https://studio.youtube.com/) で対象チャンネルを開き、動画のアップロードを開始する。
2. タイトル、概要欄、子ども向けかどうか、AI 利用の開示を設定する。指定された公開範囲か予約時刻とタイムゾーンを確認する。
3. 動画一覧で非公開・予約・公開などの状態と動画 ID を確認する。既存の予約時刻を変更する指示なら、同じ投稿を編集する。

Google OAuth を設定済みなら [YouTube Data API でのアップロード](youtube-api.md) を使える。2026年11月2日の変更により、既定の割り当て内で、未審査 API プロジェクトから公開・限定公開の動画もアップロードできる。

## TikTok Studio

1. [TikTok Studio のアップロード画面](https://www.tiktok.com/tiktokstudio/upload) でアカウントを確認し、動画を選ぶ。
2. キャプション、公開範囲、AI 生成ラベルを設定する。予約を指定されていれば、現在の画面で利用できる予約枠と時刻を確認する。予約を選べない場合、即時投稿へ切り替えず、下書きかユーザーへの引き継ぎにする。Web で AI 生成ラベルが設定できない場合は、TikTok アプリ側の該当操作を引き継ぐ。
3. 投稿または予約が一覧にあることを確認する。既存の予約時刻を画面上で変更できない場合は、既存予約をどう処理するかユーザーに確認し、重複する新規予約を入れない。

TikTok Direct Post API の審査ガイドラインは、自分や自分のチームのアカウントだけを管理するクライアントを対象外としている。

## 公式資料

- [YouTube のアップロード](https://support.google.com/youtube/answer/57407)
- [YouTube の予約公開](https://support.google.com/youtube/answer/1270709)
- [YouTube Shorts の長さ](https://support.google.com/youtube/answer/15424877)
- [YouTube の AI 利用の開示](https://support.google.com/youtube/answer/14328491)
- [YouTube Data API の動画アップロード](https://developers.google.com/youtube/v3/docs/videos/insert)
- [TikTok の動画スケジューラ](https://ads.tiktok.com/business/ja/blog/introducing-video-scheduler-now-you-can-plan-tiktoks-in-advance)
- [TikTok の AI 生成コンテンツ](https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content)
- [TikTok Direct Post API のガイドライン](https://developers.tiktok.com/doc/content-sharing-guidelines/)
