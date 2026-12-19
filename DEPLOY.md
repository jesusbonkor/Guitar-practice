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
  - headless 390px 실측: `test-transfer.py` **68/68**(등록→도장→쇠공 0/1/2/3·취소→선생님 PIN→반별 영상 A/B/C·B반 실제 업로드·재생·되돌리기→전학 A→B→퇴학), `test-move-isolation.py` **11/11**(전학·퇴학이 다른 반 기록을 건드리지 않음)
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

- 7차 배포: 2026-12-08 10:xx KST · `1bc8b13` "반별 수업 일정(A·B·C) 표시·저장·선생님 수정 시트 · 사용 방법/포도알 안내를 한 줄씩 점 목록으로 정리"
  - index.html 210,011 B, md5 `7c4e5b3bcea1b5f7b295c4134ddc2e69` (로컬 = 배포판, `curl` 일치 · Pages `status: built` = `1bc8b13`)
  - **반별 수업 일정**: 헤더 날짜 줄 아래 `2026년 · A반 · 월요일 오후 6:00–7:30` — 반마다 다른 일정, 저장 키 `c:{A|B|C}:sched` = `{"days":[0,2],"start":"18:00","end":"19:30"}`(월=0…일=6). 값이 없으면 `월요일 18:00–19:30` 기본값.
    - `fullLoad`(키 접두어 `c:{반}:`)·15초 폴에 그대로 포함되어 선생님이 바꾸면 학생 화면에도 최대 15초 안에 반영(별도 코드 없이 기존 동기화 경로 재사용).
    - **선생님 모드에서만** 일정 옆에 점선 알약 `✎ 일정 수정` 단추 → 바텀시트(`evalModal`/`moveModal` 과 같은 `.esheet`): 요일 칩 7개(월~일, 여러 개 선택, 46px) + `<input type=time>` 시작/끝(10분 단위) + `학생 화면에는 …처럼 보입니다` 미리보기 → `[닫기] [저장]`. 요일 0개면 `수업 요일을 하나 이상 골라 주세요.` 로 저장 막음.
    - 저장하면 `#weekSub` 즉시 갱신 + 토스트(`A반 수업 일정을 바꿨어요 · 월·수요일 오후 6:00–8:30`), 학생 화면에는 단추 자체가 없음(`hidden` + CSS `[hidden]`).
  - **하단 안내 정리**: 주간/월말 `.foot` 을 `<ul class="foot foot-list">` 점 목록으로 — 14px 손글씨 → **12px, line-height 1.6, word-break:keep-all, 왼쪽 정렬**, 항목마다 한 줄.
    - 주간: `• 녹음은 1인 1개(최대 45초)만 보관됩니다.` / `• 요일 도장은 누르면 바로 저장됩니다.` / `• 하루 3번 도장을 채우면 오늘 요일 도장이 찍힙니다.` / `• 선생님 평가 도장은 선생님 화면에서 찍습니다.`
    - 월말: `• 포도알은 그 달의 날짜 수만큼 달립니다.` / `• 진한 보라: 요일 도장을 찍은 날` / `• 연한 보라: 연습만 한 날` / `• 빈 윤곽: 쉰 날` (기존엔 `요.` 한 글자만 다음 줄로 떨어졌음)
    - 입장 화면 `.lnote`·`.shared-note` 에 `word-break:keep-all` + `text-wrap:balance`.
  - headless 390×844 실측: **`test-sched.py` 72/72** (목 Supabase — 운영 DB 무변경): 기본값 표시·학생에겐 단추 없음·시트 기본값/요일 칩 7개/시간 입력·요일 0개 저장 차단·저장 후 즉시 반영·`c:A:sched` 값 `{"days":[0,2],"start":"18:00","end":"20:30"}`·학생 화면 15초 폴 동기화·새로 열어도 유지·B반 따로(화요일 오전 10:00–11:30) 저장·C반 기록 그대로·시트 닫기(ESC·바깥 누르기)·반 전환 시 닫힘·저장 값이 깨졌으면 기본값·360px·다크 모드·가로 스크롤 없음.
  - 기존 스위트 재검수(로컬 판, 운영 DB는 시험이 스스로 정리): `test-files.py` 104/104 · `test-transfer.py` 68/68 · `test-files-extra.py` 8/8 · `test-move-isolation.py` 11/11.
    - `test-transfer.py` 의 `🎬 B반 영상 올리기` 기대값은 5차 배포에서 단추 이름이 `🎬 영상 올리기` 로 바뀌며 남은 낡은 검사라 `🎬 영상 올리기` 로 고침(그 밖의 실패는 없음).
    - `test-sequential.py` 는 `/workspace/mini-apps/guitar-practice`(옛 단일 파일 판, 06:08)를 보는 낡은 검사라 이번에 돌리지 않음.
  - 배포판 읽기 전용 스모크 13/13: 로드·선생님 입장·A/B/C반 기본 일정·시트 기본값·닫기·JS 오류 없음·`kv_store` **쓰기 요청 0건**.
  - 검수 뒤 운영 `kv_store` 4키(`c:C:stu:0:name`=김ㅇㅇ, `:phone`, `c:C:cnt:0:2026-12-08`, `c:C:cntTime:0:2026-12-08`) 변화 없음 — 일정 키는 만들지 않았고(미설정 = 기본값 표시) 목사님이 필요할 때 화면에서 저장하시면 된다.
  - 스크린샷: `/workspace/browser/sched-01-landing.png`, `sched-02-week-foot-student.png`(정리 후 주간 안내), `sched-04-month-foot.png`, `sched-06-sheet-default.png`, `sched-08-sheet-changed.png`, `sched-07-sheet-error.png`, `sched-09-teacher-saved.png`, `sched-10-student-synced.png`, `sched-11-teacher-B.png`, `sched-12-student-B.png`, `sched-13-360-foot.png`, `sched-14-sheet-dark.png`, `sched-20-desktop-week.png`, `sched-31-live-teacher.png`(배포판), `sched-32-live-sheet.png`(배포판)

- 8차 배포: 2026-12-08 13:4x KST · `724f691` "세로 화면 학생 이름 표시 수정: 이름 칸 최소 폭·말줄임표, 도장 자리만 비우기, 반 전환/새로고침이 동기화와 겹쳐도 읽기 유지, 반별 학생 수 표시"
  - index.html 214,007 B, md5 `214d549f3d9d0e51fa99ddf33fe715dc` (로컬 = 배포판, `curl` 일치 · Pages `status: built`)
  - **원인 1 (실제 버그, 재현·수정)**: 15초 자동 동기화와 반 전환/새로고침이 겹치면 `fullLoad()` 가 `syncing` 을 보고 **아무것도 읽지 않은 채 즉시 false** 를 돌려줬다. 그 결과 선생님 모드에서 반을 바꾸면 카드·이름이 하나도 안 뜨고(지연 목으로 9초 넘게 빈 화면 재현), 다음 전체 동기화(최대 60초)나 수동 새로고침 전까지 그대로였다. 같은 상황에서 `처음 왔어요` 등록은 명단이 빈 채로 0번 자리를 골라 **다른 학생 기록을 덮어쓸 수 있었다**.
    - 고침: `fullLoad()` 가 진행 중인 읽기(전체 읽기·짧은 폴 모두) 뒤로 **줄을 세워** 반드시 실행되게 하고(`loadPromise`/`queuedLoad` + `syncing` 대기), `pollOnce` 는 `loadedCls !== cls` 면 짧은 폴 대신 전체 읽기, 등록은 명단을 읽은 뒤에만(`loadedCls === cls`) 수행, 새로고침 토스트는 실제 성공 여부(`lastLoadOk`)대로.
  - **원인 2 (레이아웃)**: 카드 이름 줄이 `padding-right:70px`(평가 도장 자리)을 **도장이 없을 때도** 비우고 `min-width:0` 이라, 좁은 세로 화면에서 이름 칸이 계속 줄어들었다(320px 이하·분할 화면에서 30~60px까지). 긴 이름은 글자 중간에서 잘렸다.
    - 고침: 도장이 있을 때만(`.card.hasmark`) 70px 비움 → 도장 없는 카드는 이름 칸이 142px→213px(360px 기준)로 넓어짐. `.ctop` 에 `flex-wrap:wrap`, `.name{flex:1 1 96px;min-width:96px;text-overflow:ellipsis}` — 이름 칸은 **항상 96px 이상**이고 공간이 모자라면 `/7` 개수가 아랫줄로 내려간다. 긴 이름은 `김가나다라마바사아자…` 처럼 말줄임표.
    - 월말 포도송이 `.gname` 은 한 줄 nowrap → **두 줄까지** 표시(긴 이름도 끝까지 보임).
  - **원인 3 (분실 방지 UX)**: 반 칩에 **학생 수**를 표시(`A반 · 3명` / `B반` / `C반 · 1명`, `c:*:stu:*:phone` 키 1회 읽기). 고른 반에 학생이 없는데 다른 반에 있으면 `B반에는 아직 등록된 이름이 없어요. A반에 3명이 있어요 — 위에서 A반을 눌러 보세요.` 로 안내. (기본 반이 A반이라 C반 학생이 안 보이던 상황 방지)
  - 새 검수 `test-vertical-names.py` **127/127**: 360×800·390×844·320×640 × 라이트/다크에서 입장 이름 목록(6명)·선생님 주간·학생 주간 카드의 이름 칸 ≥96px·글자 있음·도장 겹침 0·이름 줄 가로 넘침 0·명암 대비 ≥3:1·긴 이름+도장·포도송이 두 줄·폴링 중 반 전환/새로고침·안 읽은 반 등록 시 0번 자리 보존.
  - 기존 검수 `test-sched.py` **72/72** (목 Supabase) 재통과. `test-files.py`·`test-transfer.py`·`test-move-isolation.py` 는 운영 DB에 쓰는 검사라 이번에는 돌리지 않았다.
  - 배포판 읽기 전용 스모크 8/8: 로드·반 칩 실제 인원(A반 3명·C반 1명)·선생님 입장·C반 `김ㅇㅇ`·A반 `신영철`/`임 차영`/`변장수` 이름 폭 212px 이상·**kv_store 쓰기 요청 0건**·JS 오류 없음.
  - 스크린샷: `work/guitar-practice-web/build/shots-vertical/` (landing/teacher-week/student-week/month × 360·390·320 × light/dark, `live-landing-360.png`, `live-teacher-A-360.png`)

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

- 9차 배포: 2026-12-08 14:2x KST · `7c97a87` "세로 화면 한글 문장 잘림 전수 교정 · 기본 과제 문구 제거 · 시범 연주 칸 '이번 주 과제 설명'"
  - index.html **223,571 B**, md5 `175387039afe388f1081eb91bf66c0fe` (로컬 = 배포판, `curl` 3회 일치 · Pages `status: built` = `7c97a87` · HTTP 200)
  - **한글 어절 줄바꿈**: `body{word-break:keep-all;overflow-wrap:break-word}` — 좁은 세로 화면에서 `「영일만 / 친구」` 처럼 단어가 쪼개지지 않고, 한 단어가 칸보다 길 때만 단어 안에서 꺾인다.
  - **실제로 잘려 안 보이던 곳(수정 전 실측)**:
    - `.dp-sub`(시범 연주 부제) — 360px 에서 327px 폭 글자가 226px 칸에 들어가 잘림 → 말줄임표 제거, 여러 줄 표시
    - `.df-name`(자료 PDF 파일명) — 271px 글자가 166px 에서 잘림 → 두 줄까지 표시 + `title` 로 전체 이름
    - `.df-fallback`(사진 대체 글자) `break-all` → `keep-all`+`anywhere`
    - `.demo-tools` 단추 3개가 카드 오른쪽으로 2px 넘침 → `flex-wrap`
    - 과제 입력칸(`input`)이 한 줄이라 긴 과제가 잘림 → 내용만큼 늘어나는 `textarea`(자동 높이)
    - 평가 한마디(`input` 60자)가 한 줄에서 잘림 → 여러 줄 `textarea`(자동 높이)
  - **기본 과제 문구 제거**: `DEFAULT_HW` 삭제(빈 값). 적힌 과제가 없으면 카드에 `.hw` 줄을 그리지 않고, 읽기 전용 카드는 `.hw-text`(줄바꿈 글자)로, 적을 수 있는 사람에게만 `＋ 과제 넣기`. 예전 기본값이 저장된 `c:*:stu:N:hw` 값은 `hwOf()` 에서 빈 과제로 처리(DB 무변경).
  - **이번 주 과제 설명**(`c:{반}:demo:desc`, 최대 120자): 「이번 주 시범 연주」 칸에서 선생님만 `✎ 이번 주 과제 설명 적기` → 여러 줄 입력 → `저장 / 지우기 / 닫기`. 있으면 학생·선생님 모두에게 keep-all 로 표시, 없으면 학생 화면에는 아무것도 그리지 않고 선생님에게만 단추.
  - headless 실측(모두 **목 Supabase** — 운영 DB 무변경): `test-ko-wrap.py` 신설 **327/327**(360×800·390×844 × 라이트/다크 × 입장·등록·수첩 열기·본인 확인·선생님 주간·학생 주간·시범 연주/자료/외부링크 폼·평가/반옮기기/일정 시트·월말·빈 반·과제 설명 있음/없음/고치기/지우기), `test-vertical-names.py` 127/127, `test-sched.py` 72/72. 320×640·360·390 추가 계측에서 keep-all 위반 0 · 잘림 0 · 가로 넘침 0.
  - 배포판 **읽기 전용 스모크 12/12**(`smoke-live-readonly.py`, GET 외 POST/PATCH/DELETE 는 라우팅에서 전부 차단): 입장·선생님 주간 정상, 실제 A반 3명 카드에 과제 줄 없음(변장수 님의 옛 기본값도 숨김), JS 오류 0, 쓰기 요청 0건.
  - ⚠️ 데이터 메모: 이번 작업 중(8차 배포 뒤) `test-files.py`/`test-files-extra.py` 를 **운영 주소로 잘못 실행**해 두 스크립트의 정리 단계가 `c:{A,B,C}:demo:{files,videoUrl,videoTitle,url,title}` 키와 `demo-videos` 버킷의 `{반}/files/*`·루트 미디어 파일을 지웠다(학생 학습 기록 `stu/tick/cnt/eval` 은 시험이 읽기만 함). 실패한 실행이 남긴 시험 산출물(`c:A:demo:files`+`A/files/*test-file*`)은 즉시 삭제해 현재 `c:*:demo:*` 0건·버킷 빈 상태. **선생님이 올려 두었던 시범 영상·자료·외부 링크가 있었다면 다시 올려야 한다.** 같은 사고를 막으려 `test-files.py`·`test-files-extra.py`·`test-live.py`·`test-transfer.py`·`test-move-isolation.py` 에 `ALLOW_LIVE=1` 없이는 운영 주소로 실행되지 않는 가드를 넣었다.

- 10차 배포: 2026-12-08 15:2x KST · `3ea5f16`+`질문·답변 쓰는 중 재렌더 금지` "세로 화면: 반 칩 2줄(반 이름/인원), 시범 연주 도구 2개로 통합(영상 폼에 링크·자료 폼에 자료 링크), 학생 「💬 질문하기」·선생님 「✎ 답변하기」, 320px·큰 글꼴 잘림 전수 교정"
  - index.html **243,277 B**, md5 `9a2ecfdba2a553502b27a837871e364f` (로컬 = 배포판, `curl` 일치 · Pages `status: built` · HTTP 200)
  - **반 칩 2줄**: 입장(등록·수첩 열기)·상단 반 전환 칩 모두 `<span class="cl-name">A반</span><span class="cl-num">4명</span>` 세로 2줄. 인원은 아직 못 읽었으면 빈 줄(자리만 비움), 0명은 흐린 `0명`. 지금 연 반은 화면 명단(`isReg`)에서 세어 등록·퇴학이 바로 반영(`paintAll` → `paintClassBar` → `setChipCount`).
  - **시범 연주 도구 2개로 통합**: `.demo-tools` 에서 바깥 `외부 링크` 단추를 없애고 `🎬 영상 올리기`·`📎 PDF/사진 올리기` 만, 2열 그리드로 머리줄 아래 한 줄에.
    - 「🎬 영상 올리기」 폼 = ①영상 파일 올리기(파일·제목·올리기·올린 영상 지우기) ②영상 링크 붙여넣기(유튜브·구글 드라이브 주소 + 제목 + `링크 저장`/`링크 지우기`). 기존 `c:{반}:demo:url`·`demo:title` 을 그대로 읽어 채우고 고치고 지운다(호환).
    - 「📎 PDF/사진 올리기」 폼 = ①PDF·사진 파일(여러 개) ②자료 링크 추가(제목+주소) → `c:{반}:demo:files` 에 `{kind:'link'}` 로 쌓여 PDF 카드와 같은 모양(🔗)으로 열기·삭제.
  - **질문·답변(새 기능)**: `c:{반}:stu:{i}:q`(학생 질문, 200자, 여러 줄 auto-grow textarea)·`c:{반}:stu:{i}:a`(선생님 답변).
    - 학생: 자기 카드에만 `💬 질문하기` → 입력·`질문 보내기` → 카드에 여러 줄로 표시, `✎ 질문 고치기`·`질문 지우기`(두 번 확인, 답변도 함께 삭제). 선생님 답변도 같은 카드에 보임.
    - 선생님: 학생 질문을 카드에서 읽고 `✎ 답변하기` → 저장·`✎ 답변 고치기`·`답변 지우기`(두 번 확인).
    - 질문은 본인과 선생님에게만 보이고, 남의 카드·질문 없는 카드에는 빈 칸을 그리지 않는다.
  - **과제는 선생님만**: 학생 화면의 `＋ 과제 넣기`·과제 입력칸 제거(선생님이 적어 둔 과제는 읽기 전용 글자로만 보임).
  - **잘림 전수 교정(320×640·360×800·390×844 × 글꼴 100%·125%)**:
    - 그리드 한 칸이 내용 폭만큼 늘어나던 곳(`.lnames`·`.lhome`·`.demo-form`·`.mlist`)을 `minmax(0,1fr)` 로 — 320px 에서 이름 목록 버튼이 323px 로 삐져나오던 문제.
    - `.wk-range`(날짜 범위)·`.when`(녹음 시각) `nowrap+말줄임` → 여러 줄. `.lname-tx`(입장 이름) 말줄임 → 두 줄까지.
    - 학생 이름 입력칸을 `<input>` → 자라나는 `textarea`(`.name`), `.df-name`(자료 이름) 두 줄 제한 해제.
    - `fitGrow()` 가 `field-sizing:content` 를 아는 브라우저에서는 높이를 비워 둔다 → 휴대폰 큰 글꼴로 글자가 커져도 과제·설명·질문 칸이 잘리지 않는다.
  - headless 실측(모두 **목 Supabase**, 운영 DB 무변경): **`test-narrow.py` 신설 1114/1114**(3폭 × 2글꼴 × 입장/등록/열기/인증/선생님 주간/영상·자료 폼/과제 설명/평가·반옮기기·일정 시트/월말/빈 반/학생 주간/질문·답변 전 과정 — 칩 2줄 구조·단추 2개·링크 저장·수정·삭제·자료 링크 추가·삭제·가로넘침 0·세로잘림 0·입력칸 잘림 0), `test-ko-wrap.py` 327/327, `test-vertical-names.py` 127/127, `test-sched.py` 72/72.
  - 배포판 **읽기 전용 스모크 12/12**(`smoke-live-readonly.py`, GET 외 차단): 실제 A반 4명(신영철·임 차영·변장수·박종일)·B반 0명·C반 1명 칩 2줄, 도구 단추 2개, 잘림 0, JS 오류 0, **kv_store 쓰기 요청 0건**.
  - 스크린샷: `/workspace/browser/narrow-live-landing-320x640-big.png`, `narrow-live-teacher-320x640-big.png`, `narrow-live-teacher-360x800.png`, `narrow-qa-teacher-360-dark.png`(다크), `narrow-week-360-light.png` — 목 데이터 판은 `work/guitar-practice-web/build/shots-narrow/`.

- 11차 배포: 2026-12-08 15:5x KST · `4acd535` "선생님 학생 카드 정리: 퇴학→내보내기, 학생별 과제 넣기 제거(읽기 전용), 전화 한 줄·평가 한 줄·반 옮기기/내보내기 두 칸"
  - index.html **241,454 B**, md5 `2bd9e64d8b9dec3a788e3ec9412c6ba3` (로컬 = 배포판, `curl` 일치 · HTTP 200)
  - **「퇴학」 → 「내보내기」**: 학생 카드 단추·확인 문구·토스트·주석에서 `퇴학` 이라는 말을 모두 없앴다. 단추는 `내보내기`, 한 번 누르면 단추가 `정말요?`(적갈색)로 바뀌고 알림줄에 `○○ 학생을 반 명단에서 내보낼까요? (연습 기록도 함께 지워집니다)` 가 4초 뜬다. 4초 안에 한 번 더 누르면 그 자리 키를 모두 지운다(동작은 4차 배포와 같음).
  - **학생별 `＋ 과제 넣기` 제거**: 카드마다 있던 `＋ 과제 넣기` 단추와 개인별 과제 입력칸(`.hw-input`, `hwAdd`, input/keydown/blur 저장)을 없앴다. 주간 과제는 맨 위 `✎ 이번 주 과제 설명`(`c:{반}:demo:desc`) 하나로 안내한다. 예전에 학생별로 적어 둔 `c:{반}:stu:{i}:hw` 값이 남아 있으면 그 카드에 `과제 …` 한 줄로 **읽기 전용**으로만 보이고(옛 기본 문구 `하루 20분 · 코드 전환 50번` 은 지금도 빈 값으로 취급), 없으면 줄 자체를 그리지 않는다. 그 자리에 `💬 학생 질문` / `✎ 답변하기`·`답변 고치기`·`답변 지우기` 가 들어간다.
  - **카드 위 정리(선생님 화면, 지시대로 3단)**: ① 이름 줄(`1 신영철` / `0/7`) 바로 아래 `전화 010-****-2404` 한 줄을 왼쪽에 가지런히(`.phone-row` flex-start, `tabular-nums`, 오른쪽 버튼과 섞이지 않음) ② `.tbtns` 2열 그리드 첫 줄에 `평가 도장 찍기`(또는 `도장 바꾸기`)가 한 줄 전체 폭(`grid-column:1/-1`) ③ 둘째 줄에 `반 옮기기`(왼쪽)·`내보내기`(오른쪽) 두 칸. 세 단추 모두 높이 40px·모서리 10px·`white-space:nowrap`·`keep-all` 로 맞춰 320px·글꼴 125%에서도 세로로 꺾이거나 잘리지 않는다. 전화번호가 없는(미등록) 자리는 `전화 미등록` + `평가 도장 찍기` 한 줄만 남는다.
  - headless 실측(모두 **목 Supabase**, 운영 DB 무변경): `test-narrow.py` **1216/1216**(3폭 × 2글꼴 — 새 항목 9개×6회: 단추 이름/`퇴학` 0건/`＋ 과제 넣기`·과제 입력칸 0개/과제 읽기 전용 표시/전화 왼쪽 정렬/평가 단추 전체 폭/반 옮기기·내보내기 같은 줄 두 칸(높이·폭·위치)/줄 밖 넘침 없음/글자 잘림·줄바꿈 없음 + `정말요?` 확인 문구가 단추 안에 들어옴), `test-ko-wrap.py` **335/335**, `test-vertical-names.py` **127/127**, `test-sched.py` **72/72**. `test-transfer.py` 문구도 `내보내기`·`정말요?` 로 맞춤.
  - 배포판 **읽기 전용 스모크 14/14**(`smoke-live-readonly.py`, GET 외 차단): 실제 A반 4명(신영철·임 차영·변장수·박종일) 카드에서 `평가 도장 찍기`·`반 옮기기`·`내보내기`, `전화 010-****-2404`, `퇴학`·`＋ 과제 넣기` 0건, 잘림 0, JS 오류 0, **kv_store 쓰기 요청 0건**.
  - 스크린샷: `/workspace/browser/teacher-320x640-big.png`(320×640 글꼴 125%), `teacher-360x800.png`, `teacher-360x800-big.png`, `teacher-card0-320x640-big.png`(카드 하나), `teacher-export-armed-320x640-big.png`(`정말요?` 상태), `teacher-live-360.png`(배포판 실제 A반) — 목 데이터 판은 `work/guitar-practice-web/build/shots-narrow/`.

- 12차 배포: 2026-12-09 07:0x KST · `c82043f` "반별(A·B·C) 입장 번호키: 학생은 반을 열 때 4자리 번호, 선생님은 🔑 입장 번호에서 확인·변경"(첫 커밋 `746b9ea` → 문서·입력칸 보호 수정 뒤 `c82043f`)
  - index.html **253,597 B**, md5 `3042ec0ebd37371e7758a78ee73acd69` (로컬 = 배포판, `curl` 일치 · HTTP 200)
  - **반별 입장 번호**: 학생이 `처음 왔어요`·`이미 등록했어요` 로 반을 열 때 4자리 번호를 묻는다. 키는 `c:{반}:entry:pin`, 저장된 값이 없으면 A·B·C 각각 기본값(문서에는 적지 않음). 번호는 숫자 4자리만 받는다.
    - 이 기기가 넣은 번호를 `localStorage`(`guitar_entry_{반}`)에 **번호 그대로** 기억 → 다음부터는 묻지 않고, 선생님이 번호를 바꾸면 지난 값과 달라져 **자동 입장도 막히고** 새 번호를 다시 묻는다.
    - 반을 바꾸면(입장 화면 반 칩, 등록 화면 반 칩) 그 반 번호를 따로 묻는다. 닫으면 반이 바뀌지 않는다.
    - 선생님 모드에서는 번호를 묻지 않고 A·B·C반을 자유롭게 오간다(`enterClass` 가 `isTeacher()` 면 그대로 통과).
    - 저장소를 못 읽으면(`entryPinsOk = false`) 잠그지 않는다 — 연결이 끊겨 수첩 자체를 못 여는 상황에서 학생이 갇히지 않게.
  - **선생님 설정**: 주간 수첩 반 일정 줄 옆 `🔑 입장 번호`(선생님에게만) → 시트에 A·B·C 세 줄, 지금 번호가 그대로 보이고 고쳐서 `저장`. 바꾼 반만 `store.set` 하고 그 기기에 기억된 지난 번호는 지운다. 4자리가 아니면 저장하지 않고 안내한다.
  - **문서**: `README.md`·`DEPLOY.md` 에서 선생님 기본 PIN 표기를 없앴다(실제 번호는 앱 코드에만). 반 입장 번호도 문서에 숫자를 적지 않는다.
  - headless 실측(모두 **목 Supabase**, 운영 DB 무변경): **`test-entry-pin.py` 신설 124/124** — 기본값/저장값/틀린·짧은 번호 거부/기억·재입장/반 전환/등록 게이트/선생님 무질문 전환/설정 창 표시·저장·거부/번호 변경 뒤 자동 입장 차단/키 이름 공간/320·360 × 글꼴 125% 잘림·가로넘침 0/문서에 번호 없음. 기존 검수 유지: `test-narrow.py` **1216/1216**, `test-ko-wrap.py` **335/335**, `test-vertical-names.py` **127/127**, `test-sched.py` **72/72**(모두 입장 번호 창을 통과시키는 `entry_pin_util.pass_entry*` 도우미 추가).
  - 배포판 **읽기 전용 스모크 21/21**(최종 배포판에서 다시 확인)(`smoke-live-readonly.py`, GET 외 차단): 입장 화면·반 입장 번호 창(학생)·선생님 주간·`🔑 입장 번호` 설정 창에 A·B·C 세 반 번호 표시, 잘림 0, JS 오류 0, **kv_store 쓰기 요청 0건**(운영 `c:*:entry:pin` 행 아직 없음 → 기본값으로 뜸).
  - 스크린샷: `work/guitar-practice-web/build/shots-entry/entry-pin-360.png`(학생 4자리 창), `teacher-entry-pins-360.png`·`-390.png`(선생님 반별 번호), `build/shots-ko/live-entry-pin-360.png`·`live-teacher-entry-pins-360.png`(배포판).

- 13차 배포: 2026-12-11 20:5x KST · `d0804c3` "반 10개(A~J)까지 늘리기·반 이름 짓기·입장 번호 창에서 반 고르기"
  - index.html **270,940 B**, md5 `934e12ed11c39469a6475e28e69a5358` (로컬 = 배포판, `curl` 일치 · HTTP 200 · Pages `built`)
  - **입장 번호 창의 반 고르기**: `#entryModal` 위에 `#entryClassBar`(지금 쓰는 반 단추)를 두고, 단추를 누르면 제목·`data-cls`가 그 반으로 바뀐다. 번호를 넣으면 `then(반)` 으로 **실제 들어간 반**을 넘겨 `cls`를 그 반으로 맞춘다(등록·이름 목록이 그 반으로 열림). 이미 그 반을 열어 둔 기기(`entryUnlocked`)면 번호를 다시 묻지 않고 지나가고, 창을 닫으면 반은 그대로다.
  - **반 10개(A~J)**: `classes:list`(JSON, 없으면 `["A","B","C"]`) · `c:{반}:name`(없으면 `{반}반`). `CLASS_IDS` A~J, 입장 번호 기본값은 `entryDefPin` (앱 코드에 정한 기본값 — 숫자는 여기 적지 않고 선생님 모드 `🔑 입장 번호`에서 확인). `loadEntryPins`·`loadClassCounts` 정규식을 `[A-J]` 로 넓혔다.
  - **선생님 🏷 반 관리**: `＋ 반 추가 (D반)` 로 D~J까지(최대 10), 이름 바로 적기(12자), 이름 고치기, `지우기`는 `fetchPhones` 로 학생 수를 확인해 **빈 반만** 표시(학생이 있으면 몇 명인지 안내), 마지막 한 반은 못 지운다. 지운 반의 `c:{반}:*` 값은 지우지 않아 되살릴 수 있다. 저장은 바뀐 이름만 `store.set`, 목록이 바뀌면 `classes:list` 1건.
  - **반 이름이 화면 전체에**: 반 칩(`makeClsChip`)·입장 번호 창·`weekSub`·시범 연주 제목·반 옮기기 목록·`🔑 입장 번호` 줄·등록/열기 안내문·토스트까지 `className()`.
  - **CSS**: `.classbar` 줄바꿈(`flex-wrap`), `.cls-chip` `flex:1 1 calc(25% - 5px)`, `.cl-name` 13.5px·`overflow-wrap:anywhere`, `.pinrow` 이름칸 `minmax(56px,38%)`, `.cname-row` 는 430px 이하에서 이름칸이 아랫줄 전체.
  - **boot**: `loadClasses()` 를 먼저 읽고 그리되, 입장 화면은 즉시 띄운다. boot 끝의 `showLanding('home')` 은 이미 반을 고르는 중이면 화면을 되돌리지 않는다(빠른 클릭 경쟁 제거).
  - headless 실측(모두 **목 Supabase**, 운영 DB 무변경): **`test-classes.py` 신설 165/165**(창에서 반 고르기·틀린 번호 거부·이미 연 반 자동 통과·등록/열기·반 3→10·이름 짓기·`classes:list`·새 반의 기본 번호로 입장·학생 등록·전학·지우기 보호·재접속 유지·320/360 × 큰 글꼴). 기존: `test-entry-pin.py` 124/124, `test-narrow.py` 1216/1216, `test-ko-wrap.py` 335/335, `test-vertical-names.py` 127/127, `test-sched.py` 72/72.
  - 배포판 **읽기 전용 스모크 21/21** + **`shots-live-classes.py` 신설 39/39**(390·360·320: 창의 반 단추 3개·제목 전환·반 관리 3줄·`＋ 반 추가 (D반)`·JS 오류 0·**kv_store 쓰기 0건**).
  - 스크린샷: `build/shots-classes/guitar-entry-class-390.png`·`-360.png`(창의 반 고르기), `guitar-classmgr-390.png`·`-360.png`·`-320.png`(반 관리), `classbar-360.png`·`entry-class-360.png`·`classmgr-360.png`·`move-360.png`(목 10반), `build/shots-ko/live-*`.
  - **안전장치**: `LOCAL=1` 이어도 화면만 로컬일 뿐 데이터는 운영 DB로 가는 시험(`test-transfer.py`·`test-move-isolation.py`·`test-files.py`·`test-files-extra.py`)에 `ALLOW_LIVE=1` 없이는 실행을 거부하는 가드를 넣었다.

- 14차 배포: 2026-12-11 23:5x KST · "시범 연주 구도 정리: 올리기 단추를 알약 칩으로, 카드 높이 절반"
  - 계기: 목사님이 실기기 스크린샷(`attachments/2026-12-11/1000026921-…jpg`)을 보내시며 "구도 상 무슨 문제가 있을까?"
  - **원인 실측**: 그 기기(삼성 브라우저)는 글자만 큰 것이 아니라 **레이아웃 폭이 약 205~215 CSS px** 로 좁아진 상태였다(화면 945px 실측 ÷ 아이콘 36px+테두리 42px = 4.45배 → 뷰포트 ≈ 212px). 1.45배 글자만 흉내 낸 360px 로는 재현되지 않았고, 210px 폭에서 그대로 재현됐다(카드 156×89px, 제목 3줄).
  - **`🎬 영상 올리기` / `📎 PDF/사진 올리기`**: 밑줄 링크 → **밑줄 없는 알약 칩**(`border-radius:999px`·`background:var(--field)`·10px·`white-space:nowrap`·높이 27px). 340px 이하에서는 두 칩을 한 줄에 넣으면 이름이 잘리므로 **한 칸씩 쌓는다**(`grid-template-columns:minmax(0,1fr)`). 단추 이름은 `extLabel()` 로 그리고 `aria-label` 에 긴 이름을 넣었다.
  - **`이번 주 시범 연주` 카드**: 여닫힘과 상관없이 제목을 `이번 주 시범 연주` 한 줄로 고정(옛 `…보기` 는 11자라 좁은 화면에서 두 줄), `「올린 영상」` 배지는 제목 줄에서 **부제 줄 맨 앞으로** 옮겨 제목이 늘 한 줄로 서게 했다. 아이콘 36→32px(360 이하 29px, 300 이하 26px), 여백 7/10→6/9px, 글자 14/11→13/10.5px(360 이하 12/10, 300 이하 11/9.5). **실측 카드 높이: 89px → 40px(210px 폭), 94px → 44px(360px·글자 1.45배).**
  - **한 화면에 들어옴**: 210×460 에서 올리기 칩 → 카드 → 영상 → `제목 수정`·`영상 삭제` 가 스크롤 없이 다 보인다(펼침 상태 기준 단추 아래 끝 350px < 460px).
  - index.html **273,340 B**, md5 `d08cb792aee155a53311492666d156ed`
  - headless 실측(모두 **목 Supabase**, 운영 DB 무변경): **`shots-demo-fit.py` 신설 72/72** — 210×460·280×620·320×640·360×740·390×844 × 글자 1.0·1.45배에서 ① 칩 이름 한 줄·밑줄 없음 ② 카드 높이 ≤64px ③ 제목·부제 1~2줄 ④ 가로 넘침·문서 넘침 0 ⑤ 펼침에서 `제목`/`영상` 단추가 화면 안 ⑥ JS 오류 0. 기존 검수 유지: `test-narrow.py` 1216/1216, `test-ko-wrap.py` 335/335, `test-vertical-names.py` 127/127, `test-classes.py` 165/165, `test-sched.py` 72/72, `test-entry-pin.py` 124/124.
  - 스크린샷: `build/shots-demo/` — `fit-210x460x1.0-open.png`(목사님 기기 조건 재현), `fit-360x740x1.45-open.png`(세로·큰 글자), `live-*.png`(배포판), `dark-210x460.png`(다크 모드).

- 15차 배포: 2026-12-12 11:3x KST · "내보내기 확인 창(토스트 대신) · 210px 요일 도장·오늘 연습·녹음 줄·주간 머리말 정리 · 올린 영상 자동 펼침"
  - index.html **285,260 B**, md5 `0192f8c0834f48c37d1934b28712a8c6` (로컬 = 배포판, `curl` 일치 · HTTP 200 · 커밋 `9ac67d0`)
  - **① 내보내기 확인 창**: 학생 카드 `내보내기` → `정말요?` 단추 + 남색 토스트(4.2초)를 없애고 **모달(`#expModal`)** 로 바꿨다. 창 안에 `○○ 학생` · `반 명단에서 내보낼까요?` · `연습 기록도 함께 지워집니다. 되돌릴 수는 없어요.` + `[취소]`·`[내보내기]`(적갈색). 210px 에서도 두 단추가 창 안에 다 들어오고(260px 이하에서는 「내보내기」 위·「취소」 아래로 쌓고, 스크롤해도 창 아래에 붙임), ESC·바깥 누르기·✕ 로 닫는다. 지우는 동작은 전과 같다(`전학·내보내기` 로직 그대로, 확인 창에서 `[내보내기]` 를 눌렀을 때만).
  - **② 요일 도장(월~일)**: `.stampbtn` 에 `min-width:0; overflow:hidden`, `.ring` 을 `width:min(36px,calc(100% - 3px)); height:auto; aspect-ratio:1/1` 로 바꿔 칸(1fr)에 맞춰 줄어들게 했다(체크 표시는 `44%×23%`·`inset -8%` 비례). 210px(카드 안쪽 145px)에서 36px 고정이던 동그라미가 18px 로 줄어 **겹침 0·카드 밖으로 나감 0**.
  - **③ 올린 영상 자동 펼침**: `videoOwnCollapsed` 를 두고 `paintDemo` 에서 그 반에 올린 영상(`demo:videoUrl`)이 있으면 `videoOpen = true` 로 시작한다(자동 재생은 안 함 — `isTap` 없이 그리므로 정지 상태). 사용자가 `▶ 이번 주 시범 연주` 로 직접 접으면 그 반에 머무는 동안은 접힌 채, 반을 바꾸면 다시 펼쳐진다. `setDemoVideo`/`resetDemoVideo`/`deleteDemoVideo`/`resetDemoView` 에서 상태를 함께 맞춘다.
  - **④ 210px 주간 머리말 컴팩트**: 300px 이하에서는 날짜를 `12.7 ~ 12.13`, 반 줄을 `A반 · 월 오후 6:00–7:30`(연도·「요일」 생략)로 짧게 쓰고, 화살표 26px·날짜 10.5px·반 줄 9px 로 줄였다 → weekbar 높이 **252→66px**(글자 1.9배에서 643→110px), `이번 주 / 12.7~12.13 / A반 · 월 오후 6:00–7:30` 3줄.
  - **⑤ 오늘 연습(1·2·3번)**: `.prac-row` 를 `grid repeat(auto-fit,minmax(0,1fr))` 로, `.pstamp` 를 `width:min(58px,100%)` + `aspect-ratio:1/1` + 「1」/「번」 세로 쌓기로 바꿔 210px 에서도 **가로 한 줄**(38px 원 3개). 머리줄은 `flex-wrap` + 글자 축소로 `번` 이 상자 밖으로 나가지 않는다.
  - **⑥ 녹음 줄**: 좁은 화면에서는 `.rec-line` 을 접어 안내 문장을 다음 줄 폭 전체로 보내고 `· 40초 안쪽 권장` 은 숨긴다 → `아직 녹음이 없어요` 한 줄(전에는 오른쪽 65px 칸에서 3~4줄).
  - **⑦ 맨 위 제목·카드 단추**: 260px 이하에서 h1 15px·도장 40px·`.tbtns` 한 칸씩 쌓기(「내보내기」가 잘리지 않게) · `.esheet h2` 에 `word-break:keep-all; overflow-wrap:anywhere`.
  - 검수(**모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건**): **`test-export-confirm.py` 신설 260/260**(210×460 글자 1.0·1.45·1.9 / 260 / 320 / 360 ×1.0·1.25 / 390 — 확인 창 두 단추가 창 안·스크롤 없음·210px 쌓임, 요일 도장 겹침 0·정원·카드 안, 올린 영상 자동 펼침·자동 재생 없음·접으면 유지·반 바꾸면 다시 펼침, 학생 화면 주간 머리말 3~5줄·오늘 연습 가로 한 줄·녹음 안내 폭, `[내보내기]` 로 그 자리 키 삭제·다른 학생 그대로), `test-narrow.py` **1288/1288**(요일 도장 7칸 겹침·정원·카드 안 항목 6개 추가), `test-ko-wrap.py` **347/347**, `test-classes.py` 165/165, `test-entry-pin.py` 124/124, `test-vertical-names.py` 127/127, `test-sched.py` 72/72, `shots-demo-fit.py` **80/80**(210·280·320·360·390 ×1.0·1.45 — 첫 상태가 「펼쳐짐」인지 확인 항목 추가).
  - 스크린샷: `build/shots-narrow/` — `exp-sheet-210x460x1.0.png`·`exp-sheet-360x800x1.0.png`·`exp-210x460x1.45.png`(확인 창), `card-210x460x1.0.png`·`card-360x800x1.0.png`(선생님 카드), `student-card-210x1.0.png`(학생 카드 전체: 오늘 연습 한 줄 + 월~일 7개 + 녹음), `student-top-210x1.0.png`(210×460 첫 화면), `days-*.png`(요일 도장), `video-auto-*.png`(올린 영상 펼침).
  - 배포 확인(2026-12-12 12:1x KST, 쓰기 요청 0건): `smoke-live-readonly.py` **21/21**(입장 번호 창 제목이 반 이름(`왕초보기타`)으로 바뀐 것에 맞춰 `endswith('입장 번호')` 로 고침), 신설 `smoke-live-210.py` **19/19**(210×460 글자 1.45배 · 360×800 — 주간 머리말 3~5줄·높이 130px 이하, 요일 도장 7칸 겹침 0·정원·카드 안, 내보내기 확인 창 두 단추가 창 안·스크롤 없음, **B반(금통반) `압축된 동영상` 이 처음부터 펼쳐짐**, JS 오류 0, **kv_store 쓰기 0건**). 실제 화면: `build/shots-narrow/live-210x460-teacher.png`·`live-210x460-export.png`·`live-360x800-video-B.png`.

- 16차 배포: 2026-12-12 12:5x KST · "210px(큰 글자) 시트 컴팩트 — 일정 수정·입장 번호·반 관리·평가·반 옮기기·학생 등록"
  - index.html **292,449 B**, md5 `fd828b73c458cc69774dc0334298152b` (로컬 = 배포판, `curl` 일치 · HTTP 200 · 커밋 `068c430`)
  - 배경: 목사님이 210px 실기기 스크린샷 2장을 보내며 "화면이 너무 길어진다. 고쳐" — ① 수업 시간 입력칸이 65px 로 눌려 `오후 06:00` 이 잘려 보이고 ② 월~일 칩이 세로 막대기로 찌그러지고 ③ 제목(`색소폰·기초 수업 일정`)이 4줄·보조 설명이 3줄로 꺾여 저장 단추가 화면 밖으로 밀렸다.
  - **① 일정 수정 시트(210px)**: 요일 칩 7개를 **4+3 두 줄**(칸 41×30px, 글자 12px, 둥근 8px)로, 시간은 **`시작`/`종료` 라벨 + 위아래 한 줄씩**(입력칸 143~150px, 왼쪽 정렬 12.5px)로 바꿔 `06:00 PM`·`오후 06:00` 이 시계 아이콘까지 다 보인다. 제목은 `수업 일정` 한 줄로 줄이고 반 이름은 위 작은 줄(`왕초보기타`)로 올렸다(`matchMedia('(max-width:300px)')` 일 때만 — 넓은 화면은 `왕초보기타 수업 일정` 그대로). `학생 화면에도 이 일정이 함께 보입니다.` 는 210px 에서 감추고(아래 미리보기가 같은 말을 함), `여러 개 골라도 됩니다`→`여러 개 가능`, `오전·오후는 시계에서 고르세요`는 감춤, 미리보기는 `학생 화면 월요일 오후 6:00–7:30` 한 줄. 요일·시간 라벨 행 여백 14→7px.
  - **② 시트 공통(300px 이하)**: `.modal` 여백 10→6px, `.esheet` 여백 8/16→5/11px·모서리 14px, 제목 21→13.5px·부제 12→9.5px·✕ 40→27px, 라벨 11→9.5px, 단추 50→38px, `.mnote` 11.5→10px. 보조 설명은 `wide-tx`/`narrow-tx` 두 벌로 두고 좁은 화면에서 짧은 판(`바꾸면 학생 기기도 새 번호를 넣어야 해요.`, `학생이 있는 반은 옮긴 뒤에 지울 수 있어요.`)만 보인다.
  - **③ 입장 번호(학생)**: 제목을 `입장 번호` 한 줄 + 위 줄에 반 이름, 칩 46→34px, 번호칸 52→43px. **④ 반별 입장 번호**: 줄 높이 46→31px·여백 4px. **⑤ 반 관리**: 줄 42→29px·`지우기` 27px·`＋ 반 추가` 31px, 긴 설명은 210px 에서 한 줄 판으로. **⑥ 평가 도장**: 두 칸이면 글자가 뭉개져 한 칸씩(칸 36px), 한마디 칸 36px. **⑦ 반 옮기기**: 목록 여백 축소.
  - **⑧ 입장 화면(학생 등록·이름 고르기·선생님 로그인)**: 제목 `clamp(27~35px)`→17px, 부제·안내 11px, 반 칩 60px·입력칸 43px·등록 단추 47px, 안내 문장은 `반을 고르고 이름·전화번호를 넣으세요.` 로 짧게 → 210×460 에서 등록 화면이 **한 화면**(글자 1.45배에서도 스크롤 417→123px).
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): 신설 **`test-sheets-210.py` 48/48**(210×460 × 글자 1.0·1.45 — 일정/입장 번호/반별 입장 번호/반 관리/평가/반 옮기기 시트마다 스크롤 0·단추 창 안·글자 잘림 0·가로 넘침 0, 요일 칩 7개 글자 잘림 0, 시간칸 ≥90px, 제목 두 줄 이하), `test-sched.py` **72/72**, `test-narrow.py` **1288/1288**, `test-ko-wrap.py` 347/347, `test-classes.py` 165/165, `test-entry-pin.py` 124/124, `test-vertical-names.py` 127/127, `test-export-confirm.py` 260/260.
  - 배포 확인(쓰기 요청 0건): `smoke-live-210.py` **23/23**(일정 시트 항목 추가 — 210×460 글자 1.45배에서 시트 높이 **362px**·스크롤 0·단추 창 안·요일 칩 41×30·시간칸 143px, 360×800 은 399px, 0 쓰기), 210×460 실물: `browser/sched210-guitar-210x460-sheet.png`(310px)·`…-210x460-big-sheet.png`(362px)·`…-360x800-sheet.png`.

- 17차 배포: 2026-12-12 20:2x KST · "시범 연주: 유튜브 링크를 화면에서 바로 본다(16:9 임베드)"
  - index.html **296,277 B**, md5 `5f541af2d54aa1f4c8ff2ecdec8015ea` (로컬 = 배포판, `curl` 일치 · HTTP 200 · 커밋 `627f8bb`)
  - 배경: 목사님이 210px 스크린샷을 보내며 "유투브 링크가 화면에 바로 표시되면 안될까?" — `c:{반}:demo:url` 이 유튜브 주소여도 「↗ 복식호흡.방법」 글자 링크 하나뿐이라 눌러 나가야 영상을 볼 수 있었다.
  - **유튜브 주소 파싱** `ytParse()`: `youtu.be/ID` · `youtube.com/watch?v=ID` · `/shorts/ID` · `/embed/ID` · `/live/ID` · `/v/ID`, `m.`·`music.`·`youtube-nocookie` 까지. 11자리 ID 가 아니면 유튜브로 보지 않는다. 시작 시간은 `?t=30`·`?t=1m30s`·`?start=30`·`&time_continue=30` → `&start=초`(`ytStart()`).
  - **화면**: `demo:url` 이 유튜브면 `demoBody` 안에 `.demo-yt`(제목 `.demo-yt-title` → 16:9 `.demo-yt-wrap` > `iframe.demo-yt-frame` → 작은 `.demo-ext-link.demo-yt-open` 「↗ 제목 · 유튜브에서 열기」). iframe 은 `?rel=0&playsinline=1(+&start=)`, `allow`·`allowfullscreen`·`referrerpolicy="strict-origin-when-cross-origin"`·`loading=lazy`, `title` 속성에 제목. 임베드를 막아 둔 영상은 보조 링크로 넘어간다. 유튜브가 아닌 링크(드라이브 등)는 예전 그대로 「↗ 제목」 하나.
  - **210px**: 래퍼 `width:100%;aspect-ratio:16/9;overflow:hidden;border 1.5px` → 실측 162×91.1px, 플레이어 안쪽 160×89.1px, 가로 넘침 0. 보조 링크는 10.5px·가운데·두 줄까지(white-space:normal)라 210px 에서도 잘리지 않는다.
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): 신설 **`test-youtube-embed.py` 221/221**(210×460 글자 1.0·1.45배)·**221/221**(360×740 ×1.0·1.45배) — 유튜브 8가지 주소 모양·무제목·일반 링크·유튜브 아닌 주소 5종, iframe 주소/allow/allowfullscreen/referrerpolicy, 16:9 비율, 칸 안에 들어감, 보조 링크 글자·href, 넘침 0·잘림 0. 기존: `test-narrow.py` **1288/1288**, `shots-demo-fit.py` **80/80**, `test-sheets-210.py` **48/48**.
  - 배포 확인(읽기 전용, kv_store 쓰기 0건): 신설 **`smoke-live-youtube.py` 8/8** — 색소폰기초 반의 실제 링크 `https://youtu.be/FiAfRGt5x5s` 가 `https://www.youtube.com/embed/FiAfRGt5x5s?rel=0&playsinline=1` 로 서고, 유튜브 플레이어가 **실제로 그려짐(video 요소 확인, 오류 153 없음)**, 210×460 에서 16:9·넘침 0. 실물: `/workspace/work/browser/live-guitar-youtube-210x460-demo.png`·`live-guitar-youtube-210x460.png`. 왕초보기타·금통반(금)은 링크가 없어 그대로.
  - 참고: `file://` 로 열면 유튜브가 referrer 를 못 받아 "오류 153" 이 뜬다 → 로컬 검수 스크린샷은 레이아웃 확인용이고, 재생 확인은 배포판(https)에서 한다.

- 18차 배포: 2026-12-14 21:4x KST · "주간 초기화 — 한 주가 지나면 도장·녹음·질문·답변·평가가 새로 시작된다"
  - index.html **301,583 B**, md5 `52965bb9b572a5cd397288629e81e014` (로컬 = 배포판, `curl` 일치 · HTTP 200 · 커밋 `b3dbadb`)
  - 배경: 목사님이 "악기 연습 수첩에서 일주일이 지나면 그게 다시 새롭게 시작돼야 되는데 안 지워지고 그대로 있는데 고쳐 줘."라고 하심. 원인 세 가지 — ① `baseMonday`/`todayKey` 가 페이지를 열 때 한 번만 계산돼, 홈 화면 앱이나 열어 둔 탭이 일요일 밤(12/13)에서 월요일(12/14)로 넘어가도 지난주 화면이 그대로였다 ② 녹음 키(`c:{반}:audio:{i}`·`ameta:{i}`)에 주 구분이 없었다 ③ 질문·답변·옛 과제 키(`stu:{i}:q`·`sa`·`hw`)에도 주 구분이 없었다.
  - **① 날짜·주 자동 전환** `refreshTodayIfNeeded()` / `refreshWeekIfNeeded()`: 지금 시각의 `dkey()`·`mondayOf()` 가 `todayKey`·`baseMonday` 와 다르면 `todayKey` 를 새 날로, 주가 바뀌었으면 `baseMonday` 를 새 월요일로 바꾸고 `weekOffset=0`·`sess['week:offset']='0'`·`buildWeek()`·`repaintAfterSync()`. `visibilitychange`·`focus`·`pageshow`·15초 폴링·30초 확인(`setInterval(refreshWeekIfNeeded, 30000)`) 다섯 곳에서 확인한다. 주가 바뀔 때 열어 둔 질문·답변·평가 칸 상태(`qaEditQ`·`qaEditA`·`qaArmed`)도 비운다.
  - **② 녹음 주간 키**: 새 녹음은 `c:{반}:audio:{i}:{월요일}`·`c:{반}:ameta:{i}:{월요일}` 에 저장. 옛 무날짜 키는 `ameta.time` 을 로컬 날짜로 바꿔 그 날이 지금 보고 있는 주(`weekKeys[0..6]`)에 들어 있을 때만 보여 준다(`legacyMetaInWeek`). 재생은 주간 키 → 옛 키 순서로 받고(`fetchAudioBody`), 지우기는 화면에 보이던 옛 키까지 함께 지운다. `loadAudioMeta`·`pump` 의 `:audio:\d+$` 판별도 `:audio:{i}:{월요일}` 를 받게 고쳤다.
  - **③ 질문·답변·과제 주간 키**: `c:{반}:stu:{i}:q:{월요일}`·`:a:{월요일}` 에 저장. 옛 무날짜 `stu:{i}:q`·`:a`·`:hw` 는 첫 주(`weekKeys[0] === '2026-12-07'`) 화면에서만 보여 주고(`legacyStuShown()`), 그 화면에서 고쳐 쓰면 주간 키로 옮겨 둔다. 다른 주에서 질문을 저장해도 옛 키는 건드리지 않는다.
  - **④ 반 옮기기·내보내기**: `slotOfKey` 가 `audio:{i}:{월요일}`·`ameta:{i}:{월요일}` 도 학생 키로 알아보고, `fetchSlotRows` 가 `like.c:A:audio:{i}`(옛 키)와 `like.c:A:audio:{i}:*`(주간 키)를 함께 읽어 주간 질문·답변·녹음·평가까지 옮기고 지운다.
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): 신설 **`test-week-reset.py` 50/50** — 2026-12-14(월) 이번 주(12/14~20)에 지난주 도장·연습 횟수·평가 도장·질문·답변·옛 과제·12/13 녹음이 안 보이고, 이번 주 질문·녹음은 보이며, 옛 키라도 12/14 녹음은 이번 주에 보인다 / ‹ 지난주(12/7~13)에서 지난주 기록 그대로·12/14 녹음은 안 보임 / 일요일 23:50에 연 화면이 월요일 00:05에 스스로 12/14~20 으로 넘어가고 도장·평가·질문·녹음이 초기화(보던 주 위치 0, 오늘 열 표시 14) / 이번 주에 새로 녹음하면 `c:A:audio:0:2026-12-14` 에 저장되고 지난주 화면엔 안 보임 / 학생이 남긴 질문은 이번 주 키로 가고 옛 질문은 지난주에서 그대로 / 반 옮기기·내보내기가 주간 키까지 옮기고 지움.
  - 기존 검수(목): `test-narrow.py` **1290/1290**, `test-ko-wrap.py` **347/347**, `test-classes.py` **165/165**, `test-entry-pin.py` **124/124**, `test-export-confirm.py` **260/260**, `test-sched.py` **72/72**, `test-sheets-210.py` **48/48**, `test-vertical-names.py` **127/127**, `test-youtube-embed.py` **221/221**(210×460)·**221/221**(360×740).
    - 시험지도 새 규칙에 맞춰 고침: `test-narrow.py`(주간 질문 키 `c:A:stu:0:q:{월요일}`, 옛 과제는 첫 주 화면에서 검사), `test-ko-wrap.py`·`test-vertical-names.py`(자료가 놓인 12/07 주로 이동), `test-export-confirm.py`(좁은 화면 날짜 표기를 오늘 날짜로 계산 — 12.7~12.13 하드코딩 제거).
  - 배포 확인(읽기 전용, 쓰기 요청 0건): `smoke-live-readonly.py` **21/21**, `smoke-live-210.py` **25/25**(쓰기 0건). 실제 운영 데이터로 반별 확인(모두 쓰기 0건·JS 오류 0): A반 이번 주 도장 2·녹음 없음 / 지난주 도장 9(신영철 7일 모두) · B반 이번 주 위정업 `12/14 19:10 녹음`(오늘 옛 키 녹음이 그대로 보임) / 지난주 장순미 `12/13 18:56 녹음`+그때 질문 · C반 이번 주 도장 1 / 지난주 2. 실물: `browser/live-week-guitar-this.png`·`live-week-guitar-last.png`.
  - 참고: 이번 수정은 `index.html` 만 고쳤다(`build/` 조각 파일은 17차 유튜브 임베드 때부터 이미 `index.html` 과 달라 그대로 두었다). `build/shots-week/` 는 검수 스크린샷이라 `.gitignore` 에 넣었다.

- 19차 배포: 2026-12-15 00:2x KST · "반별 수업 요일 기준 주간 — 한 주는 그 반 수업 요일 0시에 새로 시작한다"
  - index.html **307,728 B**, md5 `e4ea320f625bd2228abeaadc65f357e0` (로컬 = 배포판, `curl` + `cmp` 일치 · HTTP 200 · 커밋 `11672ee`)
  - 배경: 18차는 모든 반의 주가 **월요일 0시**에 시작했다. 목사님이 반마다 수업 요일이 다르니(왕초보기타 월 · 금통반(금) 금 · 색소폰기초 목) **그 반 수업 당일 0시에 새 주**가 시작되게 해 달라고 하심 — "수업 당일 0시(자정)에 새 주 시작 (금통반은 금요일로 맞춤)".
  - **① 주 시작일 = 그 반 첫 수업 요일**: `classStartDow(c)` = `c:{반}:sched` 의 `days[0]`(없으면 월=0), `weekStartOf(date, startDow)` = 그 요일로 시작하는 주에서 그 날이 든 주의 첫날. `baseMonday` 를 `baseWeekStart` 로 바꾸고 `buildWeek()` 가 `baseWeekStart + weekOffset*7` 로 7일을 잡는다. → 월요일 반 `월~일`, 금요일 반 `금~목`(오늘 12/14 기준 12/11~12/17), 목요일 반 `목~수`(12/10~12/16).
  - **② 반 전환·일정 수정·자정 넘김**: `syncWeekBase()` 를 `fullLoad()` 로 그 반의 `c:{반}:sched` 를 읽어 온 직후(주가 바뀌면 `ch=true` 로 다시 그리기), `useClass()`(반 칩), `saveSched()`(일정 수정 — 주 시작일이 바뀌면 `weekOffset=0` 으로 돌리고 「이제 ○요일 0시에 새 주가 시작합니다」 안내)에서 부른다. `refreshTodayIfNeeded()` 는 `weekStartOf(now, classStartDow(cls))` 가 `baseWeekStart` 와 달라지면 새 주로 넘긴다 — **수요일 23:50 에 연 목요일 반 화면이 목요일 00:05 에 12/17~12/23 으로 스스로 넘어간다**. `weekOffset` 이 0 이 아니어도 `baseWeekStart` 는 언제나 "이번 주" 시작일이다.
  - **③ 요일 글자**: 카드의 요일 칸 글자를 `DAYS_NAME[j](고정)` 에서 `DAYS_NAME[(d.getDay()+6)%7]`(날짜에서 계산)로 바꿨다. 머리말 범위·오늘 표시·"이번 주" 표시는 그대로.
  - **④ 주간 키 호환**(직전 배포가 월요일 기준으로 저장한 기록): `weekKeyList`/`firstWeekVal`/`audioWeekSuffix` 로 **주 시작 키를 먼저, 없으면 그 주의 다른 날짜 키도** 읽는다 → 금요일 반의 이번 주(12/11~17)에 든 `q:2026-12-14`·`a:2026-12-14`·`audio:0:2026-12-14`·`ameta:0:2026-12-14` 가 그대로 보인다. 쓰기는 언제나 주 시작 키 하나로 모으고(`delOtherWeekVals` 로 다른 날짜 사본을 지워 둘로 보이지 않게), 지우기(`delWeekVals`)는 그 주에 값이 있는 키만 지운다. 반 옮기기·내보내기는 전과 같이 그 자리의 모든 키를 옮기고 지운다.
  - **⑤ 옛 무날짜 키**: `legacyStuShown()` 을 `weekKeys[0] === '2026-12-07'` 에서 **`weekKeys[0] <= 2026-12-13 && weekKeys[6] >= 2026-12-07`**(옛 키로 기록하던 기간과 겹치는 주)로 넓혔다 → 목·금요일 반에서는 그 주(12/10~16·12/11~17)에 한 번 보이고 다음 주부터는 보이지 않는다.
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): **`test-week-reset.py` 91/91**(50 + 반별 요일 41개 추가) — 월요일 반 `월화수목금토일` 14~20 · 금요일 반 `금토일월화수목` 11~17(오늘 14일이 넷째 칸, 금~일은 지난 날·화~목은 아직 안 온 날) · 목요일 반 `목금토일월화수` 10~16 / 금요일 반에서 `12/14` 이름 질문·답변·녹음이 이번 주에 보이고 다음 주(12/18~24)에는 안 보임 / 새 답변은 `c:B:stu:0:a:2026-12-11` 로 가고 12/14 사본은 지워짐 / 목요일 반 **수 23:50 → 목 00:05** 에 12/17~23 으로 넘어가고 도장 초기화(‹ 지난주 12/10~16 기록 그대로) / 금요일 반 **목 23:50 → 금 00:05** 에 12/18~24 / 일정 수정(월→화) 직후 머리말이 화요일 기준(12/08~14)·요일 글자 `화수목금토일월`·오늘이 마지막 칸.
  - 기존 검수(목): `test-narrow.py` **1290/1290**, `test-ko-wrap.py` **347/347**, `test-classes.py` **165/165**, `test-entry-pin.py` **124/124**, `test-export-confirm.py` **260/260**, `test-sched.py` **72/72**, `test-sheets-210.py` **48/48**, `test-vertical-names.py` **127/127**, `test-youtube-embed.py` **113/113 ×4**(210×460·360×740 ×1.0·1.45 = 452).
  - 배포 확인(읽기 전용, 쓰기 요청 0건·JS 오류 0): `smoke-live-readonly.py` **21/21**, `smoke-live-210.py` **25/25**, 신설 **`smoke-live-week.py` 16/16** — 운영 데이터로 A반 `12월 14일~12월 20일 · 월화수목금토일 · 14~20` / B반(금통반) `12월 11일~12월 17일 · 금토일월화수목 · 11~17` / C반(색소폰기초) `12월 10일~12월 16일 · 목금토일월화수 · 10~16`. 실물: `build/shots-week/live-week-{A,B,C}.png`.
  - 운영 DB 변경은 **1건뿐**: `c:B:sched` = `{"days":[4],"start":"18:00","end":"19:30"}`(금요일 — 목사님 승인, 금통반(금)을 금요일로 맞춤) 신규 저장. 그 밖에 `updated_at > 2026-12-14T14:20Z` 인 키는 없음(전체 139행). `c:C:sched`(목)는 이미 있던 값 그대로.
  - 참고: 이번에도 `index.html` 만 고쳤다(`build/` 조각 파일은 이미 `index.html` 과 달라 그대로 둔다). `build/shots-week/` 는 검수 스크린샷이라 `.gitignore` 에 있다.

- 20차 배포: 2026-12-15 05:0x KST · `1c98547` "녹음 음질: 악기 원음을 그대로 담는다 — 통화용 가공 끄기 · 96kbps · 1MB 한도"
  - index.html **308,344 B**, md5 `488cae76800682a284209622ab420c79` (로컬 = 배포판 `/`·`/index.html`, `curl` + md5 일치 · HTTP 200 · Pages `built`)
  - **① 마이크 원음**: `startRec` 의 `getUserMedia({audio:true})` → `{audio:{echoCancellation:false, noiseSuppression:false, autoGainControl:false}}`. 통화용 3종 가공(에코 제거·소음 억제·자동 음량)이 악기 소리를 뭉개고 울리게 하던 것을 끈다.
    - 제약을 모르는 브라우저가 `OverconstrainedError`·`TypeError`·`NotSupportedError` 로 거절하면 `{audio:true}` 로 **한 번 더** 시도하고, 그것도 안 되면 예전처럼 파일 고르기로 넘어간다. 마이크 권한 거부(`NotAllowedError`)는 **다시 묻지 않고** 곧바로 파일 고르기 안내로 간다(불필요한 재요청 없음).
  - **② 비트레이트**: `audioBitsPerSecond` 32000 → **96000**. 45초 Opus ≈ 540KB.
  - **③ 한도**: `MAX_BYTES` 500KB → **1MB** (`MAX_LABEL '1MB'`) — 96kbps 45초가 용량 제한에 걸리지 않는다. 녹음 저장과 파일 올리기가 같은 상수를 쓴다(안내 문구도 `1.1MB / 1MB` 로 나온다).
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): 신설 **`test-rec-audio.py` 40/40**(`SLOW=1`) — 제약 3종 false 전달 · `audioBitsPerSecond 96000` · 900KB 저장 / 1.1MB 차단(녹음·파일 올리기 모두) · 제약 거절 시 `{audio:true}` 재시도 후 저장 · 권한 거부는 1회만 요청 · **실제 크로미움 가짜 마이크 4.1초 녹음 43,242 B ≈ 85kbps**(옛 32kbps 아님), 트랙 실측 `echoCancellation/noiseSuppression/autoGainControl: false`.
    - **45초를 끝까지 채운 녹음(자동 정지) 538,897 B = 526KB ≈ 96kbps** — 옛 500KB 한도에서는 `녹음이 너무 길어요(526KB / 500KB)` 로 **버려졌을 크기**이고, 1MB 한도에서 그대로 저장된다(이번 상향의 이유).
  - 기존 검수(목) 재통과: `test-week-reset.py` **91/91** · `test-entry-pin.py` **124/124** · `test-classes.py` **165/165** · `test-narrow.py` **1290/1290**.
  - 배포 확인(읽기 전용, 쓰기 요청 0건·JS 오류 0): 신설 `smoke-live-rec.py` **11/11** — 배포판 A반 9명 카드 · 실제 마이크 제약 3종 false · 레코더 96000 · 트랙 설정 false. 실물 `build/shots-rec/live-rec-guitar.png`.
  - `build/app1.js`·`build/app3.js` 조각에도 같은 세 줄을 넣어 두었다(조립본이 이미 `index.html` 과 달라 배포에는 쓰지 않지만, 다음에 조립할 때 이 수정이 빠지지 않게).

- 21차 배포: 2026-12-18 22:2x KST · `016eb77` "녹음 음질: 리버브(방 울림) 꼬리·배경 잡음 제거 — 마른 소리 처리 · 재생 차단 · exact 제약"
  - index.html **317,701 B**, md5 `a8a60c88a0c67168996c693455648f20` (로컬 = 배포판 `/`·`/index.html`, `curl` + md5 일치 · HTTP 200 · Pages `built`)
  - **원인 진단**: 앱 코드 전체를 찾아보아도 리버브·딜레이·컨볼버·AudioContext·모니터링(녹음 중 출력) 같은 오디오 처리 코드는 없었다. 12-15 배포 뒤 저장된 최근 녹음 6건(12-16~12-18, B반)을 내려받아 확인한 결과 형식은 48kHz 모노 Opus 약 97kbps·최대 44.8초로 정상이었고 통화용 가공도 꺼져 있었다. 남아 있던 '울림(리버브)'의 실제 원인은 ① 가공을 끈 원음 마이크라 방 울림 꼬리와 배경 잡음이 그대로 담히는 것 ② Chromium 안드로이드가 echoCancellation:false 일 때 고르는 캠코더/제너럴 마이크 경로에 남는 하드웨어 AGC·잡음 억제(테일이 부풀어 울리는 것처럼 들림) ③ 녹음 시작 시 재생 중인 녹음(스피커 출력)을 멈추지 않아 새 원음 마이크로 스피커 소리가 다시 들어갈 수 있던 것.
  - **① exact 제약**: `getUserMedia` 에 `echoCancellation/noiseSuppression/autoGainControl = {exact:false}` + `channelCount:{ideal:1}` + `sampleRate:{ideal:48000}`. Chromium 계열은 echoCancellation off 에서 가공 없는 마이크 경로를 고른다. 제약을 모르는 브라우저는 plain false → `{audio:true}` 순서로 물러난다(권한 거부는 재요청 안 함).
  - **② 마른 소리 처리**: 마이크 → 고역통과(70Hz: 방 웅웅거림·손잡이 잡음) → 익스팬더(AudioWorklet `rec-dry`: 최근 최대보다 16dB 아래를 2.5배 더 내림 · 최대 -44dB · hold 20ms · gain release 90ms) → 모노 48kHz `MediaStreamAudioDestinationNode` → MediaRecorder 96000bps. AudioWorklet → ScriptProcessor → 원음 순 폴백. 이제 녹음 파일은 모노 48kHz(전에는 일부 기기·데스크톱에서 스테레오 2채널 44.1k 중복이었다).
  - **③ 재생 차단**: 녹음 시작 시 재생 중인 `#player`·시범 영상을 먼저 멈추고, 녹음 중에는 재생을 막는다(`녹음 중에는 재생할 수 없어요. 녹음을 먼저 멈춰 주세요.`).
  - 검수(모두 목 Supabase — 운영 kv_store 읽기·쓰기 0건): `test-rec-audio.py` **54/54** (`SLOW=1` **57/57**) — exact 제약·3단계 폴백·목 폴백·Web Audio 스트림(모노 48000Hz)·재생 차단·45초 538,897 B(87kbps)·**울림 실측: 꼬리 +0.45s -61.0dB · +0.55s -74.3dB · +0.65s -82.4dB · 배경 -95.9dB** (같은 입력 원본은 -41/-49/-56/-63dB) · 음 자체 레벨 -15.6dBFS 그대로.
  - 기존 검수(목) 재통과: `test-week-reset.py` 91/91 · `test-entry-pin.py` 124/124 · `test-classes.py` 165/165 · `test-export-confirm.py` 260/260 · `test-sched.py` 72/72 · `test-narrow.py` 1290/1290 · `test-ko-wrap.py` 347/347 · `test-sheets-210.py` 48/48 · `test-vertical-names.py` 127/127 · `test-youtube-embed.py` 205/205 PASS·FAIL 0(외부 유튜브 iframe 로딩이 느려 280초에 끊김 — 이번 수정과 무관한 화면).
  - 배포 확인(읽기 전용, 쓰기 요청 0건·JS 오류 0): `smoke-live-rec.py` **13/13** — 배포판 HTML 에 exact 제약·`rec-dry`·고역통과·96000·1MB, 실제 마이크 제약·Web Audio 모노 48000Hz 스트림·레코더 96000·운영 DB 쓰기 0. 실물 `build/shots-rec/live-rec-guitar.png`.
  - 새로 하는 녹음부터 적용된다. 이미 저장된 녹음은 그대로 두었다(운영 DB 무변경). `build/app3.js` 조각에도 같은 수정을 넣어 두었다(조립본은 여전히 `index.html` 과 달라 배포에는 쓰지 않음).

- 22차 배포: 2026-12-19 09:xx KST · "전송량: Cached Egress 5.5GB 초과 대응 — 올린 시범 영상은 누를 때만 받는다 · 한 주일 지난 녹음은 자동 정리"
  - index.html **324,806 B**, md5 `74d92c67b5173d58707dd9d0088f312f` (로컬 = 배포판 `/`·`/index.html`, `curl` + md5 일치 · HTTP 200 · Pages `built`) — 커밋 `613dff5`+`62ae57c`(재생 단추 화면 정리)
  - **원인 진단(운영 DB·Storage 읽기 전용 조사)**
    - `kv_store` 214행 전체 3,694,302자(3.5MB) 중 녹음 본문 6건이 3,692,290자(99.9%). 그러나 앱의 목록 읽기(`fullLoad`)는 `key=not.like.*audio:*` 로 **녹음 본문을 빼고** `key,value,updated_at` 만 받고, 녹음 정보는 `select=key,updated_at`(응답 2~172 B)만 받는다. 재생은 누를 때 `select=value&key=eq.…` 한 건만. 실측 응답 크기: A반 전체 읽기 **1,497 B**, B반 **1,943 B**. → DB 쪽 전송량은 5.5GB 에 비할 수 없다.
    - Storage `demo-videos`: A반 `1797246977365.mp4` **41,519,286 B(39.6MB)**, B반 `1797596716963.mp4` **47,902,824 B(45.7MB)** — 둘 다 휴대폰 기본 저장 방식이라 **moov 원자가 파일 끝**에 있다(파일 머리 64KB 는 `ftyp`+`mdat` 뿐). 이 파일들은 `cache-control: public, max-age=3600` 으로 CDN 에 캐시되고, CDN 캐시 응답이 곧 Cached Egress 다.
    - 코드: 올린 영상이 있는 반은 `paintDemo` 가 **처음부터 플레이어를 펼치고**(`videoOpen = true`), 화면을 그릴 때마다 새 `<video preload="metadata" src=…>` 를 만들어 붙였다. 메타데이터를 읽으려면 파일 끝의 moov 까지 받아야 하므로 **앱을 열 때마다(학생 화면 + 선생님 화면) 40MB 안팎을 통째로 내려받았다.**
    - 5.5GB ÷ 89.4MB ≈ 62회. A·B반을 하루 12~15번 열면 닷새 만에 5.5GB 가 된다. 이것이 초과의 주된 몫이다.
  - **고친 것 ① 시범 연주 영상 — 재생 단추를 누를 때만 받는다**
    - `<video>` 는 **영상 주소마다 하나만** 만들어 두고(`demoVideoFor`), 누르기 전에는 `src` 를 걸지 않는다(`preload="none"`). 플레이어 자리에는 `▶ 시범 연주 영상 보기 / 누를 때만 받아요` 단추(`.demo-load`)가 덮여 있고, 누르면 그 순간 주소를 걸고 재생한다(`demoArmVideo`).
    - 화면을 다시 그려도 **같은 `<video>`·같은 `.demo-stage` 를 다시 넣기만** 한다 — 폴링·반 전환·값 변경으로 다시 그려도 재생이 끊기지 않고 영상을 다시 받지 않는다. 접을 때만 멈춘다.
    - 로컬 기본 영상(`demo.m4a`, 450KB·A반)은 전과 같이 열면 바로 메타데이터만 읽고, 카드를 누르면 재생한다. 유튜브 링크·PDF/사진·제목 수정·영상 삭제는 그대로.
  - **고친 것 ② 한 주일 지난 녹음은 남기지 않는다** (목사님 2026-12-19 "한 주일이 지난 녹음 자료는 없애도 괜찮아. 보관하지 않아도 돼.")
    - 선생님 화면을 열 때(로그인·반 불러오기) `pruneOldAudio()` 가 그 반의 이번 주(반 수업 요일 0시 기준)가 아닌 녹음만 지운다 — ① 지난 주 시작일이 붙은 키(`c:{반}:audio:{i}:{지난 주 시작일}`·`ameta`), ② 옛 무날짜 키 중 녹음 시각(`ameta.time`)이 이번 주보다 앞선 것. 아직 서버로 못 보낸 녹음(`isPending`)은 건드리지 않고, 지우기는 한 번에 `key=in.(…)` 로 보낸다.
    - **건드리지 않는 것**: 이번 주 도장·연습 횟수·질문·답변·평가 도장, 월말 포도알(도장·연습 횟수 기반), 학생 명단, 반 이름·입장 번호·수업 일정, 시범 연주 영상·자료. 지난 주 질문·답변·도장·평가는 `‹ 지난주` 에서 그대로 보인다(녹음만 없음).
  - **운영 데이터 정리(2026-12-19 09:0x KST, 목사님 허락 범위)**
    - 먼저 백업: `work/kv-backups/backup-2026-12-19-20261219-090221.json`(214행 전체, 3.7MB).
    - 삭제 4행 = **1,447,576 B(1.38MB)**: `c:B:audio:3:2026-12-11`(723,255) · `c:B:ameta:3:2026-12-11` · `c:B:audio:5:2026-12-11`(724,223) · `c:B:ameta:5:2026-12-11` — B반(금요일 반)의 **지난 주(12/11~12/17)** 녹음 2건.
    - 남긴 것: B반 이번 주(12/18~12/24) 녹음 4건 `c:B:audio:{3,4,5,7}:2026-12-18`(2,244,812 B) + `ameta` 4건, 학생 명단 22키, 도장·연습 90행, 평가·질문·답변·일정·시범 연주 키 전부, Storage `demo-videos` 2건(현재 시범 연주).
    - 결과: `kv_store` **214행 3,694,302자 → 210행 2,246,726자**.
  - **검수**
    - 신설 `test-egress.py` **24/24** (목 Supabase + 로컬 영상 서버, 운영 요청 0건): 열기만 하면 영상 **0 B**, 재생 단추를 누르면 그때 받고, 화면을 다시 그려도·접었다 펴도 **추가 0 B**, 처음 불러오기에서 녹음 본문 0건, 재생 시 그 한 건만(`key=eq.`), 지난 주 녹음 자동 삭제·이번 주/도장/질문/평가/시범 연주 보존.
    - 실측 비교(같은 8.5MB 영상, 로컬 서버): 고치기 전 **앱 열기 8,986,027 B · 선생님 화면까지 17,972,056 B**, 고친 뒤 **0 B → 재생 누른 뒤 8,986,028 B**(한 번만).
    - 기존 검수 재통과(모두 목): `test-week-reset.py` 91/91(지난 주 녹음은 남기지 않는다로 기대값 4건 수정) · `test-rec-audio.py` 54/54 · `test-classes.py` 165/165 · `test-export-confirm.py` 260/260 · `test-narrow.py` 1290/1290 · `test-ko-wrap.py` 347/347 · `test-sheets-210.py` 48/48 · `test-sched.py` 72/72 · `test-entry-pin.py` 124/124 · `test-vertical-names.py` 127/127 · `shots-demo-fit.py` 80/80 · `test-youtube-embed.py` 205 PASS·FAIL 0(외부 유튜브 iframe 로딩이 느려 280초에 끊김 — 이번 수정과 무관한 화면, C반 유튜브 상자는 실물 확인).
    - `test-sequential.py` 는 **이번 수정 전(HEAD)에서도 같은 곳에서 실패**(`.pstamp[data-k='3']` 없음) — 날짜에 따라 갈리는 기존 문제로, 이번 수정과 무관함을 원본 워크트리와 대조해 확인.
  - 새로 올리는 영상부터 재생 단추 방식이 적용된다. 이미 올린 A·B반 영상도 같은 방식으로 열린다(파일은 그대로, Storage 무변경).
