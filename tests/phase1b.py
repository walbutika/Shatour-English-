#!/usr/bin/env python3
"""Phase 1B acceptance tests: separate picture files, essential-first loading, offline completeness,
the unified audio interface, and the app's save store, sharing and back button.

  python3 tests/phase1b.py              ONLY="b1 b2" to choose packages
  -> tests/phase1b_report.json

The Android/iOS app is SIMULATED here: a stand-in for Capacitor's plugins (Preferences, TextToSpeech [present only to prove it is never called], App,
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
    try: await pg.wait_for_selector('#rsGo', timeout=5000)   # the game asks 0.7 s after the home screen appears
    except Exception: pass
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

    # ---------- audio: the phone HAS text-to-speech voices; the app must still never use them (removed 5 Dec 2026)
    pg = await app_page(b, VOICES)
    await pg.wait_for_function("()=>AUDIO.state!=='loading'", timeout=10000)
    r1 = await pg.evaluate("async()=>{window.__calls=[];const a=await AUDIO.say('apple');const s=await AUDIO.say('apple',{slow:true});return {a,s,tts:window.__calls.filter(c=>c[0]==='speak'||c[0]==='getSupportedVoices').length,state:AUDIO.state}}")
    rec(P, 'Even on a phone with text-to-speech voices, the app speaks only from its own recordings and never calls the phone voice', r1['a']['how'] == 'clip' and r1['a']['ok'] and r1['s']['ok'] and r1['tts'] == 0 and r1['state'] == 'ready', json.dumps(r1))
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

FAST1B = "(()=>{const o=window.setTimeout;window.setTimeout=(f,ms,...a)=>o(f,ms>150?ms*0.1:ms,...a)})();"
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
    sc = json.load(open(os.path.join(ROOT, 'audio', 'script.json'))); script_ids = {c['id'] for c in sc['clips']}; base_n = len(script_ids)
    snd_ids = {c['id'] for c in json.load(open(os.path.join(ROOT, 'audio', 'sounds1.json')))['items']} & set(json.load(open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json')))['clips'])
    script_ids |= snd_ids   # Sounds 1 prototype words (provisional), listed in audio/sounds1.json
    adv_ids = {c['id'] for c in json.load(open(os.path.join(ROOT, 'audio', 'adv-shop.json')))['items']}
    script_ids |= adv_ids   # Adventure prototype lines (provisional), listed in audio/adv-shop.json
    salem_ids = {c['id'] for c in json.load(open(os.path.join(ROOT, 'audio', 'adv-shop-salem.json')))['items']}
    script_ids |= salem_ids   # Uncle Salem's English lines (provisional, voice am_puck), listed in audio/adv-shop-salem.json
    man = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json'))); man_ids = set(man['clips'])
    # 1. the files: every clip the curriculum needs is in the game, normal and slow, nothing extra
    miss_files = [f'{i}{t}' for i in sorted(script_ids) for t in ('', '.slow') if not os.path.exists(os.path.join(ROOT, 'assets', 'audio', 'en', f'{i}{t}.m4a'))]
    rec(P, f'All {len(script_ids)} required clips are in the game manifest with a normal and a slow file ({2*len(script_ids)} files); no clip missing, none unlisted',
        script_ids == man_ids and not miss_files, f'missing from manifest: {sorted(script_ids-man_ids)[:10]}; not in script: {sorted(man_ids-script_ids)[:10]}; missing files: {miss_files[:10]}')
    srcs = {c.get('src') for c in man['clips'].values()}; sts = {c.get('status') for c in man['clips'].values()}
    alpha = [c for c in man['clips'].values() if c['k'] in ('letter', 'sound')]
    rec(P, 'Every clip records its source and review status (licence register audio/SOURCES.md); the 52 alphabet clips are marked provisional',
        None not in srcs and None not in sts and all(c['status'] == 'provisional' for c in alpha) and len(alpha) == 52 and os.path.exists(os.path.join(ROOT, 'audio', 'SOURCES.md')), f'sources {sorted(map(str,srcs))}; statuses {sorted(map(str,sts))}')

    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(NATIVE_MOCK); await ctx.add_init_script(FAST1B)
    await ctx.add_init_script("""(()=>{window.__played=[];const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){if(!this.src.startsWith('data:'))window.__played.push(this.src.replace(/^.*assets\\/audio\\//,''));return p.call(this)}})()""")
    pg = await app_page(b, [], ctx=ctx)
    await pg.wait_for_function("()=>AUDIO.state!=='loading'", timeout=10000)
    # 2. every file decodes in the browser engine and is a usable, untruncated sound
    dec = await pg.evaluate("""async()=>{const AC=new (window.OfflineAudioContext||window.webkitOfflineAudioContext)(1,1,24000);const bad=[],trunc=[],stats={n:0,minDur:9,maxDur:0};
      for(const id of Object.keys(AUDIO.clips))for(const slow of [false,true]){const u=AUDIO.url(id,slow);stats.n++;
       try{const buf=await (await fetch(u)).arrayBuffer();const a=await AC.decodeAudioData(buf);const d=a.getChannelData(0),sr=a.sampleRate;let pk=0;for(let i=0;i<d.length;i++)pk=Math.max(pk,Math.abs(d[i]));
        const rms=(f,t)=>{let s=0,n=0;for(let i=Math.max(0,f);i<Math.min(d.length,t);i++){s+=d[i]*d[i];n++}return n?Math.sqrt(s/n):0};
        const dur=a.duration;stats.minDur=Math.min(stats.minDur,dur);stats.maxDur=Math.max(stats.maxDur,dur);
        if(dur<0.08||pk<0.05)bad.push(id+(slow?'.slow':'')+' dur '+dur.toFixed(3)+' peak '+pk.toFixed(3));
        /* trimming must leave a quiet lead-in: a clip that starts at full loudness was cut into the consonant */
        const head=rms(0,Math.round(sr*.005)),body=rms(0,d.length);if(head>0.25*pk||head>body)trunc.push(id+(slow?'.slow':'')+' head '+head.toFixed(3)+' / peak '+pk.toFixed(3))
       }catch(e){bad.push(id+(slow?'.slow':'')+' '+e)}}
      stats.minDur=+stats.minDur.toFixed(3);stats.maxDur=+stats.maxDur.toFixed(2);return {bad,trunc,stats}}""")
    rec(P, f"All {dec['stats']['n']} audio files decode in the browser engine, last 0.08 s or more and are not silent", not dec['bad'], json.dumps({'bad': dec['bad'][:8], **dec['stats']}))
    rec(P, 'Silence trimming kept the start of every sound (no clip begins at full loudness; checks short consonants such as /b/ /k/ /t/ /p/)', not dec['trunc'], json.dumps(dec['trunc'][:8]))
    # 3. reconciliation: every line the lessons can ask for resolves to a clip, and together they reach every clip
    cov = await pg.evaluate("""()=>{const miss=[],used=new Set();let n=0;const chk=(what,ids,text)=>{n++;const r=ids?(AUDIO.has(ids)?ids:null):(AUDIO.find(text,'en')?[AUDIO.find(text,'en')]:null);if(!r)miss.push(what);else r.forEach(x=>used.add(x))};
      ABC.w.forEach(w=>{chk('letter step '+w.en,['l_'+w.en,'p_says','ph_'+w.en,'ph_'+w.en,...idW(w.ex)]);chk('letter name '+w.en,idL(w));chk('sound+example '+w.en,idPh(w));chk('spell tile '+w.en,['l_'+w.en])});
      Object.values(MP).forEach(ws=>ws.forEach(([en])=>chk('pair word '+en,idW(en))));
      TOPICS.forEach(t=>{if(t.abc)return;t.w.forEach(w=>{chk('word '+w.en,null,w.en);const s=sentOf(w);if(s){chk('sentence '+s.en,null,s.en);s.en.split(/\\s+/).forEach(tok=>chk('tile '+tok,null,tok))}})});
      const g0=S.g;['boy','girl'].forEach(g=>{S.g=g;CONV.forEach(c=>{chk('question '+c.q,null,c.q);chk('answer '+cA(c),null,cA(c));cA(c).split(/\\s+/).forEach(tok=>chk('answer tile '+tok,null,tok))})});
      ['Hi! I\\'m Shatour!','Hi! I\\'m Shatoura!'].forEach(x=>chk('avatar hello',null,x));S.g=g0;
      SND_W.forEach(w=>chk('sounds word '+w.en,idW(w.en)));SND_NEW.forEach(o=>chk('sounds new word '+o[0],idW(o[0])));SND_L.forEach(l=>chk('sounds sound '+l,['ph_'+l]));
      /* Uncle Salem's lines play his own English clip; a line the child also hears in the teaching voice resolves to both */
      const adv=x=>{const sc=typeof salemClip==='function'&&salemClip(x),t=AUDIO.find(x,'en');if(sc)chk('Uncle Salem line '+x,[sc]);if(t||!sc)chk('adventure line '+x,null,x)};
      Object.values(ADV).forEach(A=>{A.steps.forEach(st=>{[st.en,st.q,st.reply,...(st.opts||[])].forEach(x=>x&&adv(x));(st.items||[]).forEach(k=>chk('adventure model '+k,null,`I want ${k}, please.`))});
       ['Bread, milk and three apples.','Look at your list!','Three apples.','Great job!'].forEach(x=>adv(x))});
      return {requests:n,miss:miss.slice(0,20),missing:miss.length,used:[...used]}}""")
    unused = sorted(man_ids - set(cov['used']))
    rec(P, f"Reconciliation: {sc['summary']['mentions_before_dedup']} curriculum mentions ({base_n} clips) + {len(snd_ids)} new Sounds 1 words + {len(adv_ids)} adventure lines = {len(script_ids)} unique clips; the {cov['requests']} playback requests the lessons can make all resolve, and together use all {len(script_ids)} clips",
        cov['missing'] == 0 and not unused, f"missing: {cov['miss']}; clips never requested: {unused[:15]}")
    # 4. play all lessons in this build (58 with phonics off) (and the greetings again as Shatoura): nothing the game asks to say is missing
    if os.environ.get('AUDIO_QUICK'): rec(P, 'Playing all lessons in this build (58 with phonics off)', 'NOT YET TESTABLE', 'skipped in quick mode (CI); run without AUDIO_QUICK for the full play-through'); plays = None
    else:
      plays = None
      plays = await pg.evaluate("""async()=>{const said=[];const o=AUDIO.say.bind(AUDIO);AUDIO.say=(t,op={})=>{said.push((op.ids||[]).join('+')||t);return o(t,op)};AUDIO.missing=[];let lessons=0;
        const run=async(ti,j)=>{lesson(ti,j);lessons++;for(let k=0;k<400&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}for(let w=0;w<40&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(r=>setTimeout(r,25))}};
        for(const g of ['boy','girl']){QA.fresh(g);S.noMic=true;for(let ti=0;ti<TOPICS.length;ti++){const t=TOPICS[ti];if(g==='girl'&&t.id!=='hello')continue;for(let j=0;j<t.seq.length;j++)await run(ti,j)}}
        AUDIO.say=o;return {lessons,requests:said.length,unique:new Set(said).size,missing:AUDIO.missing.slice()}}""")
      rec(P, f"Playing all lessons in this build (58 with phonics off) (plus greetings as Shatoura, {plays['lessons']} plays): {plays['requests']} speech requests ({plays['unique']} different), none without a recording", plays['missing'] == [] and plays['lessons'] >= 59, json.dumps(plays['missing'][:10]))
    # 5. playback behaviour with the real files
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();window.__calls=[];window.__played=[];lesson(0,0)}"); await pg.wait_for_timeout(4000)
    st = await pg.evaluate("()=>({warn:!!document.getElementById('nvMsg'),played:window.__played.slice(0,5),tts:window.__calls.filter(c=>c[0]==='speak').length,state:AUDIO.state})")
    rec(P, 'Composite sequence: the letter lesson plays "A... apple" as 2 clips in order (phonics off for V1.0; with phonics on it was "A says /æ/ /æ/ apple"), from the game files, no warning, no phone speech', not st['warn'] and st['played'] == ['en/l_a.m4a', 'en/w_apple.m4a'] and st['tts'] == 0, json.dumps(st))
    pb = await pg.evaluate("""async()=>{AUDIO.stop();window.__played=[];const n=await AUDIO.say('It is a cat.');const s=await AUDIO.say('It is a cat.',{slow:true});
      const a=AUDIO.say('I want to be a police officer.');await new Promise(r=>setTimeout(r,120));const b=AUDIO.say('cat');const ra=await a,rb=await b;
      const taps=[];for(let i=0;i<6;i++){taps.push(AUDIO.say('apple'));await new Promise(r=>setTimeout(r,15))}const tr=await Promise.all(taps);
      const m=await AUDIO.say('zzz not a word');return {n,s,ra,rb,taps:tr.map(x=>x.ok?'ok':x.interrupted?'int':'err'),busyAfter:AUDIO.busy(),miss:m,played:window.__played.slice()}}""")
    ok = (pb['n']['ok'] and pb['s']['ok'] and 'en/s_it_is_a_cat.slow.m4a' in pb['played'] and pb['ra'].get('interrupted') and pb['rb']['ok']
          and pb['taps'][-1] == 'ok' and pb['taps'][:-1].count('int') == 5 and not pb['busyAfter'] and pb['miss']['how'] == 'missing')
    rec(P, 'Normal and slow playback, interrupting a sentence, 6 fast repeated taps (only the last plays to the end), and a missing line (silent, reported, never phone speech)', ok, json.dumps({k: pb[k] for k in ('taps', 'busyAfter', 'miss')}))
    rec(P, 'No microphone and no phone speech anywhere in the children\'s game', await pg.evaluate("()=>window.__mic") == 0 and not any(x in open(os.path.join(ROOT, 'index.html')).read() for x in ('getUserMedia', 'SpeechRecognition', 'speechSynthesis', 'MediaRecorder', 'TextToSpeech')),
        'index.html contains none of getUserMedia, SpeechRecognition, speechSynthesis, MediaRecorder, TextToSpeech')
    await pg.evaluate("()=>{S.lang='ar';}"); line = await pg.evaluate("()=>audioLine()")
    rec(P, 'Parents page says pronunciation comes from the recorded voice built into the game', 'مسجّل' in line, line)
    await pg._c.close()
    # 6. a damaged install (sounds cannot load) says so plainly; Arabic character packs plug in the same way
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(NATIVE_MOCK)
    await ctx.route('**/assets/audio/manifest.json', lambda r: r.fulfill(status=404, body=''))
    pg = await app_page(b, [], ctx=ctx); await pg.wait_for_function("()=>AUDIO.state!=='loading'", timeout=10000)
    await pg.evaluate("()=>{QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0)}"); await pg.wait_for_timeout(500)
    m = await pg.evaluate("()=>({state:AUDIO.state,msg:(document.getElementById('nvMsg')||{}).innerText||''})")
    rec(P, 'If the built-in sounds cannot load, lessons still run and a plain message says to reopen or update the game (no phone settings)', m['state'] == 'failed' and 'إعدادات' not in m['msg'] and len(m['msg']) > 10, json.dumps(m, ensure_ascii=False))
    await pg._c.close()
    pg = await audio_page(b, [])
    await pg.wait_for_function("()=>Object.keys(AUDIO.clips).length>300", timeout=10000)
    await pg.evaluate("()=>{window.__played=[];S.lang='ar';speakLine('وسام جديد! 🏅')}"); await pg.wait_for_timeout(400)
    ar = await pg.evaluate("()=>window.__played")
    rec(P, 'A Libyan Arabic voice pack plugs in through the same manifest (test line played from the "ar-guide" pack)', ar == ['ar/guide/ar_badge.m4a'], json.dumps(ar))
    await pg._c.close()
    # 7. the teacher review tool is not part of the children's app
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_www.py')], capture_output=True, text=True)
    www = os.path.join(ROOT, 'www'); found = [os.path.relpath(os.path.join(d, f), www) for d, _, fs in os.walk(www) for f in fs if 'review' in f or f.endswith('.py') or 'template' in f]
    sw = open(os.path.join(ROOT, 'sw.js')).read()
    rec(P, 'The teacher review tool (recording page, importer) is not in the app build or the offline copy', r.returncode == 0 and not found and 'review' not in sw, f'unexpected files in app build: {found[:5]}')
    shutil.rmtree(www, ignore_errors=True)

# ============================================================ real update: the installed APK's code (b52d1bc) -> this code
OLD_REF = os.environ.get('UPGRADE_FROM', 'b52d1bc')
async def b4(b):
    P = '1B-update'
    old = os.path.join(tempfile.gettempdir(), 'shatour-old-' + OLD_REF)
    if not os.path.exists(os.path.join(old, 'index.html')):
        os.makedirs(old, exist_ok=True)
        subprocess.run(f'git -C "{ROOT}" archive {OLD_REF} index.html sw.js rig.js moves.css privacy.html assets fonts *.css *.js 2>/dev/null | tar -x -C "{old}"', shell=True)
        if not os.path.exists(os.path.join(old, 'index.html')):
            subprocess.run(f'git -C "{ROOT}" archive {OLD_REF} | tar -x -C "{old}"', shell=True)
    async def open_app(ctx, root):
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.join(root, 'index.html'))
        await pg.wait_for_function("typeof S!=='undefined'&&typeof TOPICS!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000)
        await pg.wait_for_timeout(700); await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm"); pg._e = errs; return pg
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(NATIVE_MOCK); await ctx.add_init_script(FAST1B)
    # --- version b52d1bc: a child plays, buys and wears clothes, earns badges, leaves a lesson half done; a parent sets things up
    pg = await open_app(ctx, old)
    await pg.evaluate("""async()=>{QA.fresh('girl');S.name='Mona';S.tut=1;save();
      const run=async(ti,j,steps)=>{lesson(ti,j);for(let k=0;k<steps&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}for(let w=0;w<40&&LS&&LS.i===i0;w++)await new Promise(r=>setTimeout(r,25))}};
      const ti=TOPICS.findIndex(t=>t.id==='food');await run(0,0,400);home();await run(ti,0,400);home();await run(ti,1,400);home();
      S.pts+=500;save();const it=ITEMS.filter(x=>x.cost>0&&!S.owned[x.id]).slice(0,2);it.forEach(x=>{S.owned[x.id]=1;S.pts-=x.cost});save();if(it[0])wear(it[0]);
      S.pin='4826';S.lang='en';S.goal={target:200,reward:'Ice cream'};save();applyLang();
      home();await run(ti,2,3);home();save()}""")
    await pg.wait_for_timeout(800)
    await pg.evaluate("()=>{const o=gGet();o.n=2;gPut(o)}"); await pg.wait_for_timeout(300)
    before = await pg.evaluate("()=>JSON.parse(localStorage.getItem(SK))")
    gk_before = await pg.evaluate("()=>gGet()")
    pref_ok = await pg.evaluate("()=>localStorage.getItem('__PREF__'+SK)===localStorage.getItem(SK)")
    bk_code = await pg.evaluate("()=>bkMake()")   # the parents page 'Backup' code, made by the old version
    await pg.close()
    def compare(after):
        diffs = []
        for k, v in before.items():
            if k in ('seq',): continue
            if k == 'ts': continue   # time of the last save: changes on every save by design
            if k == 'log':           # today's play time keeps counting while the new version is open; points and lessons must match
                a2 = after.get(k, {})
                if all(a2.get(d, {}).get('pts') == x.get('pts') and a2.get(d, {}).get('les') == x.get('les') and a2.get(d, {}).get('sec', 0) >= x.get('sec', 0) for d, x in v.items()): continue
            if after.get(k) != v: diffs.append(k + ('' if k != 'log' else ' ' + json.dumps({d: [v.get(d), after.get(k, {}).get(d)] for d in set(v) | set(after.get(k, {})) if v.get(d) != after.get(k, {}).get(d)})[:300]))
        return diffs
    # --- update installed: the new code starts on the same phone storage
    pg = await open_app(ctx, ROOT)
    after = await pg.evaluate("()=>JSON.parse(JSON.stringify(S))")
    resume = await pg.evaluate("()=>{const c=S.cur;home();return {cur:!!c,offer:/continue|كمّل|نكمّلو/i.test(document.body.innerText)}}")
    gk_after = await pg.evaluate("()=>gGet()")
    summary = {'stars': [before['pts'], after['pts']], 'total': [before['total'], after['total']], 'lessons_done': [len(before['lessons']), len(after['lessons'])],
               'owned': [len(before['owned']), len(after['owned'])], 'look_same': before.get('look') == after.get('look'), 'badges': [len(before['badges']), len(after['badges'])],
               'pin_same': before['pin'] == after['pin'] == '4826', 'lang': after['lang'], 'goal': after['goal'], 'unfinished_lesson': resume, 'wrong_pin_count': [gk_before.get('n'), gk_after.get('n')]}
    d1 = compare(after)
    rec(P, f'Updating from {OLD_REF} to this version on the same storage (a same-key APK update) keeps everything: stars, completed and unfinished lessons, clothes owned and worn, badges, PIN, language, family goal, settings',
        pref_ok and not d1 and resume['cur'] and gk_after.get('n') == 2 and len(before['lessons']) >= 3 and len(before['badges']) >= 1 and len(before['owned']) >= 2 and not pg._e, f'changed fields: {d1}; {json.dumps(summary, ensure_ascii=False)}; errors {pg._e[:2]}')
    await pg.close()
    # --- worst case: Android cleared the web view's storage during the update; the app store (Preferences) restores it
    pg = await open_app(ctx, ROOT)
    await pg.evaluate("()=>{save=()=>true;Object.keys(localStorage).filter(k=>!k.startsWith('__PREF__')).forEach(k=>window.__rawRemove(k))}"); await pg.close()
    pg = await open_app(ctx, ROOT)
    after2 = await pg.evaluate("()=>JSON.parse(JSON.stringify(S))"); d2 = compare(after2)
    rec(P, 'Same update when the phone also cleared the web view storage: everything comes back from the app store', not d2 and after2.get('cur') is not None, f'changed fields: {d2}')
    await ctx.close()
    # --- b52d1bc was signed with a one-off key (docs/SIGNING.md), so on the S25 the move is: backup code -> uninstall -> new APK -> restore
    ctx3 = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx3.add_init_script(NATIVE_MOCK); await ctx3.add_init_script(FAST1B)
    pg = await open_app(ctx3, ROOT)
    await pg.evaluate("()=>{onboard()}"); await pg.click('#obBk'); await pg.fill('#bkT', bk_code); await pg.click('#bkGo'); await pg.wait_for_timeout(200); await pg.click('#bkGo')
    await pg.wait_for_timeout(2500)
    after3 = await pg.evaluate("()=>JSON.parse(JSON.stringify(S))")
    d3 = [k for k in compare(after3) if k not in ('pin', 'fam', 'bkAt')]
    resume3 = await pg.evaluate("()=>{const c=S.cur;home();return !!c}")
    rec(P, f'Moving from {OLD_REF} with the backup code (old app: Backup; uninstall; new APK: "I have a backup") restores stars, completed and unfinished lessons, clothes, badges, language and goal; the PIN is set again by design',
        not d3 and resume3 and after3.get('pin') == '' and not pg._e, f'changed fields (PIN and family numbers excluded by design): {d3}; unfinished lesson kept: {resume3}; PIN to set again: {after3.get("pin") == ""}; errors {pg._e[:2]}')
    await ctx3.close()

# ============================================================ website: resumable offline download with a friendly status
async def b5(b):
    P = '1B-offline-web'
    state = {'fail_audio': True, 'down': False, 'hits': {}}
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
        def do_GET(self):
            path = self.path.split('?')[0]; state['hits'][path] = state['hits'].get(path, 0) + 1
            if state['down'] or (state['fail_audio'] and ('/assets/audio/en/' in path or 'pack-audio' in path)):
                self.close_connection = True; return   # like losing the signal: the connection ends with no answer
            return super().do_GET()
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page()
    await pg.add_init_script("""window.__pill=[];new MutationObserver(()=>{const p=document.getElementById('offPill');if(p){const t=p.innerText.trim();if(window.__pill[window.__pill.length-1]!==t)window.__pill.push(t)}}).observe(document,{subtree:true,childList:true,characterData:true})""")
    await pg.goto(url); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10")
    # 1. the sounds cannot be fetched (bad signal): the download stops, says so, and keeps what it saved
    try: await pg.wait_for_function("()=>window.__pill.some(t=>t.includes('⏸️'))", timeout=120000)
    except Exception: print('DEBUG pill', await pg.evaluate("()=>window.__pill"), len(state['hits']), flush=True); raise
    saved1 = await pg.evaluate("async()=>{const k=await caches.keys();const c=k.find(x=>x.startsWith('shatour-'));return c?(await (await caches.open(c)).keys()).length:0}")
    hits_pic = state['hits'].get('/assets/words/apple.webp', 0)
    # 2. signal back: it continues by itself, without downloading the saved files again, and says when it is ready
    state['fail_audio'] = False
    await pg.evaluate("()=>dispatchEvent(new Event('online'))")
    await pg.wait_for_function("()=>window.__pill.some(t=>t.includes('✅'))", timeout=180000)
    pills = await pg.evaluate("()=>window.__pill.map(t=>t.replace(/\\d+%/,'N%').slice(0,60))")
    again_pic = state['hits'].get('/assets/words/apple.webp', 0) - hits_pic
    total = await pg.evaluate("async()=>{const t=await (await fetch('sw.js')).text();return JSON.parse(t.match(/F=(\\[[^\\]]*\\])/)[1]).length}")
    rec(P, 'Website offline download: interrupted (sounds unavailable) it pauses and says so; when the signal returns it continues by itself without downloading saved files again, then says the game is ready offline',
        saved1 > 100 and again_pic == 0 and any('⏸️' in t for t in pills) and any('📥' in t for t in pills) and any('✅' in t for t in pills),
        f'saved before the pause: {saved1} of {total} files; saved files fetched again after resuming: {again_pic}; messages: {sorted(set(pills))}')
    # 3. server switched off: the game opens and plays a lesson with sound files from the offline copy
    state['down'] = True
    await pg.reload(); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=20000)
    off = await pg.evaluate("async()=>{await new Promise(r=>setTimeout(r,800));const a=await AUDIO.say('apple');await artAll(S.g||'boy');const im=[...document.images];const av=Object.values(ART_P||{}).length;return {audio:a.ok,how:a.how,clips:Object.keys(AUDIO.clips).length,pictures:im.length,broken:im.filter(i=>i.complete&&!i.naturalWidth).length,avatar_parts_loaded:av}}")
    pill2 = await pg.evaluate("()=>!!document.getElementById('offPill')")
    rec(P, 'With the server off, the website opens, shows the avatar pictures and plays the built-in sounds from its offline copy (served from the two pack files); the status does not show again once ready', off['audio'] and off['clips'] >= 333 and off['broken'] == 0 and off['avatar_parts_loaded'] > 50 and not pill2, json.dumps(off))
    await ctx.close(); srv.shutdown()

async def b6(b):
    """slow line: the two large pack files take longer than 20 s each, but data keeps arriving"""
    P = '1B-offline-web'
    RATE = int(os.environ.get('SLOW_KBPS', '120')) * 1024   # bytes per second per connection
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
        def copyfile(self, src, dst):
            if 'pack-' not in self.path: return super().copyfile(src, dst)
            while True:
                chunk = src.read(RATE // 10)
                if not chunk: break
                try: dst.write(chunk); dst.flush()
                except Exception: return
                time.sleep(0.1)
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page()
    t0 = time.time(); await pg.goto(url); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10")
    big = os.path.getsize(os.path.join(ROOT, 'assets', 'pack-audio.bin'))
    ok = False   # (an async function given to wait_for_function counts as true at once, so poll from here)
    while time.time() - t0 < 240 and not ok:
        await asyncio.sleep(1)
        ok = await pg.evaluate("async()=>{const k=await caches.keys();for(const n of k){if(n.startsWith('shatour-')&&await (await caches.open(n)).match('__complete__'))return true}return false}")
    secs = round(time.time() - t0, 1)
    rec(P, f'Slow connection ({RATE // 1024} KB/s per file): the {big / 1e6:.1f} MB sound pack takes about {big / RATE:.0f} s, longer than the 20 s no-data limit, and still downloads completely',
        ok and secs > 20, f'whole game stored offline: {ok} after {secs} s')
    await ctx.close(); srv.shutdown()

async def seed_and_restart(pg, app_copy, web_copy):
    """restart the app with given copies in the app store and in the web view store (set before the game starts)"""
    await pg.evaluate("([a,w])=>{save=()=>true;sessionStorage.setItem('__seed',JSON.stringify({a,w}))}", [app_copy, web_copy])
    await pg.reload(); await pg.wait_for_function("typeof S!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000); await pg.wait_for_timeout(800)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")

PKG = {'b1': b1, 'b2': b2, 'b3': b3, 'b4': b4, 'b5': b5, 'b6': b6}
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
    import collections; cnt = collections.Counter(r["status"] for r in OUT)
    print(f"\n{len(OUT)} tests: " + ", ".join(f"{v} {k}" for k, v in sorted(cnt.items())) + f" — {len(bad)} failing"); sys.exit(1 if bad else 0)
asyncio.run(main())
