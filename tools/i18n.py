#!/usr/bin/env python3
"""blackjackdrill-lp の共通部分（head の canonical / hreflang・css・上のバー・言語の切り替え・フッター・更新日）を書き戻す。
digitspan-lp の tools/i18n.py をもとに、JS なしにしたもの。英語が基準（正本）で、ほかの言語は翻訳。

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
# 日本語だけのページ（特定商取引法に基づく表記・2026-12-26〜）。日本の法律の表示なので、ほかの言語版は作らない。
# ほかの言語への切替は、その言語のトップへ送る
JA_ONLY = {"tokushoho": "tokushoho"}
CONTACT = "fukuidinotech@gmail.com"
CSS = "style.css"

# **en は repo 直下、ほかは同名のサブディレクトリ。** 言語を足す／減らすときは、アプリの SiteLinks・Makefile の LANGS・
# fastlane/metadata/<locale>/ の URL も同時に直す（足す前に /reviewing-legal）。
# 韓国語は入れない（韓国のストアは模擬ギャンブル「頻繁」のアプリに等級分類番号を求めるので配信されない）
LANGS = {
    "en": {
        "dir": "", "locale": "en_US", "native": "English",
        "app": "Blackjack Drill", "tagline": "basic strategy practice for iOS",
        "home": "Home", "support": "Support", "privacy": "Privacy Policy", "terms": "Terms of Use",
        "contact": "Contact",
        "updated": "Last updated", "date": "{month} {d}, {y}",
    },
    # --- 翻訳（ここから下は英語の翻訳）---
    "ja": {"dir": "ja", "locale": "ja_JP", "native": "日本語", "pick": "言語を選ぶ", "home": "トップ", "privacy": "プライバシーポリシー", "terms": "利用規約", "tokushoho": "特定商取引法に基づく表記", "contact": "お問い合わせ", "updated": "最終更新日", "date": "{y}年{m}月{d}日", "app": "Blackjack Drill", "tagline": "iOS 向けのベーシックストラテジー練習", "support": "サポート"},
    "de": {"dir": "de", "locale": "de_DE", "native": "Deutsch", "pick": "Sprache wählen", "home": "Startseite", "privacy": "Datenschutzerklärung", "terms": "Nutzungsbedingungen", "contact": "Kontakt", "updated": "Zuletzt aktualisiert", "date": "{d}. {month} {y}", "app": "Blackjack Drill", "tagline": "Basisstrategie-Training für iOS", "support": "Support"},
    "fr": {"dir": "fr", "locale": "fr_FR", "sep": " : ", "native": "Français", "pick": "Choisir la langue", "home": "Accueil", "privacy": "Politique de confidentialité", "terms": "Conditions d’utilisation", "contact": "Nous contacter", "updated": "Dernière mise à jour", "date": "{d} {month} {y}", "app": "Blackjack Drill", "tagline": "entraînement à la stratégie de base pour iOS", "support": "Assistance"},
    "es": {"dir": "es", "locale": "es_ES", "native": "Español", "pick": "Elegir idioma", "home": "Inicio", "privacy": "Política de privacidad", "terms": "Términos de uso", "contact": "Contacto", "updated": "Última actualización", "date": "{d} de {month} de {y}", "app": "Blackjack Drill", "tagline": "práctica de estrategia básica para iOS", "support": "Soporte"},
    "it": {"dir": "it", "locale": "it_IT", "native": "Italiano", "pick": "Scegli la lingua", "home": "Home", "privacy": "Informativa sulla privacy", "terms": "Termini di utilizzo", "contact": "Contattaci", "updated": "Ultimo aggiornamento", "date": "{d} {month} {y}", "app": "Blackjack Drill", "tagline": "allenamento sulla strategia di base per iOS", "support": "Supporto"},
    "pt-BR": {"dir": "pt-BR", "locale": "pt_BR", "native": "Português (Brasil)", "pick": "Escolha o idioma", "home": "Início", "privacy": "Política de Privacidade", "terms": "Termos de Uso", "contact": "Contato", "updated": "Última atualização", "date": "{d} de {month} de {y}", "app": "Blackjack Drill", "tagline": "treino de estratégia básica para iOS", "support": "Suporte"},
    "nl": {"dir": "nl", "locale": "nl_NL", "native": "Nederlands", "pick": "Kies een taal", "home": "Home", "privacy": "Privacybeleid", "terms": "Gebruiksvoorwaarden", "contact": "Contact", "updated": "Laatst bijgewerkt", "date": "{d} {month} {y}", "app": "Blackjack Drill", "tagline": "basisstrategie oefenen voor iOS", "support": "Ondersteuning"},
    "pl": {"dir": "pl", "locale": "pl_PL", "native": "Polski", "pick": "Wybierz język", "home": "Strona główna", "privacy": "Polityka prywatności", "terms": "Regulamin", "contact": "Kontakt", "updated": "Ostatnia aktualizacja", "date": "{d} {month} {y}", "app": "Blackjack Drill", "tagline": "trening strategii podstawowej na iOS", "support": "Wsparcie"},
    "ru": {"dir": "ru", "locale": "ru_RU", "native": "Русский", "pick": "Выберите язык", "home": "Главная", "privacy": "Политика конфиденциальности", "terms": "Условия использования", "contact": "Связаться с нами", "updated": "Последнее обновление", "date": "{d} {month} {y} г.", "app": "Blackjack Drill", "tagline": "тренировка базовой стратегии для iOS", "support": "Поддержка"},
    "ar": {"dir": "ar", "locale": "ar_AR", "rtl": True, "native": "العربية", "pick": "اختيار اللغة", "home": "الرئيسية", "privacy": "سياسة الخصوصية", "terms": "شروط الاستخدام", "contact": "التواصل معنا", "updated": "آخر تحديث", "date": "{d} {month} {y}", "app": "Blackjack Drill", "tagline": "تدريب على الاستراتيجية الأساسية لنظام iOS", "support": "الدعم"},
    "he": {"dir": "he", "locale": "he_IL", "rtl": True, "native": "עברית", "pick": "בחירת שפה", "home": "דף הבית", "privacy": "מדיניות פרטיות", "terms": "תנאי שימוש", "contact": "יצירת קשר", "updated": "עודכן לאחרונה", "date": "{d} ב{month} {y}", "app": "Blackjack Drill", "tagline": "תרגול אסטרטגיה בסיסית ל-iOS", "support": "תמיכה"},
    "vi": {"dir": "vi", "locale": "vi_VN", "native": "Tiếng Việt", "pick": "Chọn ngôn ngữ", "home": "Trang chủ", "privacy": "Chính sách quyền riêng tư", "terms": "Điều khoản sử dụng", "contact": "Liên hệ", "updated": "Cập nhật lần cuối", "date": "{d} tháng {m} năm {y}", "app": "Blackjack Drill", "tagline": "luyện chiến lược cơ bản trên iOS", "support": "Hỗ trợ"},
    "zh-Hans": {"dir": "zh-Hans", "locale": "zh_CN", "native": "简体中文", "pick": "选择语言", "home": "首页", "privacy": "隐私政策", "terms": "使用条款", "contact": "联系我们", "updated": "最后更新", "date": "{y}年{m}月{d}日", "app": "Blackjack Drill", "tagline": "iOS 版基本策略练习", "support": "支持"},
    "zh-Hant": {"dir": "zh-Hant", "locale": "zh_TW", "native": "繁體中文", "pick": "選擇語言", "home": "首頁", "privacy": "隱私權政策", "terms": "使用條款", "contact": "聯絡我們", "updated": "最後更新日期", "date": "{y}年{m}月{d}日", "app": "Blackjack Drill", "tagline": "iOS 上的基本策略練習", "support": "支援"},
    # --- /翻訳 ---
}

MONTHS = {
    "en": ["", "January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"],
    # --- 月の名前（翻訳）---
    "de": ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "es": ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
    "it": ["", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
    "pt-BR": ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
    "nl": ["", "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"],
    "pl": ["", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"],
    "ru": ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "ar": ["", "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
    "he": ["", "ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"],
    # --- /月の名前 ---
}


def pages_for(lang: str) -> list[str]:
    return list(PAGES) + (list(JA_ONLY) if lang == "ja" else [])


def langs_for(page: str) -> list[str]:
    """そのページがある言語"""
    return ["ja"] if page in JA_ONLY else list(LANGS)


def page_dir(lang: str, page: str) -> str:
    """repo 直下からのディレクトリ（'' / 'privacy'）"""
    return "/".join(p for p in (LANGS[lang]["dir"], {**PAGES, **JA_ONLY}[page]) if p)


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
    if len(langs_for(page)) > 1:
        for other in LANGS:
            lines.append(f'<link rel="alternate" hreflang="{other}" href="{url_for(other, page)}">')
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{url_for("en", page)}">')
    lines.append(f'<link rel="stylesheet" href="{asset(lang, page, CSS)}?v={css_version(CSS)}">')
    # アプリのアイコンから作ったもの
    lines.append(f'<link rel="icon" href="{asset(lang, page, "favicon.ico")}" sizes="16x16 32x32 48x48">')
    lines.append(f'<link rel="icon" type="image/png" href="{asset(lang, page, "favicon.png")}" sizes="192x192">')
    lines.append(f'<link rel="apple-touch-icon" href="{asset(lang, page, "apple-touch-icon.png")}">')
    # SNS で共有されたときの情報。og:title / description は各ページで手書きする
    # og:image は ja と、それ以外（英語）の2枚。元と撮り直し方は ~/work/apps/tools/ogp/（この repo の外）
    lines.append(f'<meta property="og:url" content="{url_for(lang, page)}">')
    lines.append(f'<meta property="og:site_name" content="{LANGS[lang]["app"]}">')
    lines.append(f'<meta property="og:locale" content="{LANGS[lang]["locale"]}">')
    for other in langs_for(page):
        if other != lang:
            lines.append(f'<meta property="og:locale:alternate" content="{LANGS[other]["locale"]}">')
    lines.append(f'<meta property="og:image" content="{BASE}og-{"ja" if lang == "ja" else "en"}.png">')
    lines.append('<meta property="og:image:width" content="1200">')
    lines.append('<meta property="og:image:height" content="630">')
    lines.append('<meta name="twitter:card" content="summary_large_image">')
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
                       f'href="{rel(lang, page, other, page if other in langs_for(page) else "index")}"{cur}>{ocfg["native"]}</a></li>')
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
    pages = NAV + (list(JA_ONLY) if lang == "ja" else [])
    out = ['<footer>']
    if page == "index":
        links = [f'<a href="{rel(lang, page, lang, p)}">{cfg[p]}</a>' for p in pages]
        links.append(f'<a href="mailto:{CONTACT}">{cfg["contact"]}</a>')
        out.append('  <p class="foot-links">')
        out += [f'    {a}' for a in links]
        out.append('  </p>')
        out.append(f'  <p>{cfg["app"]} — {cfg["tagline"]}</p>')
    else:
        out.append(f'  <p><a href="{rel(lang, page, lang, "index")}">{cfg["app"]}</a> — {cfg["tagline"]}</p>')
        others = " / ".join(f'<a href="{rel(lang, page, lang, p)}">{cfg[p]}</a>' for p in pages if p != page)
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
    # 右から左の言語（ar・he）は dir を付ける。ほかは付けない（付いていたら外す）
    direction = ' dir="rtl"' if LANGS[lang].get("rtl") else ""
    text = re.sub(r'<html lang="[^"]*"(?: dir="[^"]*")?>', f'<html lang="{lang}"{direction}>', text, count=1)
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


def sitemap() -> str:
    """Search Console に渡す一覧。URL は各ページの canonical と同じにする"""
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for lang in LANGS:
        for page in pages_for(lang):
            out.append(f"  <url><loc>{url_for(lang, page)}</loc></url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def main() -> int:
    check = "--check" in sys.argv
    stale, missing, bad = [], [], []
    for lang in LANGS:
        for page in pages_for(lang):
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

    sm, want = ROOT / "sitemap.xml", sitemap()
    if not sm.exists() or sm.read_text(encoding="utf-8") != want:
        stale.append(sm.name)
        if not check:
            sm.write_text(want, encoding="utf-8")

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
