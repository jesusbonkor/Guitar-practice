# 악기 연습 수첩 — GitHub Pages 배포 기록 (저장소 이름은 예전 그대로 `Guitar-practice`)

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

- 4차 배포: 2026-12-08 07:5x KST · `cb84001`(시범 영상 안내 문구) + `41bead1` "선생님: 반 옮기기(전학)·퇴학(내보내기) · 반별 시범 연주 분리 · 쇠공 굴리기 진행 무대"
  - index.html 172,477 B, md5 `3f99acfeb63a0b41e173629a55583069` (로컬 = 배포판, `curl` 로 일치 확인)
  - **선생님 모드**: 학생 카드에 `반 옮기기`(전학) — 시트에서 A/B/C 중 빈 자리 있는 반을 골라 첫 빈자리로 이름·전화번호·과제·도장(`tick`)·연습 횟수(`cnt`/`cntTime`)·녹음(`audio`/`ameta`)·평가(`eval`) 키를 `c:{반}:` 접두어까지 바꿔 통째로 옮기고 원래 반 키는 삭제. 20자리 다 찬 반은 `빈 자리 없음`으로 비활성.
  - 기존 `등록 해제` → **`퇴학(내보내기)`**: 두 번 눌러 확인(`정말 내보낼까요?`) 후 그 자리의 모든 키를 서버에서 지운다.
  - **반별 시범 연주**: 제목이 `이번 주 시범 연주 · A반`처럼 반 이름 표시. 기본 영상(`demo.m4a`)은 **A반에만** fallback, B·C반은 올린 영상이 없으면 `아직 B반 시범 연주 영상이 올라오지 않았어요` 안내만(선생님에겐 `🎬 B반 영상 올리기`). 반 탭을 바꾸면 열린 `<video>`는 닫힌다.
  - **쇠공 굴리기 무대**: 「오늘 연습」 도장 버튼 아래 76px 인라인 SVG. 사람+큰 쇠공이 0→1→2→…→정상까지 약 1.1초씩 굴러가고, 공은 거리만큼 회전(볼트·이음선), 사람 다리는 걷는 동작, 완주하면 별 반짝임+깃발 흔들림. 목표 횟수 N만큼 깃발 표시(`목표 9`까지 확인). 취소하면 뒤로 돌아온다.
  - headless 390px 실측: `test-transfer.py` **68/68**(등록→도장→쇠공 0/1/2/3·취소→선생님 2561→반별 영상 A/B/C·B반 실제 업로드·재생·되돌리기→전학 A→B→퇴학), `test-move-isolation.py` **11/11**(전학·퇴학이 다른 반 기록을 건드리지 않음)
  - 검수 뒤 `kv_store` `[]` 복구, `demo-videos` 버킷 비움(올린 시험 영상 삭제 확인)

- 5차 배포: 2026-12-08 08:1x KST · `27934ec` "선생님: 반별 PDF·사진 자료 올리기·크게 보기·개별 삭제, 영상 제목 수정·삭제 / 학생: 매일 12시·6시 연습 알람(.ics) / 이름 '악기 연습 수첩'"
  - index.html 198,860 B, md5 `20511c630d9fb103e8b66cc5ca2eecbb` (로컬 = 배포판, `curl` 일치)
  - **반별 자료(PDF·사진)**: 헤더 `📎 PDF/사진 올리기`(선생님만) → `<input type=file accept="application/pdf,image/*" multiple>` → `demo-videos` 버킷 `{반}/files/{timestamp}_{idx}.{ext}` 로 POST(x-upsert). 목록은 kv_store `c:{반}:demo:files`(JSON 배열, 최대 10개, 항목 `{url,name,kind:'pdf'|'image',size,at}`).
    - 이미지 = 84px 미리보기 카드, 탭하면 전체 화면 라이트박스(여러 장이면 ‹ › 로 넘김, 바깥/✕/Esc 로 닫기).
    - PDF = `📄 파일명.pdf` 카드, 탭하면 새 탭(`target=_blank rel=noopener`)으로 바로 열림(공개 URL content-type `application/pdf` 확인).
    - 자료가 없으면 칸 자체를 그리지 않음(빈 상태 깔끔).
  - **수정·삭제(선생님)**: 올린 영상이 있으면 영상 바로 아래 `제목 수정`(인라인 입력+저장/취소)·`영상 삭제`(두 번 눌러 확인) 버튼. 자료마다 `× 삭제`(두 번 눌러 확인) → kv_store 갱신 + Storage 객체 삭제.
  - **반별 독립**: A/B/C 각각 `c:{반}:demo:files` 로 분리, 반 탭을 바꾸면 열린 영상·라이트박스·폼을 닫고 body 스크롤 복구.
  - **매일 연습 알람**: 「이번 주 시범 연주」 아래 `⏰ 매일 12시·6시 연습 알람 추가` 버튼 → `instrument-practice-alarm.ics` 즉시 생성·다운로드.
    - `BEGIN:VCALENDAR / VERSION:2.0 / PRODID:-//Guitar Practice//KR` + `VTIMEZONE Asia/Seoul(+0900)` + `BEGIN:VEVENT`×2 (`DTSTART;TZID=Asia/Seoul:…T120000`/`T180000`, 10분, `RRULE:FREQ=DAILY`, `VALARM/TRIGGER:-PT0M/ACTION:DISPLAY`), CRLF 줄바꿈.
  - **이름 변경**: `기타 연습 수첩` → **`악기 연습 수첩`**, `기타 강습 · 주간 점검` → `악기 강습 · 주간 점검`, `🎸` → `🎵`, `.ics` 문구 `🎵 악기 연습 시간`, `악기 연습 수첩에서…`. 배포판 HTML에 `기타`/`🎸` 0건(grep). 저장소 경로·`guitar_*` localStorage 키·DB 접두어는 호환을 위해 그대로.
  - headless 390px 실측: `test-files.py` **104/104**(로컬 = 배포판): 업로드 2개(경로 규칙·content-type·존재 확인) → 미리보기/라이트박스 → 학생 화면(삭제 버튼 없음) → B반 전환 시 안 보임 → 라이트박스 연 채 반 전환 시 닫힘 → 영상 업로드·제목 수정·2단계 삭제(키·Storage 삭제 확인) → 자료 2단계 개별 삭제 → 빈 칸 숨김 → .ics 내용 검사(120000/180000/RRULE/VALARM/CRLF/파일명) → 토스트 문구.
  - 검수 뒤 `c:*:demo:*` 키 삭제, `demo-videos` 버킷 `A/files`·`B/files`·`C/files` 비움(루트·각 반 폴더 `[]` 확인). `c: C:stu:0`(김ㅇㅇ, 07:50 등록)은 목사님이 쓰신 실제 기록이라 건드리지 않음.

- 6차 배포: 2026-12-08 08:2x KST · `83dcd16` "홈 화면에 추가(PWA): manifest.json·앱 아이콘 3종(192/512/애플 180)·head 메타 태그"
  - index.html 199,252 B, md5 `cc2db3a23c9d5b78ff5b45172dc0b9fa` (로컬 = 배포판, `curl` 일치)
  - **앱 아이콘**: `python3 build/make_icons.py` 로 생성 — 2048px 로 그려 LANCZOS 축소. 크림색 `#FAF6EC` 수첩 배경(옅은 줄) + 네이비 `#1d2942` 둥근 테두리 + 적갈색 `#C04A2B` 안쪽 금선 + 가운데 네이비 8분음표 두 개(빔만 적갈색).
    - `icon-192.png` 9,118 B md5 `651a78725c848989e00d2df9762878a2` · `icon-512.png` 27,796 B md5 `fcaf8c44bb9cf0ec740499165f64ed96` · `apple-touch-icon.png`(180) 8,207 B md5 `73246f196b788de6922c0a5f855d5449` — 모두 RGB(불투명)
  - **`manifest.json`** 602 B md5 `9f9856409168487785b68f677a85e5da`: name/short_name `악기 연습 수첩`, `start_url`·`scope` `./`, `display: standalone`, `background_color` `#FAF6EC`, `theme_color` `#C04A2B`, icons 2종 `purpose: any maskable`.
  - **`build/tmp/head.part`**(조립 후 `<head>` 안): `link rel=manifest`, `apple-touch-icon`, `icon type=image/png (icon-192)`, `apple-mobile-web-app-capable=yes`, `apple-mobile-web-app-title=악기 연습 수첩`, `theme-color #C04A2B`(뒤에 기존 라이트 `#f4ecd7`·다크 `#121419` media 판이 그대로 있어 다크 모드에서는 그 색이 쓰임).
  - **Service Worker 없음**(`grep -c serviceWorker index.html` → 0) — 고친 내용이 캐시 없이 바로 반영되도록.
  - 배포 확인: Pages `status: built` → `/`·`/index.html`·`/manifest.json`(application/json)·`/icon-192.png`·`/icon-512.png`·`/apple-touch-icon.png` 모두 HTTP 200, md5 로컬=배포 일치. 배포판에서 `link[rel=manifest]`·`apple-touch-icon`·`icon`·`apple-mobile-web-app-*`·`theme-color` 실제 DOM 확인.
  - 데이터는 건드리지 않음(`C반 0번` 그대로).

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
