#!/usr/bin/env python3
"""Playwright 용 Supabase kv_store 목(mock) 서버.

실제 운영 DB(iprekzbmihikvpabeems)에는 절대 쓰지 않고 화면·동기화를 시험한다.

    from mock_supabase import MockKV
    kv = MockKV({'c:A:stu:0:name': '김하늘', 'c:A:stu:0:phone': '01011112222'})
    kv.install(page)          # 그 페이지의 kv_store 요청을 목으로 바꾼다
    ...
    kv.rows                   # 지금 목 DB 상태 {key: value}
"""
import json
import re
import time
import urllib.parse


def _like_to_regex(pat):
    out = ''
    for ch in pat:
        if ch == '*':
            out += '.*'
        elif ch == '%':
            out += '.*'
        else:
            out += re.escape(ch)
    return re.compile('^' + out + '$', re.S)


def _parse_in(value):
    v = value.strip()
    if v.startswith('(') and v.endswith(')'):
        v = v[1:-1]
    parts = []
    buf, quoted, esc = '', False, False
    for ch in v:
        if esc:
            buf += ch
            esc = False
        elif ch == '\\':
            esc = True
        elif ch == '"':
            quoted = not quoted
        elif ch == ',' and not quoted:
            parts.append(buf)
            buf = ''
        else:
            buf += ch
    if buf or parts:
        parts.append(buf)
    return [p for p in parts if p != '']


class MockKV:
    def __init__(self, seed=None, delay_ms=0):
        self.delay_ms = delay_ms
        self.rows = {}
        self.seq = 0
        for k, v in (seed or {}).items():
            self.set(k, v)

    # ── 직접 쓰기(시험 준비용) ──
    def set(self, key, value):
        self.seq += 1
        self.rows[key] = {'value': '' if value is None else str(value),
                          'updated_at': '2026-12-08T00:00:%02d.%06dZ' % (min(59, self.seq), self.seq)}
        return self.rows[key]

    def delete(self, key):
        self.rows.pop(key, None)

    def value(self, key):
        r = self.rows.get(key)
        return r['value'] if r else None

    # ── 요청 처리 ──
    def install(self, page, pattern='**/rest/v1/kv_store*', storage_pattern='**/storage/v1/**'):
        page.route(pattern, self._route)
        page.route(storage_pattern, self._storage)

    def _cors(self):
        return {
            'access-control-allow-origin': '*',
            'access-control-allow-headers': '*',
            'access-control-allow-methods': 'GET,POST,PATCH,DELETE,OPTIONS',
            'access-control-expose-headers': '*',
        }

    def _storage(self, route):
        req = route.request
        if req.method == 'OPTIONS':
            route.fulfill(status=204, headers=self._cors())
            return
        body = '[]' if req.method == 'POST' else '{}'
        headers = dict(self._cors())
        headers['content-type'] = 'application/json'
        route.fulfill(status=200, headers=headers, body=body)

    def _route(self, route):
        if self.delay_ms:
            time.sleep(self.delay_ms / 1000.0)
        try:
            self._handle(route)
        except Exception as e:            # noqa: BLE001 - 시험 도구: 오류를 화면에 그대로
            headers = dict(self._cors())
            headers['content-type'] = 'application/json'
            route.fulfill(status=500, headers=headers, body=json.dumps({'message': str(e)}))

    def _handle(self, route):
        req = route.request
        headers = dict(self._cors())
        headers['content-type'] = 'application/json'

        if req.method == 'OPTIONS':
            route.fulfill(status=204, headers=headers)
            return

        url = urllib.parse.urlparse(req.url)
        q = urllib.parse.parse_qs(url.query, keep_blank_values=True)

        if req.method in ('POST', 'PATCH', 'PUT'):
            body = json.loads(req.post_data or '[]')
            if isinstance(body, dict):
                body = [body]
            for row in body:
                if 'key' in row:
                    self.seq += 1
                    self.rows[row['key']] = {
                        'value': row.get('value', ''),
                        'updated_at': row.get('updated_at') or '2026-12-08T00:00:%02d.%06dZ' % (min(59, self.seq), self.seq),
                    }
            route.fulfill(status=201, headers=headers, body='')
            return

        matched = self._select(q)

        if req.method == 'DELETE':
            for k in matched:
                self.delete(k)
            route.fulfill(status=204, headers=headers, body='')
            return

        # GET
        sel = (q.get('select') or ['key,value,updated_at'])[0]
        fields = [f.strip() for f in sel.split(',') if f.strip()]
        out = []
        for k in matched:
            row = {'key': k, 'value': self.rows[k]['value'], 'updated_at': self.rows[k]['updated_at']}
            out.append({f: row[f] for f in fields if f in row})
        route.fulfill(status=200, headers=headers, body=json.dumps(out))

    def _select(self, q):
        keys = list(self.rows.keys())
        for raw in q.get('key', []):
            op, _, val = raw.partition('.')
            if op == 'eq':
                keys = [k for k in keys if k == val]
            elif op == 'like':
                rx = _like_to_regex(val)
                keys = [k for k in keys if rx.match(k)]
            elif op == 'not.like':
                rx = _like_to_regex(val)
                keys = [k for k in keys if not rx.match(k)]
            elif op == 'in':
                vals = set(_parse_in(val))
                keys = [k for k in keys if k in vals]
            elif op == 'neq':
                keys = [k for k in keys if k != val]
        for raw in q.get('updated_at', []):
            op, _, val = raw.partition('.')
            if op == 'gt':
                keys = [k for k in keys if self.rows[k]['updated_at'] > val]
        if (q.get('order') or [''])[0].startswith('key'):
            desc = (q.get('order') or [''])[0].endswith('.desc')
            keys.sort(reverse=desc)
        try:
            off = int((q.get('offset') or ['0'])[0])
        except ValueError:
            off = 0
        try:
            lim = int((q.get('limit') or ['1000'])[0])
        except ValueError:
            lim = 1000
        return keys[off:off + lim]
