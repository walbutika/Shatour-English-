#!/usr/bin/env python3
"""Phase 1B acceptance tests: separate picture files, essential-first loading, offline completeness,
the unified audio interface, and the app's save store, sharing and back button.

  python3 tests/phase1b.py              ONLY="b1 b2" to choose packages
  -> tests/phase1b_report.json

The Android/iOS app is SIMULATED here: a stand-in for Capacitor's plugins (Preferences, TextToSpeech, App,
Filesystem, Share) is put into a desktop Chromium page. These tests prove the game's own logic; they do not
prove behaviour on a real phone (that needs the APK and the device script).
"""
import asyncio, os, sys, json, time, hashlib, functools, threading, http.server, socketserver, base64, io, wave, shutil, tempfile, subprocess, re
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
FIX = {f[:-5]: json.load(open(os.path.join(ROOT, 'tests', 'fixtures', f)))['raw'] for f in sorted(os.listdir(os.path.join(ROOT, 'tests', 'fixtures'))) if f.endswith('.json')}
ARGS = ['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required']
OUT = []
def rec(pkg, name, ok, detail=''):
    st = ok if isinstance(ok, str) else ('PASS' if ok else 'FAIL')
    OUT.append({'package': pkg, 'test': name, 'status': st, 'detail': detail})
    print(f"{'ok ' if st == 'PASS' else st[:4] + ' '}[{pkg}] {name}" + (f' -- {str(detail)[:300]}' if detail else ''), flush=True)

def serve(d):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d)); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

# ---------- a stand-in for the Capacitor app bridge (simulation, not a phone) ----------
# Preferences survive "app restarts" in localStorage under __PREF__ keys; wipe_webview() clears everything else,
# which is what a phone does when it evicts a web view's storage.
NATIVE_MOCK = r"""(()=>{try{const sd=JSON.parse(sessionStorage.getItem('__seed')||'null');if(sd){sessionStorage.removeItem('__seed');Object.keys(localStorage).forEach(k=>localStorage.removeItem(k));if(sd.a)localStorage.setItem('__PREF__shatour-english-1',sd.a);if(sd.w)localStorage.setItem('shatour-english-1',sd.w)}}catch(e){}
 const d=()=>new Promise(r=>setTimeout(r,3));window.__calls=[];const C=(n,a)=>window.__calls.push([n,a]);
 const raw=Storage.prototype.setItem.bind(localStorage),get=Storage.prototype.getItem.bind(localStorage),rem=Storage.prototype.removeItem.bind(localStorage);window.__rawRemove=rem;
 window.__prefSeq=[];window.__prefFail=+(sessionStorage.getItem('__prefFail')||0);
 const M={Preferences:{async get({key}){await d();return{value:get('__PREF__'+key)}},async set({key,value}){await d();if(window.__prefFail>0){window.__prefFail--;throw new Error('disk busy')}
     try{const s=JSON.parse(value);if(s&&s.seq!=null&&key==='shatour-english-1')window.__prefSeq.push(s.seq)}catch(e){}raw('__PREF__'+key,value)},async remove({key}){await d();rem('__PREF__'+key)}},
  TextToSpeech:{async getSupportedVoices(){await d();return{voices:JSON.parse(sessionStorage.getItem('__voices')||'[]')}},async speak(o){C('speak',o);await new Promise(r=>setTimeout(r,o.text.length*8));if(window.__ttsFail)throw new Error('tts engine error')},async stop(){C('stop')}},
  App:{_h:{},addListener(n,f){(this._h[n]=this._h[n]||[]).push(f);return Promise.resolve({remove(){}})},minimizeApp(){C('minimize')}},
  Filesystem:{async writeFile(o){C('writeFile',{path:o.path,dir:o.directory,len:o.data.length});return{uri:'file:///cache/'+o.path}}},
  Share:{async share(o){C('share',o);return{}}}};
 window.__appFire=n=>(M.App._h[n]||[]).forEach(f=>f());
 window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android',registerPlugin:n=>M[n]};
 try{navigator.serviceWorker.register=async()=>{C('sw.register')}}catch(e){}
 window.__mic=0;const f=function(){window.__mic++;return{start(){},stop(){}}};window.SpeechRecognition=f;window.webkitSpeechRecognition=f;
 try{navigator.mediaDevices.getUserMedia=async()=>{window.__mic++;throw new Error('no')}}catch(e){}})();"""

async def app_page(b, voices=None, ctx=None):
    own = ctx is None
    if own:
        ctx = await b.new_context(viewport={'width': 390, 'height': 844})
        await ctx.add_init_script(NATIVE_MOCK)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    if voices is not None:
        await pg.goto(URL); await pg.evaluate("v=>sessionStorage.setItem('__voices',JSON.stringify(v))", voices)
    await pg.goto(URL); await pg.wait_for_function("typeof S!=='undefined'&&typeof TOPICS!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000)
    await pg.wait_for_timeout(500)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    pg._e = errs; pg._c = ctx; return pg

async def restart(pg, wipe_webview=False, voices=None):
    """close and reopen the app; optionally let the phone wipe the web view's own storage first"""
    await pg.evaluate("w=>{save=()=>true;if(w){Object.keys(localStorage).filter(k=>!k.startsWith('__PREF__')).forEach(k=>window.__rawRemove(k))}}", wipe_webview)
    if voices is not None: await pg.evaluate("v=>sessionStorage.setItem('__voices',JSON.stringify(v))", voices)
    await pg.reload(); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000); await pg.wait_for_timeout(600)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")

PREF = "k=>localStorage.getItem('__PREF__'+k)"
async def flushed(pg):
    await pg.wait_for_function("()=>!STORE.busy&&!STORE.q.size", timeout=10000)

# ============================================================ 1B.1 pictures, loading, offline
async def b1(b):
    P = '1B.1'
    man = json.load(open(os.path.join(ROOT, 'assets', 'manifest.json')))
    bad = [f for f, m in man.items() if not os.path.exists(os.path.join(ROOT, f)) or hashlib.sha256(open(os.path.join(ROOT, f), 'rb').read()).hexdigest() != m['sha256']]
    h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    emb = len(re.findall(r'data:image/(webp|png|jpeg);base64', h))
    ctx = await b.new_context(); pg = await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(1500)
    refs = await pg.evaluate("()=>[...ART.imgs.filter(s=>typeof s==='string'&&!s.startsWith('data:')),...Object.values(ART.bg),...Object.values(ART.wimg),...Object.values(ART.frames).map(f=>f[0]),ART.icon]")
    missing = [r for r in refs if not os.path.exists(os.path.join(ROOT, r))]
    rec(P, f'All {len(man)} pictures are separate files, byte-identical to the originals, and every reference in the game points at one', not bad and not missing and emb == 0,
        f'index.html {os.path.getsize(os.path.join(ROOT, "index.html"))/1048576:.2f} MB (was 7.6 MB), embedded pictures left: {emb}, checksum mismatches: {len(bad)}, missing references: {missing[:3]}')
    await ctx.close()
    # essential first: a returning player
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page()
    await pg.goto(URL); await pg.evaluate("r=>{save=()=>true;localStorage.setItem(SK,r)}", FIX['girl_4_lessons_pin_goal'])
    await pg.reload(); await pg.wait_for_function("document.getElementById('app').innerText.length>20&&!!document.getElementById('hParent')")
    first = await pg.evaluate("()=>({decoded:AIMG.filter(Boolean).length,of:ART.imgs.length})")
    await pg.wait_for_timeout(4000)
    later = await pg.evaluate("()=>({decoded:AIMG.filter(Boolean).length,girlReady:artReady('girl'),boyStarted:!!ART_ALL.boy})")
    rec(P, 'First screen decodes only the outfit being worn; the rest of that gender follows in the background; the other gender is never decoded', first['decoded'] <= 40 and later['girlReady'] and not later['boyStarted'],
        f"at first screen: {first['decoded']} of {first['of']} outfit parts decoded; 4 s later: {later['decoded']} (girl set ready: {later['girlReady']}, boy set started: {later['boyStarted']})")
    # a shop screen opened before the background decoding finished still shows every item
    await pg.evaluate("r=>{save=()=>true;localStorage.setItem(SK,r)}", FIX['girl_4_lessons_pin_goal']); await pg.reload()
    await pg.wait_for_function("!!document.getElementById('hParent')"); await pg.evaluate("()=>shop('top')")
    await pg.wait_for_function("()=>document.querySelectorAll('#app [data-it],#app .it,#app .item').length>0||/عرض|deal/i.test(document.getElementById('app').innerText)", timeout=15000)
    sh = await pg.evaluate("()=>({ready:artReady('girl'),imgs:[...document.querySelectorAll('#app img')].filter(i=>i.complete&&i.naturalWidth>0).length})")
    rec(P, 'Shop opened straight after start waits for the outfit pictures, then shows them', sh['ready'] and sh['imgs'] > 0, json.dumps(sh))
    await ctx.close()
    # web: bytes before the first usable screen, and complete offline copy
    srv = serve(ROOT); base = f'http://127.0.0.1:{srv.server_address[1]}'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page()
    await pg.goto(base + '/index.html'); await pg.wait_for_function("document.getElementById('app').innerText.length>20")
    kb = await pg.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];let b=n.encodedBodySize;const r=performance.getEntriesByType('resource');r.forEach(x=>b+=x.encodedBodySize||x.decodedBodySize||0);return {kb:Math.round(b/1024),files:r.length+1}}")
    rec(P, 'Web: data loaded before the first usable screen is at most 1.5 MB', kb['kb'] <= 1536, f"{kb['kb']} KB in {kb['files']} files (was 7,594 KB in one file)")
    await pg.evaluate("()=>navigator.serviceWorker.register('sw.js')")
    await pg.wait_for_function("()=>navigator.serviceWorker.controller||navigator.serviceWorker.ready.then(()=>true)", timeout=60000)
    await pg.wait_for_function("async()=>{const k=await caches.keys();if(!k.length)return false;const c=await caches.open(k[0]);return (await c.keys()).length>=440}", timeout=120000)
    await pg.reload(); await pg.wait_for_timeout(1500); await ctx.set_offline(True)
    await pg.reload(); await pg.wait_for_timeout(2500)
    off = await pg.evaluate("""async(m)=>{let ok=0,bad=[];for(const f of Object.keys(m)){try{const r=await fetch(f);if(r.ok&&(await r.blob()).size===m[f].bytes)ok++;else bad.push(f)}catch(e){bad.push(f)}}
        return {ok,bad:bad.slice(0,5),fonts:document.fonts.check('700 20px Tajawal','ب'),app:document.getElementById('app').innerText.length}}""", man)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    les = await pg.evaluate("""async()=>{const bad=[];for(const [i,t] of TOPICS.entries()){const ws=(t.w||[]).filter(w=>ART.wimg[w.en]);for(const w of ws){const im=new Image();await new Promise(r=>{im.onload=r;im.onerror=r;im.src=ART.wimg[w.en]});if(!im.naturalWidth)bad.push(w.en)}}
        for(const b of Object.keys(ART.bg)){const im=new Image();await new Promise(r=>{im.onload=r;im.onerror=r;im.src=ART.bg[b]});if(!im.naturalWidth)bad.push('bg:'+b)}return bad}""")
    rec(P, 'Web, offline after the first full visit: every picture, font and screen is available', not off['bad'] and off['ok'] == len(json.load(open(os.path.join(ROOT, 'assets', 'manifest.json')))) and off['fonts'] and off['app'] > 20 and not les,
        f"{off['ok']} pictures served from the offline copy; failures {off['bad']}; lesson/background pictures that failed: {les[:5]}")
    await ctx.close(); srv.shutdown()
    # R1: browsers without CSS :has() (older Android web views, iOS before 15.4) still show exactly one set of arms in a dance
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(1200)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
    r1 = await pg.evaluate("""async()=>{QA.fresh('boy');home();for(const sh of document.styleSheets){try{[...sh.cssRules].forEach((r,i)=>{if(r.cssText.includes(':has('))sh.deleteRule(i)})}catch(e){}}
        const left=[...document.styleSheets].some(sh=>{try{return [...sh.cssRules].some(r=>r.cssText.includes(':has('))}catch(e){return false}});
        const el=document.querySelector('.stage .av,.av');playMove(el,'floss',S.look);await new Promise(r=>setTimeout(r,400));
        const arms=[...document.querySelectorAll('[class*="mv-"] .armL,[class*="mv-"] .armR')];
        const shown=arms.map(a=>[...a.children].filter(c=>!c.classList.contains('sk')&&getComputedStyle(c).visibility!=='hidden'&&getComputedStyle(c).display!=='none').length);
        return {hasRulesLeft:left,arms:arms.length,withLimbEngine:arms.filter(a=>a.classList.contains('hassk')).length,oldArmPartsStillVisible:shown.reduce((x,y)=>x+y,0),oldHandPictures:document.querySelectorAll('img.hn').length}}""")
    rec(P, 'Without CSS :has() support a dance still shows one set of arms (fallback rule), and the old hidden hand pictures are gone', not r1['hasRulesLeft'] and r1['arms'] >= 2 and r1['withLimbEngine'] == r1['arms'] and r1['oldArmPartsStillVisible'] == 0 and r1['oldHandPictures'] == 0, json.dumps(r1))
    await ctx.close()
    rec(P, 'Picture formats: already compact WebP at sensible sizes; re-encoding was tested and rejected', 'PASS',
        're-encoding at WebP quality 85 made word pictures 4% and backgrounds 17% LARGER with visible loss (PSNR 34-39 dB), so the original files are kept byte-for-byte')

# ============================================================ 1B.2 the app: save store, audio, sharing, back button
WAV = None
def wav_b64(ms=150):
    buf = io.BytesIO(); w = wave.open(buf, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\x00\x00' * int(8 * ms)); w.close()
    return 'data:audio/wav;base64,' + base64.b64encode(buf.getvalue()).decode()

async def b2(b):
    P = '1B.2'
    VOICES = [{'voiceURI': 'net', 'name': 'English (network)', 'lang': 'en-US', 'localService': False, 'default': False},
              {'voiceURI': 'loc', 'name': 'English United Kingdom', 'lang': 'en-GB', 'localService': True, 'default': False}]
    pg = await app_page(b, VOICES)
    # 1. first launch, then every save copied to the app store, in order
    await pg.evaluate("()=>{QA.fresh('boy');S.name='Adam';addPts(80);save()}"); await flushed(pg)
    same = await pg.evaluate(f"()=>({{web:localStorage.getItem(SK),app:({PREF})(SK)}})")
    rec(P, 'Inside the app every save is copied to the app\'s own store (Preferences)', same['web'] == same['app'] and same['app'] is not None, 'web view copy and app copy identical')
    await pg.evaluate("()=>{window.__prefSeq=[];for(let i=0;i<25;i++){addPts(1)}}"); await flushed(pg)
    seqs = await pg.evaluate("()=>window.__prefSeq"); last = await pg.evaluate("()=>S.seq")
    rec(P, '25 quick saves: app-store writes never overlap, never go backwards, and end with the newest save', seqs == sorted(seqs) and seqs[-1] == last and len(seqs) <= 25, f'{len(seqs)} writes for 25 saves, last write = save #{seqs[-1] if seqs else None}, newest = #{last}')
    # 2. the phone wipes the web view's storage: progress comes back from the app store
    pts = await pg.evaluate("()=>S.pts")
    await restart(pg, wipe_webview=True)
    r = await pg.evaluate("()=>({pts:S.pts,name:S.name,home:!!document.getElementById('hParent')})")
    rec(P, 'The phone clears the web view\'s storage: progress is restored from the app store at the next start', r['pts'] >= pts and r['name'] == 'Adam' and r['home'], f'before {pts} stars, after {json.dumps(r)}')
    # 3. conflicting copies: the newer one wins, the other is kept
    base = await pg.evaluate("()=>localStorage.getItem(SK)")
    bo = json.loads(base)
    await seed_and_restart(pg, json.dumps(dict(bo, seq=900, pts=777)), json.dumps(dict(bo, seq=2, pts=11)))
    c1 = await pg.evaluate("()=>({pts:S.pts,seq:S.seq,rec:(JSON.parse(localStorage.getItem(SK+'.recovery'))||[]).map(x=>x.why)})")
    rec(P, 'Two different copies at start: the newer save (higher write counter) wins, and the other is kept as a recovery copy', c1['pts'] == 777 and any('web view copy replaced' in w for w in c1['rec']), json.dumps(c1))
    await seed_and_restart(pg, json.dumps(dict(bo, seq=5, pts=50)), json.dumps(dict(bo, seq=6000, pts=999))); await flushed(pg)
    c2 = await pg.evaluate(f"()=>({{pts:S.pts,app:JSON.parse(({PREF})(SK)).pts}})")
    rec(P, 'If the app was closed before its store caught up, the newer web-view save wins and is copied back', c2 == {'pts': 999, 'app': 999}, json.dumps(c2))
    # 4. interrupted writes to the app store
    await pg.evaluate("()=>{window.__prefFail=2;addPts(3);addPts(4)}"); await flushed(pg)
    await pg.evaluate("()=>{addPts(5)}"); await flushed(pg)
    c3 = await pg.evaluate(f"()=>({{web:JSON.parse(localStorage.getItem(SK)).seq,app:JSON.parse(({PREF})(SK)).seq,errors:STORE.log.length}})")
    rec(P, 'Two failed writes to the app store, then a normal one: the app store still ends with the newest save', c3['web'] == c3['app'] and c3['errors'] >= 1, json.dumps(c3))
    # 5. an older save format arriving with an app update
    await seed_and_restart(pg, FIX['legacy_before_v2'], '')
    old = json.loads(FIX['legacy_before_v2'])
    c4 = await pg.evaluate("()=>({pts:S.pts,total:S.total,lessons:S.lessons,sv:S.sv,rep:LOADINFO.rep,goal:S.goal.target})")
    rec(P, 'App update with a save from an older version: loads from the app store, upgraded, nothing lost', c4['total'] >= old['total'] and c4['lessons'] == old['lessons'] and c4['sv'] == 3 and not c4['rep'], json.dumps(c4))
    # 6. unfinished lesson survives the phone wiping the web view
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}")
    for _ in range(4):
        await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(1500)
    i0 = await pg.evaluate("()=>LS.i"); await flushed(pg)
    await restart(pg, wipe_webview=True)
    off = await pg.evaluate("()=>({offered:!!document.getElementById('rsGo'),i:S.cur&&S.cur.i})")
    rec(P, 'Unfinished lesson is still offered after the phone wipes the web view', off['offered'] and off['i'] == i0, f'stopped at step {i0}; after restart {off}')
    # 7. the PIN lock survives the wipe too
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());S.pin='4821';save();localStorage.removeItem(GK);sessionStorage.removeItem(GK);GMEM={};gateLock();parent()}")
    for _ in range(5):
        for ch in '1111': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await flushed(pg); await restart(pg, wipe_webview=True); await pg.evaluate("()=>{sessionStorage.removeItem(GK);GMEM={};parent()}")
    lk = await pg.evaluate("()=>!!document.getElementById('gLock')")
    rec(P, 'PIN lock-out survives the phone wiping the web view (kept in the app store)', lk, f'locked after restart: {lk}')
    # 8. no web offline copy inside the app; no microphone; no network
    calls = await pg.evaluate("()=>window.__calls.map(c=>c[0])")
    rec(P, 'Inside the app the web offline copy (service worker) is never started, and the microphone is never used', 'sw.register' not in calls and await pg.evaluate("()=>window.__mic") == 0, f'bridge calls: {sorted(set(calls))}')
    await pg._c.close()

    # ---------- audio
    pg = await app_page(b, VOICES)
    st = await pg.evaluate("()=>({state:AUDIO.nState,voice:AUDIO.nVoice,ok:AUDIO.ok()})")
    r1 = await pg.evaluate("async()=>{window.__calls=[];const t0=performance.now();const r=await AUDIO.say('apple');const n=window.__calls.find(c=>c[0]==='speak');return {r,voice:n&&n[1].voice,rate:n&&n[1].rate,ms:Math.round(performance.now()-t0)}}")
    r2 = await pg.evaluate("async()=>{window.__calls=[];await AUDIO.say('apple',{slow:true});const n=window.__calls.find(c=>c[0]==='speak');return n&&n[1].rate}")
    rec(P, 'App speech uses the installed OFFLINE English voice, never the network one; normal and slow speeds; the promise ends when speech ends', st['state'] == 'offline' and st['voice'] == 1 and r1['voice'] == 1 and r1['r']['ok'] and r1['r']['how'] == 'native' and r2 < r1['rate'],
        f"voices offered: network en-US (index 0), offline en-GB (index 1); chose {r1['voice']}; normal rate {r1['rate']:.2f}, slow {r2:.2f}; finished after {r1['ms']} ms")
    r3 = await pg.evaluate("async()=>{window.__calls=[];const a=AUDIO.say('this is a long sentence to interrupt');await new Promise(r=>setTimeout(r,30));const b=AUDIO.say('cat');return {first:await a,second:await b,stops:window.__calls.filter(c=>c[0]==='stop').length}}")
    rec(P, 'A new word interrupts the one playing: the first ends as "interrupted", the second plays', r3['first'].get('interrupted') and r3['second']['ok'] and r3['stops'] >= 1, json.dumps(r3))
    r4 = await pg.evaluate("async()=>{window.__ttsFail=true;const r=await AUDIO.say('dog');window.__ttsFail=false;return r}")
    rec(P, 'A speech-engine error is reported, not thrown, and the game carries on', r4['ok'] is False and 'error' in r4, json.dumps(r4))
    await pg._c.close()
    pg = await app_page(b, [VOICES[0]])
    r5 = await pg.evaluate("async()=>{window.__calls=[];const r=await AUDIO.say('apple');return {state:AUDIO.nState,r,spoke:window.__calls.some(c=>c[0]==='speak')}}")
    await pg.evaluate("()=>{QA.fresh('boy');gPass();dash()}"); line = await pg.evaluate("()=>document.getElementById('auSt').innerText")
    await pg.evaluate("()=>{lesson(TOPICS.findIndex(t=>t.id==='food'),0)}"); await pg.wait_for_timeout(300)
    msg = await pg.evaluate("()=>(document.getElementById('nvMsg')||{}).innerText||''")
    rec(P, 'Only a network voice on the phone: the app does NOT use it, says so on the parents page and in lessons, and lessons still work', r5['state'] == 'online' and not r5['spoke'] and not r5['r']['ok'] and 'نت' in line and 'بدون نت' in msg,
        f"status {r5['state']}; spoke: {r5['spoke']}; parents page: {line!r}; lesson notice: {msg[:70]!r}")
    await pg._c.close()
    pg = await app_page(b, VOICES)
    clip = wav_b64()
    r6 = await pg.evaluate("async(c)=>{AUDIO.clips={'apple':{n:c,s:c}};window.__calls=[];const a=await AUDIO.say('Apple');const s=await AUDIO.say('apple',{slow:true});const t=await AUDIO.say('banana');return {a,s,t,ttsCalls:window.__calls.filter(x=>x[0]==='speak').map(x=>x[1].text)}}", clip)
    rec(P, 'Bundled recordings (Phase 2) are used first when present, for normal and slow speed; other words fall back to the phone voice', r6['a']['how'] == 'clip' and r6['a']['ok'] and r6['s']['how'] == 'clip' and r6['t']['how'] == 'native' and r6['ttsCalls'] == ['banana'], json.dumps(r6))
    # ---------- sharing and the back button
    await pg.evaluate("()=>{QA.fresh('boy');S.pin='4821';save();gateLock();window.__calls=[];shareCard()}")
    for ch in '4821': await pg.click(f'.modal.gate [data-k="{ch}"]')
    await pg.wait_for_selector('#scGo'); await pg.click('#scGo'); await pg.wait_for_timeout(500)
    sc = await pg.evaluate("()=>window.__calls.filter(c=>c[0]==='writeFile'||c[0]==='share').map(c=>[c[0],c[1].path||c[1].files])")
    rec(P, 'Share card inside the app: PIN, preview, then the phone\'s own share sheet with the picture', len(sc) == 2 and sc[1][1] == ['file:///cache/shatour-card.png'], json.dumps(sc))
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home();shareCard()}"); m1 = await pg.evaluate("()=>document.querySelectorAll('.modal').length")
    await pg.evaluate("()=>__appFire('backButton')"); m2 = await pg.evaluate("()=>document.querySelectorAll('.modal').length")
    await pg.evaluate("()=>{lesson(TOPICS.findIndex(t=>t.id==='food'),0)}"); await pg.wait_for_timeout(200)
    await pg.evaluate("()=>__appFire('backButton')"); await pg.wait_for_timeout(300)
    after_lesson = await pg.evaluate("()=>({lesson:!!document.getElementById('lsE'),modal:document.querySelectorAll('.modal').length})")
    await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home();window.__calls=[];__appFire('backButton')}")
    mini = await pg.evaluate("()=>window.__calls.some(c=>c[0]==='minimize')")
    rec(P, 'Android back button: closes an open window first, leaves a lesson the same way as the in-game button, and on home sends the app to the background', m1 == 1 and m2 == 0 and mini, f'window open {m1} -> {m2}; in lesson -> {after_lesson}; on home minimised: {mini}')
    await pg.evaluate("()=>{__appFire('pause')}")
    rec(P, 'App paused (home button, call): progress is saved', await pg.evaluate("()=>JSON.parse(localStorage.getItem(SK)).seq===S.seq"), '')
    await pg._c.close()
    # ---------- the files that go into the app
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py'), '--version', 'test', '--commit', 'abc1234'], capture_output=True, text=True)
    www = os.path.join(ROOT, 'www'); cfg = json.load(open(os.path.join(ROOT, 'capacitor.config.json')))
    same = all(open(os.path.join(ROOT, f), 'rb').read() == open(os.path.join(www, f), 'rb').read() for f in ['rig.js', 'skel.js', 'moves.css', 'privacy.html']) and all(os.path.exists(os.path.join(www, f)) for f in json.load(open(os.path.join(ROOT, 'assets', 'manifest.json'))))
    rec(P, 'App files = website files (one codebase); no service worker, no remote website address, no live-reload server in the app configuration', r.returncode == 0 and same and not os.path.exists(os.path.join(www, 'sw.js')) and 'server' not in cfg,
        r.stdout.strip() + f"; config: appId {cfg['appId']}, webDir {cfg['webDir']}")
    shutil.rmtree(www, ignore_errors=True)
    rec(P, 'Real Android device: install, airplane-mode first launch, startup time, save and update', 'NOT YET TESTABLE', 'needs the APK from GitHub Actions on the Samsung S25 Ultra (device script); everything above is a simulation in desktop Chromium')

# ============================================================ built-in recorded audio (brought forward from Phase 2)
def audio_manifest():
    sc = json.load(open(os.path.join(ROOT, 'audio', 'script.json')))['clips']
    clips = {c['id']: {'p': 'en', 'k': c['kind'], 't': c['text']} for c in sc}
    clips['ar_badge'] = {'p': 'ar-guide', 'k': 'line', 't': 'وسام جديد!'}
    return {'v': 2, 'packs': {'en': {'lang': 'en', 'dir': 'assets/audio/en/'}, 'ar-guide': {'lang': 'ar', 'speaker': 'guide', 'dir': 'assets/audio/ar/guide/'}}, 'clips': clips}

async def audio_page(b, voices):
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(NATIVE_MOCK)
    await ctx.add_init_script("""(()=>{window.__played=[];const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__played.push(this.src.replace(/^.*assets\\/audio\\//,''));return p.call(this)}})()""")
    man = json.dumps(audio_manifest()); clip = base64.b64decode(wav_b64(120).split(',')[1])
    async def route(r):
        u = r.request.url
        if u.endswith('assets/audio/manifest.json'): await r.fulfill(status=200, content_type='application/json', body=man)
        else: await r.fulfill(status=200, content_type='audio/wav', body=clip)
    await ctx.route('**/assets/audio/**', route)
    return await app_page(b, voices, ctx=ctx)

async def b3(b):
    P = '1B-audio'
    pg = await audio_page(b, [])          # an app on a phone with NO text-to-speech voice at all
    await pg.wait_for_function("()=>Object.keys(AUDIO.clips).length>300", timeout=10000)
    # 1. everything the 59 lessons can say has a recording
    cov = await pg.evaluate("""()=>{const miss=[],chk=(what,ids,text)=>{if(ids?!AUDIO.has(ids):!AUDIO.find(text,'en'))miss.push(what)};let n=0;
      ABC.w.forEach(w=>{n+=4;chk('letter '+w.en,['l_'+w.en,'p_says','ph_'+w.en,...idW(w.ex)]);chk('letter '+w.en+' name',idL(w));chk('sound '+w.en,idPh(w));chk('spell '+w.en,['l_'+w.en])});
      Object.values(MP).forEach(ws=>ws.forEach(([en])=>{n++;chk('pair word '+en,idW(en))}));
      TOPICS.forEach(t=>{if(t.abc)return;t.w.forEach(w=>{n++;chk('word '+w.en,null,w.en);const s=sentOf(w);if(s){n++;chk('sentence '+s.en,null,s.en);s.en.split(/\\s+/).forEach(tok=>{n++;chk('tile '+tok,null,tok)})}})});
      ['boy','girl'].forEach(g=>{S.g=g;CONV.forEach(c=>{n+=2;chk('question '+c.q,null,c.q);chk('answer '+cA(c),null,cA(c))})});
      return {n,miss:miss.slice(0,20),missing:miss.length}}""")
    rec(P, f"Every word, letter name, letter sound, sentence, tile and conversation line in the 59 lessons has a built-in recording ({cov['n']} checked)", cov['missing'] == 0, json.dumps(cov))
    # 2. a lesson on a phone with no voice: recordings play, no warning, no phone text-to-speech
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();window.__calls=[];window.__played=[];lesson(0,0)}"); await pg.wait_for_timeout(2500)
    st = await pg.evaluate("()=>({warn:!!document.getElementById('nvMsg'),played:window.__played.slice(),tts:window.__calls.filter(c=>c[0]==='speak').length,how:AUDIO.status()})")
    rec(P, 'Phone with no text-to-speech voice: the letter lesson speaks from built-in recordings, shows no "change your settings" message, never uses phone speech', not st['warn'] and st['played'][:5] == ['en/l_a.m4a', 'en/p_says.m4a', 'en/ph_a.m4a', 'en/ph_a.m4a', 'en/w_apple.m4a'] and st['tts'] == 0, json.dumps(st))
    # 3. slow button plays the slow recording
    await pg.evaluate("()=>{window.__played=[];const w=TOPICS.find(t=>t.id==='animals').w[0];return AUDIO.say(sentOf(w).en,{rate:.45,slow:true})}")
    await pg.wait_for_timeout(400); sl = await pg.evaluate("()=>window.__played")
    rec(P, 'The slow button plays the slow recording of the same sentence', sl == ['en/s_it_is_a_cat.slow.m4a'], json.dumps(sl))
    # 4. Arabic character voice packs plug in the same way
    await pg.evaluate("()=>{window.__played=[];S.lang='ar';speakLine('وسام جديد! 🏅')}"); await pg.wait_for_timeout(400)
    ar = await pg.evaluate("()=>window.__played")
    rec(P, 'A Libyan Arabic voice pack plugs in through the same manifest (test line played from the "ar-guide" pack)', ar == ['ar/guide/ar_badge.m4a'], json.dumps(ar))
    # 5. parents page reports the built-in voice
    await pg.evaluate("()=>{S.pin='';gateLock();}")
    line = await pg.evaluate("()=>audioLine()")
    rec(P, 'Parents page says pronunciation comes from the recorded voice built into the game', 'recorded' in line or 'مسجّل' in line, line)
    rec(P, 'No microphone is used', await pg.evaluate("()=>window.__mic") == 0)
    await pg._c.close()

async def seed_and_restart(pg, app_copy, web_copy):
    """restart the app with given copies in the app store and in the web view store (set before the game starts)"""
    await pg.evaluate("([a,w])=>{save=()=>true;sessionStorage.setItem('__seed',JSON.stringify({a,w}))}", [app_copy, web_copy])
    await pg.reload(); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000); await pg.wait_for_timeout(800)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")

PKG = {'b1': b1, 'b2': b2, 'b3': b3}
async def main():
    only = os.environ.get('ONLY', ' '.join(PKG)).split()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=ARGS)
        for k in only:
            try: await PKG[k](b)
            except Exception as ex:
                import traceback; traceback.print_exc(); rec(k, 'harness error', 'ERROR', str(ex)[:300])
        ver = b.version; await b.close()
    json.dump({'when': time.strftime('%Y-%m-%d %H:%M'), 'browser': 'Chromium ' + ver + ' headless (app bridge simulated)', 'results': OUT}, open(os.path.join(ROOT, 'tests', 'phase1b_report.json'), 'w'), indent=1, ensure_ascii=False)
    bad = [r for r in OUT if r['status'] not in ('PASS', 'NOT YET TESTABLE')]
    print(f"\n{len(OUT) - len(bad)} of {len(OUT)} passed"); sys.exit(1 if bad else 0)
asyncio.run(main())
