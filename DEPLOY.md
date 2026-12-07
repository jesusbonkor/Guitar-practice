# 기타 연습 수첩 — GitHub Pages 배포 기록

- **확정 주소: https://jesusbonkor.github.io/Guitar-practice/** (대소문자 구분: 소문자 `/guitar-practice/`는 404)
- 저장소: https://github.com/jesusbonkor/Guitar-practice (PUBLIC)
- 브랜치/경로: `main` / `/` (root), `.nojekyll` 포함, HTTPS 강제
- 최초 배포: 2026-12-08 06:03 KST · 커밋 `22730fd` "기타 연습 수첩 웹 배포"
- 2차 배포: 2026-12-08 06:2x KST · 커밋 `10fb64b` "오늘 연습 도장: 순서대로 하나씩만 찍히게" (index.html 90,125 B, md5 `6972db8e6459ff9b1d21b0a9701ebdb8` — 피클 미니앱 판과 동일)
  - 푸시 메모: remote 를 소문자(`guitar-practice`)로 두면 403. **대소문자 그대로** `https://github.com/jesusbonkor/Guitar-practice.git` 로 두어야 푸시된다.
  - 배포 확인: Pages `status: built` → `curl https://jesusbonkor.github.io/Guitar-practice/` md5 로컬과 일치, headless 390px 실측 7/7 통과(`test-live.py`, `test-sequential.py`)
- 3차 배포: 2026-12-08 07:10 KST · 커밋 `d42890b` "입장 화면(랜딩) 개편 · 선생님 시범 영상 직접 올리기(demo-videos Storage)"
  - index.html 144,230 B, md5 `ced860c64c28b3394e7e7f8e8839cbc5`(로컬 = 배포판)
  - `assemble.sh` 추가(조각 → index.html), `build/` 조각 파일·테스트 스크립트도 저장소에 함께 보관
  - Supabase Storage 버킷 `demo-videos`(Public, 50MB) + anon 정책 4개(select/insert/update/delete) 신설
  - headless 실측 390px·1440px 총 54항목 통과(로컬 35 + 예외 4 + 배포판 19, 업로드→재생→되돌리기→파일 삭제까지)

## 올린 파일 (mini-apps/guitar-practice/ 원본 그대로, md5 일치)
| 파일 | 크기 |
|---|---|
| index.html | 144,230 B (3차 배포 시점) |
| demo.m4a | 449,864 B |
| demo-poster.jpg | 21,777 B |
| demo-video.js | 599,868 B |
| .nojekyll, README.md | — |

## 확인된 것
- `GET repos/jesusbonkor/Guitar-practice/pages` → `status: built`
- 루트·index.html·demo.m4a·demo-poster.jpg·demo-video.js 모두 HTTP 200
- 브라우저 실측: 시범 연주 재생됨(demo.m4a, 28.7초, 오류 없음), 학생 10명 카드·주간 합계 정상

## 다시 올릴 때
    bash work/guitar-practice-web/deploy.sh

## 권한 메모 (Pickle GitHub 앱, installation 190214691)
- 가진 권한: actions:write, checks:read, contents:write, issues:write, metadata:read, pull_requests:write, statuses:read (repository_selection: all)
- 없는 권한: administration → **저장소 생성·이름 변경·Pages 켜기 API 모두 403** (`Resource not accessible by integration`). 그래서 저장소 생성과 Pages 활성화는 목사님이 웹에서 직접 하셨다. 푸시는 contents:write로 가능.

## 다음 단계 (아직 안 함)
- 도장·녹음은 아직 방문자 브라우저(localStorage)에만 저장 → 학생끼리 공유 저장은 Supabase 연결 후.
- 상단 "내 이번 주 현황 정리해 줘"(`prompt:` 링크)는 피클 앱 전용이라 일반 웹에서는 무동작 → Supabase 단계에서 숨기거나 문구 정리.
