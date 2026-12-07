#!/usr/bin/env bash
# build/ 조각 파일을 index.html 하나로 합친다.
#   head.part(+extra.css) + body.html + app1.js + stamp.js + app2.js + app3.js + app4.js
set -euo pipefail
cd "$(dirname "$0")"
OUT=index.html
{
  cat build/tmp/head.part
  cat build/extra.css
  cat build/body.html
  cat build/app1.js
  cat build/stamp.js
  cat build/app2.js
  cat build/app3.js
  cat build/app4.js
  printf '</script>\n</body>\n</html>\n'
} > "$OUT.tmp"
mv "$OUT.tmp" "$OUT"
echo "빌드 완료: $OUT ($(wc -c < "$OUT") bytes)"
