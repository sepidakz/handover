"""Regression tests for Handover.

    pip install playwright && playwright install chromium
    python tests/regression.py [path/to/index.html]

The clock of the piece is stepped by hand (60 ticks = 1 second), so drawing tests are repeatable.
Pointer positions are whole pixels, as a mouse reports them. The race tests use real time.
"""
import math, os, sys
from playwright.sync_api import sync_playwright

PAGE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'index.html'))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
results = []

def check(name, ok, detail=''):
    results.append(ok); print(('PASS  ' if ok else 'FAIL  ') + name + (f'   [{detail}]' if detail else ''))

HELP = """
self.HOLD = true;
/* a hand moving at a steady speed along a gentle curve; whole pixels only */
self.mk = (speed, o = {}) => { let x = innerWidth * .4, y = innerHeight * .5, a = o.dir ?? .5, k = 0, path = 0; return { get path() { return path; }, tick() { k++; a += (o.bend ?? .25) / 60 * Math.sin(k / 170); const on = !o.pulse || k % o.pulse[0] < o.pulse[1]; if (on) { x += Math.cos(a) * speed / 60; y += Math.sin(a) * speed / 60; path += speed / 60; } if (o.jitter) return [Math.round(x + (k * 7919 % 97 / 97 - .5) * o.jitter), Math.round(y + (k * 104729 % 89 / 89 - .5) * o.jitter)]; return [Math.round(x), Math.round(y)]; } }; };
self.press = m => { const q = m.tick(); Object.assign(handover.ptr, { down: true, x: q[0], y: q[1], sx: q[0], sy: q[1] }); if (handover.s.state === 'enter') handover.begin(); };
/* step until the test's condition holds or the seconds run out; returns the seconds used */
self.go = (m, secs, stop) => { let i = 0; for (; i < secs * 60; i++) { if (m) { const q = m.tick(); handover.ptr.x = q[0]; handover.ptr.y = q[1]; } handover.animate(); if (handover.s.state !== 'draw' || (stop && stop(handover.s))) break; } return i / 60; };
"""

def fresh(b, w=1440, h=900):
    p = b.new_page(viewport={'width': w, 'height': h}); p.errors = []; p.on('pageerror', lambda e: p.errors.append(str(e)))
    p.goto('file://' + PAGE); p.evaluate(HELP); p.wait_for_timeout(300); return p

def train(p, tries=150):
    """let real training finish while the drawing clock barely moves"""
    for _ in range(tries):
        if p.evaluate('handover.s.model'): return True
        p.evaluate('go(self.m, 1 / 60)'); p.wait_for_timeout(100)
    return False

def slow_drawing(b):
    print('\n1. Slow drawing')
    for speed in (4, 12, 24, 240):
        p = fresh(b); p.evaluate(f'self.m = mk({speed}); press(m)')
        t = p.evaluate('go(self.m, 60, s => !!s.job)'); heard = p.evaluate('handover.s.heard'); started = p.evaluate('!!handover.s.job')
        check(f'{speed} px/s: training starts within 25 s of continuous drawing', started and t <= 25, f'{heard} samples, {t:.0f} s')
        if not started: p.close(); continue
        real = p.evaluate('(() => { const S = handover.s.hand; return S ? S.reduce((a, q) => a + q[0], 0) * innerHeight / 2 / self.m.path : null; })()')
        check(f'{speed} px/s: what it learns from is the distance really drawn', real is not None and .85 < real < 1.15, 'not available' if real is None else f'{real:.2f} of the true path')
        ok = train(p); check(f'{speed} px/s: a real model results', ok, str(p.evaluate('handover.s.info && Math.round(handover.s.info.epochs)')) + ' passes')
        if ok:
            p.evaluate('go(self.m, 3)'); r = p.evaluate("""(() => { handover.ptr.down = false; go(null, 1.5); const a = handover.s, h = [...a.H], m = [...a.M]; let d = 0, z = handover.cam.z, q = m; for (let i = 0; i < 480 && handover.s.state === 'draw'; i++) { handover.animate(); const w = [...handover.s.M]; d += Math.hypot(w[0] - q[0], w[1] - q[1]) / handover.cam.z; q = w; } const e = handover.s; return { hand: Math.hypot(e.H[0] - h[0], e.H[1] - h[1]), speed: d / 8 * innerHeight / 2 }; })()""")
            check(f'{speed} px/s: the machine goes on alone at a like pace', r['hand'] == 0 and speed * .2 < r['speed'] < speed * 3, f"{r['speed']:.1f} px/s")
        check(f'{speed} px/s: no errors', not p.errors, '; '.join(p.errors)[:120]); p.close()
    p = fresh(b); p.evaluate('self.m = mk(12, { dir: Math.PI / 6, bend: 0 }); press(m); go(self.m, 12)')
    t = p.evaluate('(() => { const S = (handover.s.hand || []).filter(q => q[0] > 0).slice(60); return S.length ? S.reduce((a, q) => a + Math.abs(q[1]), 0) / S.length : null; })()')
    check('a slow straight diagonal is heard as straight, not as pixel steps', t is not None and t < .12, 'nothing heard' if t is None else f'mean turn {t:.3f} rad'); p.close()
    p = fresh(b); p.evaluate('self.m = mk(0, { jitter: 1.4 }); press(m); go(self.m, 20)'); h = p.evaluate('handover.s.heard')
    check('a finger trembling in place is not taken for drawing', h < 30, f'{h} samples in 20 s'); p.close()

def no_waiting_room(b):
    print('\n   The learning phase always ends')
    for name, setup in (('tapped once, then nothing', 'self.m = mk(0); press(m); handover.ptr.down = false'), ('held still', 'self.m = mk(0); press(m)'), ('a short stroke, then nothing', 'self.m = mk(200); press(m); go(self.m, 3); handover.ptr.down = false; self.m = null'), ('a movement now and then', 'self.m = mk(120, { pulse: [600, 30] }); press(m)'), ('half a minute of stop and go', 'self.m = mk(120, { pulse: [180, 45] }); press(m)')):
        p = fresh(b); p.evaluate(setup); t = p.evaluate('go(self.m, 180, s => !!s.job)'); s = p.evaluate('({ state: handover.s.state, job: !!handover.s.job, heard: handover.s.heard })')
        check(name, t <= 80 and (s['job'] or s['state'] != 'draw'), f"after {t:.0f} s: " + ('training on ' + str(s['heard']) + ' real samples' if s['job'] else s['state'] if s['state'] != 'draw' else 'still waiting')); p.close()

def to_question(b):
    p = fresh(b); p.evaluate('self.m = mk(300, { bend: 2 }); press(m); go(self.m, 40, s => !!s.job)'); assert train(p), 'no model'
    p.evaluate('go(self.m, 60)'); p.wait_for_function("handover.s.state === 'ask'", timeout=6000, polling=5); return p

def honest_threads(b):
    print('\n   Threads cross only where control changed hands')
    p = to_question(b); r = p.evaluate("(() => { const s = handover.s; let low = 1; for (let i = 0; i < s.lead + 150; i++) low = Math.min(low, handover.C[i * 4]); return low; })()")
    check('from the lead-in to the first strokes the thread is all hand', r == 1, f'lowest hand share {r:.2f}'); p.close()

def race(b):
    print('\n2. Choosing a percentage early')
    shown = "document.getElementById('much').textContent.trim()"
    for wait in (0, 300, 900, 1500):
        p = to_question(b); p.wait_for_timeout(wait); p.mouse.move(700, 300); p.mouse.down(); p.mouse.move(900, 300); p.mouse.up(); first = p.evaluate(shown); p.wait_for_timeout(1700)
        now, claim, seen = p.evaluate(shown), p.evaluate('Math.round(handover.s.claim * 100) + "%"'), p.evaluate("(() => { const m = document.getElementById('much'); return !m.hidden && getComputedStyle(m).opacity === '1'; })()")
        check(f'chosen {wait} ms in: the number stays', first == now == claim and seen, f'{first or "blank"} then {now or "blank"}, answer {claim}')
        p.click('#yes'); p.wait_for_timeout(1300); check(f'chosen {wait} ms in: that number is the answer given', p.inner_text('#say').startswith(claim), p.inner_text('#say')); check('no errors', not p.errors); p.close()
    p = to_question(b); p.focus('#c'); p.keyboard.press('ArrowRight'); p.keyboard.press('Enter'); p.wait_for_timeout(1900)
    check('answered by keyboard at once: number and button are gone', p.evaluate("handover.s.state === 'truth' && document.getElementById('much').hidden && document.getElementById('yes').hidden && !document.body.classList.contains('ask')"), p.inner_text('#say')); p.close()
    p = to_question(b); p.wait_for_timeout(1700); check('nothing chosen: no number and no button', p.evaluate(shown) == '' and not p.is_visible('#yes')); p.close()

with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS); slow_drawing(b); no_waiting_room(b); honest_threads(b); race(b); b.close()
print(f'\n{sum(results)} of {len(results)} passed'); sys.exit(0 if all(results) else 1)
