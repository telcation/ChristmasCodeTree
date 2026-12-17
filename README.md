# Christmas Code Tree

あなたの学びが、ツリーを彩る。

職業訓練でプログラミングを学ぶ成人向けの、日本語の復習アプリです。9カテゴリー、3難易度、解説付きの200問を収録しています。問題に初めて正解するとオーナメントを1個獲得し、10問ごとにツリーの装飾が増えます。200問すべて習得するとツリーに星が付きます。

復習、お気に入り、カテゴリー別の学習記録、41件の知識・応援カードを利用できます。季節の自動切替は端末のローカル日付を使います。12月はクリスマス、1月は正月、3〜4月は桜、それ以外は知識の樹です。設定からテーマの固定や演出の軽減ができます。

季節ごとにホームのイラストとページの配色が変わります。設定のプレビューで切替先を確認できます。「演出を軽減する」を選ぶと、背景のモチーフの明滅が止まります。

公開予定先は `https://telcation.f5.si/christmas/` です。ログイン方式では students-deployer の受講者台帳で登録を確認し、学習記録を同じアカウントで共有します。ローカルではテスト用の台帳を使えます。

## Windowsで起動

Python 3.12をインストール済みのPowerShellで、プロジェクトのフォルダーから実行します。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app run
```

ブラウザーで [http://127.0.0.1:5000/](http://127.0.0.1:5000/) を開きます。5000番が使用中なら起動コマンドに `--port 5001` を付け、URLも変更します。ポートを変えるとブラウザーでは別オリジンになるため、既存の記録は元のポート側に残ります。Flaskの開発用サーバーは手元での確認に使います。

この作業環境ではプロジェクト配下に用意したPython 3.12を使い、次のコマンドでも起動できます。

```powershell
.\.venv\test312\Scripts\python.exe -m flask --app app run
```

### ローカルでログインと端末間同期を試す

前の節で起動したサーバーを停止してから、プロジェクトのPowerShellで実行します。この例ではテスト用の受講者番号 `000001` を登録します。

```powershell
$christmasPython = '.\.venv\test312\Scripts\python.exe'
# 上の仮想環境がない場合は .\.venv\Scripts\python.exe を指定
New-Item -ItemType Directory -Force instance | Out-Null
$env:CHRISTMAS_STUDENTS_DB = Join-Path $PWD 'instance/demo-roster.sqlite3'
$env:CHRISTMAS_LEARNING_DB = Join-Path $PWD 'instance/demo-learning.sqlite3'
$env:CHRISTMAS_SECRET_KEY = & $christmasPython -c "import secrets; print(secrets.token_hex(32))"
& $christmasPython -c "import os, sqlite3; db = sqlite3.connect(os.environ['CHRISTMAS_STUDENTS_DB']); db.execute('CREATE TABLE IF NOT EXISTS students (student_id TEXT PRIMARY KEY, created_at TEXT NOT NULL)'); db.execute('INSERT OR IGNORE INTO students VALUES (?, CURRENT_TIMESTAMP)', ('000001',)); db.commit(); db.close()"
& $christmasPython -m flask --app app issue-code 000001
& $christmasPython -m flask --app app run
```

端末に表示されたアクセスコードと番号 `000001` でログインし、クイズを1問解きます。別ブラウザーまたはプライベートウィンドウで同じアドレスを開き、同じ番号とコードでログインすると「学習記録」に反映されます。アクセスコード発行コマンドを再実行すると、その受講者のコードが更新されます。

## 学習データとバックアップ

ログイン方式の正本は `CHRISTMAS_LEARNING_DB` のSQLiteです。登録確認には `CHRISTMAS_STUDENTS_DB` のSQLiteを読み取り専用で使います。学習記録は別端末へのログイン時やページの再読み込み時に取得します。JSONの受講者情報を元にアカウントを切り替えることはなく、インポートと初期化はログイン中の記録に適用されます。旧版からは設定のJSONエクスポートとインポートで移行できます。

ログイン設定を指定せずにローカル起動した場合は、以下のブラウザー保存方式になります。

- データはブラウザーのLocalStorageに `christmas-code-tree:v1` として保存します。同一端末でもブラウザーやプロファイルが違うと別データになります。
- LocalStorageの区分はスキーム、ホスト、ポートです。同じオリジンの別アプリとはパスで隔離されません。教室の共有PCでは、受講者ごとにブラウザープロファイルを分けるか、利用終了時にJSONを保存してからアプリの記録を初期化してください。
- 設定からJSONをエクスポートし、バックアップとして保管できます。移行先でインポートすると、確認後に既存データを置き換えます。上限は2MBで、バージョン・型・ID・解答履歴の整合性を検証します。移行前のデータが必要なら先にエクスポートしてください。
- プライベートブラウズやブラウザー設定により、記録が残らない場合があります。複数タブで同時に学習すると、後から保存したタブの状態が優先されます。
- 名前・学生番号・メールアドレスは取得せず、解答はFlaskに送信しません。正解は配布される問題JSONに含まれるため、自己学習に使ってください。

## ファイル構成と教材の編集

| ファイル | 内容 |
| --- | --- |
| `app.py`、`wsgi.py` | Flaskの起点、レスポンスヘッダー、本番プロキシ設定 |
| `accounts.py`、`templates/login.html` | 受講者認証、SQLite連携、学習データAPI、ログイン画面 |
| `templates/index.html`、`static/css/app.css` | 日本語UIの骨格とレイアウト |
| `static/js/` | UI、保存、クイズの集計、SVGツリーと季節テーマ |
| `static/data/questions.json`、`gifts.json` | 200問の問題バンク、41件のカード |
| `tests/` | データ・Flask・コード例・ブラウザーのテスト |
| `deploy/` | Nginxとsystemdの設定例 |

問題は `static/data/questions.json` に追加します。既存のオブジェクトを手本に、永続的な `id`、`category`、`difficulty`、`prompt`、ID付きの `choices` 4件、`correctChoiceId`、`explanation` を指定します。コード欄があれば `code` と `language` の両方を指定します。難易度は `beginner`、`intermediate`、`advanced` です。別問題への改訂には新IDを採用してください。公開後に旧IDを削除する場合は、旧バックアップの扱いと履歴の移行を設計してから変更してください。問題総数を変更する場合は、テストの件数、全問達成時の文言とツリーの上限も見直してください。カードは `id`、`topic`、`message` を指定します。

教材確認に使った参照先は [VS Codeの既定キー操作](https://code.visualstudio.com/docs/reference/default-keybindings)、[VS Codeの設定優先順位](https://code.visualstudio.com/docs/configure/settings)、[VBAのReDim文](https://learn.microsoft.com/en-us/office/vba/language/reference/user-interface-help/redim-statement) です。

## テスト

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
$env:JAVA21_HOME = 'C:\Program Files\Java\jdk-21'
.\.venv\Scripts\python.exe -m pytest -q
```

Chromiumの代わりにインストール済みのEdgeを使う場合は、`CHROMIUM_PATH` に `msedge.exe` の絶対パスを指定できます。Java 21のJDKの場所が未指定の場合、Java出力テストはスキップします。ブラウザーを使えない環境では `python -m pytest -q tests/test_app.py` でデータとFlask、コード問題を確認できます。

ブラウザーの手動確認では、新規プロファイルでカードの開封とスキップ、クイズの誤答と再正解、復習リストからの消去、再解答時の報酬数、お気に入りの登録と解除を順に試します。続けて学習記録、リロード後の保存、テーマと演出、ガチャ、JSONエクスポートと復元、初期化のキャンセルと確定を確認します。開発者ツールで幅320・390・768・1280pxに切り替え、Tab・矢印キー・Enterで操作し、長いコードだけが横スクロールすることを確認します。

### ローカルでの検証結果

Python 3.12.16、Java 21、Edgeで50テストが成功しました。200問の構造と難易度配分、41件のガチャカード、Flaskの応答と404、Nginx相当のパス書き換えを模した `/christmas/` でのHTML・CSS・JavaScript・JSONの読み込みを確認しました。テスト用SQLiteを使い、PCとスマホ相当の別ブラウザーでの学習履歴共有、別受講者の分離、解答の再送、初期化時の競合、ログアウトも確認しました。

コード問題はPython 30件（例外を問う3件を含む）、Java 26件、SQL 5件を実行して照合しました。SQLの実行環境はSQLiteです。VBAは静的レビューを行い、コード付き5件のExcelデスクトップ版での実行は未確認です。

Edgeの自動テストでは、カードの開封・スキップ、クイズの正誤と再送信防止、未習得の優先とセッション内の重複防止、復習とお気に入り、集計と再読み込み、200問習得時の星、ガチャ、テーマ切替、演出軽減、JSONの移行、破損と保存失敗、初期化を確認しました。320・390・768・1280pxのビューポートでページ全体の横スクロールが発生しないことと、Enterキーでの操作を検証しました。実機スマートフォン、スクリーンリーダー、教室の4GBメモリ端末、実VPS上のNginx・systemdは未検証です。

## 承認後のLinux公開手順

公開候補は `https://telcation.f5.si/christmas/`、配置先は `/srv/christmas-code-tree`、待受候補は `127.0.0.1:5012` です。対象ホストのDNS、TLS証明書、受講者台帳の配置と専用ユーザーの読み取り権限を事前に確認します。

1. `sudo ss -ltnp` で5012番が空いていることを確認します。既存Nginxサイト設定を退避し、現在のサイトを `sudo nginx -t` で検証します。アクセスログにはIPアドレスなどが記録され得るため、講師とログの保存期間・閲覧権限を確認します。
2. 専用の非rootユーザー `christmas-code-tree` を用意し、アプリを配置します。Python 3.12で仮想環境を作り、FlaskとGunicornを入れます。
   ```sh
   cd /srv/christmas-code-tree
   python3.12 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt gunicorn
   ```
3. `/etc/christmas-code-tree.env` に `CHRISTMAS_STUDENTS_DB`、`CHRISTMAS_LEARNING_DB`、`CHRISTMAS_SECRET_KEY` を設定します。台帳には既存の `REQUESTS_DB_PATH` を指定し、専用ユーザーには読み取り権限を与えます。学習用SQLiteの親ディレクトリには書き込み権限を与え、秘密鍵には専用のランダム値を使います。同じ設定下で `.venv/bin/flask --app app issue-code 受講者番号` を実行し、出力を本人に配布します。サービス例を `/etc/systemd/system/christmas-code-tree.service` に配置し、`sudo systemctl daemon-reload`、`sudo systemctl start christmas-code-tree`、`sudo systemctl status christmas-code-tree` の順で確認します。`curl -I http://127.0.0.1:5012/` でログインへのリダイレクトを確認します。
4. `deploy/nginx.conf.example` の断片を既存のHTTPS用 `server` ブロックに追加します。末尾のスラッシュ付き `proxy_pass` が `/christmas` を除去し、固定の `X-Forwarded-Prefix` を本番時のみFlaskが信頼してURLを生成します。Gunicornの待受はループバックに限定します。
5. `sudo nginx -t` が成功してから `sudo systemctl reload nginx` を実行します。`curl -I https://telcation.f5.si/christmas` でリダイレクト、`curl -fsS https://telcation.f5.si/christmas/` でHTMLを確認します。同じ配下の `static/css/app.css`、`static/js/app.js`、`static/data/questions.json` も `curl -fsS` で確認し、テスト用の受講者アカウントでログインしてクイズを1問試します。既存サイトの応答を確認してから `sudo systemctl enable christmas-code-tree` を実行します。
6. 切り戻し時は退避したNginx設定を復元し、`sudo nginx -t` の成功後にNginxをreloadします。新規サービスは `sudo systemctl disable --now christmas-code-tree` で停止します。公開版の学習記録は専用SQLiteからバックアップします。
