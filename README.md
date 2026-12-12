악기 연습 수첩 (웹판 · GitHub Pages) — 저장소 이름은 예전 그대로 Guitar-practice

학생들의 주간 연습 도장 · 웹 마이크 녹음 · 선생님 평가 도장 · 월말 포도송이 평가를
한 화면에서 보는 수첩. 반은 A·B·C 세 개, 반마다 20자리.

▶ 주소: https://jesusbonkor.github.io/Guitar-practice/

## 공용 저장소 (Supabase)
- 프로젝트: `guitar-practice` (조직 `jesusbon`, Free, Northeast Asia (Seoul))
- Project URL: https://iprekzbmihikvpabeems.supabase.co
- 공개 키(publishable, anon 역할): `sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB`
  → index.html 상단 `SUPA_URL` / `SUPA_KEY` 상수에 들어 있음. `service_role`/secret 키는 쓰지 않습니다.
- 테이블: `public.kv_store (key text pk, value text not null, updated_at timestamptz)`
- RLS: 켜져 있고 select/insert/update/delete 모두 `true` 정책(학급용 공개 수첩).
- SQL (필요할 때 다시 실행):
```sql
create table if not exists public.kv_store (
  key text primary key,
  value text not null,
  updated_at timestamptz not null default now()
);
alter table public.kv_store enable row level security;
create policy allow_select on public.kv_store for select using (true);
create policy allow_insert on public.kv_store for insert with check (true);
create policy allow_update on public.kv_store for update using (true) with check (true);
create policy allow_delete on public.kv_store for delete using (true);
grant select, insert, update, delete on public.kv_store to anon, authenticated;
```

## 저장 키 (모두 반 접두어 `c:{A|B|C}:`)
| 키 | 뜻 |
|---|---|
| `c:A:stu:{i}:name` | 학생 이름 |
| `c:A:stu:{i}:phone` | 등록 전화번호(숫자만) — 본인 확인용 |
| `c:A:stu:{i}:hw` / `:goal` | 이번 주 과제(선생님만 적음 · 없으면 빈칸 — 적힌 학생만 카드에 보임) / 하루 목표 횟수 |
| `c:A:stu:{i}:q` / `:a` | 학생이 남긴 질문(최대 200자) / 선생님 답변 — 학생 본인과 선생님에게만 보임 |
| `c:A:tick:{i}:{YYYY-MM-DD}` | 요일 도장 |
| `c:A:cnt:{i}:{YYYY-MM-DD}` / `cntTime:...` | 그날 연습 횟수 / 마지막 도장 시각(1시간 간격) |
| `c:A:eval:{i}:{월요일}:badge|note` | 선생님 평가 도장 / 한마디 (주마다) |
| `c:A:audio:{i}` / `ameta:{i}` | 녹음 본문(data URL) / 녹음 정보(시각·크기) |
| `c:A:demo:url` / `:title` | 반별 영상 링크(유튜브·드라이브 등) — 「🎬 영상 올리기」 폼 안에서 저장 |
| `c:A:demo:files` | 반별 자료 목록 JSON(최대 10개) — `kind` 는 `pdf`·`image`·`link` |
| `c:A:sched` | 반 수업 일정 JSON `{"days":[0,2],"start":"18:00","end":"19:30"}` (days: 월=0 … 일=6, 없으면 `월요일 18:00–19:30`) |
| `c:A:demo:videoUrl` / `:videoTitle` | 선생님이 직접 올린 시범 영상 공개 주소 / 제목 (없으면 기본 `demo.m4a`) |
| `c:A:demo:desc` | 이번 주 과제 설명(시범 연주 칸에 표시, 최대 120자). 비우면 학생 화면에는 안 보이고 선생님에게만 `✎ 이번 주 과제 설명 적기` 단추 |
| `teacher:pin` | (선택) 선생님 비밀번호. 없으면 앱 코드에 설정된 기본값(문서에는 적지 않음) |
| `c:A:entry:pin` | (선택) 그 반의 4자리 입장 번호. 없으면 앱 코드에 정한 기본값(A·B·C 반마다 다름, 문서에는 적지 않음) |

## 시범 영상 저장소 (Supabase Storage)
- 버킷 `demo-videos` — **Public**, 파일 크기 제한 50MB
- 정책 4개(역할 `anon`, 조건 `bucket_id = 'demo-videos'`): SELECT · INSERT · UPDATE · DELETE
  (지우고 다시 만들 때: Storage → Policies → `demo-videos` → New policy, 또는 SQL Editor)
```sql
create policy "demo_videos_select" on storage.objects for select to anon using (bucket_id = 'demo-videos');
create policy "demo_videos_insert" on storage.objects for insert to anon with check (bucket_id = 'demo-videos');
create policy "demo_videos_update" on storage.objects for update to anon using (bucket_id = 'demo-videos');
create policy "demo_videos_delete" on storage.objects for delete to anon using (bucket_id = 'demo-videos');
```
- 업로드 경로: `demo-videos/{A|B|C}/{timestamp}.{ext}` → 공개 주소 `…/storage/v1/object/public/demo-videos/...`
- 선생님 화면 「이번 주 시범 연주」 → `🎬 영상 올리기`: 파일 + 제목 → 올리기 → `demo:videoUrl`·`demo:videoTitle` 저장,
  이전에 올린 파일은 자동 삭제. 「기본 영상으로 되돌리기」는 두 번 눌러 확인하고 파일·키를 지움.

## 쓰는 법
- **입장 화면**(로그인 전): 수첩 본문은 숨기고 전체 화면 입장 페이지를 보여 줍니다.
  1) `📝 처음 왔어요 · 내 이름 등록하기` — 반(A/B/C) 고르고 이름·전화번호 → 그 반의 첫 빈자리에 자동 배정
  2) `🙋 이미 등록했어요 · 내 수첩 열기` — 반 고르고 **등록된 이름만** 고른 뒤 전화번호(또는 뒤 4자리)
  3) `👨‍🏫 선생님 로그인` — 선생님 비밀번호(앱 코드에 설정된 기본값, 문서에는 적지 않음)
- **반별 입장 번호**: 학생이 `처음 왔어요`·`이미 등록했어요` 로 반(A/B/C)을 열 때 4자리 **반 입장 번호**를 넣습니다.
  반마다 번호가 따로 있고(`c:{반}:entry:pin`), 저장된 값이 없으면 앱 코드에 정한 기본값(반마다 다르고 문서에는 적지 않음)을 씁니다.
  지금 쓰는 번호는 선생님 모드 `🔑 입장 번호` 에서 그대로 보입니다.
  한 번 맞게 넣은 기기는 그 번호를 기억해 다음부터는 묻지 않고, 선생님이 번호를 바꾸면 그 기기도 새 번호를 다시 넣습니다.
  선생님 모드에서는 번호를 묻지 않고 A·B·C반을 자유롭게 오갑니다.
  선생님 모드 주간 수첩의 반 일정 줄 옆 `🔑 입장 번호` → 세 반 번호를 한 화면에서 보고 고친 뒤 `저장`합니다(4자리 숫자만).
  ※ 이 번호는 학생 화면을 가리는 잠금장치이고, 공용 키로 열려 있는 학급 수첩이라 DB 자체를 지키는 암호는 아닙니다.
- 이미 들어온 기기는 다음 방문에 바로 수첩으로 들어갑니다(자동 입장). `이름 바꾸기`/`역할 바꾸기`를 누르면 입장 화면으로 돌아갑니다.
- 「이번 주 시범 연주」 도구는 **`🎬 영상 올리기`·`📎 PDF/사진 올리기` 두 개**뿐입니다.
  - `🎬 영상 올리기` 폼 안에서 **영상 파일을 올리거나 유튜브·구글 드라이브 영상 링크를 붙여** 저장·수정·삭제합니다(예전 `demo:url`·`demo:title` 값도 그대로 읽고 고치고 지웁니다).
  - `📎 PDF/사진 올리기` 폼 안에서 **파일 업로드와 자료 링크(제목+주소) 추가**를 함께 합니다. 링크 자료도 같은 목록(`demo:files`)에 쌓여 열기·삭제가 됩니다.
- **질문·답변**: 학생은 자기 카드의 `💬 질문하기`로 질문을 남기고 고치고 지웁니다(여러 줄). 선생님은 학생 카드에서 질문을 읽고 `✎ 답변하기`로 답을 달거나 고치고 지웁니다. 질문·답변은 그 학생과 선생님에게만 보이고, 없으면 칸을 그리지 않습니다.
- **학생 카드(선생님 화면) 순서**: 이름 줄 → `전화 010-****-2404` 한 줄(왼쪽) → `평가 도장 찍기`(한 줄 전체) → `반 옮기기`·`내보내기`(같은 줄 두 칸). 320px·큰 글꼴에서도 세로로 꺾이지 않습니다. 260px 이하(삼성 브라우저 큰 글자)에서는 세 단추를 한 칸씩 쌓아 글자가 잘리지 않습니다.
- **내보내기**: 학생 카드를 반 명단에서 빼고 그 자리의 이름·도장·녹음·평가 기록을 모두 지웁니다. 누르면 **확인 창**(`○○ 학생` · `반 명단에서 내보낼까요?` · `연습 기록도 함께 지워집니다. 되돌릴 수는 없어요.` + `[취소]`·`[내보내기]`)이 떠서 한 번 더 묻고, `[내보내기]`를 눌러야 지웁니다. 확인 창은 210px 화면에서도 두 단추가 창 안에 다 들어옵니다(260px 이하에서는 위아래로 쌓임).
- **과제**: 학생마다 적는 칸은 없습니다. 주간 과제는 맨 위 `✎ 이번 주 과제 설명` 하나로 안내합니다. 예전에 학생별로 적어 둔 과제 값이 남아 있으면 그 카드에 `과제 …` 한 줄로 읽기 전용으로만 보입니다.
- **이번 주 과제 설명**: 선생님 모드에서 「이번 주 시범 연주」 칸 아래 `✎ 이번 주 과제 설명 적기` → 여러 줄 입력 → `저장`(`c:{반}:demo:desc`).
  학생·선생님 화면 모두 같은 설명이 보이고, 비워 두면 학생 화면에는 아무것도 그리지 않습니다(기본 문구 없음).
- 학생 카드의 질문·답변 칸은 그 학생이 남긴 질문이 있을 때만 그립니다. 질문이 없으면 선생님 카드에도 빈 칸을 그리지 않습니다.
- **반별 수업 일정**: 주간 수첩 날짜 줄 아래 `2026년 · A반 · 월요일 오후 6:00–7:30` 처럼 반 일정이 보입니다(반마다 따로, 없으면 월요일 오후 6:00–7:30).
  선생님 모드에서만 그 옆에 `✎ 일정 수정` 단추가 나오고, 요일 칩(월~일, 여러 개 가능) + 시작·끝 시간을 고른 뒤 `저장`하면 `c:{반}:sched` 에 저장되어 학생 화면에도(최대 15초 안에) 함께 바뀝니다.

## 반 늘리기(최대 10개) · 반 이름 짓기
- 반은 처음에 A·B·C 세 개입니다. 선생님 모드 주간 수첩의 `🏷 반 관리`에서 **D~J까지 최대 10개**로 늘릴 수 있습니다.
  - 지금 쓰는 반 목록은 `classes:list`(예: `["A","B","C","D"]`, 값이 없으면 A·B·C), 반 이름은 `c:{반}:name`(없으면 `A반`)에 저장합니다.
  - 새로 만든 반도 학생 20자리(`c:{반}:stu:*`)·시범 연주(`c:{반}:demo:*`)·수업 일정(`c:{반}:sched`)·입장 번호(`c:{반}:entry:pin`, 기본값 D 4444 … I 9999 · J 0000)를 따로 가집니다. 기존 `c:A:*`·`c:B:*`·`c:C:*` 기록은 손대지 않습니다.
  - `＋ 반 추가 (D반)` → 이름을 바로 적고 `저장`(이름 12자까지). `지우기`는 **학생이 없는 빈 반만** 되고, 학생이 있으면 몇 명인지 알려 주며 막습니다. 마지막 한 반은 지울 수 없고, 지운 반의 `c:{반}:*` 값은 지우지 않아 되살릴 수 있습니다.
- 반 이름(`화요 기타반`처럼)은 반 탭·입장 번호 창·주간 머리말·시범 연주 제목·반 옮기기 목록·`🔑 입장 번호` 목록에 그대로 보입니다. 320px·큰 글꼴에서도 칩이 줄바꿈되어 잘리지 않습니다.

## 입장 번호 창에서 반 고르기
- `처음 왔어요`·`이미 등록했어요`를 누르면 4자리 번호 창이 뜨는데, 창 위에 **지금 쓰는 반 단추**가 함께 있습니다. B반·C반 학생은 창에서 그 반을 눌러(제목이 `B반 입장 번호`로 바뀜) 그 반 번호를 넣으면 그 반으로 바로 들어갑니다. 이미 그 반을 열어 둔 기기면 번호를 다시 묻지 않고 지나갑니다. 등록 화면에서 반을 잘못 골랐어도 창 안에서 바꿀 수 있습니다.

## 배포
    ./deploy.sh          # jesusbonkor/Guitar-practice main 브랜치로 push

수정은 `build/` 의 조각 파일(app1~4.js, stamp.js, extra.css, body.html, tmp/head.part)에서 하고
    ./assemble.sh        # head.part+extra.css+body.html+app1·stamp·app2·app3·app4 → index.html
로 합친 뒤 push 하세요.

## 홈 화면에 추가 (앱처럼 열기)
- `manifest.json`(이름 `악기 연습 수첩`, `display: standalone`, `start_url`·`scope` `./`,
  `background_color` `#FAF6EC`, `theme_color` `#C04A2B`) + 아이콘 3종 `icon-192.png`·`icon-512.png`(any maskable)·`apple-touch-icon.png`(180).
- 아이콘은 `python3 build/make_icons.py` 로 다시 그립니다(크림색 수첩 배경 + 네이비 테두리 + 적갈색 빔의 8분음표, 2048px 로 그려 축소).
- **Service Worker 는 넣지 않습니다** — 캐시 때문에 고친 것이 바로 반영되지 않기 때문입니다.
