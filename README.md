# blackjackdrill-lp

iOS アプリ「Blackjack Drill」（仮称）の公開サイト。ブラックジャックの基本戦略を4択で覚える練習帳。
**練習専用。実際の賭け・チップは無い。18歳以上向け。**

公開先（予定）: https://fukuidinotech.github.io/blackjackdrill-lp/

## 構成

```
index.html            トップ
privacy/index.html    プライバシーポリシー   → /privacy/
terms/index.html      利用規約（サブスクの条件を含む） → /terms/
support/index.html    サポート（連絡先・よくある質問） → /support/
style.css             全ページ共通
tools/i18n.py         共通部分（canonical・上のバー・フッター・更新日）の正本
scripts/secret-scan.sh  秘密情報・個人情報の検査（pre-commit）
```

- **英語のみ**（v1.0）。en は repo 直下。言語を足すときは同名のサブディレクトリを作り、`tools/i18n.py` の `LANGS` に足す
- `privacy/` `terms/` `support/` の URL は、アプリとストアの登録が指す。**消さない・動かさない**
- **JS は置かない。外部からの読み込み（フォント・CDN・解析・画像）も置かない**
- 画像はまだ無い。トップの画面の見本は CSS だけで描いている（スクリーンショットではない）

## 直し方

```bash
python3 tools/i18n.py            # 共通部分を書き戻す（<!--chrome:…--> のあいだは手で書かない）
python3 tools/i18n.py --check    # ずれ・JS・外部読み込みの検査だけ
scripts/secret-scan.sh --install # 初回: pre-commit に登録
scripts/secret-scan.sh --all     # 追跡中の全ファイルを検査
```

- 法務ページの更新日は `<p class="updated" data-updated="YYYY-MM-DD">` の日付だけを直す
- `style.css` を直したら `python3 tools/i18n.py`（CSS の URL に付く印が変わる）

## 書くときの決まり

- 使う語: learn / practice / fewer mistakes。**使わない語**: 勝ちや儲けを約束する表現、「必ず」の類、札を数える道具を名乗る語（審査 5.3.4）
- 免責を必ず載せる: 練習専用・実際のお金の賭けなし・賭け金やチップなし・結果を保証しない・18歳以上
- 価格は書かない（「アプリと App Store に表示」と書く）
- 連絡先は公開窓口のアドレスだけ。提供者名は `Toru Fukui`、フッターは `© 2026 Toru Fukui`
- アプリの名前は仮称。決まったら `tools/i18n.py` の `app` と各ページの title・本文を直す
- App Store のリンクはまだ無い（「Coming soon to the App Store」の文字だけ）。公開されたら実際のリンクに替える
