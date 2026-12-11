#!/usr/bin/env python3
"""Phase 1B baseline: startup and memory, measured the same way before and after every optimisation.

  python3 tests/perf.py              -> tests/evidence/perf_<label>.json   (LABEL=baseline by default)
  RUNS=10 LABEL=after-assets python3 tests/perf.py

What is measured (headless Chromium on this machine; NOT a phone — phones must be timed with the device script):
  cold start  : new browser profile each run (nothing cached), until the first game screen has text
  warm start  : same profile reloaded (browser cache / offline copy available)
  each at CPU slowdown 1x, 4x, 6x; file:// (= what a store app does, all files on the device)
  and over http on simulated 4G (= the web version)
  memory      : JS heap and the whole browser's resident memory (all its processes) after start
  sustained   : 20 lessons in a row (the first 20 of the lessons, in curriculum order); memory after each; time per lesson and memory after each
Reported as median, P90 and worst of RUNS runs (the same RUNS for every case, before and after).
Memory is reported three ways, none of which is phone memory:
  js_heap_mb            JavaScript heap of the page
  browser_rss_mb        resident memory of ALL browser processes added up (over-counts shared memory)
  decoded_images_mb_est width x height x 4 bytes for every decoded outfit part and every picture on screen
"""
import re, asyncio, os, json, time, statistics, functools, threading, http.server, socketserver
import psutil
from playwright.async_api import async_playwright
ROOT = os.environ.get('PERF_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # PERF_ROOT: measure another copy of the game (e.g. the Phase 1A baseline)
OUTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests', 'evidence')
RUNS = int(os.environ.get('RUNS', '10')); LABEL = os.environ.get('LABEL', 'baseline')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
READY = "document.getElementById('app')&&document.getElementById('app').innerText.length>20"

def p90(xs):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))]
def summary(xs): return {'median_s': round(statistics.median(xs), 2), 'p90_s': round(p90(xs), 2), 'worst_s': round(max(xs), 2), 'runs': [round(x, 2) for x in xs]}

def serve(d):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d)); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def serve_throttled(d, bytes_per_s, latency_s):
    """A server whose whole connection is limited like a 4G phone line (shared by every request, including the
    service worker's background downloads, which DevTools network emulation does not slow down)."""
    lock = threading.Lock(); state = {'t': time.time()}
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self):
            self.send_header('Cache-Control', 'no-store'); super().end_headers()
        def copyfile(self, src, dst):
            time.sleep(latency_s)
            while True:
                buf = src.read(16384)
                if not buf: break
                with lock:  # one shared line: chunks queue for it
                    now = time.time(); start = max(now, state['t']); state['t'] = start + len(buf) / bytes_per_s
                    wait = state['t'] - now
                time.sleep(wait); dst.write(buf)
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=d)); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def browser_rss(b_pid):
    try:
        p = psutil.Process(b_pid); procs = [p] + p.children(recursive=True)
        return round(sum(x.memory_info().rss for x in procs) / 1048576)
    except Exception: return None

async def one(b, url, cpu, net, warm):
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
    await cdp.send('Network.enable')
    if net: await cdp.send('Network.emulateNetworkConditions', {'offline': False, 'downloadThroughput': net[0], 'uploadThroughput': net[1], 'latency': net[2]})
    if warm:
        await pg.goto(url); await pg.wait_for_function(READY, timeout=300000); await pg.wait_for_timeout(1500)
    await cdp.send('Emulation.setCPUThrottlingRate', {'rate': cpu})
    t0 = time.time()
    if warm: await pg.reload()
    else: await pg.goto(url)
    await pg.wait_for_function(READY, timeout=300000); t = time.time() - t0
    heap = await pg.evaluate("()=>Math.round(performance.memory.usedJSHeapSize/1048576)")
    kb = await pg.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];let b=n?n.encodedBodySize:0;performance.getEntriesByType('resource').forEach(r=>{b+=r.encodedBodySize||r.decodedBodySize||0});return Math.round(b/1024)}")
    await ctx.close(); return t, heap, kb

async def offline_ready(b, url, net=None):
    """web version: seconds from opening the page until the WHOLE game (pictures, sounds, code) is stored for offline use"""
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
    t0 = time.time(); await pg.goto(url); await pg.wait_for_function(READY, timeout=300000); first = time.time() - t0
    # read the file list once (fetching sw.js on every poll would itself use the slow line)
    CHECK = """async()=>{try{const t=window.__swt||(window.__swt=await (await fetch('sw.js',{cache:'no-store'})).text());const F=JSON.parse(t.match(/F=(\\[[^\\]]*\\])/)[1]),V=t.match(/V='([^']+)'/)[1];
      if(!(await caches.has('shatour-'+V)))return 0;const c=await caches.open('shatour-'+V);return (await c.keys()).length/F.length}catch(e){return -1}}"""
    while time.time() - t0 < 600:   # a plain poll: an async check must be awaited, not taken as "truthy"
        if await pg.evaluate(CHECK) >= 1: break
        await pg.wait_for_timeout(250)
    ready = time.time() - t0; await ctx.close(); return first, ready

async def main():
    srv = serve(ROOT); http_url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'; file_url = 'file://' + ROOT + '/index.html'
    out = {'label': LABEL, 'when': time.strftime('%Y-%m-%d %H:%M'), 'runs_each': RUNS, 'machine': f'{psutil.cpu_count()} CPU, {round(psutil.virtual_memory().total/2**30)} GB', 'index_html_bytes': os.path.getsize(os.path.join(ROOT, 'index.html')), 'startup': {}, 'note': 'desktop Chromium with DevTools CPU slowdown; an estimate, not a phone measurement'}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        out['browser'] = 'Chromium ' + b.version
        if os.environ.get('ONLY_OFFLINE'): cases = []
        else: cases = [('on-device files (store-app-like)', file_url, None)] + [('web over simulated 4G (4 Mbit/s, 60 ms)', http_url, (4e6 / 8, 2e6 / 8, 60))]
        for name, url, net in cases:
            for cpu in ([1, 4, 6] if net is None else [1, 6]):
                for warm in (False, True):
                    ts, heaps, kbs = [], [], []
                    for _ in range(RUNS):  # same number of runs for every case
                        t, hp, kb = await one(b, url, cpu, net, warm); ts.append(t); heaps.append(hp); kbs.append(kb)
                    key = f"{name} | CPU {cpu}x | {'warm' if warm else 'cold'}"
                    out['startup'][key] = dict(summary(ts), js_heap_mb=statistics.median(heaps), bytes_loaded_by_first_screen_kb=statistics.median(kbs) if net else None); print(key, 'median', out['startup'][key]['median_s'], 'P90', out['startup'][key]['p90_s'], 'worst', out['startup'][key]['worst_s'], flush=True)
        # complete offline readiness of the web version (all pictures + all 666 sound files + code), simulated 4G, cold
        sw = open(os.path.join(ROOT, 'sw.js')).read(); F = json.loads(re.search(r'F=(\[[^\]]*\])', sw).group(1))
        total = sum(os.path.getsize(os.path.join(ROOT, f)) for f in F if f not in ('./',) and os.path.exists(os.path.join(ROOT, f)))
        audio = sum(os.path.getsize(os.path.join(ROOT, f)) for f in F if f.startswith('assets/audio/'))
        fs, rs = [], []
        tsrv = serve_throttled(ROOT, 4e6 / 8, 0.06); t_url = f'http://127.0.0.1:{tsrv.server_address[1]}/index.html'
        for _ in range(RUNS):
            f1, r1 = await offline_ready(b, t_url); fs.append(f1); rs.append(r1)
        tsrv.shutdown()
        out['web_offline_readiness_4g'] = {'first_usable_screen': summary(fs), 'whole_game_stored_offline': summary(rs), 'files': len(F), 'bytes_total_mb': round(total / 1e6, 2), 'of_which_audio_mb': round(audio / 1e6, 2),
            'note': 'server-side 4 Mbit/s line shared by all requests (incl. the service worker), 60 ms per request; offline download starts 3 s after the first screen, in the background; the child can play meanwhile'}
        print('offline readiness (medians): first usable screen', out['web_offline_readiness_4g']['first_usable_screen']['median_s'], 's; whole game stored', out['web_offline_readiness_4g']['whole_game_stored_offline']['median_s'], 's;', round(total / 1e6, 2), 'MB', flush=True)
        if os.environ.get('ONLY_OFFLINE'):
            await b.close(); srv.shutdown(); prev = json.load(open(os.path.join(OUTDIR, f'perf_{LABEL}.json'))); prev['web_offline_readiness_4g'] = out['web_offline_readiness_4g']
            json.dump(prev, open(os.path.join(OUTDIR, f'perf_{LABEL}.json'), 'w'), indent=1); return
        # memory after start and over 20 lessons
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        await pg.goto(file_url); await pg.wait_for_function(READY); await pg.wait_for_timeout(2000)
        m_start_img = await pg.evaluate("()=>{let b=0;(typeof AIMG!=='undefined'?AIMG:[]).forEach(i=>{if(i)b+=i.naturalWidth*i.naturalHeight*4});return Math.round(b/1048576*10)/10}")
        await pg.add_script_tag(path=os.path.join(ROOT, 'tests', 'helpers.js')); await pg.evaluate("()=>window.__artWarm"); await pg.evaluate("()=>{afterSpeech=(f,m)=>setTimeout(f,Math.min(m,200))}")  # sounds really play (built-in clips), as in the game
        bpid = None
        for proc in psutil.process_iter(['name', 'cmdline']):
            try:
                if proc.info['cmdline'] and CHROME in proc.info['cmdline'][0] and '--type=' not in ' '.join(proc.info['cmdline']): bpid = proc.pid
            except Exception: pass
        IMGMEM = "()=>{let b=0;const seen=new Set();(typeof AIMG!=='undefined'?AIMG:[]).forEach(i=>{if(i&&!seen.has(i)){seen.add(i);b+=i.naturalWidth*i.naturalHeight*4}});document.querySelectorAll('img').forEach(i=>{if(i.complete&&!seen.has(i.src)){seen.add(i.src);b+=i.naturalWidth*i.naturalHeight*4}});return Math.round(b/1048576*10)/10}"
        m0 = {'js_heap_mb': await pg.evaluate("()=>Math.round(performance.memory.usedJSHeapSize/1048576)"), 'browser_rss_mb': browser_rss(bpid), 'decoded_images_mb_est': await pg.evaluate(IMGMEM)}
        topics = await pg.evaluate("()=>TOPICS.flatMap((t,i)=>t.seq.map(j=>[i,j])).slice(0,20)")
        lessons = []
        for ti, j in topics:
            await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true}"); t0 = time.time(); await pg.evaluate(f"()=>lesson({ti},{j})")
            for _ in range(300):
                if await pg.evaluate("()=>!!document.getElementById('again')"): break
                await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(60)
            await cdp.send('HeapProfiler.collectGarbage')
            lessons.append({'s': round(time.time() - t0, 1), 'js_heap_mb': await pg.evaluate("()=>Math.round(performance.memory.usedJSHeapSize/1048576)"), 'browser_rss_mb': browser_rss(bpid), 'decoded_images_mb_est': await pg.evaluate(IMGMEM)})
            await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
        out['decoded_outfit_parts_at_first_screen_mb_est'] = m_start_img
        out['memory_after_start'] = m0; out['sustained_20_lessons'] = {'per_lesson': lessons, 'js_heap_growth_mb': lessons[-1]['js_heap_mb'] - lessons[0]['js_heap_mb'],
            'rss_growth_mb': (lessons[-1]['browser_rss_mb'] or 0) - (lessons[0]['browser_rss_mb'] or 0)}
        print('memory', m0, 'outfit parts decoded at first screen (MB est)', m_start_img, 'sustained growth', out['sustained_20_lessons']['js_heap_growth_mb'], out['sustained_20_lessons']['rss_growth_mb'])
        await ctx.close(); await b.close()
    srv.shutdown()
    json.dump(out, open(os.path.join(OUTDIR, f'perf_{LABEL}.json'), 'w'), indent=1)
asyncio.run(main())
