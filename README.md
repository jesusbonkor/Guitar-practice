기타 연습 수첩 (웹판 · GitHub Pages)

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
| `c:A:stu:{i}:hw` / `:goal` | 이번 주 과제 / 하루 목표 횟수 |
| `c:A:tick:{i}:{YYYY-MM-DD}` | 요일 도장 |
| `c:A:cnt:{i}:{YYYY-MM-DD}` / `cntTime:...` | 그날 연습 횟수 / 마지막 도장 시각(1시간 간격) |
| `c:A:eval:{i}:{월요일}:badge|note` | 선생님 평가 도장 / 한마디 (주마다) |
| `c:A:audio:{i}` / `ameta:{i}` | 녹음 본문(data URL) / 녹음 정보(시각·크기) |
| `c:A:demo:url` / `:title` | 반별 외부 시범 링크 |
| `teacher:pin` | (선택) 선생님 비밀번호. 없으면 기본 `2561` |

## 쓰는 법
- 학생: 이름 + 전화번호로 자기 등록 → 다음부터는 그 기기에서 자동 입장(또는 뒤 4자리 확인).
- 선생님: `👨‍🏫 선생님 (목사님)` → 비밀번호 `2561`.
- 도장·녹음은 15초마다, 창을 다시 열면 즉시 다른 기기에도 반영됩니다.

## 배포
    ./deploy.sh          # jesusbonkor/Guitar-practice main 브랜치로 push

수정은 `build/` 의 조각 파일(app1~4.js, extra.css, body.html)에서 하고 `index.html` 로 합친 뒤 push 하세요.
