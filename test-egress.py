#!/usr/bin/env python3
"""전송량(Cached Egress) 절감 검증 — 운영 Supabase 는 읽지도 쓰지도 않는다.

Supabase kv_store 는 mock(MockKV), 시범 연주 영상은 이 작업실 안의 작은 로컬 서버가 준다.
그래서 '앱을 열기만 해도 영상/녹음이 몇 바이트나 내려가는지'를 실제 숫자로 잴 수 있다.

    LOCAL=1 python3 test-egress.py
    REPO=baek-practice-web LOCAL=1 python3 test-egress.py     # 백승국 님 사본도 같은 코드

확인하는 것
A) 시범 연주 영상 — 앱을 열고 화면을 그려도 영상은 0바이트, 재생 단추를 눌렀을 때만 내려받는다
B) 누른 뒤 재생이 시작되고, 화면을 다시 그려도·접었다 펴도 영상을 또 받지 않는다
C) 녹음 — 처음 불러오기·폴링에서 녹음 본문을 받지 않고, 재생을 누르면 그 한 건만 받는다
D) 한 주일이 지난 녹음은 선생님 화면을 열 때 자동으로 지워진다(이번 주 녹음·도장·질문·영상은 그대로)
"""
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

REPO = os.environ.get('REPO', '')
BASE = os.path.abspath(os.path.join('/workspace/work', REPO)) if REPO else os.path.dirname(os.path.abspath(__file__))
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
URL = 'file://' + os.path.join(BASE, 'index.html')
WORK = os.path.join(BASE, 'build', 'egress')
os.makedirs(WORK, exist_ok=True)
k = lambda s: NS + s

res = []


def chk(name, ok, extra=None):
    res.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if extra is None else ' | ' + str(extra)))


# ── 영상 서버(로컬) ────────────────────────────────────────────────────
VIDEO = os.path.join(WORK, 'demo-big.mp4')
BYTES = {'n': 0}
PORT = 8791
VID_URL = 'http://127.0.0.1:%d/demo-big.mp4' % PORT


def make_video():
    """moov 가 파일 끝에 있는 MP4(휴대폰 기본 저장 방식) — 15초·약 4MB."""
    if os.path.exists(VIDEO) and os.path.getsize(VIDEO) > 1000000:
        return True
    try:
        subprocess.run(['ffmpeg', '-y', '-f', 'lavfi', '-i', 'testsrc=size=480x270:rate=25:duration=15',
                        '-f', 'lavfi', '-i', 'sine=frequency=440:duration=15',
                        '-c:v', 'libx264', '-preset', 'ultrafast', '-b:v', '2000k',
                        '-c:a', 'aac', '-b:a', '64k', VIDEO, '-loglevel', 'error'], check=True)
        return True
    except Exception:                                     # noqa: BLE001
        return False


class Vid(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def do_GET(self):
        size = os.path.getsize(VIDEO)
        start, end, status = 0, size - 1, 200
        rng = self.headers.get('Range')
        if rng and rng.startswith('bytes='):
            a, _, b = rng[6:].partition('-')
            start = int(a) if a else 0
            if b:
                end = min(size - 1, int(b))
            status = 206
        n = end - start + 1
        BYTES['n'] += n
        self.send_response(status)
        self.send_header('Content-Type', 'video/mp4')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(n))
        if status == 206:
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        self.end_headers()
        with open(VIDEO, 'rb') as f:
            f.seek(start)
            left = n
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)


class CountKV(MockKV):
    """kv_store 요청을 세면서 mock 으로 넘긴다 — 녹음 본문이 몇 번 내려갔는지 잰다."""

    def __init__(self, seed):
        super().__init__(seed)
        self.audio_body_calls = []

    def _handle(self, route):
        req = route.request
        super()._handle(route)
        if req.method == 'GET' and 'select=value' in req.url and 'audio' in req.url:
            self.audio_body_calls.append(req.url)


# 2026-12-14(월) 20:00 KST — A반 이번 주 12/14~12/20, 지난 주 12/07~12/13
NOW_MS = int(time.mktime(time.strptime('2026-12-14 20:00:00', '%Y-%m-%d %H:%M:%S')) * 1000) + 9 * 3600 * 1000
FAKE_CLOCK = ("window.__nowMs = %d;\n"
              "Date = class extends Date { constructor(...a){ if (!a.length) super(window.__nowMs); "
              "else super(...a); } static now(){ return window.__nowMs; } };" % NOW_MS)

SEED_VIDEO = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:demo:videoUrl'): VID_URL,
    k('c:A:demo:videoTitle'): '이번 주 시범 연주',
}

SEED_AUDIO = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:stu:1:name'): '박서준', k('c:A:stu:1:phone'): '01033334444',
    k('c:A:demo:videoUrl'): VID_URL,
    k('c:A:tick:1:2026-12-08'): '1', k('c:A:cnt:1:2026-12-08'): '3',
    k('c:A:eval:0:2026-12-07:badge'): 'great',
    k('c:A:stu:1:q:2026-12-14'): '이번 주 질문입니다',
    # 지난 주(12/07~) 녹음 — 지워져야 한다
    k('c:A:audio:0:2026-12-07'): 'data:audio/webm;base64,' + 'A' * 40000,
    k('c:A:ameta:0:2026-12-07'): json.dumps({'time': '2026-12-08T01:00:00.000Z', 'size': 30000}),
    # 이번 주(12/14~) 녹음 — 그대로
    k('c:A:audio:1:2026-12-14'): 'data:audio/webm;base64,' + 'B' * 30000,
    k('c:A:ameta:1:2026-12-14'): json.dumps({'time': '2026-12-14T01:00:00.000Z', 'size': 22000}),
    # 옛 무날짜 키 — 12/09 녹음(지난 주)은 지워지고, 12/14 녹음(이번 주)은 남는다
    k('c:A:audio:2'): 'data:audio/webm;base64,' + 'C' * 20000,
    k('c:A:ameta:2'): json.dumps({'time': '2026-12-09T01:00:00.000Z', 'size': 15000}),
    k('c:A:audio:3'): 'data:audio/webm;base64,' + 'D' * 20000,
    k('c:A:ameta:3'): json.dumps({'time': '2026-12-14T02:00:00.000Z', 'size': 15000}),
}


def login_teacher(pg):
    if not pg.locator('#lGoTeacher').count():
        return
    pg.click('#lGoTeacher')
    pg.fill('#lTPin', TPIN)
    pg.click('#lTOk')
    pg.wait_for_timeout(2500)


def run_video_checks(pg, kv):
    BYTES['n'] = 0
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    pg.wait_for_timeout(2500)
    chk('A1. 앱을 열기만 하면 영상 0바이트', BYTES['n'] == 0, BYTES['n'])
    login_teacher(pg)
    chk('A1b. 선생님 화면까지 그려도 영상 0바이트', BYTES['n'] == 0, BYTES['n'])
    chk('A2. 올린 영상은 처음부터 펼쳐 보인다', pg.locator('.demo-stage').count() == 1)
    chk('A3. <video> 에 아직 영상 주소를 걸지 않았다',
        pg.evaluate("() => { const v = document.querySelector('.demo-stage video'); return v ? !v.getAttribute('src') : null; }") is True)
    chk('A4. 재생 단추가 있다', pg.locator('.demo-stage .demo-load').count() == 1)
    chk('A5. 재생 단추 글자가 잘리지 않는다',
        pg.evaluate("""() => Array.from(document.querySelectorAll('.demo-load *'))
            .every(e => e.scrollWidth <= e.clientWidth + 1)"""))

    pg.click('.demo-stage .demo-load')
    pg.wait_for_timeout(3000)
    got = BYTES['n']
    chk('B1. 재생 단추를 누르면 그때 영상을 받는다', got > 0, got)
    chk('B2. 누른 뒤에는 재생 단추가 사라진다', pg.locator('.demo-stage .demo-load').count() == 0)
    chk('B3. 누른 뒤 <video> 에 영상 주소가 걸린다',
        pg.evaluate("() => { const v = document.querySelector('.demo-stage video'); return v ? !!v.getAttribute('src') : null; }") is True)

    pg.wait_for_timeout(600)
    before = BYTES['n']
    kv.set('c:A:demo:desc', '설명이 바뀌면 화면을 다시 그린다')
    pg.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    pg.wait_for_timeout(2500)
    chk('B4. 화면을 다시 그려도 영상을 또 받지 않는다', BYTES['n'] - before == 0, BYTES['n'] - before)

    before = BYTES['n']
    pg.click('.demo-play'); pg.wait_for_timeout(600)
    pg.click('.demo-play'); pg.wait_for_timeout(1500)
    chk('B5. 접었다 펴도 영상을 다시 받지 않는다', BYTES['n'] - before == 0, BYTES['n'] - before)


def run_audio_and_prune_checks(pg, kv):
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    pg.wait_for_timeout(2500)
    chk('C1. 처음 불러오기에서 녹음 본문을 받지 않는다', not kv.audio_body_calls, kv.audio_body_calls[:2])

    login_teacher(pg)
    kv.audio_body_calls.clear()
    pg.evaluate("""() => { const c = document.querySelector('#roster .card[data-i="1"] .play');
        if (c) c.click(); }""")
    pg.wait_for_timeout(2000)
    calls = kv.audio_body_calls
    chk('C2. 녹음 재생을 누르면 그 한 건만 받는다', len(calls) <= 2 and all('key=eq.' in c for c in calls), calls)
    chk('C3. 받은 녹음은 이번 주 것 하나', all('audio%3A1%3A2026-12-14' in c or 'audio:1:2026-12-14' in c for c in calls), calls)

    rows = kv.rows
    chk('D1. 지난 주 녹음(12/07) 본문이 지워졌다', k('c:A:audio:0:2026-12-07') not in rows)
    chk('D2. 지난 주 녹음 정보(ameta)도 지워졌다', k('c:A:ameta:0:2026-12-07') not in rows)
    chk('D3. 옛 무날짜 녹음(12/09 녹음)도 지워졌다',
        k('c:A:audio:2') not in rows and k('c:A:ameta:2') not in rows)
    chk('D4. 이번 주 녹음은 그대로', k('c:A:audio:1:2026-12-14') in rows and k('c:A:ameta:1:2026-12-14') in rows)
    chk('D5. 옛 키라도 이번 주에 녹음한 것은 그대로', k('c:A:audio:3') in rows and k('c:A:ameta:3') in rows)
    chk('D6. 도장·연습 횟수는 그대로', k('c:A:tick:1:2026-12-08') in rows and k('c:A:cnt:1:2026-12-08') in rows)
    chk('D7. 질문·평가 도장은 그대로', k('c:A:stu:1:q:2026-12-14') in rows and k('c:A:eval:0:2026-12-07:badge') in rows)
    chk('D8. 시범 연주·학생 명단은 그대로', k('c:A:demo:videoUrl') in rows and k('c:A:stu:0:name') in rows)


def main():
    if not make_video():
        print('SKIP: ffmpeg 가 없어 영상 시험을 못 합니다')
        return
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), Vid)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.5)
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        try:
            ctx = br.new_context(viewport={'width': 360, 'height': 740})
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            kv = CountKV(dict(SEED_VIDEO))
            kv.install(pg)
            pg.add_init_script(FAKE_CLOCK)
            run_video_checks(pg, kv)
            chk('AB. 자바스크립트 오류 없음', not errs, errs[:2])
            ctx.close()

            ctx = br.new_context(viewport={'width': 360, 'height': 740})
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            kv2 = CountKV(dict(SEED_AUDIO))
            kv2.install(pg)
            pg.add_init_script(FAKE_CLOCK)
            run_audio_and_prune_checks(pg, kv2)
            chk('CD. 자바스크립트 오류 없음', not errs, errs[:2])
            ctx.close()
        finally:
            br.close()
    srv.shutdown()

    bad = [r for r in res if not r[1]]
    print('\n=== %d/%d 통과 ===' % (len(res) - len(bad), len(res)))
    if bad:
        for n, _ in bad:
            print('  실패:', n)
        sys.exit(1)


if __name__ == '__main__':
    main()
