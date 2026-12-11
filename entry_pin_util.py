#!/usr/bin/env python3
"""반별 입장 번호 창을 통과시키는 시험 도우미 (목 Supabase 전용).

앱은 학생이 반을 열 때 4자리 입장 번호를 묻는다. 시험에서는 저장된 번호가
없으면 기본값(A 1111 · B 2222 · C 3333)을 쓰므로, 그 값을 넣어 통과시킨다.

    from entry_pin_util import pass_entry, entry_open

    pg.click('#lGoOpen')
    pass_entry(pg, 'A')                    # 창이 떠 있으면 1111 을 넣고 들어간다
    pass_entry(pg, 'B', pin='7788')        # 시험에서 다른 번호를 심었을 때
"""
DEF_PIN = {'A': '1111', 'B': '2222', 'C': '3333', 'D': '4444', 'E': '5555',
           'F': '6666', 'G': '7777', 'H': '8888', 'I': '9999', 'J': '0000'}


def entry_open(pg):
    """입장 번호 창이 떠 있는지"""
    try:
        return pg.locator('#entryModal').is_visible()
    except Exception:
        return False


def pass_entry(pg, cls='A', pin=None, wait=500, timeout=6000):
    """입장 번호 창이 떠 있으면 번호를 넣고 들어간다. 창이 없으면 그냥 지나간다."""
    try:
        pg.wait_for_selector('#entryModal:not([hidden])', timeout=timeout)
    except Exception:
        return False
    pg.fill('#entryPin', pin if pin is not None else DEF_PIN.get(cls, '1111'))
    pg.click('#entryOk')
    pg.wait_for_timeout(wait)
    return True


def pass_entry_any(pg, pins=None, wait=500, timeout=6000):
    """어느 반 창인지에 맞춰 번호를 넣는다 (pins: {'B': '7788'} 처럼 덮어쓰기)."""
    tbl = dict(DEF_PIN)
    tbl.update(pins or {})
    try:
        pg.wait_for_selector('#entryModal:not([hidden])', timeout=timeout)
    except Exception:
        return False
    # 어느 반 창인지는 창의 data-cls 로 안다(반 이름을 지어도 흔들리지 않게)
    cls = (pg.get_attribute('#entryModal', 'data-cls') or '').strip()
    if not cls:
        title = pg.inner_text('#entryTitle')      # 예: 'B반 입장 번호'
        cls = title.strip()[:1] if title else 'A'
    pg.fill('#entryPin', tbl.get(cls, '1111'))
    pg.click('#entryOk')
    pg.wait_for_timeout(wait)
    return True
