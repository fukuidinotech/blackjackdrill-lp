#!/usr/bin/env bash
# コミット対象（または repo 全体）に秘密情報・個人情報が混ざっていないか検査する。
#
#   scripts/secret-scan.sh            # ステージ済みファイルのみ（pre-commit 用）
#   scripts/secret-scan.sh --all      # 追跡中の全ファイル
#   scripts/secret-scan.sh --history  # 全ブランチの全履歴（private→public にする前に必須）
#   scripts/secret-scan.sh --install  # .git/hooks/pre-commit として登録
#
# 検出したら exit 1。誤検出なら該当行に `# secret-scan: allow` を付ける。
set -uo pipefail

# 公開してよい窓口アドレス（LP・プライバシーポリシーに載せるもの）。ここ以外のフリーメールは止める
PUBLIC_CONTACTS='fukuidinotech@gmail.com'

self=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "git repo ではない"; exit 0; }
cd "$root"

if [ "${1:-}" = "--install" ]; then
  hook=.git/hooks/pre-commit
  # スクリプト自身の絶対パスを指す。docs/ や <slug>-lp/（scripts/ を持たない repo）から
  # <slug>-app/scripts/secret-scan.sh --install しても正しく入る
  printf '#!/usr/bin/env bash\nexec "%s"\n' "$self" > "$hook"
  chmod +x "$hook"
  echo "installed: $hook"
  exit 0
fi

mode=${1:-staged}
if [ "$mode" = "--all" ]; then
  files=$(git ls-files)
elif [ "$mode" = "--history" ]; then
  # 全ブランチ・全コミットのオブジェクト（"sha path"）。作業ツリーから消しても履歴には残るため、
  # private → public にする前はこちらで見る。オブジェクト数に比例して遅い
  objs=$(git rev-list --objects --all | awk 'NF>1')
  files=$(printf '%s\n' "$objs" | cut -d' ' -f2- | sort -u)
else
  files=$(git diff --cached --name-only --diff-filter=ACMR)
fi
[ -n "$files" ] || exit 0

fail=0
report() { echo "  [$1] $2"; fail=1; }

# --- 1. ファイル名で弾く（中身を見る必要がない） -----------------------------
while IFS= read -r f; do
  case "$f" in
    *.p8|*.p12|*.pem|*.key|*.mobileprovision|*.provisionprofile|*.cer|*.keystore|*.jks)
      report "FILE" "$f  署名・鍵ファイル" ;;
    .env.example|*/.env.example) ;;   # 雛形はコミットしてよい
    .env|.env.*|*/.env|*/.env.*|*secrets/*|*credentials*|*client_secret*|*token.json)
      report "FILE" "$f  認証情報ファイル" ;;
    *.xcconfig)
      case "$f" in *.template) ;; *) report "FILE" "$f  xcconfig（.template だけをコミットする）" ;; esac ;;
  esac
done <<< "$files"

# --- 2. 中身のパターン --------------------------------------------------------
# 「正規表現<TAB>ラベル」。正規表現に | や / を含むので区切りはタブ。
# AdMob 本番ID: テスト用 publisher 3940256099942544 は許可
patterns=(
  $'-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----\t秘密鍵'
  $'AIza[0-9A-Za-z_-]{35}\tGoogle API キー'
  $'gh[pousr]_[0-9A-Za-z]{36}\tGitHub トークン'
  $'\\bsk-[A-Za-z0-9_-]{20,}\tAPI シークレット'
  $'xox[abprs]-[0-9A-Za-z-]{10,}\tSlack トークン'
  $'AKIA[0-9A-Z]{16}\tAWS アクセスキー'
  $'\\bappl_[A-Za-z0-9]{20,}\tRevenueCat 公開キー（Release ならコード側で許可）'
  $'ca-app-pub-(?!3940256099942544)[0-9]{16}[~/][0-9]{10}\tAdMob 本番ID（xcconfig に置く）'
  $'[A-Za-z0-9._%+-]+@(gmail|icloud|yahoo|outlook)\\.[a-z]+\t個人メールアドレス'
  $'\\b0[789]0-?[0-9]{4}-?[0-9]{4}\\b\t携帯電話番号'
)

if [ "$mode" = "--history" ]; then
  # 履歴モード: ブロブの中身を直接読む。パターンは1回の perl でまとめて当てる（オブジェクト数が多いため）
  PATS=$(printf '%s\n' "${patterns[@]}")
  while IFS=' ' read -r sha path; do
    [ -n "$path" ] || continue
    case "$path" in *.png|*.jpg|*.jpeg|*.gif|*.pdf|*.zip|*.gz|*.xcassets/*|*.svg) continue ;; esac
    hits=$(git cat-file blob "$sha" 2>/dev/null | PATS="$PATS" PC="$PUBLIC_CONTACTS" perl -ne '
      BEGIN { @P = map { [split /\t/, $_, 2] } grep { length } split /\n/, $ENV{PATS};
              @C = grep { length } split /\s+/, $ENV{PC}; }
      next if /secret-scan: allow/;
      my $l = $_; $l =~ s/\Q$_\E//g for @C;
      for my $p (@P) { if ($l =~ /$p->[0]/) { print "$.:[$p->[1]] $_"; last } }' 2>/dev/null | head -3)
    [ -n "$hits" ] && report "HIST" "$path  @ $(echo "$sha" | cut -c1-8)"$'\n'"$hits"
  done <<< "$objs"

  if [ "$fail" -ne 0 ]; then
    echo ""
    echo "履歴に秘密情報・個人情報が残っています。**この repo を public にしないでください。**"
    echo "対応: 履歴を捨てて新しい public repo を作り直す（squash した初期コミットから始める）、"
    echo "      または git filter-repo で該当ブロブを除去し、露出した鍵は必ず失効・再発行する。"
    exit 1
  fi
  echo "履歴クリーン（$(printf '%s\n' "$objs" | wc -l | tr -d ' ') オブジェクト）"
  exit 0
fi

while IFS= read -r f; do
  [ -f "$f" ] || continue
  case "$f" in *.png|*.jpg|*.jpeg|*.gif|*.pdf|*.zip|*.gz|*.xcassets/*|*.svg) continue ;; esac
  for p in "${patterns[@]}"; do
    re=${p%%$'\t'*}; label=${p#*$'\t'}
    # macOS の grep は -P 非対応なので perl で照合する。正規表現は環境変数で渡す（/ や ' を含むため）
    # 公開窓口アドレスは照合前に行から取り除く（同じ行に別の個人アドレスがあればそれは止まる）
    hits=$(RE="$re" PC="$PUBLIC_CONTACTS" perl -ne '
      my $l = $_; $l =~ s/\Q$_\E//g for grep { length } split /\s+/, $ENV{PC};
      print "$.:$_" if $l =~ /$ENV{RE}/ && !/secret-scan: allow/' "$f" 2>/dev/null | head -3)
    [ -n "$hits" ] && report "TEXT" "$f  $label"$'\n'"$hits"
  done
done <<< "$files"

if [ "$fail" -ne 0 ]; then
  echo ""
  echo "秘密情報・個人情報の疑いがあります。除外するか、誤検出なら該当行に '# secret-scan: allow' を付けてください。"
  exit 1
fi
exit 0
