#!/usr/bin/env bash
# 기타 연습 수첩 — GitHub Pages 배포 (저장소가 생긴 뒤 한 번 실행)
#   사용: ./deploy.sh            (기본: jesusbonkor/guitar-practice)
set -uo pipefail
REPO="${REPO:-jesusbonkor/Guitar-practice}"
OWNER="${REPO%%/*}"; NAME="${REPO##*/}"
URL="https://${OWNER}.github.io/${NAME}/"
cd "$(dirname "$0")"

echo "== 1) 저장소 확인: $REPO"
if ! gh repo view "$REPO" --json name,visibility,defaultBranchRef -q '"저장소 있음: " + .name + " (" + .visibility + ", 기본 브랜치 " + (.defaultBranchRef.name // "없음") + ")"'; then
  echo "!! 저장소가 없습니다. github.com/new 에서 공개 저장소 $NAME 을 만든 뒤 다시 실행하세요."
  exit 1
fi

echo "== 2) 푸시 (main)"
git remote remove origin 2>/dev/null
git remote add origin "https://github.com/${REPO}.git"
git push -u origin main || { echo "!! 푸시 실패"; exit 1; }

echo "== 3) GitHub Pages 켜기"
if gh api "repos/${REPO}/pages" >/dev/null 2>&1; then
  echo "   이미 켜져 있음"
else
  gh api -X POST "repos/${REPO}/pages" \
    -f "source[branch]=main" -f "source[path]=/" \
    --jq '"   생성: " + (.html_url // "?") + " / status=" + (.status // "?")' \
    || echo "!! Pages API 거부됨 — 저장소 Settings → Pages 에서 Branch: main / (root) 로 직접 켜 주세요."
fi

echo "== 4) 빌드 상태 대기"
for i in $(seq 1 20); do
  st=$(gh api "repos/${REPO}/pages" --jq '.status + " " + (.html_url // "")' 2>/dev/null)
  echo "   [$i] ${st:-<none>}"
  case "$st" in built*) break;; esac
  sleep 6
done

echo "== 5) 실제 접속 확인: $URL"
for i in $(seq 1 10); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -L "$URL")
  echo "   [$i] HTTP $code"
  [ "$code" = "200" ] && break
  sleep 6
done
echo "-- 자산 확인"
for f in index.html demo.m4a demo-poster.jpg demo-video.js; do
  printf '   %-16s %s\n' "$f" "$(curl -s -o /dev/null -w 'HTTP %{http_code} %{size_download}B %{content_type}' -L "${URL}${f}")"
done
