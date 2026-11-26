#!/usr/bin/env python3
"""blackjackdrill-lp の共通部分（head の canonical・css・上のバー・フッター・更新日）を書き戻す。
digitspan-lp の tools/i18n.py をもとに、英語1言語・JS なしにしたもの。

各 HTML は次の3つの目印を持つ。目印のあいだはこのスクリプトが上書きするので、
手で書かない。目印の外（title / description / og / 本文）だけを手で書く。

    <!--chrome:alt-->  ... <!--/chrome:alt-->    canonical / hreflang / css / og
    <!--chrome:nav-->  ... <!--/chrome:nav-->    上のバー（ページへのリンク）
    <!--chrome:foot--> ... <!--/chrome:foot-->   フッター

法務ページの更新日は `<p class="updated" data-updated="YYYY-MM-DD">` の日付から埋める。
**日付を直すのは1か所だけ**でよい。

**このサイトに JS は置かない。外部からの読み込み（フォント・CDN・解析・画像）も置かない。**
`--check` は共通部分のずれに加えて、この2つも見る。

使い方: python3 tools/i18n.py        （全ファイルを書き戻す）
        python3 tools/i18n.py --check（差分・違反があれば異常終了）
"""
from __future__ import annotations

import hashlib
import pathlib
import posixpath
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://fukuidinotech.github.io/blackjackdrill-lp/"

# ページの鍵 → 言語ディレクトリからの置き場（空 = 言語の直下）。
# **privacy / terms / support の URL は固定。** アプリ（SiteLinks）とストアの登録がこの URL を指す
PAGES = {"index": "", "support": "support", "privacy": "privacy", "terms": "terms"}
NAV = ["support", "privacy", "terms"]
CONTACT = "fukuidinotech@gmail.com"
CSS = "style.css"

# **v1.0 は英語のみ。en は repo 直下。** 言語を足すときは同名のサブディレクトリを作ってここに足す
# （アプリの SiteLinks・fastlane/metadata/<locale>/ の URL も同時に直す。足す前に /reviewing-legal）
LANGS = {
    "en": {
        "dir": "", "locale": "en_US", "native": "English",
        "app": "Blackjack Drill", "tagline": "basic strategy practice for iOS",
        "home": "Home", "support": "Support", "privacy": "Privacy Policy", "terms": "Terms of Use",
        "contact": "Contact",
        "updated": "Last updated", "date": "{month} {d}, {y}",
    },
}

MONTHS = {
    "en": ["", "January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"],
}


def page_dir(lang: str, page: str) -> str:
    """repo 直下からのディレクトリ（'' / 'privacy'）"""
    return "/".join(p for p in (LANGS[lang]["dir"], PAGES[page]) if p)


def url_for(lang: str, page: str) -> str:
    d = page_dir(lang, page)
    return BASE + (f"{d}/" if d else "")


def rel(from_lang: str, from_page: str, to_lang: str, to_page: str) -> str:
    """ページ間のリンク。手元で開いても辿れるよう index.html まで書く"""
    src = page_dir(from_lang, from_page) or "."
    dst = page_dir(to_lang, to_page) or "."
    return posixpath.normpath(posixpath.join(posixpath.relpath(dst, src), "index.html"))


def asset(lang: str, page: str, name: str) -> str:
    """css は repo 直下に1つだけ置く"""
    src = page_dir(lang, page) or "."
    return posixpath.normpath(posixpath.join(posixpath.relpath(".", src), name))


_versions: dict[str, str] = {}


def css_version(name: str) -> str:
    """css の中身から作る短い印。**手で上げない。**

    GitHub Pages は HTML と CSS の両方に `max-age=600` を付けるので、CSS を変えた直後は
    「新しい HTML ＋ 古い CSS」で見る人が出る。URL に中身の印を入れて取り直させる。
    """
    if name not in _versions:
        _versions[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:8]
    return _versions[name]


def date_text(lang: str, iso: str) -> str:
    y, m, d = (int(v) for v in iso.split("-"))
    cfg = LANGS[lang]
    month = MONTHS[lang][m] if "{month}" in cfg["date"] else ""
    return cfg["updated"] + cfg.get("sep", ": ") + cfg["date"].format(y=y, m=m, d=d, month=month)


def block_alt(lang: str, page: str) -> str:
    lines = [f'<link rel="canonical" href="{url_for(lang, page)}">']
    if len(LANGS) > 1:
        for other in LANGS:
            lines.append(f'<link rel="alternate" hreflang="{other}" href="{url_for(other, page)}">')
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{url_for("en", page)}">')
    lines.append(f'<link rel="stylesheet" href="{asset(lang, page, CSS)}?v={css_version(CSS)}">')
    # アイコンの画像はまだ無い。ブラウザが /favicon.ico を取りに行かないよう、空のアイコンを指す
    lines.append('<link rel="icon" href="data:,">')
    # SNS で共有されたときの情報。og:title / description は各ページで手書きする（og:image はアイコンができてから）
    lines.append(f'<meta property="og:url" content="{url_for(lang, page)}">')
    lines.append(f'<meta property="og:site_name" content="{LANGS[lang]["app"]}">')
    lines.append(f'<meta property="og:locale" content="{LANGS[lang]["locale"]}">')
    for other in LANGS:
        if other != lang:
            lines.append(f'<meta property="og:locale:alternate" content="{LANGS[other]["locale"]}">')
    lines.append('<meta name="twitter:card" content="summary">')
    return "\n".join(lines)


def block_nav(lang: str, page: str) -> str:
    cfg = LANGS[lang]
    out = ['<header class="topbar">',
           f'  <a class="brand" href="{rel(lang, page, lang, "index")}">'
           f'<span class="brand-mark" aria-hidden="true">21</span>{cfg["app"]}</a>']
    if len(LANGS) > 1:
        # 今の言語だけを出して開閉する（details/summary。JS なし）
        out += ['  <nav class="langs">', '    <details class="langpick">',
                f'      <summary>{cfg["native"]}</summary>', '      <ul>']
        for other, ocfg in LANGS.items():
            cur = ' aria-current="true"' if other == lang else ""
            out.append(f'        <li><a lang="{other}" hreflang="{other}" '
                       f'href="{rel(lang, page, other, page)}"{cur}>{ocfg["native"]}</a></li>')
        out += ['      </ul>', '    </details>', '  </nav>']
    out.append('  <nav class="pages">')
    for p in ["index", *NAV]:
        cur = ' aria-current="page"' if p == page else ""
        label = cfg["home"] if p == "index" else cfg[p]
        out.append(f'    <a href="{rel(lang, page, lang, p)}"{cur}>{label}</a>')
    out.append('  </nav>')
    out.append('</header>')
    return "\n".join(out)


def block_foot(lang: str, page: str) -> str:
    cfg = LANGS[lang]
    out = ['<footer>']
    if page == "index":
        links = [f'<a href="{rel(lang, page, lang, p)}">{cfg[p]}</a>' for p in NAV]
        links.append(f'<a href="mailto:{CONTACT}">{cfg["contact"]}</a>')
        out.append('  <p class="foot-links">')
        out += [f'    {a}' for a in links]
        out.append('  </p>')
        out.append(f'  <p>{cfg["app"]} — {cfg["tagline"]}</p>')
    else:
        out.append(f'  <p><a href="{rel(lang, page, lang, "index")}">{cfg["app"]}</a> — {cfg["tagline"]}</p>')
        others = " / ".join(f'<a href="{rel(lang, page, lang, p)}">{cfg[p]}</a>' for p in NAV if p != page)
        out.append(f'  <p>{others}</p>')
    out.append('  <p>&copy; 2026 Toru Fukui</p>')
    out.append('</footer>')
    return "\n".join(out)


BLOCKS = {"alt": block_alt, "nav": block_nav, "foot": block_foot}


def apply(text: str, lang: str, page: str) -> str:
    for key, fn in BLOCKS.items():
        pattern = re.compile(f"(<!--chrome:{key}-->).*?(<!--/chrome:{key}-->)", re.S)
        if not pattern.search(text):
            raise SystemExit(f"目印 chrome:{key} が無い: {lang}/{page}")
        text = pattern.sub(lambda m: f"{m.group(1)}\n{fn(lang, page)}\n{m.group(2)}", text)
    text = re.sub(r'(<p class="updated" data-updated="(\d{4}-\d{2}-\d{2})">).*?(</p>)',
                  lambda m: f"{m.group(1)}{date_text(lang, m.group(2))}{m.group(3)}", text, flags=re.S)
    text = re.sub(r'<html lang="[^"]*"(?: dir="[^"]*")?>', f'<html lang="{lang}">', text, count=1)
    return text


# 読み込みが起きる属性（<a href> は読み込みではないので見ない）
_LOADS = re.compile(
    r'<(?:script|img|iframe|video|audio|source|embed|object|track)\b[^>]*?\b(?:src|data|poster)\s*=\s*["\']?\s*(?:https?:)?//'
    r'|<link\b(?![^>]*\brel="(?:canonical|alternate)")[^>]*?\bhref\s*=\s*["\']?\s*(?:https?:)?//'
    r'|@import\b|url\(\s*["\']?\s*(?:https?:)?//', re.I)
_SCRIPT = re.compile(r'<script\b|\bon[a-z]+\s*=\s*["\']|href\s*=\s*["\']?\s*javascript:', re.I)


def violations(text: str) -> list[str]:
    """JS と外部からの読み込み。このサイトはどちらも置かない"""
    out = []
    if _SCRIPT.search(text):
        out.append("JS（<script>・on…=・javascript:）")
    if _LOADS.search(text):
        out.append("外部からの読み込み")
    return out


def main() -> int:
    check = "--check" in sys.argv
    stale, missing, bad = [], [], []
    for lang in LANGS:
        for page in PAGES:
            d = page_dir(lang, page)
            path = ROOT / d / "index.html" if d else ROOT / "index.html"
            name = str(path.relative_to(ROOT))
            if not path.exists():
                missing.append(name)
                continue
            before = path.read_text(encoding="utf-8")
            after = apply(before, lang, page)
            if before != after:
                stale.append(name)
                if not check:
                    path.write_text(after, encoding="utf-8")
            bad += [f"{name}: {v}" for v in violations(after)]
    bad += [f"{CSS}: {v}" for v in violations((ROOT / CSS).read_text(encoding="utf-8"))]

    for name in missing:
        print(f"無い: {name}")
    for name in stale:
        print(("ずれ: " if check else "直した: ") + name)
    for line in bad:
        print(f"違反: {line}")
    if bad or missing or (check and stale):
        return 1
    if not stale:
        print("共通部分は全ページ一致・JS と外部読み込みなし")
    return 0


if __name__ == "__main__":
    sys.exit(main())
