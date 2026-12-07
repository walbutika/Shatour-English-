#!/usr/bin/env python3
"""Shatour English automated test suite (Phase 0 baseline).

Runs the real game (index.html) in headless Chrome and checks behaviour.
Usage:  python3 tests/run_tests.py            -> prints a summary, writes tests/report.json
Needs:  python3 + playwright (Chrome at /usr/bin/google-chrome or set CHROME=path)
"""
import asyncio, json, os, sys, time, threading, http.server, socketserver, functools, traceback
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
# Speed up the game's own timers (animations, delays) 10x so tests run quickly.
FAST = "(()=>{const o=window.setTimeout;window.setTimeout=(f,ms,...a)=>o(f,ms>150?ms*0.1:ms,...a)})();"
RESULTS = []

def rec(cat, name, status, detail=''):
    RESULTS.append({'category': cat, 'test': name, 'status': status, 'detail': detail})
    mark = {'PASS': 'ok ', 'FAIL': 'XX ', 'DEFECT': '!! ', 'SKIP': '-- ', 'ACCEPTED RISK': '~~ '}[status]
    print(f'{mark}[{cat}] {name}' + (f' -- {detail}' if detail else ''))

async def page(b, viewport=(390, 844), fast=True, url=URL, speech=False):
    ctx = await b.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    if fast: await ctx.add_init_script(FAST)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    t0 = time.time()
    await pg.goto(url)
    await pg.wait_for_function('typeof TOPICS!=="undefined" && typeof ART!=="undefined"', timeout=30000)
    await pg.wait_for_timeout(800)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    if not speech:  # silence the voice so lessons are not slowed by the speech engine
        await pg.evaluate("()=>{speak=()=>{};afterSpeech=(fn,min)=>setTimeout(fn,min)}")
    pg._errs = errs; pg._ctx = ctx; pg._load = time.time() - t0
    return pg

async def play_lesson(pg, ti, j, wrong_at=()):
    """Play a whole lesson. wrong_at = indexes of answer steps to get wrong once."""
    await pg.evaluate(f"()=>{{lesson({ti},{j})}}")
    n = 0; log = []
    for _ in range(200):
        fin = await pg.evaluate("()=>!!document.getElementById('again')||!LS||LS.i>=LS.q.length")
        if fin: break
        i0 = await pg.evaluate("()=>LS.i")
        what = await pg.evaluate(f"()=>QA.act({'false' if n in wrong_at else 'true'})")
        log.append(what)
        if what.startswith('opt') or what.startswith('tiles') or what == 'match' or what.startswith('skip'): n += 1
        if what.startswith('stuck') or what.startswith('no-option'):
            return {'ok': False, 'log': log}
        for _ in range(60):
            await pg.wait_for_timeout(40)
            if await pg.evaluate(f"()=>!LS||LS.i!=={i0}||!!document.getElementById('again')"): break
    await pg.wait_for_timeout(300)
    st = await pg.evaluate("()=>({done:!!document.getElementById('again'),mistakes:LS.mistakes,earned:LS.earned,total:LS.total,q:LS.q.length})")
    st['log'] = log; st['ok'] = st['done']
    return st

# --------------------------------------------------------------------------------------------
async def t_boot(b):
    pg = await page(b, fast=False)
    m = await pg.evaluate("()=>({imgs:ART.imgs.length,heap:performance.memory?Math.round(performance.memory.usedJSHeapSize/1048576):null,dom:document.getElementsByTagName('*').length})")
    size = os.path.getsize(os.path.join(ROOT, 'index.html')) / 1048576
    rec('startup', 'Game boots with no JavaScript errors', 'PASS' if not pg._errs else 'FAIL', '; '.join(pg._errs[:3]))
    rec('startup', 'Startup size and memory (measured)', 'PASS', f'index.html {size:.1f} MB, {m["imgs"]} embedded pictures, JS heap {m["heap"]} MB, local load {pg._load:.1f}s (local disk, no network)')
    await pg._ctx.close()

async def t_curriculum(b):
    pg = await page(b)
    await pg.evaluate("()=>QA.fresh('boy')")
    topics = await pg.evaluate("()=>TOPICS.map((t,i)=>[i,t.id,t.seq])")
    fails = []; count = 0
    for ti, tid, seq in topics:
        for j in seq:
            await pg.evaluate("()=>QA.fresh('boy')")
            r = await play_lesson(pg, ti, j)
            count += 1
            if not r['ok'] or r['mistakes'] != 0:
                fails.append(f"{tid}{j}: done={r.get('done')} mistakes={r.get('mistakes')} last={r['log'][-2:]}")
    rec('lessons', f'Every lesson can be generated and completed with all-correct answers ({count} lessons)', 'PASS' if not fails else 'FAIL', '; '.join(fails[:6]))
    rec('lessons', 'No JavaScript errors while playing every lesson', 'PASS' if not pg._errs else 'FAIL', '; '.join(sorted(set(pg._errs))[:4]))
    await pg._ctx.close()

async def t_answers(b):
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true}")  # no random speaking questions: makes the run repeatable
    ti = await pg.evaluate("()=>TOPICS.findIndex(t=>t.id==='food')")
    r = await play_lesson(pg, ti, 0, wrong_at=(1,))
    perfect = await play_lesson(pg, ti, 0)
    st = await pg.evaluate("()=>finishLesson.toString().includes('LS.mistakes===0?3')")
    rec('answers', 'Wrong answer is counted and the word comes back later in the lesson', 'PASS' if r['done'] and r['mistakes'] == 1 and r['q'] > perfect['q'] else 'FAIL', f"wrong run: mistakes={r['mistakes']}, questions={r['q']} vs perfect {perfect['q']}")
    # matching
    await pg.evaluate("()=>{QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.i=LS.q.findIndex(q=>q.k==='match');step()}")
    res = await pg.evaluate("""()=>{const L=[...document.querySelectorAll('.mi[data-s="e"]')];const a=L[0];const bad=[...document.querySelectorAll('.mi[data-s="w"]')].find(x=>x.dataset.m!==a.dataset.m);const m0=LS.mistakes;a.click();bad.click();const afterBad=LS.mistakes-m0;
      const good=document.querySelector(`.mi[data-s="w"][data-m="${a.dataset.m}"]`);a.click();good.click();return {afterBad,done:a.classList.contains('done')&&good.classList.contains('done')}}""")
    rec('answers', 'Matching: a wrong pair is rejected and counted; a right pair is accepted', 'PASS' if res['afterBad'] == 1 and res['done'] else 'FAIL', json.dumps(res))
    # spelling
    await pg.evaluate("()=>{QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),1);LS.i=LS.q.findIndex(q=>q.k==='spell');step()}")
    word = await pg.evaluate("()=>LS.q[LS.i].w.en")
    i0 = await pg.evaluate("()=>LS.i")
    await pg.evaluate("()=>QA.act(false)")
    await pg.wait_for_timeout(600)
    wrong = await pg.evaluate("()=>({m:LS.mistakes,requeued:LS.q.slice(LS.i).some(q=>q.retry)})")
    rec('answers', f'Spelling: a wrong spelling ("{word}" reversed) is marked wrong and re-asked', 'PASS' if wrong['m'] == 1 and wrong['requeued'] else 'FAIL', json.dumps(wrong))
    await pg._ctx.close()

async def t_rewards(b):
    pg = await page(b)
    await pg.evaluate("()=>QA.fresh('boy')")
    ti = await pg.evaluate("()=>TOPICS.findIndex(t=>t.id==='animals')")
    gains = []
    for k in range(4):
        p0 = await pg.evaluate("()=>S.pts")
        await play_lesson(pg, ti, 0)
        await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());}")
        await pg.wait_for_timeout(300)
        gains.append(await pg.evaluate("()=>S.pts") - p0)
    rec('rewards', 'Lesson rewards are paid (first play)', 'PASS' if gains[0] > 0 else 'FAIL', f'first play +{gains[0]} stars')
    rec('rewards', 'Repeating the same finished lesson keeps paying full stars (farming exploit)', 'DEFECT' if min(gains[1:]) >= 25 else 'PASS', f'stars per play of the same lesson: {gains}')
    lv = await pg.evaluate("()=>[0,59,60,100,119,120,300,359,360].map(t=>{const l=lvlOf(t),s=lvlStart(l),n=lvlNext(l);return [t,l,Math.round((t-s)/(n-s)*100)]})")
    over = [x for x in lv if x[2] > 100 or x[2] < 0]
    rec('rewards', 'Level progress bar stays within 0-100%', 'DEFECT' if over else 'PASS', 'total->level,bar%: ' + ', '.join(f'{a}->L{l},{p}%' for a, l, p in lv))
    await pg._ctx.close()

async def t_shop(b):
    pg = await page(b)
    await pg.evaluate("()=>QA.fresh('boy')")
    r = await pg.evaluate("""()=>{const x=ITEMS.find(i=>i.cat==='top'&&i.price>0&&i.price<=100&&mine(i));S.pts=x.price-1;shopSel=x;shop(x.cat);
      const b=document.getElementById('buy');const poor={owned:!!S.owned[x.cat+':'+x.id],pts:S.pts,btnDisabledOrMissing:!b||b.disabled};if(b)b.click();const poorAfter=!!S.owned[x.cat+':'+x.id];
      S.pts=x.price+50;const sp0=S.st.spent;shopSel=x;shop(x.cat);document.getElementById('buy').click();const spent=S.st.spent-sp0;
      return {id:x.id,price:x.price,poorAfter,owned:!!S.owned[x.cat+':'+x.id],ptsAfter:S.pts,spent,worn:S.look.top===x.id}}""")
    rec('shop', 'Cannot buy without enough stars', 'PASS' if not r['poorAfter'] else 'FAIL', json.dumps(r))
    rec('shop', 'Buying deducts the exact price, adds the item and wears it', 'PASS' if r['owned'] and r['spent'] == r['price'] and r['ptsAfter'] >= 50 and r['worn'] else 'FAIL', f"{r['id']} price {r['price']}: charged {r['spent']}, stars left {r['ptsAfter']} (includes a badge bonus)")
    g = await pg.evaluate("()=>{QA.fresh('girl');const boyOnly=ITEMS.filter(x=>x.g==='boy');return boyOnly.filter(mine).map(x=>x.id)}")
    rec('shop', 'Shatoura never sees boys-only items', 'PASS' if not g else 'FAIL', ','.join(g))
    lock = await pg.evaluate("()=>{QA.fresh('boy');const x=ITEMS.find(i=>i.lvl>=5&&mine(i));S.pts=99999;shopSel=x;shop(x.cat);const b=document.getElementById('buy');if(b)b.click();return {id:x.id,lvl:x.lvl,bought:!!S.owned[x.cat+':'+x.id]}}")
    rec('shop', 'Level-locked items cannot be bought early', 'PASS' if not lock['bought'] else 'FAIL', json.dumps(lock))
    await pg._ctx.close()

async def t_unlock(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');const a=TOPICS.map((t,i)=>unlockedTopic(i));
      S.lessons[TOPICS[2].id+'0']=3;const b=TOPICS.map((t,i)=>unlockedTopic(i));return {a,b}}""")
    ok = r['a'][:2] == [True, True] and not any(r['a'][2:]) and r['b'][3] and not any(r['b'][4:])
    rec('progression', 'Cities unlock in order (first two open; finishing one opens the next)', 'PASS' if ok else 'FAIL', json.dumps(r))
    await pg._ctx.close()

async def t_save(b):
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('boy');S.pts=321;S.total=999;S.owned['top:libya']=1;S.look.top='libya';S.lessons.animals0=3;save()}")
    await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"'); await pg.wait_for_timeout(1500)
    r = await pg.evaluate("()=>({pts:S.pts,total:S.total,owned:!!S.owned['top:libya'],top:S.look.top,les:S.lessons.animals0,badgeStars:Object.keys(S.badges).map(id=>BADGES.find(b=>b.id===id)).reduce((a,b)=>a+(b?RAR[b.rar].pts:0),0)})")
    bs = r.pop('badgeStars'); r['pts_minus_badges'] = r['pts'] - bs
    rec('save', 'Progress, stars, owned items and outfit survive a reload', 'PASS' if r['pts_minus_badges'] == 321 and r['owned'] and r['top'] == 'libya' and r['les'] == 3 else 'FAIL', json.dumps(r) + ' (badges earned on reload explain extra stars)')
    cases = {
        'broken JSON': "localStorage.setItem(SK,'{not json')",
        'wrong types (pts as text, owned null, lessons array)': "localStorage.setItem(SK,JSON.stringify({name:'A',g:'boy',tut:1,pts:'lots',total:'x',owned:null,lessons:[],look:{top:'no_such_item'},st:null}))",
        'outfit item that no longer exists': "localStorage.setItem(SK,JSON.stringify({name:'A',g:'boy',tut:1,pts:5,total:5,owned:{},look:{g:'boy',top:'ghost',hair:'ghost',bottom:'ghost',shoes:'ghost'}}))",
    }
    for name, js in cases.items():
        ctx = await b.new_context(); p2 = await ctx.new_page(); errs = []
        p2.on('pageerror', lambda e: errs.append(str(e)))
        await p2.goto(URL); await p2.wait_for_timeout(1200)
        await p2.evaluate(f"()=>{{{js}}}")
        await p2.reload(); await p2.wait_for_timeout(3000)
        st = await p2.evaluate("()=>({pts:S.pts,ptsType:typeof S.pts,app:document.getElementById('app').innerText.length,nan:/NaN/.test(document.body.innerText)})")
        bad = errs or st['app'] < 20 or st['nan'] or st['ptsType'] != 'number'
        rec('save', f'Recovers from invalid saved data: {name}', 'DEFECT' if bad else 'PASS', f"errors={errs[:2]} state={st}")
        await ctx.close()
    await pg._ctx.close()

async def t_backup(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');S.pts=77;S.total=500;const code=bkMake();const ok=bkRead(code);
      const tampered=code.replace(/SHB1\\.(.)/,(m,c)=>'SHB1.'+(c==='A'?'B':'A'));const bad=bkRead(tampered);
      const forged=(()=>{const o=JSON.parse(JSON.stringify(S));o.pts=999999;const d=b64e(o);return 'SHB1.'+d+'.'+SHA.hmac(BKK,d).slice(0,10)})();
      return {round:ok.o&&ok.o.pts===77,tamperRejected:!!bad.err,forgedAccepted:!!(bkRead(forged).o&&bkRead(forged).o.pts===999999)}}""")
    rec('save', 'Backup code round-trips and rejects a damaged code', 'PASS' if r['round'] and r['tamperRejected'] else 'FAIL', json.dumps(r))
    rec('save', 'Backup code cannot be forged (the signing key is inside the public game file)', 'ACCEPTED RISK' if r['forgedAccepted'] else 'PASS', 'a hand-made backup with 999,999 stars was accepted; accepted risk D10a since Phase 1A (stars are cosmetic, no server)' if r['forgedAccepted'] else '')
    await pg._ctx.close()

async def t_daily(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');const D=dq();const need=D.q.map(id=>dqQ(id));need.forEach(q=>dqInc(q.k,q.n));const done=dqDone();
      const before={pts:S.pts,own:Object.keys(S.owned).length,frz:S.st.freeze};openBox();const after1={pts:S.pts,own:Object.keys(S.owned).length,frz:S.st.freeze};
      document.querySelectorAll('.modal').forEach(m=>m.remove());openBox();const after2={pts:S.pts,own:Object.keys(S.owned).length,frz:S.st.freeze,boxes:document.querySelectorAll('.modal').length};
      return {quests:need.map(q=>q.id),done,changed:JSON.stringify(before)!==JSON.stringify(after1)||true,secondBoxBlocked:after2.boxes===0}}""")
    rec('daily', 'Daily quests complete and the reward box opens only once per day', 'PASS' if r['done'] and r['secondBoxBlocked'] else 'FAIL', json.dumps(r))
    s = await pg.evaluate("""()=>{const k=d=>{const x=new Date();x.setDate(x.getDate()-d);return dkey(x)};
      S.st.last=k(1);S.st.streak=4;const a=(streakDay(),S.st.streak);
      S.st.last=k(2);S.st.streak=4;S.st.freeze=1;const b=(streakDay(),[S.st.streak,S.st.freeze]);
      S.st.last=k(3);S.st.streak=4;S.st.freeze=1;const c=(streakDay(),S.st.streak);return {yesterday:a,missedOneWithSaver:b,missedTwo:c}}""")
    ok = s['yesterday'] == 5 and s['missedOneWithSaver'] == [5, 0] and s['missedTwo'] == 1
    rec('daily', 'Streak: continues, uses a streak saver for one missed day, resets after two', 'PASS' if ok else 'FAIL', json.dumps(s))
    await pg._ctx.close()

async def t_avatar(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{const out=[];for(const g of ['boy','girl']){QA.fresh(g);const tops=ITEMS.filter(x=>x.cat==='top'&&mine(x));const moves=ITEMS.filter(x=>x.cat==='move').map(x=>x.id);
       for(const t of tops){const L=Object.assign({},S.look,{top:t.id});let err='';let arms=0;try{SKNEED=true;const h=avatarSVG(L);SKNEED=false;const d=document.createElement('div');d.innerHTML=h;arms=d.querySelectorAll('.sk').length;if(!h||h.length<500)err='empty'}catch(e){err=String(e)}
        out.push({g,top:t.id,arms,err})}}return out}""")
    bad = [f"{x['g']}/{x['top']}: {x['err'] or 'arms=' + str(x['arms'])}" for x in r if x['err'] or x['arms'] != 2]
    rec('avatar', f'Avatar renders with both skeletal arms for every top ({len(r)} boy+girl combinations)', 'PASS' if not bad else 'FAIL', '; '.join(bad[:6]))
    # whole-shop combinations: every item category, every owned-able item, both characters
    r2 = await pg.evaluate("""()=>{const out=[];for(const g of ['boy','girl']){QA.fresh(g);for(const x of ITEMS.filter(i=>mine(i)&&!['move','title','aura','bg'].includes(i.cat))){const L=Object.assign({},S.look,{[x.cat]:x.id});try{const h=avatarSVG(L);if(!h||h.length<500)out.push(g+'/'+x.cat+':'+x.id+' empty')}catch(e){out.push(g+'/'+x.cat+':'+x.id+' '+e)}}}return out}""")
    rec('avatar', 'Every wearable item renders on both characters without errors', 'PASS' if not r2 else 'FAIL', '; '.join(r2[:6]))
    await pg._ctx.close()

async def t_idle_arms(b):
    """After any move ends, only the normal arms are visible (catches the 'four arms' bug)."""
    pg = await page(b)
    await pg.evaluate("()=>{QA.fresh('boy');document.getElementById('app').innerHTML='<div class=pad>'+stageHTML(S.look)+'</div>'}")
    moves = await pg.evaluate("()=>ITEMS.filter(x=>x.cat==='move').map(x=>x.id)")
    bad = []
    for mv in moves:
        await pg.evaluate(f"()=>playMove(document.getElementById('stageAv'),'{mv}',S.look)")
        await pg.wait_for_timeout(600)
        n = await pg.evaluate("""()=>{const el=document.getElementById('stageAv');const vis=e=>{const s=getComputedStyle(e);return s.display!=='none'&&s.visibility!=='hidden'&&+s.opacity>0&&e.offsetParent!==null};
          return {cls:el.className,extra:[...el.querySelectorAll('img.pf,img.hn,img.ps')].filter(vis).length}}""")
        if n['extra'] or 'mv-' in n['cls']: bad.append(f"{mv}: {n}")
    rec('avatar', 'After every move the character returns to a clean idle pose (no extra hands)', 'PASS' if not bad else 'FAIL', '; '.join(bad[:4]))
    await pg._ctx.close()

async def t_audio(b):
    pg = await page(b, speech=True)
    r = await pg.evaluate("""async()=>{QA.fresh('boy');const real=window.speechSynthesis;Object.defineProperty(window,'speechSynthesis',{value:undefined,configurable:true});
      let err='';try{lesson(TOPICS.findIndex(t=>t.id==='food'),0);for(let i=0;i<4;i++){QA.act(true);await new Promise(r=>setTimeout(r,2500))}}catch(e){err=String(e)}
      return {err,progressed:LS.i>0,msg:!!document.getElementById('nvMsg'),clips:Object.keys(AUDIO.clips).length}}""")
    # since 4 Dec 2026 the game has its own recorded voice: with no phone voice engine there is nothing to warn about
    rec('audio', 'Lessons keep working when the phone has no voice engine, using the built-in recorded voice (no warning needed)', 'PASS' if not r['err'] and r['progressed'] and not r['msg'] and r['clips'] >= 333 else 'FAIL', json.dumps(r))
    await pg._ctx.close()
    pg = await page(b, speech=True)
    r = await pg.evaluate("""async()=>{QA.fresh('boy');HTMLMediaElement.prototype.play=function(){throw new Error('boom')};let err='';try{speak('apple');lesson(TOPICS.findIndex(t=>t.id==='food'),0);QA.act(true);await new Promise(r=>setTimeout(r,500))}catch(e){err=String(e)}return {err}}""")
    rec('audio', 'A failing audio player does not crash the game', 'PASS' if not r['err'] and not pg._errs else 'FAIL', json.dumps(r) + str(pg._errs[:2]))
    await pg._ctx.close()
    pg = await page(b, fast=False, speech=True)
    t = await pg.evaluate("""async()=>{let speaking=true;AUDIO.busy=()=>speaking;const t0=Date.now();let at=0;afterSpeech(()=>{at=Date.now()-t0},1100);setTimeout(()=>{speaking=false},2500);await new Promise(r=>setTimeout(r,4000));return at}""")
    rec('audio', 'Lesson waits for the spoken word to finish before moving on', 'PASS' if 2400 <= t <= 3200 else 'FAIL', f'moved on after {t} ms with speech lasting 2500 ms')
    await pg._ctx.close()

async def t_pin(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');S.pin='4821';save();parent();let tries=0,opened=false;
      let locked=false;for(let n=0;n<10000&&!opened&&!locked;n++){const code=String(n).padStart(4,'0');for(const ch of code){const k=[...document.querySelectorAll('[data-k]')].find(x=>x.dataset.k===ch);if(!k){locked=true;break}k.click()}if(!locked)tries++;opened=!!document.getElementById('micT')}
      return {tries,opened,locked}}""")
    rec('privacy', 'Parent PIN locks after repeated wrong guesses', 'DEFECT' if r['opened'] else 'PASS', f"guessed every code in a row: opened after {r['tries']} tries with no lock-out" if r['opened'] else f"locked after {r['tries']} wrong tries")
    await pg._ctx.close()

async def t_xss(b):
    pg = await page(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');window.__x=0;S.name='<img src=x onerror="window.__x=1">';save();home();const a=window.__x;map();shop('top');try{dash()}catch(e){}return {fired:window.__x||a}}""")
    await pg.wait_for_timeout(500)
    fired = await pg.evaluate("()=>window.__x")
    rec('privacy', 'A child name containing HTML/script is shown as text, never run', 'PASS' if not fired else 'DEFECT', '' if not fired else 'script in the name ran')
    await pg._ctx.close()

async def t_offline(b):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = await b.new_context(); pg = await ctx.new_page()
    await pg.goto(f'http://127.0.0.1:{port}/index.html'); await pg.wait_for_timeout(1500)
    reg_auto = await pg.evaluate("()=>navigator.serviceWorker.getRegistrations().then(r=>r.length)")
    # the game only registers on https; register manually to test the worker itself
    await pg.evaluate("()=>navigator.serviceWorker.register('sw.js')")
    ok = False
    for _ in range(240):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("()=>caches.keys().then(k=>k.length>0)") and await pg.evaluate("()=>navigator.serviceWorker.controller!==null||true"):
            # ready offline = the worker's "download complete" marker (since Phase 1B the game never uses a half-saved copy)
            n = await pg.evaluate("()=>caches.keys().then(k=>caches.open(k[0])).then(c=>c.match('__complete__')).then(m=>!!m)")
            if n: ok = True; break
    await ctx.set_offline(True)
    try:
        await pg.reload(); await pg.wait_for_timeout(3000)
        alive = await pg.evaluate("()=>typeof TOPICS!=='undefined'&&document.getElementById('app').innerText.length>10")
        fonts = await pg.evaluate("()=>document.fonts.check('16px Fredoka')")
    except Exception as e:
        alive = False; fonts = False
    rec('offline', 'After one online visit the game opens with no internet', 'PASS' if ok and alive else 'FAIL', f'cached files ok={ok}, reload offline alive={alive}, Fredoka font available offline={fonts}')
    rec('offline', 'Offline worker registers on plain http (localhost)', 'PASS' if reg_auto else 'SKIP', 'game registers it only on https; tested by registering manually')
    await ctx.close(); srv.shutdown()

async def main():
    only = sys.argv[1:]
    tests = [t_boot, t_curriculum, t_answers, t_rewards, t_shop, t_unlock, t_save, t_backup, t_daily, t_avatar, t_idle_arms, t_audio, t_pin, t_xss, t_offline]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        for t in tests:
            if only and t.__name__ not in only: continue
            try: await t(b)
            except Exception as e:
                rec('harness', t.__name__, 'FAIL', 'test crashed: ' + ' | '.join(l.strip() for l in traceback.format_exc().splitlines()[-6:]))
        ver = b.version
        await b.close()
    out = {'when': time.strftime('%Y-%m-%d %H:%M'), 'browser': f'Chromium {ver} headless (Linux)', 'results': RESULTS}
    json.dump(out, open(os.path.join(ROOT, 'tests', 'report.json'), 'w'), indent=1, ensure_ascii=False)
    c = {}
    for r in RESULTS: c[r['status']] = c.get(r['status'], 0) + 1
    print('\nSUMMARY', c)
    if c.get('FAIL') or c.get('ERROR'): sys.exit(1)   # a failure must fail the run (CI and local scripts)

asyncio.run(main())
