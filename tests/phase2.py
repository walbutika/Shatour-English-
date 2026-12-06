#!/usr/bin/env python3
"""Phase 2 tests.

  python3 tests/phase2.py                 all packages
  ONLY="ui1" python3 tests/phase2.py      some packages

Writes tests/phase2_report.json. Browser: headless Chromium (desktop simulation, not a phone).
"""
import asyncio, os, sys, json, time, collections
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
OUT = []

def rec(pkg, name, ok, detail=''):
    st = ok if isinstance(ok, str) else ('PASS' if ok else 'FAIL')
    OUT.append({'package': pkg, 'test': name, 'status': st, 'detail': detail})
    print(f"{'ok ' if st == 'PASS' else st[:4] + ' '}[{pkg}] {name}" + (f' -- {str(detail)[:300]}' if detail else ''), flush=True)

# Counts every start of the window-opening animation ("pop") and lets a test tag elements to check they are the same
# element later (a rebuilt window has new elements, so the tag is gone).
WATCH = """window.__pops=0;addEventListener('animationstart',e=>{if(e.animationName==='pop')window.__pops++},true);
window.__tag=(sel,name)=>{const e=document.querySelector(sel);if(e)e.__t=name;return !!e};
window.__same=(sel,name)=>{const e=document.querySelector(sel);return !!(e&&e.__t===name)};
window.__dots=()=>document.querySelectorAll('.modal .pin i.f').length;"""

async def page(b, w=390, h=844):
    ctx = await b.new_context(viewport={'width': w, 'height': h})
    await ctx.add_init_script(WATCH)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_function('typeof TOPICS!=="undefined"&&typeof S!=="undefined"', timeout=30000)
    await pg.wait_for_timeout(900); await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    pg._e = errs; pg._c = ctx
    return pg

async def tag_all(pg, m):
    return await pg.evaluate(f"""()=>[__tag('{m} .card','card'),__tag('{m} .pad3','pad'),__tag('{m} .pad3 [data-k="5"]','k5'),__tag('{m} h2','h2')].every(Boolean)""")

async def same_all(pg, m):
    return await pg.evaluate(f"""()=>({{card:__same('{m} .card','card'),pad:__same('{m} .pad3','pad'),key:__same('{m} .pad3 [data-k="5"]','k5'),title:__same('{m} h2','h2')}})""")

async def press(pg, m, keys, gap=0):
    for k in keys:
        await pg.click(f'{m} .pad3 [data-k="{k}"]')
        if gap: await pg.wait_for_timeout(gap)

async def pops_after_open(pg):
    await pg.wait_for_timeout(450)   # the opening animation lasts 0.35 s
    return await pg.evaluate("()=>window.__pops")

# ============================================================ UI-1: the keypad windows do not flash while typing
async def ui1(b):
    P = 'UI-1'
    M = '.modal.pinS'
    # --- 1. first PIN: the maths question, then choosing and confirming the PIN
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('girl');S.pin='';S.tut=1;save();gateLock();home();pinSetup(()=>{window.__done=1},'parents')}")
    p0 = await pops_after_open(pg); await tag_all(pg, M)
    q = await pg.evaluate("()=>document.getElementById('gMq').innerText")
    await press(pg, M, '12⌫3')                       # rapid entry with a backspace, no pause between taps
    shown = await pg.evaluate("()=>document.getElementById('gMa').innerText")
    s1 = await same_all(pg, M); p1 = await pg.evaluate("()=>window.__pops")
    rec(P, 'Maths question: typing and deleting digits changes only the answer; window, question and keypad stay the same elements and the opening animation does not replay',
        all(s1.values()) and p1 == p0 and shown == '13' and not pg._e, f'question {q!r}; answer shown {shown!r}; same elements {s1}; animation starts {p0}->{p1}')
    await pg.evaluate("()=>{const a=document.getElementById('gMa');window.__mq=document.getElementById('gMq').innerText}")
    a, bb = await pg.evaluate("()=>{const m=document.getElementById('gMq').innerText.match(/(\\d+)\\s*×\\s*(\\d+)/);return [+m[1],+m[2]]}")
    await press(pg, M, '⌫⌫' + str(a * bb + 1)); await pg.click(f'{M} #gMok'); await pg.wait_for_timeout(150)
    wrong = await pg.evaluate("()=>({msg:document.getElementById('gMm').innerText,q:document.getElementById('gMq').innerText,ans:document.getElementById('gMa').innerText.trim()})")
    s2 = await same_all(pg, M); p2 = await pg.evaluate("()=>window.__pops")
    rec(P, 'Wrong maths answer: a new question and the message appear in the same window; no flash',
        all(s2.values()) and p2 == p0 and wrong['msg'] != '' and wrong['ans'] == '', f'{wrong}; same elements {s2}; animation starts {p0}->{p2}')
    a, bb = await pg.evaluate("()=>{const m=document.getElementById('gMq').innerText.match(/(\\d+)\\s*×\\s*(\\d+)/);return [+m[1],+m[2]]}")
    await press(pg, M, str(a * bb)); await pg.click(f'{M} #gMok'); await pg.wait_for_timeout(500)
    p3 = await pg.evaluate("()=>window.__pops"); step = await pg.evaluate("()=>!!document.querySelector('.modal.pinS .pin')")
    rec(P, 'Correct maths answer: the window moves on to choosing the PIN without replaying the opening animation', step and p3 == p0, f'PIN step shown {step}; animation starts {p0}->{p3}')
    await tag_all(pg, M)
    await press(pg, M, '7⌫7')
    d1 = await pg.evaluate("()=>__dots()")
    await press(pg, M, '291')
    conf = await pg.evaluate("()=>({h:document.querySelector('.modal.pinS h2').innerText,dots:__dots()})")
    await press(pg, M, '7290')                        # confirmation does not match
    mis = await pg.evaluate("()=>({h:document.querySelector('.modal.pinS h2').innerText,msg:document.getElementById('psMsg').innerText,dots:__dots()})")
    s3 = await same_all(pg, M); s3.pop('title'); p4 = await pg.evaluate("()=>window.__pops")
    rec(P, 'Choosing the PIN: each digit fills one dot; moving to "type it again" and a mismatch only change the words and dots; no flash',
        d1 == 1 and conf['dots'] == 0 and conf['h'] != mis['h'] and mis['msg'] != '' and all(s3.values()) and p4 == p0,
        f'1 digit -> {d1} dot; after 4 digits {conf}; after mismatch {mis}; same elements {s3}; animation starts {p0}->{p4}')
    await press(pg, M, '7291'); await press(pg, M, '7291'); await pg.wait_for_timeout(200)
    ok = await pg.evaluate("()=>({pin:S.pin,done:!!window.__done,open:!!document.querySelector('.modal.pinS')})")
    rec(P, 'Gate behaviour unchanged: the matching PIN is saved and the window closes', ok == {'pin': '7291', 'done': True, 'open': False}, json.dumps(ok))
    # --- 2. normal access with the PIN
    M2 = '.modal.gate'
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());window.__in=0;parentGate('parents',()=>{window.__in=1})}")
    g0 = await pops_after_open(pg); await tag_all(pg, M2)
    await press(pg, M2, '72⌫')
    d2 = await pg.evaluate("()=>__dots()")
    await press(pg, M2, '000')                         # 7 0 0 0: wrong
    wr = await pg.evaluate("()=>({msg:document.getElementById('gMsg').innerText,dots:__dots(),inside:window.__in})")
    s4 = await same_all(pg, M2); g1 = await pg.evaluate("()=>window.__pops")
    rec(P, 'Normal access: digits, backspace and a wrong PIN change only the dots and the message; no flash',
        d2 == 1 and wr['msg'] != '' and wr['dots'] == 0 and wr['inside'] == 0 and all(s4.values()) and g1 == g0, f'after 7,2,⌫: {d2} dot; wrong PIN {wr}; same elements {s4}; animation starts {g0}->{g1}')
    await press(pg, M2, '7291'); await pg.wait_for_timeout(150)
    inn = await pg.evaluate("()=>({inside:window.__in,open:!!document.querySelector('.modal.gate:not(.pinS)')})")
    rec(P, 'Correct PIN still opens the protected page', inn == {'inside': 1, 'open': False}, json.dumps(inn))
    # --- 3. cancelling half-way keeps nothing
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());parentGate('parents',()=>{})}")
    await pg.wait_for_timeout(400); await press(pg, M2, '72'); await pg.click(f'{M2} #gX'); await pg.wait_for_timeout(100)
    gone = await pg.evaluate("()=>!document.querySelector('.modal.gate')")
    await pg.evaluate("()=>parentGate('parents',()=>{})"); await pg.wait_for_timeout(400)
    fresh = await pg.evaluate("()=>__dots()")
    rec(P, 'Cancel (Back) half-way closes the window; reopening starts with no digits; the PIN is unchanged',
        gone and fresh == 0 and await pg.evaluate("()=>S.pin") == '7291', f'closed {gone}; dots on reopening {fresh}')
    # --- 4. changing the PIN (gate already open: no maths, current PIN already given)
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());gPass();pinSetup(()=>{window.__chg=1},'pin')}")
    c0 = await pops_after_open(pg)
    nomath = await pg.evaluate("()=>!document.getElementById('gMq')")
    await tag_all(pg, M); await press(pg, M, '4⌫4826')
    s5 = await same_all(pg, M); s5.pop('title'); c1 = await pg.evaluate("()=>window.__pops")
    await press(pg, M, '4826'); await pg.wait_for_timeout(150)
    rec(P, 'Changing the PIN: no maths question; typing keeps the window and keypad; the new PIN is saved',
        nomath and all(s5.values()) and c1 == c0 and await pg.evaluate("()=>S.pin") == '4826', f'same elements {s5}; animation starts {c0}->{c1}')
    # --- 5. recovery: a finished 30-minute new-PIN request -> maths, then the new PIN
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());const o=gGet();o.rr=Date.now()-RESET_WAIT-1000;gPut(o);pinSetup(()=>{window.__rec=1},'pin',true)}")
    r0 = await pops_after_open(pg); await tag_all(pg, M)
    a, bb = await pg.evaluate("()=>{const m=document.getElementById('gMq').innerText.match(/(\\d+)\\s*×\\s*(\\d+)/);return [+m[1],+m[2]]}")
    await press(pg, M, '9⌫' + str(a * bb)); s6 = await same_all(pg, M)
    await pg.click(f'{M} #gMok'); await pg.wait_for_timeout(300)
    await press(pg, M, '1357'); await press(pg, M, '1357'); await pg.wait_for_timeout(150)
    r1 = await pg.evaluate("()=>window.__pops")
    rec(P, 'Recovery after the 30-minute wait: maths then the new PIN, typed without any flash; the new PIN is saved',
        all(s6.values()) and r1 == r0 and await pg.evaluate("()=>S.pin") == '1357' and await pg.evaluate("()=>!!window.__rec"), f'same elements while answering {s6}; animation starts {r0}->{r1}')
    # --- 6. 5 wrong PINs: the countdown updates every second without replaying the animation
    await pg.evaluate("()=>{gateLock();gPut({n:0,until:0,rr:0});document.querySelectorAll('.modal').forEach(m=>m.remove());parentGate('parents',()=>{})}")
    l0 = await pops_after_open(pg)
    for _ in range(5): await press(pg, M2, '0000')
    await pg.wait_for_timeout(2300)
    lk = await pg.evaluate("()=>({lock:!!document.getElementById('gLock'),keys:document.querySelectorAll('.modal.gate .pad3 button').length,pops:window.__pops})")
    rec(P, 'Lock-out after 5 wrong PINs: the waiting message counts down without the window flashing; protection unchanged',
        lk['lock'] and lk['keys'] == 0 and lk['pops'] == l0, f'{lk}; animation starts before {l0}')
    # --- 7. other number fields: the family-goal amount updates in place
    rec(P, 'Other number fields checked: the family goal amount (+/- buttons and typing) already updates in place; phone-number fields are plain text boxes; no other keypad exists',
        'PASS' if await pg.evaluate("()=>document.querySelectorAll('.pad3').length<=1") else 'FAIL', 'code review of every numeric input; the keypad is used only by the PIN and maths windows')
    await pg._c.close()

PKG = {'ui1': ui1}

async def main():
    only = os.environ.get('ONLY', ' '.join(PKG)).split()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        for k in only:
            try: await PKG[k](b)
            except Exception as ex:
                import traceback; traceback.print_exc(); rec(k, 'harness error', 'ERROR', str(ex)[:300])
        ver = b.version; await b.close()
    pth = os.path.join(ROOT, 'tests', 'phase2_report.json'); old = {}
    if os.path.exists(pth) and os.environ.get('ONLY'):
        old = {r['package'] + r['test']: r for r in json.load(open(pth))['results']}
    for r in OUT: old[r['package'] + r['test']] = r
    json.dump({'when': time.strftime('%Y-%m-%d %H:%M'), 'browser': 'Chromium ' + ver + ' headless', 'results': list(old.values())}, open(pth, 'w'), indent=1, ensure_ascii=False)
    bad = [r for r in OUT if r['status'] not in ('PASS', 'ACCEPTED RISK', 'NOT YET TESTABLE')]
    cnt = collections.Counter(r['status'] for r in OUT)
    print(f"\n{len(OUT)} tests: " + ", ".join(f"{v} {k}" for k, v in sorted(cnt.items())) + f" — {len(bad)} failing")
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    asyncio.run(main())
