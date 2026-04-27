<div align="center">

<img src="docs/header.svg" alt="mdlinkcheck" width="100%">

**Markdownリンクチェッカー -- ローカルファイル、画像、アンカー、ウィキリンク対応**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/izag8216/mdlinkcheck/ci.yml?style=flat-square&label=CI)](https://github.com/izag8216/mdlinkcheck/actions)
[![PyPI](https://img.shields.io/pypi/v/mdlinkcheck?style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/mdlinkcheck/)

[English](README.md) | [Japanese](README.ja.md)

</div>

---

## なぜmdlinkcheckなのか？

Markdownリポジトリは時間が経つとリンク切れが蓄積します。ファイルの移動、見出しのリネーム、画像の削除、古いウィキリンクなど。既存のリンクチェッカーはHTTP URLの検証に焦点を当てていますが、**ローカルファイル参照、相対パス解決、画像の存在確認、Obsidian等で使われるウィキリンク構文**を無視しています。

mdlinkcheckは単一のCLIから**すべての**リンクタイプを検証します:

| リンクタイプ | 例 | 検証内容 |
|-------------|---|---------|
| ローカルファイル | `[doc](guide.md)` | パスの存在、ファイルの読み取り可否 |
| 画像 | `![alt](photo.png)` | 画像ファイルの存在 |
| 見出しアンカー | `[see](#introduction)` | ターゲット内の見出し存在 |
| クロスファイルアンカー | `[see](doc.md#section)` | ターゲットファイル内の見出し存在 |
| ウィキリンク | `[[other-note]]` | 拡張子を付けて解決 |
| ウィキリンクエイリアス | `[[note\|表示名]]` | ファイルの解決 |
| ウィキリンクアンカー | `[[note#heading]]` | 見出しの存在 |

## インストール

```bash
pip install mdlinkcheck
```

ソースからのインストール:

```bash
git clone https://github.com/izag8216/mdlinkcheck.git
cd mdlinkcheck
pip install -e .
```

**依存関係ゼロ。** Python標準ライブラリ(3.10+)のみ使用。

## クイックスタート

```bash
# ディレクトリをスキャン
mdlinkcheck scan ./docs

# 単一ファイルをスキャン
mdlinkcheck scan README.md

# アンカー検証付きでスキャン
mdlinkcheck scan ./docs --check-anchors
```

## コマンド

### `scan`

Markdownファイルのリンク切れを検証します。

```bash
mdlinkcheck scan <path> [options]
```

**オプション:**

| フラグ | 説明 |
|--------|------|
| `--check-anchors` | 見出しアンカーを検証 (デフォルト: ON) |
| `--no-anchors` | 見出しアンカー検証をスキップ |
| `--check-http` | HTTP URLのHEADチェック (低速) |
| `--no-images` | 画像参照チェックをスキップ |
| `--no-wikilinks` | ウィキリンクチェックをスキップ |
| `--format text\|json\|github-actions` | 出力形式 |
| `--exclude <patterns>` | 除外するグロブパターン |
| `--output <file>` | 出力をファイルに書き込み |

### 出力形式

**text** (デフォルト):
```
Found 2 broken link(s) in 3 file(s):

  docs/guide.md:12
    type:   local_file
    target: missing.md
    reason: File not found: missing.md
```

**json**:
```json
{
  "files_scanned": 3,
  "links_checked": 42,
  "broken_count": 2,
  "is_clean": false,
  "broken_links": [...]
}
```

**github-actions** (CI連携):
```
::warning file=docs/guide.md,line=12::[local_file] File not found: missing.md -- missing.md
```

## CI連携

GitHub Actionsワークフローに追加:

```yaml
- name: Check markdown links
  run: |
    pip install mdlinkcheck
    mdlinkcheck scan . --format github-actions
```

## Obsidian Vault対応

mdlinkcheckは`[[wikilinks]]`をネイティブに検証するため、Obsidianのvaultに最適です:

```bash
mdlinkcheck scan ~/vault --check-anchors
```

`.md`、`.markdown`、`.txt`拡張子を自動的に試行してウィキリンクを解決します。

## 比較

| 機能 | mdlinkcheck | markdown-link-check | lychee |
|------|-------------|---------------------|--------|
| ローカルファイルパス | Yes | No | Partial |
| 画像参照 | Yes | HTTP only | HTTP only |
| 見出しアンカー | Yes | No | No |
| ウィキリンク | Yes | No | No |
| HTTP URLチェック | Optional | Yes | Yes |
| 依存関係ゼロ | Yes | Node.js | Rust binary |
| Pythonネイティブ | Yes | No | No |

## ライセンス

MIT -- [LICENSE](LICENSE)を参照。
