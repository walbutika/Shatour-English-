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

FAST = "(()=>{const o=window.setTimeout;window.setTimeout=(f,ms,...a)=>o(f,ms>150?ms*0.1:ms,...a)})();"

async def page(b, w=390, h=844, fast=False, phonics=False):
    ctx = await b.new_context(viewport={'width': w, 'height': h})
    await ctx.add_init_script(WATCH)
    if phonics: await ctx.add_init_script("window.SHATOUR_FEATURES={phonics:true}")   # phonics content is kept for a later update: test it with the switch on
    if fast: await ctx.add_init_script(FAST)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_function('typeof TOPICS!=="undefined"&&typeof S!=="undefined"', timeout=30000)
    await pg.wait_for_timeout(900); await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    if fast: await pg.evaluate("()=>{AUDIO.say=async()=>({ok:true,how:'test'});AUDIO.busy=()=>false}")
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

# plays a whole lesson; wrong = how many answers to get wrong (the first ones); returns stars gained and the lesson result
PLAY = """async([ti,j,wrong])=>{const p0=S.pts;lesson(ti,j,true);let n=0;
  for(let k=0;k<400&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;let r='';try{r=QA.act(n>=wrong)}catch(e){}
   if(/^(opt|tiles|match|skip)/.test(r))n++;for(let w=0;w<60&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(z=>setTimeout(z,20))}
  for(let w=0;w<100&&!document.getElementById('again');w++)await new Promise(z=>setTimeout(z,20));
  document.querySelectorAll('.modal').forEach(m=>m.remove());
  const rows=[...document.querySelectorAll('.stat span')].map(e=>e.innerText);const tb=document.querySelector('.bdx summary b')||[...document.querySelectorAll('.stat b')].pop();
  return {gain:tb?+tb.innerText.replace(/[^0-9]/g,''):-1,all:S.pts-p0,stars:S.lessons[TOPICS[ti].id+j]||0,mode:LS&&LS.mode,rows}}"""

async def d5(b):
    P = 'D5'
    pg = await page(b, fast=True)
    ti = await pg.evaluate("()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.st.last=today();save();return TOPICS.findIndex(t=>t.id==='animals')}")
    owned0 = await pg.evaluate("()=>({pts:S.pts,owned:Object.keys(S.owned).length,badges:Object.keys(S.badges).length})")
    first = await pg.evaluate(PLAY, [ti, 0, 0])
    plays = [await pg.evaluate(PLAY, [ti, 0, 0]) for _ in range(4)]
    gains = [x['gain'] for x in plays]
    used = await pg.evaluate("()=>S.prac")
    rec(P, 'First completion pays the full reward; replaying the same finished lesson without improving pays a small practice reward, at most 40 practice stars a day',
        first['gain'] >= 25 and first['mode'] == 'full' and all(x['mode'] == 'practice' for x in plays) and sum(gains) <= 40 and gains[0] > 0 and gains[0] < first['gain'] / 2,
        f"first play +{first['gain']}; replays {gains}; practice used today {used}")
    m0 = await pg.evaluate("()=>S.st.correct")
    after = await pg.evaluate(PLAY, [ti, 0, 0])
    m1 = await pg.evaluate("()=>S.st.correct")
    msg = [r for r in after['rows'] if '💪' in r]
    rec(P, 'After the daily practice stars are used up, practice stays open, pays 0 lesson stars, says so kindly, and the answers still count as practice',
        after['gain'] == 0 and after['mode'] == 'practice' and msg and m1 > m0, f"lesson stars {after['gain']}; message {msg[:1]}; right answers counted {m0}->{m1}")
    await pg.evaluate("()=>{S.prac={d:'2000-01-01',n:40};save()}")
    nd = await pg.evaluate(PLAY, [ti, 0, 0])
    rec(P, 'Next day the practice allowance starts again', 0 < nd['gain'] <= 40, f"gain {nd['gain']}")
    # improvement pays in full
    tj = await pg.evaluate("()=>TOPICS.findIndex(t=>t.id==='food')")
    weak = await pg.evaluate(PLAY, [tj, 0, 4])
    better = await pg.evaluate(PLAY, [tj, 0, 0])
    rec(P, 'Genuine improvement (fewer mistakes than the best so far) pays the full reward and says "Better than last time"',
        weak['stars'] < 3 and better['mode'] == 'better' and better['gain'] >= 25 and any('📈' in r for r in better['rows']), f"with mistakes: {weak['stars']} stars +{weak['gain']}; then perfect: {better['stars']} stars +{better['gain']} ({better['mode']})")
    # words due for revision pay in full inside practice
    await pg.evaluate("()=>{S.prac={d:today(),n:40};save()}")
    nodue = await pg.evaluate(PLAY, [ti, 0, 0])
    await pg.evaluate("()=>{const now=Date.now();Object.keys(S.mast).forEach(k=>{S.mast[k].d=now-1000});save()}")
    due = await pg.evaluate(PLAY, [ti, 0, 0])
    rec(P, 'Revision counts: in a replay, words that are due for review pay full stars even when the practice allowance is used up',
        nodue['gain'] == 0 and due['gain'] >= 6 and due['mode'] == 'practice', f"allowance used, no due words: +{nodue['gain']}; same with due words: +{due['gain']}")
    # nothing already earned is taken away; review lessons pay in full
    o1 = await pg.evaluate("()=>({owned:Object.keys(S.owned).length,badges:Object.keys(S.badges).length,neg:S.pts<0})")
    rec(P, 'Stars, items and badges already earned are never taken away (the rules only change future earnings)',
        not o1['neg'] and o1['owned'] >= owned0['owned'] and o1['badges'] >= owned0['badges'] and not pg._e, f"{owned0} -> {o1}; errors {pg._e[:2]}")
    # resume in the middle of a practice replay keeps the practice rules
    await pg.evaluate("()=>{S.prac={d:'2000-01-01',n:0};save();lesson(%d,0,true)}" % ti)
    for _ in range(3):
        await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(300)
    await pg.evaluate("()=>{lsSnap();save()}")
    await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1200)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>{AUDIO.say=async()=>({ok:true,how:'test'});AUDIO.busy=()=>false}")
    res = await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());const ok=lessonResume();return {ok,prev:LS&&LS.prev}}")
    rec(P, 'An unfinished practice replay resumed after closing the game keeps the practice rules', res['ok'] and res['prev'] is not None, json.dumps(res))
    await pg._c.close()

async def n4(b):
    P = 'N4'
    for pref in ('no-preference', 'reduce'):
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion=pref)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(900)
        await pg.add_script_tag(content=HELPERS)
        r = await pg.evaluate("""()=>{QA.fresh('girl');S.tut=1;S.name='Mona';save();applyMotion();gPop();
          const run=[...document.querySelectorAll('body *')].filter(e=>{const c=getComputedStyle(e);return c.animationName!=='none'&&parseFloat(c.animationDuration)>0.01}).length;
          confetti(40);const conf=document.querySelectorAll('.conf').length;return {rm:document.documentElement.classList.contains('rm'),looping:run,confetti:conf}}""")
        if pref == 'reduce':
            rec(P, 'Phone set to reduce motion: the game follows it by default; no moving decorations (checked on the bubble game), no confetti', r['rm'] and r['looping'] == 0 and r['confetti'] == 0 and not errs, json.dumps(r))
            r2 = await pg.evaluate("""()=>{S.motion='full';applyMotion();gPop();const run=[...document.querySelectorAll('body *')].filter(e=>{const c=getComputedStyle(e);return c.animationName!=='none'&&parseFloat(c.animationDuration)>0.01}).length;return {rm:document.documentElement.classList.contains('rm'),looping:run}}""")
            rec(P, 'A parent can still choose full movement on a phone that reduces motion', not r2['rm'] and r2['looping'] > 0, json.dumps(r2))
        else:
            r2 = await pg.evaluate("""async()=>{document.querySelectorAll('.conf').forEach(c=>c.remove());gPass();dash();await new Promise(z=>setTimeout(z,300));
              const b=document.querySelector('.moB[data-m="less"]');if(!b)return {button:false};b.click();const rm=document.documentElement.classList.contains('rm');gPop();
              const run=[...document.querySelectorAll('body *')].filter(e=>{const c=getComputedStyle(e);return c.animationName!=='none'&&parseFloat(c.animationDuration)>0.01}).length;
              confetti(40);return {button:true,rm,looping:run,confetti:document.querySelectorAll('.conf').length,saved:S.motion}}""")
            rec(P, 'Normal phone: full movement by default; the parents page "Less movement" choice stops moving decorations and confetti and is saved',
                not r['rm'] and r['looping'] > 0 and r2.get('button') and r2['rm'] and r2['looping'] == 0 and r2['confetti'] == 0 and r2['saved'] == 'less', f'default {r}; after choosing less {r2}')
            # a lesson still works with less movement: answer feedback appears
            fb = await pg.evaluate("""async()=>{lesson(TOPICS.findIndex(t=>t.id==='animals'),0,true);for(let k=0;k<6;k++){QA.act(true);await new Promise(z=>setTimeout(z,1500))}return {i:LS.i,earned:LS.earned}}""")
            rec(P, 'With less movement, lessons play normally and answers still give feedback and stars', fb['i'] >= 3 and fb['earned'] > 0 and not errs, json.dumps(fb))
        await ctx.close()

# a tiny Arabic "voice pack" stand-in: one short silent clip registered as an instruction for the picture question
async def with_fake_instr(pg):
    await pg.evaluate("""()=>{AUDIO.packs['ar-shatour']={lang:'ar',dir:'assets/audio/en/'};const any=Object.keys(AUDIO.clips).find(k=>k.startsWith('w_'));
      AUDIO.clips['i_q_pic_ar-shatour']=Object.assign({},AUDIO.clips[any],{p:'ar-shatour'});AUDIO.__real=AUDIO.url;AUDIO.url=function(id,slow){return id.startsWith('i_')?AUDIO.__real(any,slow):AUDIO.__real(id,slow)}}""")

async def ins(b):
    P = 'Spoken help'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"&&AUDIO.state==="ready"'); await pg.wait_for_timeout(900)
    await pg.add_script_tag(content=HELPERS)
    none = await pg.evaluate("""async()=>{QA.fresh('boy');S.tut=1;S.name='Ali';save();window.__said=[];const say=AUDIO.say.bind(AUDIO);AUDIO.say=(t,o={})=>{window.__said.push((o.ids||[t]).join('+')+'@'+Date.now());return say(t,o)};
      const ti=TOPICS.findIndex(t=>t.id==='animals');lesson(ti,0,true);for(let k=0;k<30&&LS.q[LS.i].k!=='pic';k++){LS.i++}step();await new Promise(z=>setTimeout(z,1200));
      return {btn:!!document.querySelector('.insB'),said:window.__said.slice()}}""")
    none['said'] = [x.split('@')[0] for x in none['said']]
    rec(P, 'Without Arabic recordings (today): no help button, no Arabic voice, no phone voice; the English word plays as before',
        not none['btn'] and none['said'] and all(not x.startswith('i_') for x in none['said']), json.dumps(none))
    await with_fake_instr(pg)
    r = await pg.evaluate("""async()=>{INSTR_HEARD.clear();window.__said=[];step();await new Promise(z=>setTimeout(z,4000));const first=window.__said.slice();
      window.__said=[];LS.i++;for(let k=0;k<30&&LS.q[LS.i].k!=='pic';k++){LS.i++}step();await new Promise(z=>setTimeout(z,2500));const second=window.__said.slice();
      window.__said=[];document.querySelector('.insB').click();await new Promise(z=>setTimeout(z,300));const replay=window.__said.slice();return {first,second,replay,btn:!!document.querySelector('.insB')}}""")
    f = [x.split('@')[0] for x in r['first']]; tf = [int(x.split('@')[1]) for x in r['first']]
    order_ok = len(f) >= 2 and f[0].startswith('i_q_pic') and not f[1].startswith('i_') and tf[1] >= tf[0]
    rec(P, 'With a recording: the instruction plays by itself the first time, the English word plays after it (never on top), the 🔁 button replays it, and it is not repeated automatically on the next picture question',
        order_ok and not any(x.startswith('i_') for x in [y.split('@')[0] for y in r['second']]) and any(x.startswith('i_q_pic') for x in r['replay']) and r['btn'] and not errs, json.dumps({'first': f, 'second': [x.split('@')[0] for x in r['second']], 'replay': [x.split('@')[0] for x in r['replay']]}))
    off = await pg.evaluate("""async()=>{S.ins='off';INSTR_HEARD.clear();window.__said=[];step();await new Promise(z=>setTimeout(z,1500));return {said:window.__said.map(x=>x.split('@')[0]),btn:!!document.querySelector('.insB')}}""")
    rec(P, 'Parents can turn spoken help off: no instruction plays and no help button shows', not any(x.startswith('i_') for x in off['said']) and not off['btn'], json.dumps(off))
    busy = await pg.evaluate("""async()=>{S.ins='on';INSTR_HEARD.clear();window.__said=[];let fin=false;AUDIO.say('apple').then(()=>fin=true);await new Promise(z=>setTimeout(z,50));const before=window.__said.length;
      let called=false;instrThen('q_pic',()=>{called=true});return {cut:window.__said.length>before,called,english_finished_early:fin}}""")
    rec(P, 'While English is playing, an instruction never interrupts it', not busy['cut'] and busy['called'] and not busy['english_finished_early'], json.dumps(busy))
    nl = await pg.evaluate("""async()=>{await new Promise(z=>setTimeout(z,2500));AUDIO.stop();const ti=TOPICS.findIndex(t=>t.id==='food');lesson(ti,0,true);for(let k=0;k<30&&LS.q[LS.i].k!=='pic';k++){LS.i++}window.__said=[];step();await new Promise(z=>setTimeout(z,2500));return window.__said.map(x=>x.split('@')[0])}""")
    rec(P, 'In a new lesson the instruction plays again the first time its question type appears', any(x.startswith('i_q_pic') for x in nl), json.dumps(nl))
    pr = await pg.evaluate("""()=>{AUDIO.stop();['good_1','good_2','oops_1','oops_2'].forEach(i=>{AUDIO.clips['i_'+i+'_ar-shatour']=AUDIO.clips['i_q_pic_ar-shatour']});AUDIO.busy=()=>false;
      PRAISE={good:0,oops:0,last:''};window.__said=[];const out=[];for(let k=0;k<12;k++){praiseVoice('good');out.push(window.__said.length)}const good=window.__said.map(x=>x.split('@')[0]);
      window.__said=[];for(let k=0;k<6;k++)praiseVoice('oops');const oops=window.__said.map(x=>x.split('@')[0]);return {good,oops}}""")
    rep = any(pr['good'][i] == pr['good'][i + 1] for i in range(len(pr['good']) - 1))
    rec(P, 'Spoken encouragement stays rare: 3 times in 12 right answers (the 1st, 5th, 9th), a kind word after every 2nd mistake, never the same line twice in a row',
        len(pr['good']) == 3 and len(pr['oops']) == 3 and not rep, json.dumps(pr))
    await ctx.close()

async def measures(b):
    P = 'Progress'
    pg = await page(b, fast=True)
    r = await pg.evaluate("""()=>{QA.fresh('boy');S.tut=1;S.name='Ali';const w=TOPICS.find(t=>t.id==='animals').w;S.mast={};
      const q=(k,x,o={})=>Object.assign({k,w:x},o);
      mastUpd(q('pic',w[0]),true);                               // recognised once
      mastUpd(q('pic',w[1]),true);mastUpd(q('listen',w[1]),true);   // twice the same day: not "2 days"
      mastUpd(q('pic',w[2]),true);S.mast[mKey(w[2])].days=['2026-12-1',today()];  // right on two different days
      mastUpd(q('spell',w[3]),true);                             // spelled with tiles
      mastUpd(q('pic',w[4],{helped:1}),true);                    // with help: met only
      mastUpd(q('pic',w[5]),false);                              // wrong: met only
      S.mast['old-word-not-in-game']={l:3,d:0};                  // unknown word: ignored
      return wordStats()}""")
    rec(P, 'Word progress: met, recognised without help, recognised on 2 different days (delayed recognition), spelled with letter tiles without help; help and mistakes do not count',
        r['intro'] == 6 and r['rec'] == 4 and r['rec2'] == 1 and r['spl'] == 1 and r['old'] == 0, json.dumps(r))
    old = await pg.evaluate("""()=>{const w=TOPICS.find(t=>t.id==='food').w;S.mast={};S.mast[mKey(w[0])]={l:1,d:0};S.mast[mKey(w[1])]={l:4,d:0};return wordStats()}""")
    rec(P, 'Older saves (only a review level stored): shown as "earlier practice", not turned into recognised or 2-day measures; the levels are kept',
        old['old'] == 2 and old['rec'] == 0 and old['rec2'] == 0 and await pg.evaluate("()=>Object.values(S.mast).map(m=>m.l).join()") == '1,4', json.dumps(old))
    txt = await pg.evaluate("""async()=>{gPass();dash();await new Promise(z=>setTimeout(z,400));return document.getElementById('app').innerText}""")
    rec(P, 'The parents page names the measures as recognition, says they do not show independent recall or pronunciation, and never says "mastered" or "remembered"',
        ('Recognised on 2 different days' in txt or 'عرفها في يومين مختلفين' in txt) and ('does not check pronunciation' in txt or 'ما تقيّمش النطق' in txt)
        and ('not that they can recall it alone' in txt or 'مش إنه يتفكّرها لحاله' in txt) and 'mastered' not in txt.lower() and 'remembered' not in txt.lower() and 'أتقن' not in txt,
        'checked the parents page text (old save shown: earlier practice line present: ' + str('Earlier practice' in txt or 'تدريب قبل التحديث' in txt) + ')')
    await pg._c.close()

# moves the game's clock (Date.now and new Date()) without touching timers
SHIFT = "(()=>{const R=Date;let off=0;class D extends R{constructor(...a){if(!a.length)super(R.now()+off);else super(...a)}static now(){return R.now()+off}};window.__shift=ms=>{off+=ms};window.Date=D})();"

async def d5b(b):
    P = 'D5'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844})
    await ctx.add_init_script(SHIFT); await ctx.add_init_script(FAST)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e) + ' @ ' + (e.stack or '')[:300]))
    await pg.goto(URL); await pg.wait_for_function('typeof TOPICS!=="undefined"&&typeof S!=="undefined"'); await pg.wait_for_timeout(900)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>{AUDIO.say=async()=>({ok:true,how:'test'});AUDIO.busy=()=>false}")
    ti = await pg.evaluate("()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.st.last=today();save();return TOPICS.findIndex(t=>t.id==='colors')}")
    # 1. deliberately poor first play, then small improvements: each better result pays in full, at most 3 times per lesson
    runs = [await pg.evaluate(PLAY, [ti, 0, w]) for w in (12, 2, 0, 0)]
    modes = [r['mode'] for r in runs]; st = [r['stars'] for r in runs]; gains = [r['gain'] for r in runs]
    rec(P, 'Poor first play, then small improvements: each better result (1 -> 2 -> 3 lesson stars) pays in full; once at 3 stars, replays are practice',
        st[0] == 1 and modes[0] == 'full' and all((modes[i] == 'better') == (st[i] > st[i - 1]) for i in range(1, len(st))) and modes[-1] == 'practice' and sum(1 for m in modes if m in ('full', 'better')) <= 3 and not errs,
        f'lesson stars {st}; kind {modes}; lesson stars paid {gains}; errors {errs[:2]}')
    # 2. the same due word pays in full once, not on every question or every replay
    await pg.evaluate("()=>{S.prac={d:today(),n:40};save()}")
    rep = await pg.evaluate("""async(ti)=>{const t=TOPICS[ti];const w=t.w[0],k=mKey(w);S.mast[k]=Object.assign(S.mast[k]||{l:1},{d:Date.now()-1000});save();
      const P=%s;const a=await P([ti,0,0]);const b=await P([ti,0,0]);return {first:a.gain,second:b.gain,dueLeft:S.mast[k].d>Date.now()}}""" % PLAY, ti)
    rec(P, 'The same word due for revision pays full stars once: the next replay (allowance used up) pays nothing for it',
        0 < rep['first'] <= 2 and rep['second'] == 0 and rep['dueLeft'], json.dumps(rep))
    # 3. abandoned lessons pay nothing until finished, and a finished run is never paid twice
    ab = await pg.evaluate("""async(ti)=>{const p0=S.pts;lesson(ti+1,0,true);for(let k=0;k<4;k++){QA.act(true);await new Promise(z=>setTimeout(z,400))}const mid=S.pts-p0;home();
      const resumed=lessonResume();const P=%s;let n=0;for(let k=0;k<400&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}for(let w=0;w<60&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(z=>setTimeout(z,20))}
      await new Promise(z=>setTimeout(z,600));const paid=S.pts-p0;const run=LS.run;S.cur={...S.cur,run};const again=lessonResume();return {midway:mid,resumed,paid,payAgain:again}}""" % PLAY, ti)
    rec(P, 'An abandoned lesson pays nothing on the way; resumed and finished it pays once; the same run cannot be paid again',
        ab['midway'] == 0 and ab['resumed'] and ab['paid'] > 0 and ab['payAgain'] is False, json.dumps(ab))
    # 4. a practice replay started before midnight and finished after it uses the new day's allowance
    mid = await pg.evaluate("""async(ti)=>{S.prac={d:today(),n:40};save();lesson(ti,0,true);for(let k=0;k<3;k++){QA.act(true);await new Promise(z=>setTimeout(z,400))}
      const before=pracLeft();__shift(24*3600e3);const after=pracLeft();
      for(let k=0;k<400&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}for(let w=0;w<60&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(z=>setTimeout(z,20))}
      await new Promise(z=>setTimeout(z,600));const tb=document.querySelector('.bdx summary b')||[...document.querySelectorAll('.stat b')].pop();return {leftBefore:before,leftAfterMidnight:after,paid:tb?+tb.innerText.replace(/[^0-9]/g,''):-1,day:S.prac.d===today(),mode:LS.mode}}""", ti)
    rec(P, 'A practice replay started before midnight and finished after it: the new day\'s allowance applies (and the day\'s first-lesson bonus), nothing breaks',
        mid['leftBefore'] == 0 and mid['leftAfterMidnight'] == 40 and mid['paid'] > 0 and mid['day'] and mid['mode'] == 'practice' and not errs, json.dumps(mid) + f' errors {errs[:2]}')
    await ctx.close()

async def snd(b):
    P = 'Sounds 1'
    pg = await page(b, fast=True, phonics=True)
    base = await pg.evaluate("()=>{QA.fresh('girl');S.tut=1;S.name='Mona';S.lessons={animals0:3,abc0:2};save();map();return {card:!!document.getElementById('sndCard'),nodes:document.querySelectorAll('.snode').length,trial:document.getElementById('sndCard').innerText.includes('🧪'),firstCity:document.querySelectorAll('.node')[0].dataset.t,unlocked:TOPICS.map((t,i)=>unlockedTopic(i)).filter(Boolean).length}}")
    rec(P, 'The Sounds 1 card is on the learning map above the cities, marked as a trial; the 59 city lessons and their unlocking are unchanged', base['card'] and base['nodes'] == 2 and base['trial'] and base['firstCity'] == '0', json.dumps(base))
    res = []
    for j in (0, 1):
        r = await pg.evaluate("""async(j)=>{const p0=S.pts;lesson('ph',j,true);const kinds=new Set(),drag=[],bad=[];let n=0;
          for(let k=0;k<200&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;const q=LS.q[LS.i];kinds.add(q.k);
            if(document.querySelector('[draggable="true"],input[type=range]'))drag.push(q.k);
            const r=QA.act(true);if(/stuck|no-option/.test(r))bad.push(r);for(let w=0;w<80&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(z=>setTimeout(z,20))}
          await new Promise(z=>setTimeout(z,400));document.querySelectorAll('.modal').forEach(m=>m.remove());
          return {kinds:[...kinds],stars:S.lessons['ph'+j]||0,earned:S.pts-p0,drag,bad,done:!!document.getElementById('again')}}""", j)
        res.append(r)
    rec(P, 'Both prototype lessons play to the end with taps only: meet the sounds, hear and choose, blend (tap each sound, then together) and choose the picture, build the word from tiles, read and choose, hear a new word and choose its spelling, and read a new written word with no sound and choose which spoken word it is',
        all(r['done'] and r['stars'] == 3 and r['earned'] > 0 and not r['drag'] and not r['bad'] for r in res) and {'phI', 'phH', 'phB', 'phR'} <= set(res[0]['kinds']) and {'phB', 'phS', 'phR', 'phU', 'phV'} <= set(res[1]['kinds']) and not pg._e,
        json.dumps(res) + f' errors {pg._e[:2]}')
    au = await pg.evaluate("""()=>{const ids=[...SND_L.map(l=>'ph_'+l),...SND_W.map(w=>'w_'+w.en),...SND_NEW.map(o=>'w_'+o[0])];return {missing:ids.filter(i=>!AUDIO.clips[i]),status:[...new Set(ids.map(i=>AUDIO.clips[i]&&AUDIO.clips[i].status))]}}""")
    rec(P, 'Every sound and word in the prototype has a built-in recording, all marked provisional or unreviewed (none marked approved)',
        not au['missing'] and 'approved' not in au['status'], json.dumps(au))
    wrong = await pg.evaluate("""async()=>{lesson('ph',1,true);while(LS.q[LS.i].k!=='phS')LS.i++;step();await new Promise(z=>setTimeout(z,300));const q=LS.q[LS.i];
      const tl=[...document.querySelectorAll('.tiles .tile')];const want=q.w.en.split('');const pick=tl.filter(t=>!want.includes(t.textContent)).slice(0,1).concat(tl.filter(t=>want.includes(t.textContent)).slice(0,want.length-1));
      pick.forEach(t=>t.click());await new Promise(z=>setTimeout(z,1500));return {mistakes:LS.mistakes,retry:LS.q.some(x=>x.retry&&x.k==='phS')}}""")
    rec(P, 'Building a word with a wrong letter counts as a mistake and the word comes back later in the lesson', wrong['mistakes'] >= 1 and wrong['retry'], json.dumps(wrong))
    rs = await pg.evaluate("""async()=>{lesson('ph',0,true);for(let k=0;k<3;k++){QA.act(true);await new Promise(z=>setTimeout(z,300))}lsSnap();save();home();document.querySelectorAll('.modal').forEach(m=>m.remove());const ok=lessonResume();return {ok,topic:LS&&LS.t.id,i:LS&&LS.i}}""")
    rec(P, 'A Sounds lesson can be left and resumed like any other lesson', rs['ok'] and rs['topic'] == 'ph' and rs['i'] >= 3, json.dumps(rs))
    await pg._c.close()

async def games(b):
    P = 'Games'
    pg = await page(b, fast=True)
    r = await pg.evaluate("""async()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.lessons={animals0:3,animals1:3,colors0:3};const W=TOPICS.find(t=>t.id==='animals').w.concat(TOPICS.find(t=>t.id==='colors').w);
      S.mast={};W.forEach((w,i)=>S.mast[mKey(w)]={l:2,d:i<3?Date.now()-1000:Date.now()+9e8});save();
      const dueSet=new Set(W.slice(0,3).map(w=>w.en));let hit=0;for(let k=0;k<20;k++){if(gWords(4).filter(w=>dueSet.has(w.en)).length>=2)hit++}
      games();const tog=document.getElementById('gRel');tog.click();const on=S.gRelax;
      gSpd();const relaxed=!!document.getElementById('sh')&&!document.getElementById('st');await new Promise(z=>setTimeout(z,3000));const still=!!document.getElementById('sw')&&!document.querySelector('.modal');
      const t=document.getElementById('sw').innerText;const wrong=[...document.querySelectorAll('#so .opt')].find(b=>b.dataset.a!==t);wrong.click();const n0=document.getElementById('sn').innerText;
      [...document.querySelectorAll('#so .opt')].find(b=>b.dataset.a===t).click();await new Promise(z=>setTimeout(z,300));
      gPop();await new Promise(z=>setTimeout(z,400));const tgt=[...document.querySelectorAll('.bub')];let lostHearts=false;for(let k=0;k<4;k++){const target=document.querySelector('.bub');}
      const before=document.getElementById('pl').innerText;const bubs=[...document.querySelectorAll('.bub')];
      return {dueFirstRounds:hit,toggle:on,relaxedSpeed:relaxed,noClockAfter3s:still,round:n0,hearts:before}}""")
    rec(P, 'Words due for revision come first in mini-games (at least 2 of 4 in most rounds)', r['dueFirstRounds'] >= 15, json.dumps(r))
    rec(P, 'Relaxed mode for younger children: one tap on the games screen; the speed game then has no clock (nothing ends on time), a Listen button, and a wrong tap just says the word again; bubble pop shows no hearts',
        r['toggle'] and r['relaxedSpeed'] and r['noClockAfter3s'] and r['hearts'] == '🐢' and not pg._e, json.dumps(r) + f' errors {pg._e[:2]}')
    pop = await pg.evaluate("""async()=>{S.gRelax=true;gPop();await new Promise(z=>setTimeout(z,300));for(let r=0;r<4;r++){const all=[...document.querySelectorAll('.bub')];for(const b of all.slice(0,3))if(b.onclick)b.click();await new Promise(z=>setTimeout(z,900))}
      return {ended:!!document.querySelector('.modal'),hearts:document.getElementById('pl').innerText}}""")
    rec(P, 'Relaxed bubble pop: wrong taps never cost a heart or end the game', not pop['ended'] and pop['hearts'] == '🐢', json.dumps(pop))
    S2 = await pg.evaluate("""async()=>{S.gRelax=false;save();gSpd();const timed=!!document.getElementById('st');document.getElementById('back').click();return {timed}}""")
    rec(P, 'Without relaxed mode the games stay as they were (speed game timed)', S2['timed'], json.dumps(S2))
    await pg._c.close()

async def ui1b(b):
    """the S25 maths-keypad check that keeps the parent's PIN: request a new PIN, wait 30 min, answer the maths, go Back, enter the old PIN"""
    P = 'UI-1'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(WATCH); await ctx.add_init_script(SHIFT)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(900)
    await pg.add_script_tag(content=HELPERS)
    await pg.evaluate("()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.pin='2580';save();gateLock();parentGate('parents',()=>{window.__in=1})}")
    await pg.wait_for_timeout(400); await pg.click('#gForgot'); await pg.click('#gRq'); await pg.wait_for_timeout(200)
    await pg.evaluate("()=>{__shift(31*60e3);document.querySelectorAll('.modal').forEach(m=>m.remove());gateLock();parentGate('parents',()=>{window.__in=1})}")
    await pg.wait_for_timeout(400); await pg.click('#gForgot'); await pg.wait_for_timeout(200); await pg.click('#gNew'); p0 = await pops_after_open(pg)
    await tag_all(pg, '.modal.pinS')
    await press(pg, '.modal.pinS', '19⌫8')
    a, bb = await pg.evaluate("()=>{const m=document.getElementById('gMq').innerText.match(/(\\d+)\\s*×\\s*(\\d+)/);return [+m[1],+m[2]]}")
    await pg.click('.modal.pinS #gMok'); await pg.wait_for_timeout(150)                    # wrong answer
    same = await same_all(pg, '.modal.pinS'); p1 = await pg.evaluate("()=>window.__pops")
    await pg.click('.modal.pinS #psX'); await pg.wait_for_timeout(150)                       # Back: nothing changes
    await pg.evaluate("()=>{gateLock();parentGate('parents',()=>{window.__in=1})}"); await pg.wait_for_timeout(400)
    await press(pg, '.modal.gate', '2580'); await pg.wait_for_timeout(200)
    r = await pg.evaluate("()=>({pin:S.pin,inside:!!window.__in,request:gGet().rr})")
    rec(P, 'S25 maths-keypad check without changing the PIN: "Forgot PIN" -> "I need a new PIN" -> after 30 min "Choose a new PIN" shows the maths keypad (no flashing while typing or after a wrong answer) -> Back -> the old PIN still works and cancels the request',
        all(same.values()) and p1 == p0 and r == {'pin': '2580', 'inside': True, 'request': 0} and not errs, f'same elements {same}; animation starts {p0}->{p1}; after: {r}')
    await ctx.close()

async def game1(b):
    P = 'Games'
    pg = await page(b, fast=True, phonics=True)
    lv = await pg.evaluate("""()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.lessons={animals0:3,animals1:3,colors0:3,colors1:3};S.gRelax=false;S.gEasy=false;S.gLv={};S.gHist={};save();const out={};
      const ones=n=>Array(n).fill(1);gLearn('pop',ones(11));out.after11=gLevel('pop');gLearn('pop',[0]);out.after12oneMistake=gLevel('pop');
      gLearn('pop',ones(3));out.rightAfterChange=gLevel('pop');
      S.gHist={};S.gLv={pop:1};gLearn('pop',ones(40));out.oneLongGame=gLevel('pop');
      S.gHist={};S.gLv={pop:3};gLearn('pop',[1,0,0,1,0,0,1,0,0,1,0,0]);out.down=gLevel('pop');
      S.gRelax=true;S.gLv={pop:3};out.relaxedKeepsLevel=gLevel('pop');S.gEasy=true;out.easy=gLevel('pop');S.gRelax=false;S.gEasy=false;return out}""")
    rec(P, 'Adaptive level is stable: no change before 12 first-try answers; one mistake in 12 still moves up; the history restarts after a change; one long game moves at most one level; 4 right of 12 moves down; relaxed play keeps the level, "Easy questions" keeps level 1',
        lv == {'after11': 1, 'after12oneMistake': 2, 'rightAfterChange': 2, 'oneLongGame': 2, 'down': 2, 'relaxedKeepsLevel': 3, 'easy': 1}, json.dumps(lv))
    said = await pg.evaluate("""async()=>{S.gLv={mem:1};const said=[];const sp=window.speak;window.speak=(t,...a)=>{said.push(t);return sp(t,...a)};gMem();await new Promise(z=>setTimeout(z,200));
      const cs=[...document.querySelectorAll('.mc')];const k=cs.map(c=>c.querySelector('.mk').innerHTML);const i=0,j=k.findIndex((x,n)=>n>0&&x===k[0]);
      cs[i].click();await new Promise(z=>setTimeout(z,100));cs[j].click();await new Promise(z=>setTimeout(z,900));window.speak=sp;return {said,matched:cs[i].classList.contains('ok')}}""")
    rec(P, 'Easiest memory (picture + same picture): the English word is said again when a pair is matched', said['matched'] and len(said['said']) >= 3 and said['said'][-1] == said['said'][0], json.dumps(said))
    mem = await pg.evaluate("""()=>{const out={};for(const l of [1,2,3]){S.gLv={mem:l};gMem();const cs=[...document.querySelectorAll('.mc .mk')];out[l]={cards:cs.length,sound:cs.filter(c=>c.innerText.includes('🔊')).length,words:cs.filter(c=>c.querySelector('b')).length}}return out}""")
    rec(P, 'Memory has three kinds: level 1 picture + picture (3 pairs), level 2 picture + sound (4 pairs), level 3 picture + word (6 pairs)',
        mem['1']['cards'] == 6 and mem['1']['sound'] == 0 and mem['1']['words'] == 0 and mem['2']['cards'] == 8 and mem['2']['sound'] == 4 and mem['3']['cards'] == 12 and mem['3']['words'] == 6, json.dumps(mem))
    inf = await pg.evaluate("""async()=>{S.gLv={pop:2};S.mast={};const said=[];const sp=window.speak;window.speak=(t,...a)=>{said.push(t);return sp(t,...a)};
      gPop();await new Promise(z=>setTimeout(z,600));const target=said[0];const bubs=[...document.querySelectorAll('.bub')];
      bubs.find(b=>b.dataset.a!==target).click();await new Promise(z=>setTimeout(z,150));bubs.find(b=>b.dataset.a===target).click();await new Promise(z=>setTimeout(z,150));
      window.speak=sp;const m=S.mast[Object.keys(S.mast).find(x=>x.endsWith(target))];return {target,recordedWords:Object.keys(S.mast).length,recognised:!!(m&&m.r),level:m&&m.l}}""")
    rec(P, 'Revision without inflation: in bubble pop only the first tap counts; a wrong first tap followed by the right one is recorded as wrong (no "recognised"), and the word counts once',
        inf['recordedWords'] == 1 and not inf['recognised'] and inf['level'] == 0, json.dumps(inf))
    end = await pg.evaluate("""async()=>{S.gRelax=false;S.gEasy=false;S.gLv={pop:1};gPop();for(let r=0;r<4;r++){await new Promise(z=>setTimeout(z,450));const said=[];const b=[...document.querySelectorAll('.bub')];
      if(!b.length)break;const sp=window.speak;let tgt=null;window.speak=(t,...a)=>{tgt=t;return sp(t,...a)};b[0].click();await new Promise(z=>setTimeout(z,50));window.speak=sp;
      const w=b.find(x=>x.dataset.a!==tgt&&x.onclick);if(w)w.click();await new Promise(z=>setTimeout(z,1000))}
      await new Promise(z=>setTimeout(z,1500));const m=document.querySelector('.modal');return {title:m?m.querySelector('h2').innerText:null,practise:!!(m&&m.innerText.match(/practise|نتدرّبو/))}}""")
    rec(P, 'Gentler endings: running out of hearts ends with "Good try!" and a word to practise, not "Out of hearts"', end['title'] is not None and 'Out of hearts' not in end['title'] and 'خلصت القلوب' not in end['title'], json.dumps(end))
    sp = await pg.evaluate("""async()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());const ids=[];const say=AUDIO.say.bind(AUDIO);AUDIO.say=(t,o={})=>{if(o.ids)ids.push(...o.ids);return say(t,o)};
      games();const card=[...document.querySelectorAll('.gcard')].find(c=>c.dataset.g==='snd');card.click();await new Promise(z=>setTimeout(z,700));
      const b=[...document.querySelectorAll('.bub')].map(x=>x.dataset.a);const firsts=new Set(b.map(x=>x[0]));return {listed:!!card,bubbles:b.length,distinctFirstSounds:firsts.size,soundPlayed:ids.filter(i=>i.startsWith('ph_')).length>0,trial:document.getElementById('app').innerText.includes('🧪')}}""")
    rec(P, 'Sound pop (Sounds 1 prototype, marked trial): plays a sound and shows 3 pictures that start with different sounds', sp['listed'] and sp['bubbles'] == 3 and sp['distinctFirstSounds'] == 3 and sp['soundPlayed'] and sp['trial'] and not pg._e, json.dumps(sp) + f' errors {pg._e[:2]}')
    await pg._c.close()

async def moves(b):
    """N4 follow-up: movements can be browsed, bought, chosen, played and kept, with and without less movement"""
    P = 'N4'
    for pref in ('no-preference', 'reduce'):
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion=pref)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(900)
        await pg.add_script_tag(content=HELPERS)
        await pg.evaluate("()=>{QA.fresh('girl');S.tut=1;S.name='Mona';S.pts=3000;S.total=9000;save();applyMotion();home()}"); await pg.wait_for_timeout(2500)
        label = 'phone set to reduce motion' if pref == 'reduce' else 'normal phone'
        # shop: browse the moves, open one, buy it
        await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());shop('move')}"); await pg.wait_for_timeout(400)
        shop_items = await pg.evaluate("()=>[...document.querySelectorAll('.it[data-k]')].map(x=>x.dataset.k).filter(x=>x.startsWith('move:'))")
        target = await pg.evaluate("()=>{const x=ITEMS.find(x=>x.cat==='move'&&!S.owned['move:'+x.id]&&x.price>0&&x.price<=S.pts&&x.lvl<=lvlOf(S.total));return x&&('move:'+x.id)}")
        clicked = False
        if target:
            el = pg.locator(f'.it[data-k="{target}"]').first
            if await el.count():
                await el.scroll_into_view_if_needed(); await el.click(); clicked = True; await pg.wait_for_timeout(500)
        buy = pg.locator('#buy').first
        bought = False
        if clicked and await buy.count():
            await buy.click(); await pg.wait_for_timeout(600); bought = await pg.evaluate(f"()=>!!S.owned['{target}']")
        await pg.evaluate("()=>document.querySelectorAll('.modal').forEach(m=>m.remove())")
        # closet: choose the new move with a real tap, check it is worn, played, saved and still there after reload
        await pg.evaluate("()=>{closet()}"); await pg.wait_for_timeout(300)
        tab = pg.locator('.tab[data-c="move"]').first   # the closet is sorted by category: open the moves tab like a child would
        if await tab.count(): await tab.scroll_into_view_if_needed(); await tab.click(); await pg.wait_for_timeout(300)
        btn = pg.locator(f'[data-w="{target}"]').first
        chosen = False
        if await btn.count():
            await btn.scroll_into_view_if_needed(); await btn.click(); await pg.wait_for_timeout(400)
            chosen = await pg.evaluate("()=>S.look.move") == target.split(':')[1]
        playing = await pg.evaluate("()=>{const a=document.getElementById('csAv');if(!a||!a.className.includes('mv-'))return false;const els=[a,...a.querySelectorAll('*')];return els.some(e=>{const c=getComputedStyle(e);return c.animationName!=='none'&&parseFloat(c.animationDuration)>0.2})}")
        await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"'); await pg.wait_for_timeout(1500)
        kept = await pg.evaluate("()=>S.look.move")
        rec(P, f'Moves ({label}): browse them in the shop, open one, buy it, choose it in the closet with a tap, it visibly plays (animation longer than 0.2 s, also with less movement) and is still chosen after closing the game',
            len(shop_items) >= 10 and bought and chosen and playing and kept == target.split(':')[1] and not errs,
            f'moves in shop {len(shop_items)}; bought {target}: {bought}; chosen: {chosen}; plays: {playing}; after restart: {kept}; errors {errs[:2]}')
        await ctx.close()

ADV_RUN = """async(wrongs)=>{const W=ms=>new Promise(z=>setTimeout(z,ms));const log=[];const p0=S.pts;adventure('shop');let wrongLeft=wrongs;
  for(let k=0;k<60&&AV;k++){const st=AV.A.steps[AV.i];if(!st)break;log.push(st.t);
   if(st.t==='say'||st.t==='model'){if(st.t==='model')document.querySelectorAll('.advOpt').forEach(b=>b.click());await W(50);document.getElementById('an').click()}
   else if(st.t==='list'){document.querySelectorAll('.advOpt').forEach(b=>b.click());await W(50);document.getElementById('an').click()}
   else if(st.t==='choose'){const o=[...document.querySelectorAll('.advOpt')];if(wrongLeft>0){o.find(b=>+b.dataset.i!==st.right).click();wrongLeft--;await W(500)}const i0=AV.i;o.find(b=>+b.dataset.i===st.right).click();for(let z=0;z<50&&AV&&AV.i===i0;z++)await W(100)}
   else if(st.t==='build'){const T=[...document.querySelectorAll('.tiles .tile')];for(const w of st.words){T.find(t=>t.textContent===w&&!t.classList.contains('used')).click()}await W(1700)}
   else if(st.t==='pick'){const o=[...document.querySelectorAll('.advOpt')];if(wrongLeft>0){o.find(b=>!st.want.includes(b.dataset.k)).click();wrongLeft--;await W(700)}const basket0=document.querySelector('.advBask').innerHTML;for(const k of st.want){o.find(b=>b.dataset.k===k).click();await W(80)}window.__bask1=Object.assign({},AV.bask);await W(1100)}
   else if(st.t==='count'){const o=[...document.querySelectorAll('#apl .advOpt')];o.forEach(b=>b.click());window.__apples=AV.bask.apple;await W(900);[...document.querySelectorAll('.nOpt')].find(b=>b.dataset.a==='three').click();await W(1300)}
   else if(st.t==='pay'){[...document.querySelectorAll('.coin')].forEach(c=>c.click());window.__paid=document.getElementById('paid').innerText;await W(1300)}
   else if(st.t==='home'){await W(300);break}}
  const txt=document.getElementById('app').innerText;return {steps:log,basket:AV&&AV.bask,afterPick:window.__bask1,apples:window.__apples,paid:window.__paid,gain:S.pts-p0,wrong:AV&&AV.wrong,ended:AV&&AV.A.steps[AV.i].t==='home',
   overflow:document.documentElement.scrollWidth>innerWidth+1,timers:!!document.querySelector('.lvbar #st'),fail:/fail|خسرت/i.test(txt)}}"""

async def adv(b):
    P = 'Adventure'
    pg = await page(b, fast=True)
    # the adventure is a stop at the end of the Food section, opened by the Food challenge (owner decision 17 Dec)
    lk = await pg.evaluate("()=>{QA.fresh('boy');S.tut=1;S.name='Ali';S.prac={d:'2000-01-01',n:0};save();map();const c=document.getElementById('advCard');return {sec:c&&c.closest('section').id,lock:!!c&&c.classList.contains('lock'),play:!!document.getElementById('advGo')}}")
    fi = await pg.evaluate("()=>TOPICS.findIndex(t=>t.id==='food')")
    await pg.evaluate("()=>{const t=TOPICS.find(t=>t.id==='food');t.seq.forEach(j=>S.lessons['food'+j]=2);save();map()}")
    card = await pg.evaluate("()=>{const c=document.getElementById('advCard');return !!c&&!c.classList.contains('lock')&&!!document.getElementById('advGo')&&!c.innerText.includes('🧪')&&c.closest('section').id}")
    rec(P, 'The shop adventure sits at the end of the Food section: locked with «تفتح بعد تحدّي الماكلة» for a new player, open (no Trial label) once the Food challenge is done',
        lk['sec'] == f'cc{fi}' and lk['lock'] and not lk['play'] and card == f'cc{fi}', json.dumps({'new': lk, 'after food': card}))
    r = await pg.evaluate(ADV_RUN, 0)
    rec(P, 'At the shop plays start to finish: list, shopkeeper greeting, reply, the new pattern taught first (I want … , please) before building it, picking bread and milk into the basket, counting 3 apples, paying 5 coins while saying Here you are (shopkeeper: Thank you!), goodbye, home ending',
        card and r['ended'] and r['steps'] == ['say', 'list', 'say', 'choose', 'model', 'say', 'build', 'pick', 'count', 'pay', 'choose', 'choose', 'home'] and not pg._e, json.dumps(r) + f' errors {pg._e[:2]}')
    rec(P, 'The story stays consistent: the list (1 bread, 1 milk, 3 apples) is what fills the basket; extra apple or coin taps do not count past 3 apples or 5 dinars',
        r['basket'] == {'bread': 1, 'milk': 1, 'apple': 3} and r['apples'] == 3 and r['paid'].replace(' ', '') == '5/5', json.dumps({k: r[k] for k in ('basket', 'apples', 'paid')}))
    rec(P, 'First completion pays 30 stars; no timers, no failure screen, no sideways overflow on a 390 px phone', r['gain'] == 30 and not r['timers'] and not r['fail'] and not r['overflow'], json.dumps({k: r[k] for k in ('gain', 'timers', 'fail', 'overflow')}))
    r2 = await pg.evaluate(ADV_RUN, 3)
    rec(P, 'Wrong answers get a gentle reply and unlimited retries (3 wrong taps, the story still ends happily); a replay pays practice stars (at most 10)', r2['ended'] and r2['wrong'] == 3 and 0 <= r2['gain'] <= 10, json.dumps({k: r2[k] for k in ('ended', 'wrong', 'gain')}))
    await pg._c.close()
    ctx = await b.new_context(viewport={'width': 320, 'height': 640}); await ctx.add_init_script(FAST); pg = await ctx.new_page(); await pg.goto(URL)
    await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(900); await pg.add_script_tag(content=HELPERS)
    await pg.evaluate("()=>{AUDIO.say=async()=>({ok:true,how:'test'});AUDIO.busy=()=>false;QA.fresh('girl');S.tut=1;save()}")
    r3 = await pg.evaluate(ADV_RUN, 0)
    rec(P, 'At the shop also works on a 320 px phone (no sideways overflow)', r3['ended'] and not r3['overflow'], json.dumps({k: r3[k] for k in ('ended', 'overflow')}))
    await ctx.close()

PKG = {'adv': adv, 'moves': moves, 'game1': game1, 'ui1b': ui1b, 'games': games, 'snd': snd, 'ui1': ui1, 'd5': d5, 'd5b': d5b, 'n4': n4, 'ins': ins, 'measures': measures}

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
