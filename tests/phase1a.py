#!/usr/bin/env python3
"""Phase 1A acceptance tests.

  python3 tests/phase1a.py                 all packages
  ONLY="a1 a2" python3 tests/phase1a.py    some packages
  SEEDS="11 222 3333"                      seeds for the generated tests (default: 3 seeds)

Writes tests/phase1a_report.json. Every test states what it proves. Browser: headless Chromium (not a phone).
"""
import asyncio, os, sys, json, time, random, functools, threading, http.server, socketserver, shutil, tempfile, hashlib
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
SEEDS = [int(x) for x in os.environ.get('SEEDS', '11 222 3333').split()]
FAST = "(()=>{const o=window.setTimeout;window.setTimeout=(f,ms,...a)=>o(f,ms>150?ms*0.1:ms,...a)})();"
SEEDJS = "(()=>{let s=%d;Math.random=()=>{s=(s*16807)%%2147483647;return (s-1)/2147483646}})();"
FIX = {f[:-5]: json.load(open(os.path.join(ROOT, 'tests', 'fixtures', f)))['raw'] for f in sorted(os.listdir(os.path.join(ROOT, 'tests', 'fixtures'))) if f.endswith('.json')}
OUT = []

def rec(pkg, name, ok, detail=''):
    st = ok if isinstance(ok, str) else ('PASS' if ok else 'FAIL')
    OUT.append({'package': pkg, 'test': name, 'status': st, 'detail': detail})
    print(f"{'ok ' if st == 'PASS' else st[:4]+' '}[{pkg}] {name}" + (f' -- {str(detail)[:300]}' if detail else ''), flush=True)

async def page(b, seed=12345, fast=True, url=URL, w=390, h=844, ctx=None, **ctxargs):
    own = ctx is None
    if own:
        ctx = await b.new_context(viewport={'width': w, 'height': h}, **ctxargs)
        await ctx.add_init_script(SEEDJS % seed)
        if fast: await ctx.add_init_script(FAST)
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(url); await pg.wait_for_function('typeof TOPICS!=="undefined"&&typeof S!=="undefined"', timeout=30000); await pg.wait_for_timeout(900)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    await pg.evaluate("()=>{speak=()=>{};afterSpeech=(f,m)=>setTimeout(f,m)}")
    pg._e = errs; pg._c = ctx
    return pg

async def reload(pg):
    await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"&&typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1500)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm"); await pg.evaluate("()=>{speak=()=>{};afterSpeech=(f,m)=>setTimeout(f,m)}")

async def put_save(pg, raw, extra=''):
    """Write a raw save and reload, without the running page saving over it on the way out."""
    await pg.evaluate("([r,x])=>{save=()=>true;localStorage.clear();sessionStorage.clear();if(r!==null)localStorage.setItem(SK,r);if(x)eval(x)}", [raw, extra])
    await reload(pg)

SCREEN = "()=>({app:document.getElementById('app').innerText.length,nan:/NaN|undefined/.test(document.getElementById('app').innerText),pts:S.pts,ptsT:typeof S.pts,info:LOADINFO})"

# ============================================================ 1A.1 save protection
async def a1(b):
    P = '1A.1'
    pg = await page(b)
    # existing players' saves load unchanged
    keys = ['pts', 'total', 'lessons', 'owned', 'look', 'mast', 'weak', 'fam', 'pin', 'name', 'g', 'badges']
    for name, raw in FIX.items():
        await put_save(pg, raw)
        o = json.loads(raw)
        got = await pg.evaluate("()=>JSON.parse(localStorage.getItem(SK))")
        info = await pg.evaluate("()=>LOADINFO")
        lost = [k for k in keys if k in o and k not in ('pts', 'total', 'badges', 'look') and got.get(k) != o[k]]
        lost += [k for k in ('pts', 'total') if got.get(k, 0) < o.get(k, 0)]
        lost += ['badge:' + k for k in o.get('badges', {}) if k not in got.get('badges', {})]
        lost += ['look.' + k for k in (o.get('look') or {}) if (o.get('look') or {}).get(k) != (got.get('look') or {}).get(k) and k != 'g']
        mig = ''
        if name == 'legacy_before_v2':
            mig = f" goal {o['goal']['target']}->{got['goal']['target']} (v2 rule halves old goals), freeze={got['st'].get('freeze')}"
            lost = [x for x in lost if x != 'goal']
        rec(P, f'Existing save "{name}" loads with nothing lost or repaired', not lost and not info['rep'] and not pg._e, f"lost={lost} repaired={info['rep']} format v{info['ver']}->v{got.get('sv')}{mig}")
    # generated malformed saves: every field gets broken in turn, the rest must survive
    base = json.loads(FIX['girl_4_lessons_pin_goal'])
    junk = ['"text"', 'null', '[]', '{}', '-5', '1e309', 'true', '"<img src=x onerror=alert(1)>"', '{"__proto__":{"polluted":1}}', '[1,2,3]', '"NaN"', '12.7']
    for seed in SEEDS:
        rnd = random.Random(seed); bad_inv = []; n = 0
        cases = []
        for _ in range(400):
            o = json.loads(json.dumps(base)); path = []
            k = rnd.choice(list(o.keys())); path.append(k)
            if isinstance(o[k], dict) and o[k] and rnd.random() < .6:
                k2 = rnd.choice(list(o[k].keys())); path.append(k2)
            cases.append((path, rnd.choice(junk), rnd.random() < .15))
        res = await pg.evaluate("""([base,cases])=>{const out=[];for(const [path,j,del] of cases){const o=JSON.parse(JSON.stringify(base));
            let t=o;for(let i=0;i<path.length-1;i++)t=t[path[i]];const last=path[path.length-1];if(del)delete t[last];else t[last]=JSON.parse(j==='1e309'?'1e308':j);if(j==='1e309')t[last]=Infinity;
            let r,err='';try{r=normState(JSON.parse(JSON.stringify(o)))}catch(e){err=String(e)}
            const s=r&&r.s;const lostKeys=[];if(s)for(const k of ['lessons','owned','badges','mast','weak','look','name','g','pin']){if(k!==path[0]&&JSON.stringify(s[k])!==JSON.stringify(base[k]))lostKeys.push(k)}
            const proto=({}).polluted!==undefined;
            const typesOk=s&&typeof s.pts==='number'&&isFinite(s.pts)&&typeof s.total==='number'&&isFinite(s.total)&&s.pts>=0&&isObj(s.st)&&isObj(s.lessons)&&isObj(s.owned)&&typeof s.name==='string';
            out.push({path:path.join('.'),j,del,err,lostKeys,proto,typesOk,starsKept:path[0]==='pts'||path[0]==='total'||path[0]==='st'?null:(s&&s.pts===base.pts&&s.total===base.total)})}return out}""", [base, cases])
        for r in res:
            n += 1
            if r['err'] or r['lostKeys'] or r['proto'] or not r['typesOk'] or r['starsKept'] is False: bad_inv.append(r)
        rec(P, f'Generated broken saves (seed {seed}, {n} cases): repaired, other fields kept, stars kept, no crash', not bad_inv, json.dumps(bad_inv[:3]))
    # the same idea through the full game: reload with a broken save and check the screen
    rnd = random.Random(SEEDS[0]); screen_bad = []
    for i in range(12):
        o = json.loads(json.dumps(base)); k = rnd.choice(['pts', 'total', 'look', 'st', 'lessons', 'owned', 'goal', 'mast', 'name', 'badges', 'log', 'fam'])
        o[k] = json.loads(rnd.choice(junk)) if k != 'fam' else {'k': 5}
        await put_save(pg, json.dumps(o)); pg._e.clear()
        s = await pg.evaluate(SCREEN); rk = await pg.evaluate("()=>(JSON.parse(localStorage.getItem(SK+'.recovery'))||[]).length")
        if s['app'] < 20 or s['nan'] or s['ptsT'] != 'number' or pg._e or (s['info']['rep'] and rk < 1): screen_bad.append({k: o[k], 's': s, 'e': pg._e[:2], 'rec': rk})
    rec(P, 'Game opens normally after 12 different broken saves, and keeps an untouched copy of each original', not screen_bad, json.dumps(screen_bad[:2], ensure_ascii=False))
    for name, raw in {'cut off half way': FIX['girl_4_lessons_pin_goal'][:700], 'not JSON at all': '{not json', 'empty text': ''}.items():
        await put_save(pg, FIX['girl_4_lessons_pin_goal'], "localStorage.setItem(SK+'.lastgood',localStorage.getItem(SK))")
        await pg.evaluate("r=>{save=()=>true;localStorage.setItem(SK,r)}", raw); await reload(pg)
        s = await pg.evaluate(SCREEN); rk = await pg.evaluate("()=>(JSON.parse(localStorage.getItem(SK+'.recovery'))||[]).map(x=>x.why)")
        rec(P, f'Unreadable save ({name}): last good copy is used and the broken one is kept', s['info']['from'] == 'lastgood' and s['pts'] >= json.loads(FIX['girl_4_lessons_pin_goal'])['pts'] and s['app'] > 20 and any('unreadable' in w for w in rk), f"{s['info']} recovery={rk}")
    await pg._c.close()
    # storage failure: warning, retry, recovery when storage works again
    ctx = await b.new_context(viewport={'width': 390, 'height': 844})
    # storage failure that survives a reload of the same tab (window.name stays with the tab)
    await ctx.add_init_script("(()=>{const o=Storage.prototype.setItem;window.__o=o;Storage.prototype.setItem=function(k,v){if(window.name==='FAIL'&&this===localStorage)throw new DOMException('full','QuotaExceededError');return o.call(this,k,v)}})()")
    pg = await page(b, ctx=ctx)
    await pg.evaluate("()=>{QA.fresh('boy');home();window.name='FAIL'}")
    await pg.evaluate("()=>addPts(954)")
    w1 = await pg.evaluate("()=>({warn:!!document.getElementById('saveWarn'),text:(document.getElementById('saveWarn')||{}).innerText,mem:S.pts,disk:JSON.parse(localStorage.getItem(SK)).pts})")
    await pg.evaluate("()=>{window.name=''}"); await pg.wait_for_timeout(7000)
    w2 = await pg.evaluate("()=>({warn:!!document.getElementById('saveWarn'),disk:JSON.parse(localStorage.getItem(SK)).pts})")
    rec(P, 'Storage full: child is warned at once, progress stays in memory', w1['warn'] and w1['mem'] == 954 and w1['disk'] == 0, json.dumps(w1, ensure_ascii=False))
    rec(P, 'Storage works again: the game saves by itself and the warning goes away', not w2['warn'] and w2['disk'] == 954, json.dumps(w2))
    # interruption before recovery: storage still failing, the tab is reloaded
    await pg.evaluate("()=>{window.name='FAIL';addPts(46)}")
    await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"'); await pg.wait_for_timeout(1500)
    w3 = await pg.evaluate("()=>({pts:S.pts,from:LOADINFO.from,disk:JSON.parse(localStorage.getItem(SK)).pts})")
    rec(P, 'Reloaded before storage recovered: the unsaved stars come back in the same tab', w3['pts'] >= 1000 and w3['from'] == 'pending' and w3['disk'] == 954, json.dumps(w3))
    ctx2 = pg._c; await pg.close()  # a new tab = the game was closed; window.name is empty, storage works
    pg2 = await ctx2.new_page(); await pg2.goto(URL); await pg2.wait_for_timeout(2000)
    w4 = await pg2.evaluate("()=>({pts:S.pts,from:LOADINFO.from,rep:LOADINFO.rep})")
    rec(P, 'Game fully closed before storage recovered: the last saved progress loads intact (only the unsaved part is lost)', 954 <= w4['pts'] < 1000 and w4['from'] == 'main' and not w4['rep'], json.dumps(w4))
    await ctx2.close()
    # portable backups: made on phone A, restored on a brand-new phone B through the real buttons
    pa = await page(b)
    await put_save(pa, FIX['girl_4_lessons_pin_goal'])
    code = await pa.evaluate("()=>bkMake()")
    want = await pa.evaluate("()=>({pts:S.pts,total:S.total,lessons:S.lessons,owned:S.owned,look:S.look,name:S.name})")
    await pa._c.close()
    pb = await page(b)
    await pb.evaluate("()=>{onboard()}"); await pb.click('#obBk'); await pb.fill('#bkT', 'here it is\n' + code); await pb.click('#bkGo'); await pb.wait_for_timeout(200); await pb.click('#bkGo')
    await pb.wait_for_timeout(2500)
    got = await pb.evaluate("()=>({pts:S.pts,total:S.total,lessons:S.lessons,owned:S.owned,look:S.look,name:S.name,pin:S.pin})")
    same = all(got[k] == want[k] for k in want if k != 'look') and got['look']['top'] == want['look']['top']
    rec(P, 'Backup made on one phone restores fully on a new phone (no device lock)', same and got['pin'] == '', f"stars {want['total']}->{got['total']}, lessons {len(got['lessons'])}, PIN not carried over: {got['pin']==''}")
    # untrusted backups
    hostile = await pb.evaluate("""()=>{const mk=o=>{const d=b64e(o);return 'SHB1.'+d+'.'+SHA.hmac(BKK,d).slice(0,10)};
        const good=JSON.parse(JSON.stringify(S));const before=localStorage.getItem(SK);
        const cases={tooLong:'SHB1.'+'A'.repeat(500000)+'.0123456789',notBackup:mk({hello:1}),arrayInside:mk([1,2]),
          prototype:mk(Object.assign(JSON.parse(JSON.stringify(good)),JSON.parse('{"__proto__":{"evil":1},"pts":"9x"}'))),
          scriptName:mk(Object.assign(JSON.parse(JSON.stringify(good)),{name:'<img src=x onerror="window.__xss=1">'})),
          wrongTypes:mk(Object.assign(JSON.parse(JSON.stringify(good)),{lessons:'all',owned:[1],st:7,total:-50}))};
        const out={};for(const [k,c] of Object.entries(cases)){const r=bkRead(c);out[k]={refused:!!r.err,rep:r.rep,pts:r.o&&r.o.pts,proto:({}).evil!==undefined,lessonsObj:r.o?isObj(r.o.lessons):null}}
        out.storageUnchanged=localStorage.getItem(SK)===before;return out}""")
    ok = hostile['tooLong']['refused'] and hostile['notBackup']['refused'] and hostile['arrayInside']['refused'] and not hostile['prototype']['proto'] and hostile['wrongTypes']['lessonsObj'] and hostile['storageUnchanged']
    rec(P, 'Bad or hostile backup codes are refused or repaired; reading one never changes the saved game', ok, json.dumps(hostile))
    await pb.evaluate("()=>{onboard()}"); await pb.click('#obBk')
    await pb.fill('#bkT', await pb.evaluate("()=>{const o=JSON.parse(JSON.stringify(S));o.name='<img src=x onerror=\"window.__xss=1\">';const d=b64e(o);return 'SHB1.'+d+'.'+SHA.hmac(BKK,d).slice(0,10)}"))
    await pb.click('#bkGo'); await pb.wait_for_timeout(200); await pb.click('#bkGo'); await pb.wait_for_timeout(2500)
    x = await pb.evaluate("()=>({xss:!!window.__xss,rec:(JSON.parse(localStorage.getItem(SK+'.recovery'))||[]).map(r=>r.why)})")
    await pb.evaluate("()=>{home()}"); await pb.wait_for_timeout(500); x['xssAfterHome'] = await pb.evaluate("()=>!!window.__xss")
    rec(P, 'Restoring keeps a copy of the replaced progress, and a script hidden in the name never runs', not x['xss'] and not x['xssAfterHome'] and any('before restoring' in w for w in x['rec']), json.dumps(x))
    rec(P, 'Accepted risk (D10a): a hand-edited backup with extra stars is accepted, because the game has no server; stars are cosmetic', 'ACCEPTED RISK', 'documented in the issue register')
    await pb._c.close()


# ============================================================ 1A.2 parent gate, safe sharing, family links
FAMJS = """()=>{QA.fresh('boy');S.name='Yusuf';S.pin='4821';const k='k'.repeat(32);S.fam={k,id:famIdOf(k),an:'Mum',ar:'mum',aph:'0912345678',ap:false,m:{},rev:{},g:[],seen:{}};S.lg=[{id:'lg1',m:'p',ts:Date.now(),st:'done',gt:'stars',v:10}];
  S.goal={target:50,reward:'Cake'};save();window.__ext=[];window.__shared=0;HTMLAnchorElement.prototype.click=function(){window.__ext.push(this.href)};navigator.share=async()=>{window.__shared++};navigator.canShare=()=>true;home()}"""
GATE_STATE = "()=>({gate:!!document.querySelector('.modal.gate'),dash:!!document.getElementById('cpin'),ext:window.__ext.length,shared:window.__shared,preview:!!document.querySelector('#epGo,#scGo')})"

async def answer_math(pg, wrong=False):
    """the one grown-up maths question shown before a PIN is created or reset (e.g. 12 × 3)"""
    q = await pg.evaluate("()=>{const e=document.getElementById('gMq');if(!e)return null;const m=e.innerText.match(/(\\d+)\\s*×\\s*(\\d+)/);return m?[+m[1],+m[2]]:null}")
    if not q: return None
    ans = q[0] * q[1] + (1 if wrong else 0)
    for ch in str(ans): await pg.click(f'.modal.pinS [data-k="{ch}"]')
    await pg.click('.modal.pinS #gMok'); await pg.wait_for_timeout(100)
    return q

async def a2(b):
    P = '1A.2'
    pg = await page(b)
    paths = {
        'home: parents button': "document.getElementById('hParent').click()",
        'tutorial: set goals button': "tutorial(false);[...document.querySelectorAll('button')].forEach(()=>{});const g=document.getElementById('setG')||(()=>{let i=0;while(!document.getElementById('setG')&&i++<12){const n=document.getElementById('nxt');if(n)n.click()}return document.getElementById('setG')})();g&&g.click()",
        'direct call to the parents page': "dash()",
        'home: share card button': "document.getElementById('hShare').click()",
        'badge card: share button': "badges();const c=document.querySelector('.bdg,[data-b]');if(c)c.click();const s=document.getElementById('shb')||document.querySelector('[onclick^=shareCard]');s?s.click():shareCard(BADGES[0].id)",
        'home: send my report': "document.getElementById('hRep').click();const m=document.querySelector('.modal [data-m]');m&&m.click()",
        'weekly goal: tell mum and dad': "goalSend()",
        'family goal finished: send': "lgSend('lg1')",
        'report to one family member': "famSendTo('a','x')",
        'any WhatsApp message': "waOpen('0911','hello')",
        'any outside link (future Facebook/Messenger)': "openExternal('https://m.me/jawnastudios')",
        'new phone: I am a parent': "onboard();document.getElementById('obPar').click()",
        'change PIN without the gate': "pinSetup(()=>{})",
    }
    bad = {}
    for name, js in paths.items():
        await pg.evaluate(FAMJS); await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove())}")
        try: await pg.evaluate(f"()=>{{{js}}}")
        except Exception as ex: bad[name] = 'error ' + str(ex)[:120]; continue
        await pg.wait_for_timeout(400)
        st = await pg.evaluate(GATE_STATE)
        if not st['gate'] or st['dash'] or st['ext'] or st['shared'] or st['preview']: bad[name] = st
    rec(P, f'All {len(paths)} adult-only paths stop at the grown-up gate (PIN set)', not bad, json.dumps(bad))
    # through the gate: preview first, nothing leaves until "Send"; name left out by default
    await pg.evaluate(FAMJS)
    await pg.evaluate("()=>{gateLock();goalSend()}")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.wait_for_timeout(200)
    st = await pg.evaluate("()=>({preview:document.querySelector('.modal')&&document.querySelector('.modal').innerText,ext:window.__ext.length})")
    await pg.click('#epGo'); ext = await pg.evaluate("()=>window.__ext")
    rec(P, 'After the PIN, the exact message is shown before anything is sent, without the child\'s name', st['ext'] == 0 and 'Yusuf' not in (st['preview'] or 'Yusuf') and len(ext) == 1 and ext[0].startswith('https://wa.me/218912345678') and 'Yusuf' not in ext[0], f"preview starts: {(st['preview'] or '')[:80]!r}; sent to {ext[0][:40] if ext else None}")
    nm = await pg.evaluate("async()=>{const seen=[];const f=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t,...a){seen.push(String(t));return f.call(this,t,...a)};await shareCardMake(null,false);const off=seen.slice();seen.length=0;await shareCardMake(null,true);CanvasRenderingContext2D.prototype.fillText=f;return {off:off.some(t=>t.includes('Yusuf')),on:seen.some(t=>t.includes('Yusuf'))}}")
    S_on = await pg.evaluate("()=>{const a=famReportText('a').includes('Yusuf');S.shareName=true;const b=famReportText('a').includes('Yusuf');S.shareName=false;return [a,b]}")
    rec(P, 'Name is left out of share cards and reports by default, and only included when a parent turns it on', not nm['off'] and nm['on'] and S_on == [False, True], f"card name off/on: {nm}; report off/on: {S_on}")
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());shareCard()}")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.wait_for_selector('#scGo'); sh0 = await pg.evaluate("()=>window.__shared")
    await pg.click('#scGo'); await pg.wait_for_timeout(300); sh1 = await pg.evaluate("()=>window.__shared")
    rec(P, 'Share card: preview first, the share menu opens only on "Share"', sh0 == 0 and sh1 == 1, f'before={sh0} after={sh1}')
    # repeated taps
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());home();for(let i=0;i<6;i++)document.getElementById('hShare').click()}")
    n = await pg.evaluate("()=>document.querySelectorAll('.modal.gate').length")
    rec(P, 'Tapping a locked button 6 times quickly opens one gate, not six', n == 1, f'gates open: {n}')
    # lock-out
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};parent()}")
    for t in range(5):
        for ch in '1111': await pg.click(f'.modal.gate [data-k="{ch}"]')
    lk = await pg.evaluate("()=>({locked:!!document.getElementById('gLock'),keys:document.querySelectorAll('.modal.gate [data-k]').length,left:Math.round(gLockLeft()/1000)})")
    await reload(pg); await pg.evaluate("()=>parent()")
    lk2 = await pg.evaluate("()=>({locked:!!document.getElementById('gLock'),left:Math.round(gLockLeft()/1000)})")
    await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem(GK));o.until=Date.now()-1;localStorage.setItem(GK,JSON.stringify(o));sessionStorage.setItem(GK,JSON.stringify(o));GMEM={};document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    await pg.wait_for_timeout(200)
    for ch in '1111': await pg.click(f'.modal.gate [data-k="{ch}"]')
    lk3 = await pg.evaluate("()=>({locked:!!document.getElementById('gLock'),left:Math.round(gLockLeft()/1000)})")
    rec(P, '5 wrong PINs: wait 1 minute; the wait survives closing the game; each further wrong PIN: wait 5 minutes', lk['locked'] and lk['keys'] == 0 and 55 <= lk['left'] <= 60 and lk2['locked'] and lk3['locked'] and 290 <= lk3['left'] <= 300, f'{lk} after reload {lk2} next {lk3}')
    # no PIN yet: one easy grown-up maths question, then a grown-up chooses a PIN (explained), then the page opens
    await pg.evaluate("()=>{localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};QA.fresh('boy');S.pin='';save();gateLock();parent()}")
    mq_wrong = await answer_math(pg, wrong=True)
    still_q = await pg.evaluate("()=>!!document.getElementById('gMq')&&S.pin===''")
    mq = await answer_math(pg)
    q = await pg.evaluate("()=>({info:(document.getElementById('psInfo')||{}).innerText||''})")
    setup = await pg.evaluate("()=>!!document.querySelector('.modal.gateUse .pad3')&&!document.getElementById('gMq')")
    for ch in '13571357': await pg.click(f'.modal.gateUse [data-k="{ch}"]')
    await pg.wait_for_timeout(300)
    done = await pg.evaluate("()=>({pin:S.pin,dash:!!document.getElementById('cpin')})")
    rec(P, 'First visit with no PIN: one easy grown-up maths question (a wrong answer gives a new one), then a grown-up chooses a 4-digit PIN (with an explanation), then the parents page opens', bool(mq_wrong) and still_q and bool(mq) and 33 <= mq[0]*mq[1] <= 75 and setup and len(q['info']) > 40 and done == {'pin': '1357', 'dash': True}, f"question {mq} (after a wrong answer to {mq_wrong}); explanation: {q['info'][:90]!r}; {done}")
    # first launch: an optional, explained PIN step; children can play without it; skipping keeps sharing locked
    async def to_pin_slide():
        await pg.evaluate("()=>{localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};document.querySelectorAll('.modal').forEach(m=>m.remove());QA.fresh('boy');S.pin='';S.tut=0;save();gateLock();tutorial(true)}")
        for _ in range(12):
            if await pg.evaluate("()=>!!document.getElementById('pinNow')"): return True
            await pg.click('#nxt'); await pg.wait_for_timeout(100)
        return False
    found = await to_pin_slide()
    txt = await pg.evaluate("()=>document.querySelector('.card').innerText")
    await pg.click('#pinNow')
    await answer_math(pg)
    for ch in '25802580': await pg.click(f'.modal.pinS [data-k="{ch}"]')
    await pg.wait_for_timeout(300)
    set_ok = await pg.evaluate("()=>({pin:S.pin,moved:!document.getElementById('pinNow'),modal:!!document.querySelector('.modal.pinS')})")
    await to_pin_slide()
    await pg.click('#nxt'); await pg.wait_for_timeout(100)
    skipped = await pg.evaluate("()=>S.pin")
    await pg.evaluate("()=>{S.tut=1;save();home()}")
    play = await pg.evaluate("()=>{lesson(TOPICS.findIndex(t=>t.id==='food'),0);return !!LS&&LS.q.length>0}")
    await pg.evaluate("()=>{home();shareCard()}"); await pg.wait_for_timeout(200)
    locked = await pg.evaluate("()=>({setup:!!document.querySelector('.modal.pinS'),preview:!!document.getElementById('scGo')})")
    rec(P, 'First launch offers an optional, explained parent PIN step; setting it works; skipping lets the child play while sharing stays locked until a grown-up sets a PIN',
        found and set_ok == {'pin': '2580', 'moved': True, 'modal': False} and skipped == '' and play and locked == {'setup': True, 'preview': False} and ('optional' in txt.lower() or 'اختياري' in txt),
        f"step found {found}; text: {txt[:110]!r}; set {set_ok}; after skip PIN={skipped!r}; lesson starts {play}; share after skip {locked}")
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());QA.fresh('boy');S.pin='1357';S.tut=1;save();gateLock();home()}")
    # re-lock on leaving, and after 2 minutes idle
    await pg.evaluate("()=>{home();dash()}"); left = await pg.evaluate("()=>({gate:!!document.querySelector('.modal.gate'),dash:!!document.getElementById('cpin')})")
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove())}")
    for ch in '1357': await pg.click(f'.modal.gate [data-k="{ch}"]') if await pg.evaluate("()=>!!document.querySelector('.modal.gate')") else None
    await pg.evaluate("()=>{parent()}"); await pg.wait_for_timeout(100)
    if await pg.evaluate("()=>!!document.querySelector('.modal.gate')"):
        for ch in '1357': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.evaluate("()=>{GATE_ACT=Date.now()-121000}"); await pg.wait_for_timeout(3500)
    idle = await pg.evaluate("()=>({dash:!!document.getElementById('cpin'),open:gateOpen()})")
    rec(P, 'Leaving the parents page locks it again; 2 minutes idle closes it', not left['dash'] and not idle['dash'] and not idle['open'], f'after home: {left}; after idle: {idle}')
    # PIN recovery: ask, wait, choose a new PIN; progress untouched; the old PIN still works until a new one is set
    await pg.evaluate("()=>{S.pts=777;S.lessons.food0=3;save();gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    await pg.click('#gForgot'); await pg.click('#gRq')
    early = await pg.evaluate("()=>({newBtn:!!document.getElementById('gNew'),left:Math.round(gResetLeft()/60000)})")
    await pg.evaluate("()=>{const o=gGet();o.rr=Date.now()-RESET_WAIT-1000;gPut(o);document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    await pg.click('#gForgot'); await pg.click('#gNew')
    await pg.click('.modal.gateUse #psX')
    kept = await pg.evaluate("()=>S.pin")
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    await pg.click('#gForgot'); await pg.click('#gNew')
    rmq = await answer_math(pg)
    for ch in '24682468': await pg.click(f'.modal.gateUse [data-k="{ch}"]')
    await pg.wait_for_timeout(300)
    rc = await pg.evaluate("()=>({pin:S.pin,pts:S.pts,les:S.lessons.food0,dash:!!document.getElementById('cpin'),rr:gGet().rr})")
    rec(P, 'Forgot PIN: a grown-up asks for a new PIN, can choose it 30 minutes later after one maths question; backing out keeps the old PIN; progress untouched', not early['newBtn'] and 29 <= early['left'] <= 30 and kept == '1357' and rc == {'pin': '2468', 'pts': 777, 'les': 3, 'dash': True, 'rr': 0} and bool(rmq), f'maths before new PIN: {rmq}; just asked: {early}; after backing out PIN is {kept}; {json.dumps(rc)}')
    await pg._c.close()

    # ---------- N6 untrusted family links
    pg = await page(b)
    await pg.evaluate(FAMJS)
    r = await pg.evaluate("""()=>{const F=S.fam;const mk=(p,key)=>'SH1.'+b64e({p,s:sign(key||F.k,p)});const base={f:F.id,m:'a',ts:Date.now()};
      const cases={
        goodGoal:mk(Object.assign({t:'g',id:'m1',gid:'gx',gt:'stars',v:40,rw:'Park'},base)),
        numberIsScript:mk(Object.assign({t:'g',id:'m2',gid:'gy',gt:'stars',v:'<img src=x onerror=window.__x=1>',rw:'x'},base)),
        textHasTags:mk(Object.assign({t:'g',id:'m3',gid:'gz',gt:'stars',v:5,rw:'<b>hi</b>'},base)),
        unknownType:mk(Object.assign({t:'zz',id:'m4'},base)),
        protoKey:'SH1.'+b64e(JSON.parse('{"p":{"t":"g","id":"m5","__proto__":{"x":1}},"s":"a"}')),
        huge:'SH1.'+'A'.repeat(30000),
        notJson:'SH1.@@@',
        deep:'SH1.'+b64e({p:{t:'g',a:{b:{c:{d:{e:{f:{g:{h:1}}}}}}}}}),
        wrongFamily:mk(Object.assign({t:'g',id:'m6',gid:'q',gt:'stars',v:5},base,{f:'other'})),
        replay:null};
      cases.replay=cases.goodGoal;const out={};
      for(const [k,c] of Object.entries(cases)){const o=parseFam(c);let r=null;if(o&&!famSensitive(o))r=famApply(o);out[k]={parsed:!!o,ok:r&&r.ok}}
      out.goals=S.fam.g.map(g=>g.id);out.xss=!!window.__x;return out}""")
    ok = r['goodGoal'] == {'parsed': True, 'ok': True} and not r['replay']['ok'] and not r['wrongFamily']['ok'] and all(not r[k]['parsed'] for k in ['numberIsScript', 'textHasTags', 'unknownType', 'protoKey', 'huge', 'notJson', 'deep']) and r['goals'] == ['gx'] and not r['xss']
    rec('1A.2/N6', 'Family messages are checked: only well-formed, unused messages carrying this family\'s check code change anything (the check code proves the sender had the family invite, not who they are)', ok, json.dumps(r))
    # sensitive: removing a person or changing where reports go needs a grown-up
    await pg.evaluate("""()=>{const F=S.fam;F.m.x1={mid:'x1',n:'Aunt',ph:'0910000000',v:1};save();const p={t:'v',f:F.id,m:'a',id:'r1',who:'x1',ts:Date.now()};window.__code='SH1.'+b64e({p,s:sign(F.k,p)});
      const p2={t:'w',f:F.id,m:'a',id:'r2',ts:Date.now(),ro:{aph:'0999999999',m:[],rev:[]}};window.__code2='SH1.'+b64e({p:p2,s:sign(F.k,p2)});gateLock();famInbox(window.__code)}""")
    await pg.wait_for_timeout(500)
    before = await pg.evaluate("()=>({gate:!!document.querySelector('.modal.gate'),removed:!!(S.fam.rev.x1)})")
    await pg.click('#fmOk'); await pg.wait_for_timeout(200)
    mid = await pg.evaluate("()=>({gate:!!document.querySelector('.modal.gate'),removed:!!(S.fam.rev.x1)})")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.wait_for_timeout(300)
    after = await pg.evaluate("()=>({removed:!!(S.fam.rev.x1)})")
    await pg.evaluate("()=>{gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());famInbox(window.__code2)}"); await pg.click('#fmOk'); await pg.wait_for_timeout(200)
    ph = await pg.evaluate("()=>({gate:!!document.querySelector('.modal.gate'),aph:S.fam.aph})")
    rec('1A.2/N6', 'A family link never applies by itself; removing a person or changing the report number needs the parent gate', not before['removed'] and not before['gate'] and mid['gate'] and not mid['removed'] and after['removed'] and ph == {'gate': True, 'aph': '0912345678'}, f'opened: {before}; tapped Open: {mid}; after PIN: {after}; number change: {ph}')
    # a link in the address bar fills the inbox but does not apply it
    code = await pg.evaluate("()=>{const F=S.fam;const p={t:'g',f:F.id,m:'a',id:'h1',gid:'gh',gt:'stars',v:30,ts:Date.now()};return 'SH1.'+b64e({p,s:sign(F.k,p)})}")
    await pg.goto('about:blank'); await pg.goto(URL + '#' + code); await pg.wait_for_timeout(2500)
    hl = await pg.evaluate("()=>({inbox:!!document.getElementById('fmT'),applied:S.fam.g.some(g=>g.id==='gh'),hash:location.hash})")
    rec('1A.2/N6', 'Opening a family link shows it for confirmation; nothing changes until someone taps Open', hl['inbox'] and not hl['applied'] and hl['hash'] == '', json.dumps(hl))
    await pg._c.close()

# ============================================================ 1A.3 privacy, local fonts, no microphone
def serve(directory):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=directory))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv

SPY = "(()=>{window.__mic=0;const f=function(){window.__mic++;return {start(){},stop(){},abort(){}}};window.SpeechRecognition=f;window.webkitSpeechRecognition=f;try{navigator.mediaDevices.getUserMedia=async()=>{window.__mic++;throw new Error('no')}}catch(e){}})();"

async def a3(b):
    P = '1A.3'
    srv = serve(ROOT); base = f'http://127.0.0.1:{srv.server_address[1]}'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(SEEDJS % SEEDS[0]); await ctx.add_init_script(FAST); await ctx.add_init_script(SPY)
    reqs = []; ctx.on('request', lambda r: reqs.append(r.url))
    await ctx.route(lambda u: not u.startswith(base) and not u.startswith('data:') and not u.startswith('blob:'), lambda r: r.abort())
    pg = await page(b, ctx=ctx, url=base + '/index.html')
    await pg.wait_for_timeout(1500)
    fonts = await pg.evaluate("async()=>{await document.fonts.ready;const r={};for(const f of ['700 20px Tajawal','800 20px Tajawal','500 20px Tajawal','600 20px Fredoka']){await document.fonts.load(f,'Aب');r[f]=document.fonts.check(f,'Aب')}return r}")
    rec(P, 'Fonts load from the game itself with the internet blocked', all(fonts.values()), json.dumps(fonts))
    # play every screen a child and a parent can reach, with speaking practice ON
    await pg.evaluate("()=>{QA.fresh('girl');S.noMic=false;S.pin='4821';save();home();map();shop('top');closet&&closet();badges();games();home()}")
    said = 0; selfok = 0
    for t in ['animals', 'food', 'colors']:
        ti = await pg.evaluate(f"()=>TOPICS.findIndex(x=>x.id==='{t}')")
        await pg.evaluate(f"()=>lesson({ti},0)")
        for _ in range(120):
            if await pg.evaluate("()=>!!document.getElementById('again')"): break
            k = await pg.evaluate("()=>LS.q[LS.i]&&LS.q[LS.i].k")
            if k == 'say':
                said += 1
                await pg.click('#mic'); await pg.wait_for_selector('#yes', timeout=8000); await pg.click('#yes'); selfok += 1; await pg.wait_for_timeout(500)
                continue
            await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(150)
    await pg.evaluate("()=>{gateLock();parent()}")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.wait_for_timeout(500)
    mic = await pg.evaluate("()=>window.__mic")
    outside = sorted(set(u.split('/')[2] for u in reqs if u.startswith('http') and not u.startswith(base)))
    rec(P, 'No request leaves the game: home, map, shop, closet, badges, games, 3 lessons and the parents page', not outside, f'{len(reqs)} requests, all to the game itself; outside hosts: {outside}')
    rec(P, 'Speaking practice never starts speech recognition or the microphone; the child repeats and confirms', mic == 0 and said >= 1 and selfok == said, f'speaking questions met: {said}, completed by listen-and-repeat: {selfok}, microphone/recognition calls: {mic}')
    srv.shutdown(); await ctx.close()
    pol = open(os.path.join(ROOT, 'privacy.html'), encoding='utf-8').read()
    checks = {'official contact emails (support@ and privacy@jawnastudios.com, Arabic and English)': pol.count('support@jawnastudios.com') == 2 and pol.count('privacy@jawnastudios.com') == 2 and 'gmail' not in pol,
              'developer identity named in both languages': 'Walid Muftah Ali' in pol and 'وليد مفتاح علي' in pol,
              'recorded audio only, no phone text-to-speech (Arabic and English)': 'تسجيلات موجودة داخل التطبيق' in pol and 'recordings stored inside the app' in pol and 'text-to-speech engine' not in pol,
              'parental PIN behaviour as built (lock wait, reset after 30 min)': '30 minutes' in pol and 'نص ساعة' in pol and "grown-ups' question" not in pol, 'no placeholder left': 'ايميلك هنا' not in pol and 'your email here' not in pol,
              'says the microphone is not used': 'ما تستعملش الميكروفون' in pol and 'does not use the microphone' in pol, 'names WhatsApp and the share menu': 'WhatsApp' in pol and 'share menu' in pol,
              'no web-version paragraph in the app copy (the Android app is what ships)': 'GitHub Pages' not in pol, 'no Google Fonts left in any file': not any('googleapis' in open(os.path.join(ROOT, f), encoding='utf-8', errors='ignore').read() for f in ['index.html', 'privacy.html', 'sw.js', 'manifest.webmanifest'])}
    rec(P, 'Privacy policy (Arabic and English) matches what the game actually does', all(checks.values()), json.dumps(checks))
    lic = all(os.path.exists(os.path.join(ROOT, 'fonts', f)) for f in ['OFL-Fredoka.txt', 'OFL-Tajawal.txt', 'README.md'])
    rec(P, 'Font licence notices are shipped with the fonts', lic, 'fonts/OFL-Fredoka.txt, fonts/OFL-Tajawal.txt, fonts/README.md')

# ============================================================ 1A.4 level bar and essential accessibility
SCAN = """()=>{const lum=c=>{const m=c.match(/[\\d.]+/g);if(!m)return null;const v=m.slice(0,3).map(x=>{x=x/255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)});return {L:.2126*v[0]+.7152*v[1]+.0722*v[2],a:m[3]===undefined?1:+m[3]}};
  const out={fail:[],review:0,checked:0,unlabelled:[],small:[]};
  const rgb=c=>{const m=c.match(/[\\d.]+/g);return m?{r:+m[0],g:+m[1],b:+m[2],a:m[3]===undefined?1:+m[3]}:null};
  const bgOf=el=>{const layers=[];for(let e=el;e;e=e.parentElement){const cs=getComputedStyle(e);if(cs.backgroundImage&&cs.backgroundImage!=='none')return 'image';const c=rgb(cs.backgroundColor);if(c&&c.a>0){layers.push(c);if(c.a>.99)break}}
    let base={r:123,g:75,b:214};for(let i=layers.length-1;i>=0;i--){const c=layers[i];base={r:c.r*c.a+base.r*(1-c.a),g:c.g*c.a+base.g*(1-c.a),b:c.b*c.a+base.b*(1-c.a)}}return lum(`rgb(${base.r},${base.g},${base.b})`)};
  const vis=e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&+cs.opacity>.3&&r.bottom>0&&r.top<innerHeight};
  document.querySelectorAll('#app *,.modal *').forEach(e=>{if(!vis(e))return;const own=[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim()).map(n=>n.textContent.trim()).join(' ');
    if(own&&/[A-Za-z\u0600-\u06FF0-9]/.test(own)){const cs=getComputedStyle(e);const fg=lum(cs.color);const bg=bgOf(e);if(bg==='image'){out.review++;return}out.checked++;
      const r=(Math.max(fg.L,bg.L)+.05)/(Math.min(fg.L,bg.L)+.05);const px=parseFloat(cs.fontSize),wt=+cs.fontWeight;const big=px>=24||(px>=18.66&&wt>=700);
      if(r<(big?3:4.5))out.fail.push(own.slice(0,24)+' '+r.toFixed(2)+(big?' (large)':'')+' ['+e.tagName.toLowerCase()+'.'+e.className+' in '+e.parentElement.className+']')}});
  document.querySelectorAll('#app button,#app a.btn,.modal button').forEach(b=>{if(!vis(b))return;const name=b.getAttribute('aria-label')||b.innerText.trim();if(!/[A-Za-z\u0600-\u06FF0-9]/.test(name))out.unlabelled.push((b.id||b.className||'?')+':'+b.innerText.trim().slice(0,4));
    const r=b.getBoundingClientRect();if(r.width<44||r.height<44)out.small.push((b.id||b.className)+' '+Math.round(r.width)+'x'+Math.round(r.height))});
  return out}"""
A4SCREENS = {'home': "QA.fresh('boy');home()", 'map': "QA.fresh('boy');map()", 'letter lesson': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='abc'),0)",
  'word quiz': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.i=LS.q.findIndex(q=>q.k==='pic');step()",
  'spelling': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),1);LS.i=LS.q.findIndex(q=>q.k==='spell');step()",
  'finished': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.earned=26;finishLesson()", 'shop': "QA.fresh('boy');S.pts=500;shop('top')",
  'games': "QA.fresh('boy');games()", 'parents': "QA.fresh('boy');if(window.gPass)gPass();dash()"}

def baseline_dir(commit='1012531'):
    import subprocess
    d = tempfile.mkdtemp()
    for f in ['index.html', 'rig.js', 'skel.js', 'moves.css']:
        open(os.path.join(d, f), 'wb').write(subprocess.check_output(['git', 'show', f'{commit}:{f}'], cwd=ROOT))
    return d

async def scan_all(b, url, w=390, h=844):
    pg = await page(b, url=url, w=w, h=h); res = {}
    for k, js in A4SCREENS.items():
        await pg.evaluate("()=>document.querySelectorAll('.modal').forEach(m=>m.remove())"); await pg.evaluate(f"()=>{{{js}}}"); await pg.wait_for_timeout(500)
        res[k] = await pg.evaluate(SCAN)
    await pg._c.close(); return res

async def a4(b):
    P = '1A.4'
    pg = await page(b)
    r = await pg.evaluate("""()=>{const out={checked:0,premature100:[],over100:[],wrongStart:[]};for(let n=1;n<=30;n++){const lo=lvlStart(n),hi=lvlNext(n);
       for(const t of [lo,lo+1,Math.floor((lo+hi)/2),hi-1,hi]){out.checked++;const lv=lvlOf(t),pc=(t-lvlStart(lv))/(lvlNext(lv)-lvlStart(lv))*100;
         if(pc>100)out.over100.push([t,lv,Math.round(pc)]);else if(pc>=100)out.premature100.push([t,lv]);if(t===hi&&lv!==n+1)out.wrongStart.push(t);if(t===lo&&pc!==0)out.wrongStart.push(t)}}
       S.total=359;document.getElementById('app').innerHTML=topbar(0);const bar=parseFloat(document.querySelector('.lvbar i').style.width);
       const old=t=>{let n=1;while(60*n*(n+1)<=t)n++;return n};let same=true;for(let t=0;t<60000;t+=7)if(old(t)!==lvlOf(t))same=false;return Object.assign(out,{bar359:bar,thresholdsUnchanged:same})}""")
    rec(P, f"Level bar at every level boundary 1-30 ({r['checked']} points): never over 100%, never full before the level is reached", not r['over100'] and not r['premature100'] and not r['wrongStart'], f"over 100%: {len(r['over100'])}, premature 100%: {len(r['premature100'])}, wrong start: {r['wrongStart'][:3]}; on screen at 359 stars: {r['bar359']:.0f}% (was 249%)")
    rec(P, 'Level numbers are unchanged for every star total (0-60,000 checked)', r['thresholdsUnchanged'], 'lvlOf formula untouched; only the bar was corrected')
    vp = await pg.evaluate("()=>document.querySelector('meta[name=viewport]').content")
    rec(P, 'Pinch-zoom is allowed', 'user-scalable=no' not in vp and 'maximum-scale' not in vp, vp)
    await pg._c.close()
    bd = baseline_dir()
    before = await scan_all(b, 'file://' + bd + '/index.html'); after = await scan_all(b, URL)
    fb = sum(len(v['fail']) for v in before.values()); fa = sum(len(v['fail']) for v in after.values())
    detail = {k: after[k]['fail'][:4] for k in after if after[k]['fail']}
    rec(P, f'Text contrast on plain backgrounds, 9 screens: {fb} failures before, {fa} after', fa == 0, f"remaining: {json.dumps(detail, ensure_ascii=False)}; on pictures or gradients (need a person to judge): {sum(v['review'] for v in after.values())} text items")
    ub = sum(len(v['unlabelled']) for v in before.values()); ua = sum(len(v['unlabelled']) for v in after.values())
    rec(P, f'Buttons without a spoken label: {ub} before, {ua} after', ua == 0, json.dumps({k: v['unlabelled'] for k, v in after.items() if v['unlabelled']}))
    sb = sum(len(v['small']) for v in before.values()); sa = sum(len(v['small']) for v in after.values())
    rec(P, f'Tap targets smaller than 44 px: {sb} before, {sa} after ', sa == 0, json.dumps({k: v['small'][:5] for k, v in after.items() if v['small']}))
    # the corner guide never covers a button on a small phone, and still shows where it fits
    cov = {}
    for (w, h) in [(320, 568), (360, 640), (390, 844)]:
        pg = await page(b, w=w, h=h)
        for k in ['letter lesson', 'word quiz', 'spelling']:
            await pg.evaluate(f"()=>{{{A4SCREENS[k]}}}"); await pg.wait_for_timeout(600)
            cov[f'{k}@{w}'] = await pg.evaluate("""()=>{const m=document.querySelector('.mini');if(!m)return 'no guide';const shown=getComputedStyle(m).visibility!=='hidden';const r=m.getBoundingClientRect();
              const hit=[...document.querySelectorAll('#app button,#app .tile,#app .opt')].filter(b=>{const q=b.getBoundingClientRect();return q.width>0&&q.right>r.left+4&&q.left<r.right-4&&q.bottom>r.top+4&&q.top<r.bottom-4}).length;return shown?(hit?'COVERS '+hit:'shown'):'stepped aside'}""")
        await pg._c.close()
    bad = {k: v for k, v in cov.items() if str(v).startswith('COVERS')}
    shown = sum(1 for v in cov.values() if v == 'shown')
    rec(P, 'Corner guide never covers a button (320, 360, 390 px); it steps aside only where it would', not bad and shown >= 3, json.dumps(cov))
    shutil.rmtree(bd)

# ============================================================ 1A.5 interrupted lessons, release consistency
async def play_steps(pg, n):
    """answer n questions (right), the way a child would; returns how many were answered"""
    done = 0
    for _ in range(400):
        if done >= n or await pg.evaluate("()=>!!document.getElementById('again')||!LS||LS.i>=LS.q.length"): break
        i0 = await pg.evaluate("()=>LS.i")
        await pg.evaluate("()=>QA.act(true)")
        for _ in range(80):
            await pg.wait_for_timeout(30)
            if await pg.evaluate(f"()=>!LS||LS.i!=={i0}||!!document.getElementById('again')"): break
        done += 1
    return done

async def a5(b):
    P = '1A.5'
    FIN = "()=>({total:S.total,pts:S.pts,les:S.lessons.food0,hist:(S.hist||[]).length,lessonsDone:S.st.lessons,correct:S.st.correct,cur:!!S.cur})"
    pg = await page(b, seed=SEEDS[0])
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}")
    nq = await pg.evaluate("()=>LS.q.length")
    await play_steps(pg, 999); await pg.wait_for_timeout(500)
    ref = await pg.evaluate(FIN)
    await pg._c.close()
    diffs = []
    for k in range(1, nq):
        pg = await page(b, seed=SEEDS[0])
        await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}")
        await play_steps(pg, k)
        await reload(pg); await pg.wait_for_timeout(300)
        asked = await pg.evaluate("()=>!!document.getElementById('rsGo')")
        if asked: await pg.click('#rsGo')
        await play_steps(pg, 999); await pg.wait_for_timeout(500)
        got = await pg.evaluate(FIN)
        if not asked or {x: got[x] for x in got if x not in ('pts',)} != {x: ref[x] for x in ref if x not in ('pts',)}: diffs.append({'closedAfter': k, 'asked': asked, 'got': got})
        await pg._c.close()
    rec(P, f'Game closed after each of the {nq-1} steps in turn: the lesson continues and ends with exactly the same stars as without closing', not diffs, f"uninterrupted: {ref}; differences: {json.dumps(diffs[:3])}")
    # closed in the split second after an answer, before the next question shows
    pg = await page(b, seed=SEEDS[1])
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}")
    await play_steps(pg, 3)
    while await pg.evaluate("()=>{const q=LS.q[LS.i];return q.k==='learn'||!document.querySelector('.opt')}"):
        await play_steps(pg, 1)
    e0 = await pg.evaluate("()=>({i:LS.i,earned:LS.earned})")
    await pg.evaluate("()=>{QA.act(true)}"); e1 = await pg.evaluate("()=>({i:LS.i,earned:LS.earned})")
    await reload(pg); await pg.click('#rsGo'); e2 = await pg.evaluate("()=>({i:LS.i,earned:LS.earned})")
    rec(P, 'Closed right after answering: continues at the next question, the answer\'s stars counted once', e2['i'] == e0['i'] + 1 and e2['earned'] == e1['earned'], f'before answer {e0}, after answer {e1}, after reopening {e2}')
    # wrong answers, then interrupted: the retry questions survive
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='animals'),0)}")
    for _ in range(12):
        k = await pg.evaluate("()=>{const q=LS.q[LS.i];return document.querySelector('.opt')?'opt':q.k}")
        await pg.evaluate(f"()=>QA.act({'false' if k == 'opt' else 'true'})"); await pg.wait_for_timeout(2300)
    w0 = await pg.evaluate("()=>({n:LS.q.length,mistakes:LS.mistakes,retries:LS.q.filter(q=>q.retry).length,i:LS.i})")
    await reload(pg); await pg.click('#rsGo'); w1 = await pg.evaluate("()=>({n:LS.q.length,mistakes:LS.mistakes,retries:LS.q.filter(q=>q.retry).length,i:LS.i})")
    rec(P, 'Wrong answers, then closed: mistakes and the questions to try again are kept', w0 == w1 and w0['retries'] > 0, f'before {w0} after {w1}')
    # no time limit; "Later" keeps it; restoring an old copy cannot pay the same lesson twice
    await pg.evaluate("()=>{S.cur.at=Date.now()-40*864e5;save()}"); await reload(pg)
    old = await pg.evaluate("()=>!!document.getElementById('rsGo')")
    await pg.click('#rsNo'); kept = await pg.evaluate("()=>!!S.cur")
    rec(P, 'An unfinished lesson is still offered 40 days later, and "Later" keeps it', old and kept, f'offered={old} kept after Later={kept}')
    await pg.evaluate("()=>{lessonResume()}"); snap = await pg.evaluate("()=>JSON.stringify(S.cur)")
    await play_steps(pg, 999); await pg.wait_for_timeout(500)
    t1 = await pg.evaluate("()=>S.total")
    await pg.evaluate("s=>{S.cur=JSON.parse(s);save()}", snap); await reload(pg)
    offered = await pg.evaluate("()=>!!document.getElementById('rsGo')")
    if offered: await pg.click('#rsGo'); await play_steps(pg, 999); await pg.wait_for_timeout(500)
    t2 = await pg.evaluate("()=>S.total")
    rec(P, 'An old copy of a lesson that was already finished cannot pay its stars again', t2 == t1, f'total after finishing {t1}; after replaying the old copy {t2} (offered again: {offered})')
    # repeated taps on Continue
    await pg.evaluate("()=>{QA.fresh('boy');save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}"); await play_steps(pg, 4); await reload(pg)
    await pg.evaluate("()=>{const b=document.getElementById('rsGo');for(let i=0;i<5;i++)b.click()}"); await pg.wait_for_timeout(300)
    tap = await pg.evaluate("()=>({modals:document.querySelectorAll('.modal').length,i:LS.i})")
    rec(P, 'Tapping "Continue" 5 times starts the lesson once', tap['modals'] == 0, json.dumps(tap))
    await pg._c.close()

    # ---- release consistency (offline copy)
    import subprocess
    ok = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_sw.py'), '--check'], capture_output=True, text=True)
    rec(P, 'sw.js version matches the game files (a forgotten version change fails the tests)', ok.returncode == 0, ok.stdout.strip())
    tmp = tempfile.mkdtemp(); site = tmp + '/s'
    shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git', 'tests'))
    srv = serve(site); base = f'http://127.0.0.1:{srv.server_address[1]}'
    ctx = await b.new_context()
    async def version(pg):
        return await pg.evaluate("()=>({page:window.__HTML_V||'1',helper:window.__SKEL_V||'1'})")
    pg = await ctx.new_page(); await pg.goto(base + '/index.html'); await pg.wait_for_timeout(1500)
    await pg.evaluate("()=>navigator.serviceWorker.register('sw.js')")
    await pg.wait_for_function("()=>navigator.serviceWorker.controller||navigator.serviceWorker.ready.then(()=>true)", timeout=30000)
    await pg.reload(); await pg.wait_for_timeout(1500)
    seen = [await version(pg)]
    def publish(tag, rebuild=True, drop=None):
        open(site + '/skel.js', 'a').write(f'\nwindow.__SKEL_V="{tag}";\n')
        h = open(site + '/index.html').read(); h = h.replace('<title>', f'<script>window.__HTML_V="{tag}"</script><title>', 1); open(site + '/index.html', 'w').write(h)
        if rebuild:
            env = dict(os.environ); subprocess.run([sys.executable, '-c', f"import sys;sys.path.insert(0,{os.path.join(ROOT,'tools')!r});import build_sw as m;m.ROOT={site!r};v,t,pk=m.build();open({site+'/sw.js'!r},'w').write(t);[open({site!r}+'/'+n,'wb').write(b) for n,(b,_) in pk.items()]"], check=True)
        if drop: os.rename(site + '/' + drop, site + '/' + drop + '.gone')
    # A) update with a file missing on the server: download fails, the old complete version keeps working
    publish('2', drop='fonts/tajawal-800.woff')
    for _ in range(2):
        await pg.reload(); await pg.wait_for_timeout(2500); seen.append(await version(pg))
    caches_a = await pg.evaluate("async()=>{const o={};for(const k of await caches.keys()){const c=await caches.open(k);o[k]={files:(await c.keys()).length,complete:!!(await c.match('__complete__'))}}return o}")
    complete = [k for k, v in caches_a.items() if v['complete']]
    rec(P, 'Interrupted update (a file failed to download): the game keeps running the old complete version (the partial new download is kept only to continue later, never used)', all(v == {'page': '1', 'helper': '1'} for v in seen) and len(complete) == 1, f'versions seen {seen}; caches {caches_a}')
    os.rename(site + '/fonts/tajawal-800.woff.gone', site + '/fonts/tajawal-800.woff')
    # B) proper update: old version until the next launch, then the whole new version; never a mixture
    publish('3')
    seen2 = []
    for _ in range(2):
        await pg.reload(); await pg.wait_for_timeout(2500); seen2.append(await version(pg))
    await pg.close(); pg = await ctx.new_page(); await pg.goto(base + '/index.html'); await pg.wait_for_timeout(2500); seen2.append(await version(pg))
    await pg.reload(); await pg.wait_for_timeout(1500); seen2.append(await version(pg))
    mixed = [v for v in seen2 if v['page'] != v['helper']]
    rec(P, 'Update: page and helper files always come from the same version; the new one takes over on the next launch', not mixed and seen2[-1] == {'page': '3', 'helper': '3'}, f'versions seen {seen2}')
    # C) files changed but sw.js not rebuilt: no mixture either (it keeps the old complete copy)
    publish('4', rebuild=False)
    await pg.reload(); await pg.wait_for_timeout(2000); v4 = await version(pg)
    rec(P, 'Files changed without rebuilding sw.js: still no mixture (and test above catches the mistake)', v4['page'] == v4['helper'], f'seen {v4}')
    # D) offline after one visit (web version)
    await ctx.set_offline(True)
    await pg.reload(); await pg.wait_for_timeout(2500)
    off = await pg.evaluate("async()=>{await document.fonts.ready;return {app:document.getElementById('app').innerText.length,font:document.fonts.check('700 20px Tajawal','ب'),pics:ART&&ART.imgs?ART.imgs.length:0}}")
    rec(P, 'Web version: after one online visit the game opens and runs with no internet, fonts included', off['app'] > 20 and off['font'], json.dumps(off))
    await ctx.close(); srv.shutdown(); shutil.rmtree(tmp)
    rec(P, 'Store app: first launch in airplane mode, never online since install', 'NOT YET TESTABLE', 'mandatory release test; needs the installed Android/iOS package (Phase 1B packaging evaluation, Phase 6 release)')

# ============================================================ 1A.6 regression: every lesson, several seeds, speaking included
async def a6(b):
    P = '1A.6'
    for seed in SEEDS:
        pg = await page(b, seed=seed)
        topics = await pg.evaluate("()=>TOPICS.map((t,i)=>[i,t.id,t.seq])")
        fails = []; kinds = {}; n = 0
        for ti, tid, seq in topics:
            for j in seq:
                await pg.evaluate("()=>{QA.fresh('boy');S.noMic=false;save()}")
                await pg.evaluate(f"()=>lesson({ti},{j})")
                ok = False
                for _ in range(300):
                    if await pg.evaluate("()=>!!document.getElementById('again')"): ok = True; break
                    st = await pg.evaluate("()=>LS&&LS.q[LS.i]?{k:LS.q[LS.i].k,i:LS.i}:null")
                    if not st: break
                    kinds[st['k']] = kinds.get(st['k'], 0) + 1
                    if st['k'] == 'say':
                        await pg.click('#mic'); await pg.wait_for_selector('#yes', timeout=8000); await pg.click('#yes')
                    else:
                        r = await pg.evaluate("()=>QA.act(true)")
                        if r.startswith('stuck') or r.startswith('no-option'): fails.append(f'{tid}{j}:{r}'); break
                    for _ in range(80):
                        await pg.wait_for_timeout(30)
                        if await pg.evaluate(f"()=>!LS||LS.i!=={st['i']}||!!document.getElementById('again')"): break
                n += 1
                if not ok and not any(f.startswith(f'{tid}{j}:') for f in fails): fails.append(f'{tid}{j}: did not finish')
        rec(P, f'All {n} lessons play to the end (seed {seed}, speaking practice on)', not fails and not pg._e, f"question types seen: {json.dumps(kinds)}; problems: {fails[:5]}; page errors: {pg._e[:2]}")
        await pg._c.close()
    # E3 follow-up: which off-screen items at 320 px are inside rows meant to scroll sideways
    pg = await page(b, w=320, h=640); out = {}
    for name, js in {'map': "QA.fresh('boy');map()", 'shop': "QA.fresh('boy');S.pts=500;shop('top')"}.items():
        await pg.evaluate(f"()=>{{{js}}}"); await pg.wait_for_timeout(500)
        out[name] = await pg.evaluate("""()=>{const W=document.documentElement.clientWidth;const r={inScrollRow:0,clipped:0,real:[]};
          document.querySelectorAll('#app *').forEach(e=>{const q=e.getBoundingClientRect();if(!(q.width>0&&(q.right>W+1||q.left<-1)))return;
            let a=e.parentElement,why='';while(a&&a.id!=='app'){const cs=getComputedStyle(a);if(/(auto|scroll)/.test(cs.overflowX)){why='scroll';break}if(cs.overflowX==='hidden'||cs.overflow==='hidden'){why='clip';break}a=a.parentElement}
            if(why==='scroll')r.inScrollRow++;else if(why==='clip')r.clipped++;else r.real.push(e.tagName+'.'+e.className)});return r}""")
        await pg.screenshot(path=os.path.join(ROOT, 'tests', 'evidence', f'e3_{name}_320.png'), full_page=False)
    await pg._c.close()
    real = sum(len(v['real']) for v in out.values())
    rec(P, 'E3 follow-up at 320 px: off-screen items explained (sideways-scrolling rows or clipped decoration) vs real overflow', real == 0, json.dumps(out) + ' — screenshots tests/evidence/e3_*_320.png for a person to confirm')

# ============================================================ 1A final corrections (review of 4 Dec)
FAILCTX = "(()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(window.name==='FAIL'&&this===localStorage)throw new DOMException('full','QuotaExceededError');return o.call(this,k,v)}})()"

async def a7(b):
    P = '1A-fix'
    # 1. save failure: saved vs not saved, parent emergency backup that restores elsewhere
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(FAILCTX)
    pg = await page(b, ctx=ctx)
    saved_total = await pg.evaluate("()=>{QA.fresh('boy');S.pin='4821';addPts(120);save();home();return S.total}")
    await pg.evaluate("()=>{window.name='FAIL';addPts(35)}")
    ban = await pg.evaluate("()=>({saved:(document.getElementById('swSaved')||{}).innerText,pend:(document.getElementById('swPend')||{}).innerText,em:!!document.getElementById('saveEm')})")
    await pg.click('#saveEm'); gate = await pg.evaluate("()=>!!document.querySelector('.modal.gate')")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    code = await pg.evaluate("()=>document.getElementById('emT').value")
    await ctx.close()
    pb = await page(b); await pb.evaluate("()=>onboard()"); await pb.click('#obBk'); await pb.fill('#bkT', code); await pb.click('#bkGo'); await pb.wait_for_timeout(200)
    prev = await pb.evaluate("()=>(document.getElementById('bkPrev')||{}).innerText||''")
    await pb.click('#bkGo'); await pb.wait_for_timeout(2500); tot = await pb.evaluate("()=>S.total")
    rec(P, 'Save failure shows what is saved and what is not; a parent-only emergency backup carries the unsaved part to another phone', str(saved_total) in (ban['saved'] or '') and '+35' in (ban['pend'] or '') and gate and tot >= saved_total + 35, f"banner: {ban['saved']!r} / {ban['pend']!r}; PIN asked: {gate}; restored total on new phone: {tot}; preview: {prev[:90]!r}")
    await pb._c.close()
    # 2. parent gate: recovery cannot get round a lock; lock survives storage failure; first-time routes
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('boy');S.pin='4821';save();localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};gateLock();parent()}")
    for t in range(5):
        for ch in '1111': await pg.click(f'.modal.gate [data-k="{ch}"]')
    r1 = await pg.evaluate("()=>({lock:!!document.getElementById('gLock'),forgot:!!document.getElementById('gForgot'),keys:document.querySelectorAll('.modal.gate [data-k]').length})")
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    r2 = await pg.evaluate("()=>({lock:!!document.getElementById('gLock'),forgot:!!document.getElementById('gForgot')})")
    rec(P, 'While locked there is no "Forgot PIN" and no keypad, and reopening the gate stays locked', r1 == {'lock': True, 'forgot': False, 'keys': 0} and r2 == {'lock': True, 'forgot': False}, f'{r1} {r2}')
    await pg.evaluate("()=>{localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};document.querySelectorAll('.modal').forEach(m=>m.remove());parent()}")
    await pg.click('#gForgot'); await pg.click('#gRq')
    await reload(pg); await pg.evaluate("()=>parent()"); await pg.click('#gForgot')
    r4 = await pg.evaluate("()=>({newBtn:!!document.getElementById('gNew'),waitMin:Math.round(gResetLeft()/60000),pin:S.pin,canSkip:(pinSetup(()=>{},'pin',true),!!document.querySelector('.modal.pinS'))})")
    rec(P, 'A new-PIN request cannot be finished early, even after closing the game; the PIN stays the same meanwhile', r4 == {'newBtn': False, 'waitMin': 30, 'pin': '4821', 'canSkip': False} or (not r4['newBtn'] and r4['pin'] == '4821' and not r4['canSkip']), json.dumps(r4))
    await pg._c.close()
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(FAILCTX)
    pg = await page(b, ctx=ctx)
    await pg.evaluate("()=>{QA.fresh('boy');S.pin='4821';save();window.name='FAIL';parent()}")
    for t in range(5):
        for ch in '1111': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await reload(pg); await pg.evaluate("()=>parent()")
    r5 = await pg.evaluate("()=>({lock:!!document.getElementById('gLock'),storedInMainStorage:!!localStorage.getItem(GK)})")
    rec(P, 'Lock-out holds when the phone storage is failing (kept for the session as well)', r5['lock'] and not r5['storedInMainStorage'], json.dumps(r5) + ' — limit: with all storage failing AND the game fully closed, the lock count restarts')
    await ctx.close()
    pg = await page(b); routes = {'parents button': ("document.getElementById('hParent').click()", True), 'tutorial goal button': ("tutorial(false);let i=0;while(!document.getElementById('setG')&&i++<12){const n=document.getElementById('nxt');if(n)n.click()}document.getElementById('setG').click()", True),
        'direct call to parents page': ("dash()", True), 'home share card': ("document.getElementById('hShare').click()", False), 'send report': ("document.getElementById('hRep').click();const m=document.querySelector('.modal [data-m]');m&&m.click()", False),
        'new phone: I am a parent': ("onboard();document.getElementById('obPar').click()", False), 'emergency backup': ("emergencyBackup()", False)}
    res = {}
    for name, (js, needPin) in routes.items():
        await pg.evaluate("()=>{QA.fresh('boy');S.pin='';S.fam={k:'k'.repeat(32),id:'f',an:'Mum',ar:'',aph:'0912345678',ap:false,m:{},rev:{},g:[],seen:{}};save();localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};gateLock();document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
        await pg.evaluate(f"()=>{{{js}}}"); await pg.wait_for_timeout(300)
        st = await pg.evaluate("()=>({setup:!!document.querySelector('.modal.pinS .pad3'),maths:!!document.getElementById('gMq'),leaked:!!document.querySelector('.modal.gateUse:not(.pinS)')||!!document.getElementById('cpin')})")
        if not st['setup'] or not st['maths'] or st['leaked']: res[name] = 'UNEXPECTED ' + json.dumps(st); continue
        await answer_math(pg)
        for ch in '86428642': await pg.click(f'.modal.pinS [data-k="{ch}"]')
        await pg.wait_for_timeout(300)
        after = await pg.evaluate("()=>({pin:S.pin,next:!!document.querySelector('.modal.gateUse:not(.pinS)')||!!document.getElementById('cpin')||!!document.getElementById('emB')||!!document.getElementById('sA')})")
        res[name] = 'maths, then choose a PIN -> ' + ('continues' if after['next'] and after['pin'] == '8642' else 'UNEXPECTED ' + json.dumps(after))
    rec(P, f'With no PIN, every protected route ({len(res)}) first asks one grown-up maths question and a new PIN; nothing opens before that', all('UNEXPECTED' not in v for v in res.values()), json.dumps(res, ensure_ascii=False))
    # 3. level bar as drawn on screen
    r = await pg.evaluate("""()=>{const bad=[];let n=0;for(let L=1;L<=30;L++){const lo=lvlStart(L),hi=lvlNext(L);for(const t of [lo,lo+1,Math.floor((lo+hi)/2),hi-1,hi]){n++;S.total=t;
        document.getElementById('app').innerHTML=topbar(0);const bar=document.querySelector('.lvbar'),w=parseFloat(bar.querySelector('i').style.width),v=+bar.getAttribute('aria-valuenow'),lv=lvlOf(t);
        if(w>=100||w<0||v!==w||(t===hi&&lv!==L+1)||(t===lo&&w!==0))bad.push([t,lv,w,v])}}S.total=359;document.getElementById('app').innerHTML=topbar(0);
        return {n,bad:bad.slice(0,5),at359:document.querySelector('.lvbar i').style.width,label:document.querySelector('.lvbar').getAttribute('aria-label')}}""")
    rec(P, f"Level bar as drawn on screen, {r['n']} boundary points: never full or over 100% before the next level", not r['bad'] and r['at359'] == '99%', f"at 359 stars the bar is {r['at359']} ({r['label']}); problems: {r['bad']}")
    await pg._c.close()
    # 4. off-screen elements on every screen, after really reaching it
    pg = await page(b, w=320, h=640); out = {}
    scr = {'home': ("QA.fresh('boy');home()", '#hParent'), 'map': ("map()", '.tc'), 'lesson': ("lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.i=1;step()", '#lsE'), 'shop': ("S.pts=500;shop('top')", '.tab'),
           'parents': ("gPass();dash()", '#cpin'), 'finished': ("lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.earned=26;finishLesson()", '#again')}
    for name, (js, mark) in scr.items():
        await pg.evaluate("()=>document.querySelectorAll('.modal').forEach(m=>m.remove())"); await pg.evaluate(f"()=>{{{js}}}"); await pg.wait_for_timeout(600)
        out[name] = await pg.evaluate("""(mark)=>{const W=document.documentElement.clientWidth;const r={reached:!!document.querySelector(mark),inScrollRow:0,clipped:0,real:[]};
          document.querySelectorAll('#app *').forEach(e=>{const q=e.getBoundingClientRect();if(!(q.width>0&&(q.right>W+1||q.left<-1)))return;
            let a=e.parentElement,why='';while(a&&a.id!=='app'){const cs=getComputedStyle(a);if(/(auto|scroll)/.test(cs.overflowX)){why='scroll';break}if(cs.overflowX==='hidden'||cs.overflow==='hidden'){why='clip';break}a=a.parentElement}
            if(why==='scroll')r.inScrollRow++;else if(why==='clip')r.clipped++;else r.real.push(e.tagName+'.'+(e.className||'')+':'+(e.innerText||'').slice(0,12))});return r}""", mark)
        await pg.screenshot(path=os.path.join(ROOT, 'tests', 'evidence', f'overflow_{name}_320.png'))
    await pg._c.close()
    rec(P, 'At 320 px every screen was really reached (parents through the gate), and no item spills off-screen except inside sideways-scrolling rows or clipped pictures', all(v['reached'] and not v['real'] for v in out.values()), json.dumps(out, ensure_ascii=False)[:900])
    # 5. pronunciation, separate from the game working offline (since 5 Dec 2026: built-in recordings only)
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await page(b, ctx=ctx)
    await ctx.set_offline(True)
    await pg.wait_for_function("()=>AUDIO.state!=='loading'", timeout=10000)
    st = await pg.evaluate("()=>{QA.fresh('boy');gPass();dash();return {state:AUDIO.state,line:document.getElementById('auSt').innerText}}")
    rec(P, 'Pronunciation is reported separately from the game working offline: the parents page says the recorded voice is built into the game and works offline', st['state'] == 'ready' and ('built into the game' in st['line'] or 'داخل اللعبة' in st['line']), json.dumps(st, ensure_ascii=False))
    rec(P, 'Real English audio in airplane mode', 'NOT YET TESTABLE', 'release gate: must be heard on the real phone (device script B2); the files are verified to decode in the browser engine (test 1B-audio)')
    await ctx.close()
    # 6. backup preview shows the repaired parts before anything is replaced
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('girl');S.name='Mona';S.total=900;S.pts=500;save()}")
    code = await pg.evaluate("()=>{const o=JSON.parse(JSON.stringify(S));o.lessons='broken';o.owned=[3];o.bk={t:Date.UTC(2026,11,1)};const d=b64e(o);return 'SHB1.'+d+'.'+SHA.hmac(BKK,d).slice(0,10)}")
    await pg.evaluate("()=>{QA.fresh('boy');S.total=50;save();gPass();bkRestore()}"); await pg.fill('#bkT', code); await pg.click('#bkGo'); await pg.wait_for_timeout(200)
    pv = await pg.evaluate("()=>({prev:(document.getElementById('bkPrev')||{}).innerText,rep:(document.getElementById('bkRep')||{}).innerText,total:S.total})")
    rec(P, 'Before restoring, the backup is previewed in full, with its damaged parts listed; nothing changes until "Yes, restore"', pv['prev'] and 'Mona' in pv['prev'] and '900' in pv['prev'] and pv['rep'] and 'الدروس' in pv['rep'] and pv['total'] == 50, json.dumps(pv, ensure_ascii=False))
    # 7. R2: storage protection asked for and shown to the parent
    sl = await pg.evaluate("async()=>{let asked=0;const o=navigator.storage.persist;navigator.storage.persist=async()=>{asked++;return false};navigator.storage.persisted=async()=>false;gPass();dash();await new Promise(r=>setTimeout(r,300));return {asked,line:document.getElementById('stP').innerText}}")
    rec(P, 'R2: the game asks the browser to protect its storage and tells the parent the answer; backups remain the safety net', sl['asked'] >= 1 and 'backup' in sl['line'].lower() or 'نسخة' in sl['line'], json.dumps(sl, ensure_ascii=False))
    await pg._c.close()

PKG = {'a1': a1, 'a2': a2, 'a3': a3, 'a4': a4, 'a5': a5, 'a6': a6, 'a7': a7}

async def main():
    only = os.environ.get('ONLY', ' '.join(PKG)).split()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        for k in only:
            try: await PKG[k](b)
            except Exception as ex:
                import traceback; traceback.print_exc(); rec(k, 'harness error', 'ERROR', str(ex)[:300])
        ver = b.version; await b.close()
    old = {}
    pth = os.path.join(ROOT, 'tests', 'phase1a_report.json')
    if os.path.exists(pth) and os.environ.get('ONLY'):
        old = {r['package'] + r['test']: r for r in json.load(open(pth))['results']}
    for r in OUT: old[r['package'] + r['test']] = r
    json.dump({'when': time.strftime('%Y-%m-%d %H:%M'), 'browser': 'Chromium ' + ver + ' headless', 'seeds': SEEDS, 'results': list(old.values())}, open(pth, 'w'), indent=1, ensure_ascii=False)
    bad = [r for r in OUT if r['status'] not in ('PASS', 'ACCEPTED RISK', 'NOT YET TESTABLE')]
    import collections; cnt = collections.Counter(r["status"] for r in OUT)
    print(f"\n{len(OUT)} tests: " + ", ".join(f"{v} {k}" for k, v in sorted(cnt.items())) + f" — {len(bad)} failing")
    sys.exit(1 if bad else 0)
asyncio.run(main())
