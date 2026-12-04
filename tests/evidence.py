#!/usr/bin/env python3
"""Phase 0.1 evidence tests: things the independent review asked to be proven, not assumed.

  python3 tests/evidence.py        -> prints results, writes tests/evidence/evidence.json

E1  storage failure is silent             (R3)
E2  child-facing exits without a parent gate (D4/R8: share card, WhatsApp report, first PIN)
E3  reflow at 320 px width (text enlargement proxy)   (D11)
E4  interrupted lesson                    (lifecycle)
E5  performance breakdown with exact settings          (D1)
E6  memory over repeated play             (R7, browser only)
E7  offline cache update: forgotten version bump serves old helper files   (R6)
E8  reduced-motion preference ignored     (accessibility)
E9  level boundaries 1-30                 (D6)
Random numbers are seeded (SEED, default 12345) so runs are repeatable.
"""
import asyncio, os, json, time, gzip, shutil, tempfile, threading, http.server, socketserver, functools
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
SEED = int(os.environ.get('SEED', '12345'))
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
SEEDJS = "(()=>{let s=%d;Math.random=()=>{s=(s*16807)%%2147483647;return (s-1)/2147483646}})();" % SEED
OUT = []
def rec(i, name, status, data):
    OUT.append({'id': i, 'check': name, 'status': status, 'data': data}); print(f'[{i}] {status:9} {name}\n      {json.dumps(data, ensure_ascii=False)[:400]}')

def serve(directory):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=directory))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv

async def game(b, w=390, h=844, url=URL):
    ctx = await b.new_context(viewport={'width': w, 'height': h}); await ctx.add_init_script(SEEDJS)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(url); await pg.wait_for_function('typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1200)
    await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm"); await pg.evaluate("()=>{speak=()=>{};afterSpeech=(f,m)=>setTimeout(f,m)}")
    pg._e = errs; pg._c = ctx; return pg

async def e1(b):
    pg = await game(b)
    r = await pg.evaluate("""()=>{QA.fresh('boy');S.pts=50;save();const o=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('QuotaExceededError','QuotaExceededError')};
      S.pts=999;save();addPts(5);const warned=[...document.querySelectorAll('.modal,.toast,.bubble.on,#saveWarn')].map(e=>e.innerText).join('|');Storage.prototype.setItem=o;
      return {inMemory:S.pts,onDisk:JSON.parse(localStorage.getItem(SK)).pts,warningShown:warned.length>0,warningText:warned.slice(0,80)}}""")
    rec('E1', 'Saving while storage is full: progress is lost with no warning', 'CONFIRMED' if not r['warningShown'] and r['onDisk'] != r['inMemory'] else 'NOT SEEN', r)
    await pg._c.close()

async def e2(b):
    pg = await game(b)
    r = await pg.evaluate("""async()=>{QA.fresh('boy');S.fam={k:'testkey',id:'f1',an:'Mum',ar:'',aph:'0911111111',ap:false,m:{},rev:{},g:[],seen:{}};S.pin='1234';save();home();
      const exits=[];window.__shared=null;navigator.share=async d=>{window.__shared=d};navigator.canShare=()=>true;
      const a0=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){exits.push(this.href.slice(0,40))};
      const ids=[...document.querySelectorAll('#app button[id]')].map(b=>b.id);
      document.getElementById('hShare').click();await new Promise(r=>setTimeout(r,2500));
      const rep=document.getElementById('hRep');if(rep){rep.click();const m=document.querySelector('.modal [data-m]');if(m)m.click()}
      HTMLAnchorElement.prototype.click=a0;
      return {homeButtons:ids,shareSheetOpenedWithoutPin:!!window.__shared,sharedText:window.__shared&&(window.__shared.text||window.__shared.title||'(image)'),whatsappOpenedWithoutPin:exits}}""")
    rec('E2a', 'Child can open the phone share menu from home with no parent gate', 'CONFIRMED' if r['shareSheetOpenedWithoutPin'] else 'NOT SEEN', r)
    rec('E2b', 'Child can open WhatsApp with a progress report from home with no parent gate', 'CONFIRMED' if r['whatsappOpenedWithoutPin'] else 'NOT SEEN', {'opened': r['whatsappOpenedWithoutPin']})
    f = await pg.evaluate("""()=>{QA.fresh('boy');S.pin='';save();parent();for(const d of '11111111')[...document.querySelectorAll('[data-k]')].find(x=>x.dataset.k===d).click();return {pinSetByWhoeverOpensFirst:S.pin==='1111',parentPageOpen:!!document.getElementById('micT')}}""")
    rec('E2c', 'The first person to open the parents page sets the PIN (no adult check)', 'CONFIRMED' if f['pinSetByWhoeverOpensFirst'] else 'NOT SEEN', f)
    await pg._c.close()

async def e3(b):
    pg = await game(b, 320, 640)
    scr = {'home': "QA.fresh('boy');home()", 'map': "map()", 'lesson': "lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.i=1;step()", 'shop': "shop('top')", 'parents': "if(window.gPass)gPass();dash()", 'finished': "lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.earned=26;finishLesson()"}
    res = {}
    for k, js in scr.items():
        await pg.evaluate("()=>document.querySelectorAll('.modal').forEach(m=>m.remove())"); await pg.evaluate(f"()=>{{{js}}}"); await pg.wait_for_timeout(500)
        res[k] = await pg.evaluate("""()=>{const W=document.documentElement.clientWidth;const over=[...document.querySelectorAll('#app *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.right>W+1||r.left<-1)}).length;return {pageWiderThanScreen:document.documentElement.scrollWidth>W,elementsOutside:over}}""")
    zoom = await pg.evaluate("()=>document.querySelector('meta[name=viewport]').content")
    bad = {k: v for k, v in res.items() if v['pageWiderThanScreen'] or v['elementsOutside']}
    rec('E3', 'At 320 px width (= 400% zoom of 1280 / large text) every screen fits without sideways scrolling', 'PASS' if not bad else 'CONFIRMED PROBLEM', {'screens': res, 'viewport': zoom, 'note': 'pinch-zoom is ' + ('OFF (user-scalable=no in the viewport tag)' if 'user-scalable=no' in zoom else 'allowed by the viewport tag')})
    await pg._c.close()

async def e4(b):
    pg = await game(b)
    await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;save();lesson(TOPICS.findIndex(t=>t.id==='food'),0)}")
    for _ in range(6):
        await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(1400)
    before = await pg.evaluate("()=>({step:LS.i,of:LS.q.length,pts:S.pts})")
    await pg.reload(); await pg.wait_for_function('typeof S!=="undefined"'); await pg.wait_for_timeout(1500)
    after = await pg.evaluate("()=>({screen:document.getElementById('app').innerText.slice(0,40),pts:S.pts,lessonResumable:(typeof LS!=='undefined'&&!!LS&&LS.i>0)||!!document.getElementById('rsGo')})")
    rec('E4', 'Closing the game mid-lesson: stars kept, lesson position lost (restarts from the start)', 'CONFIRMED' if after['pts'] >= before['pts'] and not after['lessonResumable'] else 'NOT SEEN', {'before': before, 'after': after})
    await pg._c.close()

async def e5(b):
    raw = os.path.getsize(os.path.join(ROOT, 'index.html'))
    gz = len(gzip.compress(open(os.path.join(ROOT, 'index.html'), 'rb').read(), 6))
    srv = serve(ROOT); port = srv.server_address[1]; rows = []
    for label, cpu, net in [('desktop CPU, no throttle', 1, None), ('CPU x6, 4G (4 Mbit/s down, 60 ms)', 6, (4e6 / 8, 2e6 / 8, 60)), ('CPU x6, slow 3G (0.4 Mbit/s, 400 ms)', 6, (400e3 / 8, 400e3 / 8, 400))]:
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Network.enable'); await cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
        await cdp.send('Emulation.setCPUThrottlingRate', {'rate': cpu})
        if net: await cdp.send('Network.emulateNetworkConditions', {'offline': False, 'downloadThroughput': net[0], 'uploadThroughput': net[1], 'latency': net[2]})
        await ctx.add_init_script("window.__t={};const _l=window.loadArt;Object.defineProperty(window,'loadArt',{configurable:true,set(f){Object.defineProperty(window,'loadArt',{value:async(...a)=>{const t=performance.now();const r=await f(...a);window.__t.art=performance.now()-t;return r},writable:true})},get(){return undefined}});")
        t0 = time.time(); await pg.goto(f'http://127.0.0.1:{port}/index.html', timeout=400000)
        await pg.wait_for_function("document.getElementById('app')&&document.getElementById('app').innerText.length>20", timeout=400000)
        usable = time.time() - t0
        nav = await pg.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];return {transferKB:Math.round(n.transferSize/1024),responseEnd:Math.round(n.responseEnd),domInteractive:Math.round(n.domInteractive),domContentLoaded:Math.round(n.domContentLoadedEventEnd),load:Math.round(n.loadEventEnd)}}")
        rows.append({'setting': label, 'firstUsableScreen_s': round(usable, 1), **nav}); await ctx.close()
    srv.shutdown()
    rec('E5', 'Startup breakdown (python http.server, no compression; milliseconds from navigation start)', 'MEASURED', {'index.html_bytes': raw, 'gzip_level6_bytes_estimate': gz, 'gzip_saving_pct': round((1 - gz / raw) * 100), 'runs': rows,
        'settings': 'Chromium headless, viewport 390x844, cache disabled, CDP CPU throttling and network emulation as named; GitHub Pages compression not measurable from this sandbox'})

async def e6(b):
    pg = await game(b)
    await pg.evaluate("()=>QA.fresh('boy')")
    ti = await pg.evaluate("()=>TOPICS.findIndex(t=>t.id==='animals')")
    heap = []
    cdp = await pg._c.new_cdp_session(pg)
    for k in range(8):
        await pg.evaluate(f"()=>{{lesson({ti},0)}}")
        for _ in range(40):
            if await pg.evaluate("()=>!!document.getElementById('again')"): break
            await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(250)
        await cdp.send('HeapProfiler.collectGarbage')
        heap.append(await pg.evaluate("()=>Math.round(performance.memory.usedJSHeapSize/1048576*10)/10"))
        await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
    rec('E6', 'JavaScript memory over 8 lessons in a row (MB after each, after garbage collection)', 'MEASURED', {'heapMB': heap, 'growthMB': round(heap[-1] - heap[0], 1), 'note': 'picture (bitmap) memory is not visible to this measure; needs a real device'})
    await pg._c.close()

async def e7(b):
    tmp = tempfile.mkdtemp(); shutil.copytree(ROOT, tmp + '/s', ignore=shutil.ignore_patterns('.git', 'tests'))
    srv = serve(tmp + '/s'); port = srv.server_address[1]
    ctx = await b.new_context(); pg = await ctx.new_page(); await pg.goto(f'http://127.0.0.1:{port}/index.html'); await pg.wait_for_timeout(1500)
    await pg.evaluate("()=>navigator.serviceWorker.register('sw.js')")
    for _ in range(60):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("()=>caches.keys().then(k=>k.length?caches.open(k[0]).then(c=>c.keys()).then(r=>r.length):0)") >= 10: break
    # publish an update WITHOUT bumping the cache version: new index.html + new skel.js
    open(tmp + '/s/skel.js', 'a').write('\nwindow.__SKEL_VERSION="NEW";\n')
    html = open(tmp + '/s/index.html').read().replace('<title>', '<script>window.__HTML_VERSION="NEW"</script><title>', 1); open(tmp + '/s/index.html', 'w').write(html)
    vers = []
    for _ in range(2):
        await pg.reload(); await pg.wait_for_timeout(2500)
        vers.append(await pg.evaluate("()=>({html:window.__HTML_VERSION||'old',skel:window.__SKEL_VERSION||'old'})"))
    rec('E7', 'Update published without changing the cache version: new page loads with OLD helper files', 'CONFIRMED' if vers[-1] == {'html': 'NEW', 'skel': 'old'} else 'DIFFERENT', {'after reload 1, 2': vers, 'why': 'sw.js serves the page network-first but helper files cache-first'})
    await ctx.close(); srv.shutdown(); shutil.rmtree(tmp)

async def e8(b):
    out = {}
    for rm in ['no-preference', 'reduce']:
        ctx = await b.new_context(reduced_motion=rm, viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
        out[rm] = await pg.evaluate("""async()=>{QA.fresh('boy');home();const el=document.querySelector('.avw');playMove(el,'floss',S.look);await new Promise(r=>setTimeout(r,400));
          const css=[...document.styleSheets].flatMap(x=>{try{return [...x.cssRules]}catch(e){return []}}).filter(r=>r.media&&/reduced-motion/.test(r.media.mediaText)).length;
          return {asked:matchMedia('(prefers-reduced-motion: reduce)').matches,runningAnimations:document.getAnimations().filter(a=>a.playState==='running').length,reducedMotionCssRules:css}}""")
        await ctx.close()
    ignored = out['reduce']['runningAnimations'] > 0 and out['reduce']['runningAnimations'] >= out['no-preference']['runningAnimations']
    rec('E8', 'Phone setting "reduce motion" is ignored (a dance plays the same with it on)', 'CONFIRMED' if ignored else 'NOT SEEN', out)

async def e9(b):
    pg = await game(b)
    r = await pg.evaluate("""()=>{const bad=[];let checked=0;for(let n=1;n<=30;n++){const lo=lvlStart(n),hi=lvlNext(n);
       for(const t of [lo,hi-1,hi]){checked++;const lv=lvlOf(t),pc=(t-lvlStart(lv))/(lvlNext(lv)-lvlStart(lv))*100;if(pc<0||pc>=100)bad.push({stars:t,level:lv,barPct:Math.round(pc)})}}
       return {boundariesChecked:checked,outOfRange:bad.length,examples:bad.slice(0,4),formulas:[lvlOf.toString(),lvlStart.toString(),lvlNext.toString()]}}""")
    rec('E9', 'Level number and level progress bar use different formulas (bar goes past 100%)', 'CONFIRMED' if r['outOfRange'] else 'PASS', r)
    await pg._c.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        for t in [globals()[n] for n in os.environ.get('ONLY','e1 e2 e3 e4 e8 e9 e6 e7 e5').split()]:
            try: await t(b)
            except Exception as ex: rec(t.__name__.upper(), 'harness error', 'ERROR', str(ex)[:300])
        ver = b.version; await b.close()
    os.makedirs(os.path.join(ROOT, 'tests', 'evidence'), exist_ok=True)
    OUTF = os.environ.get('OUTFILE', 'evidence.json')
    json.dump({'when': time.strftime('%Y-%m-%d %H:%M'), 'browser': 'Chromium ' + ver + ' headless', 'seed': SEED, 'results': OUT}, open(os.path.join(ROOT, 'tests', 'evidence', OUTF), 'w'), indent=1, ensure_ascii=False)
asyncio.run(main())
