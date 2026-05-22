# Git / GitHub 入門

## 1. Git とは

**Git** は分散型バージョン管理システムです。
ソースコードの変更履歴を記録し、過去の状態に戻したり、複数人で並行して開発したりすることができます。

### なぜバージョン管理が必要か

- コードの変更履歴をすべて追跡できる
- 複数人が同時に同じプロジェクトを編集できる
- 問題が発生した場合に以前の状態に戻せる

## 2. 基本用語

| 用語 | 説明 |
|------|------|
| **リポジトリ (repository)** | プロジェクトの全ファイルと変更履歴を格納する場所 |
| **コミット (commit)** | ある時点のファイル状態を記録すること |
| **ブランチ (branch)** | 開発の流れを分岐させる仕組み |
| **リモート (remote)** | GitHub 等のサーバ上にあるリポジトリ |
| **クローン (clone)** | リモートリポジトリをローカルに複製すること |

## 3. 基本操作

### リポジトリの取得

```bash
# GitHub 上のリポジトリをクローン
git clone https://github.com/<org>/<repo>.git
cd <repo>
```

### 変更の記録

```bash
# 変更されたファイルの状態を確認
git status

# 変更をステージング（コミット対象に追加）
git add main.py
git add utils/helpers.py

# コミット（変更を記録）
git commit -m "FastAPIのヘルスチェックエンドポイントを追加"
```

### コミットメッセージの書き方

良いコミットメッセージはプロジェクトの保守性を高めます。

```
良い例:
  MQTTクライアントの再接続ロジックを追加
  CO2データのバリデーションを修正
  Streamlitダッシュボードにグラフ表示機能を実装

悪い例:
  修正した
  update
  fix
```

## 4. ブランチとマージ

ブランチを使うことで、`main` ブランチに影響を与えずに機能開発ができます。

```bash
# 新しいブランチを作成して切り替え
git switch -c feature/mqtt-subscriber

# 作業を行い、コミットする
git add .
git commit -m "MQTTサブスクライバの初期実装"

# リモートにプッシュ
git push -u origin feature/mqtt-subscriber
```

![Git ブランチフロー](../fig/concepts-git.drawio.svg)

## 5. GitHub Flow

本演習では **GitHub Flow** というシンプルなワークフローを採用します。

### 手順

1. **`main` から新しいブランチを作成する**
2. **ブランチ上で変更をコミットする**
3. **Pull Request（PR）を作成する**
4. **チームメンバーがレビューする**
5. **`main` にマージする**

```bash
# 1. 最新の main を取得
git switch main
git pull origin main

# 2. 作業ブランチを作成
git switch -c feature/co2-chart

# 3. 開発・コミット
git add .
git commit -m "CO2濃度の時系列グラフを追加"

# 4. リモートにプッシュ
git push -u origin feature/co2-chart

# 5. GitHub の Web UI または gh コマンドで PR を作成
gh pr create --title "CO2濃度の時系列グラフを追加" --body "Streamlitで直近24時間のCO2データを折れ線グラフで表示します"
```

## 6. Pull Request とコードレビュー

**Pull Request（PR）** はブランチの変更を `main` に統合するためのリクエストです。

### PR に書くべき内容

- **何を変更したか**（概要）
- **なぜ変更したか**（目的・背景）
- **動作確認の方法**（テスト手順）

### コードレビューのポイント

- コードの可読性は十分か
- エラーハンドリングは適切か
- 命名が分かりやすいか
- 不要なコードが残っていないか

## 7. Issue の活用

**Issue** はタスク管理や不具合報告に使います。

```markdown
## 概要
CO2センサから取得したデータが時刻順にソートされていない

## 再現手順
1. ダッシュボードを開く
2. 直近1時間のデータを表示する
3. 時刻が前後しているデータポイントがある

## 期待する動作
時刻の昇順でデータが表示される
```

Issue 番号を PR やコミットメッセージに含めることで、自動的に紐づけできます。

```bash
git commit -m "データの時刻順ソートを修正 (#12)"
```

## 8. コンフリクトの解消

複数人が同じファイルの同じ箇所を編集すると **コンフリクト（競合）** が発生します。

```
<<<<<<< HEAD
broker_host = "mosquitto"
=======
broker_host = "mqtt-broker"
>>>>>>> feature/rename-broker
```

コンフリクトが発生した場合は、手動でどちらの変更を採用するか決めてから、再度コミットします。

```bash
# コンフリクトを手動で解消した後
git add <解消したファイル>
git commit -m "コンフリクトを解消: ブローカのホスト名を統一"
```

## 9. よく使うコマンドまとめ

| コマンド | 説明 |
|----------|------|
| `git clone <url>` | リポジトリを複製 |
| `git status` | 変更状態を確認 |
| `git add <file>` | ステージングに追加 |
| `git commit -m "msg"` | コミットを作成 |
| `git push` | リモートに送信 |
| `git pull` | リモートから取得・統合 |
| `git switch -c <branch>` | ブランチ作成・切替 |
| `git log --oneline` | コミット履歴を簡易表示 |
| `gh pr create` | PR を作成 |

> **`gh` コマンドの初回セットアップ**: `gh` コマンドを使うには、事前に GitHub の認証が必要です。
> ```bash
> gh auth login
> ```
> 画面の指示に従って認証を完了してください。認証が済んでいないと `gh pr create` 等は失敗します。

## 参考リンク

- [Git 公式ドキュメント](https://git-scm.com/doc)
- [GitHub Flow について（GitHub 公式）](https://docs.github.com/en/get-started/using-github/github-flow)
- [サル先生の Git 入門](https://backlog.com/ja/git-tutorial/)
- [gh コマンドリファレンス](https://cli.github.com/manual/)
