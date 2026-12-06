#!/usr/bin/env python3
"""Memory investigation: does memory keep growing, or level off, over repeated play?

  CYCLES=30 python3 tests/memory.py        -> tests/evidence/memory_<LABEL>.json

One cycle = one lesson played to the end (curriculum order, real built-in audio playing) + open the shop + open the
closet + one mini-game played for ~8 seconds + back home. After every cycle, with a forced garbage collection:
  - renderer:   JS heap, DOM nodes, documents, event listeners (DevTools Memory.getDOMCounters)
  - live objects of each kind (DevTools Runtime.queryObjects): <audio>/Audio, <img>/Image, AudioBuffer
  - decoded picture estimate (width x height x 4 of every loaded picture the game keeps)
  - per-process memory of desktop Chrome: unique (USS) and resident (RSS) for the renderer, the GPU process,
    the audio/utility processes and the browser process
SCOPE: desktop Chromium on a Linux computer. This is NOT Android app memory; it shows trends and causes, not phone
numbers. Phone memory must be read on the phone (Android Studio profiler or `adb shell dumpsys meminfo`).
"""
import asyncio, os, sys, json, time
import psutil
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
CYCLES = int(os.environ.get('CYCLES', '30')); LABEL = os.environ.get('LABEL', 'investigation')
OUT = os.path.join(ROOT, 'tests', 'evidence', f'memory_{LABEL}.json')

def procs(browser_pid):
    out = {}
    try:
        p = psutil.Process(browser_pid)
        for x in [p] + p.children(recursive=True):
            cl = ' '.join(x.cmdline()); t = 'browser'
            if '--type=renderer' in cl: t = 'renderer'
            elif '--type=gpu-process' in cl: t = 'gpu'
            elif 'audio' in cl and '--type=utility' in cl: t = 'audio'
            elif '--type=utility' in cl: t = 'utility'
            elif '--type=zygote' in cl: t = 'zygote'
            elif '--type=' in cl: t = 'other'
            try: mi = x.memory_full_info(); uss, rss = mi.uss, mi.rss
            except Exception: mi = x.memory_info(); uss, rss = 0, mi.rss
            o = out.setdefault(t, {'uss_mb': 0, 'rss_mb': 0, 'n': 0}); o['uss_mb'] += uss / 1048576; o['rss_mb'] += rss / 1048576; o['n'] += 1
    except Exception: pass
    return {k: {'uss_mb': round(v['uss_mb']), 'rss_mb': round(v['rss_mb']), 'n': v['n']} for k, v in out.items()}

async def count(cdp, ctor):
    try:
        r = await cdp.send('Runtime.evaluate', {'expression': ctor + '.prototype'}); proto = r['result']['objectId']
        q = await cdp.send('Runtime.queryObjects', {'prototypeObjectId': proto, 'objectGroup': 'm'})
        n = await cdp.send('Runtime.callFunctionOn', {'objectId': q['objects']['objectId'], 'functionDeclaration': 'function(){return this.length}', 'returnByValue': True})
        await cdp.send('Runtime.releaseObjectGroup', {'objectGroup': 'm'}); return n['result']['value']
    except Exception as e: return None

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None, args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
        bpid = None
        for proc in psutil.process_iter(['cmdline']):
            try:
                cl = proc.info['cmdline'] or []
                if cl and CHROME in cl[0] and not any(a.startswith('--type=') for a in cl): bpid = proc.pid
            except Exception: pass
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        await pg.wait_for_function("typeof S!=='undefined'&&typeof TOPICS!=='undefined'&&document.getElementById('app').innerText.length>10", timeout=30000)
        await pg.add_script_tag(path=os.path.join(ROOT, 'tests', 'helpers.js')); await pg.evaluate("()=>window.__artWarm")
        await pg.evaluate("()=>{QA.fresh('boy');S.noMic=true;S.pts=99999;save();afterSpeech=(f,m)=>setTimeout(f,Math.min(m,200))}")
        PARTS = os.environ.get('PARTS', 'lesson,shop,closet,game').split(',')
        if os.environ.get('NOAUDIO'): await pg.evaluate("()=>{AUDIO.say=()=>Promise.resolve({ok:true,how:'off'})}")
        IMG = "()=>{let b=0;const seen=new Set();const add=i=>{if(i&&i.naturalWidth&&!seen.has(i)){seen.add(i);b+=i.naturalWidth*i.naturalHeight*4}};(typeof AIMG!=='undefined'?AIMG:[]).forEach(add);Object.values(typeof ART_P!=='undefined'?ART_P:{}).forEach(x=>add(x&&x.im||x));document.querySelectorAll('img').forEach(add);return Math.round(b/1048576*10)/10}"
        async def sample(i, what):
            await cdp.send('HeapProfiler.collectGarbage'); await pg.wait_for_timeout(300); await cdp.send('HeapProfiler.collectGarbage')
            dom = await cdp.send('Memory.getDOMCounters')
            heap = await pg.evaluate("()=>Math.round(performance.memory.usedJSHeapSize/1048576*10)/10")
            return {'cycle': i, 'after': what, 'js_heap_mb': heap, 'dom_nodes': dom['nodes'], 'documents': dom['documents'], 'listeners': dom['jsEventListeners'],
                    'audio_elements': await count(cdp, 'HTMLAudioElement'), 'img_elements': await count(cdp, 'HTMLImageElement'), 'audio_buffers': await count(cdp, 'AudioBuffer'),
                    'decoded_pictures_mb_est': await pg.evaluate(IMG), 'processes': procs(bpid)}
        async def mem_dump():
            """Chrome's own memory breakdown (memory-infra): which part of the page process holds the memory"""
            bcdp = await b.new_browser_cdp_session(); events = []; done = asyncio.Event()
            bcdp.on('Tracing.dataCollected', lambda e: events.extend(e['value'])); bcdp.on('Tracing.tracingComplete', lambda e: done.set())
            await bcdp.send('Tracing.start', {'traceConfig': {'includedCategories': ['disabled-by-default-memory-infra'], 'memoryDumpConfig': {'triggers': []}}, 'transferMode': 'ReportEvents'})
            await bcdp.send('Tracing.requestMemoryDump', {'deterministic': True, 'levelOfDetail': 'detailed'}); await bcdp.send('Tracing.end'); await asyncio.wait_for(done.wait(), 60)
            per_pid = {}
            for ev in events:
                if ev.get('ph') != 'v': continue
                dumps = ev.get('args', {}).get('dumps', {}).get('allocators', {})
                top = {}
                for name, d in dumps.items():
                    root = name.split('/')[0]
                    if '/' in name and root not in ('cc', 'gpu', 'media', 'web_cache', 'blink_objects'): continue
                    v = d.get('attrs', {}).get('size', {}).get('value')
                    if v is None: continue
                    key = root if '/' not in name else name.split('/')[0] + '/' + name.split('/')[1]
                    top[key] = max(top.get(key, 0), int(v, 16) / 1048576)
                per_pid[ev['pid']] = {k: round(v, 1) for k, v in sorted(top.items(), key=lambda x: -x[1]) if v >= 1}
            await bcdp.detach(); return per_pid
        dumps = {}
        try: dumps['start'] = await mem_dump()
        except Exception as e: dumps['start'] = str(e)
        topics = await pg.evaluate("()=>TOPICS.flatMap((t,i)=>t.seq.map(j=>[i,j]))")
        rows = [await sample(0, 'start')]
        t_start = time.time()
        for c in range(1, CYCLES + 1):
            ti, j = topics[(c - 1) % len(topics)]
            if 'lesson' in PARTS: await pg.evaluate(f"()=>lesson({ti},{j})")
            for _ in range(300 if 'lesson' in PARTS else 0):
                if await pg.evaluate("()=>!!document.getElementById('again')||!LS"): break
                await pg.evaluate("()=>{try{QA.act(true)}catch(e){}}"); await pg.wait_for_timeout(60)
            await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
            if 'shop' in PARTS: await pg.evaluate("()=>shop()"); await pg.wait_for_timeout(500); await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
            if 'closet' in PARTS: await pg.evaluate("()=>closet()"); await pg.wait_for_timeout(500); await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}")
            game = ['gMem', 'gPop', 'gSpd'][c % 3]
            if 'game' in PARTS: await pg.evaluate(f"()=>{{try{{S.gday=null;{game}()}}catch(e){{}}}}")
            for _ in range(16 if 'game' in PARTS else 0):   # tap around like a child for ~8 s
                await pg.evaluate("()=>{const b=[...document.querySelectorAll('#app button,#app .card,#app [data-w],#app .opt')].filter(x=>x.offsetParent);if(b.length)b[Math.floor(Math.random()*b.length)].click()}")
                await pg.wait_for_timeout(500)
            await pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());home()}"); await pg.wait_for_timeout(300)
            r = await sample(c, f'lesson {ti}/{j} + shop + closet + {game}'); rows.append(r)
            print(c, r['js_heap_mb'], r['dom_nodes'], r['listeners'], r['audio_elements'], r['img_elements'], r['decoded_pictures_mb_est'], {k: v['uss_mb'] for k, v in r['processes'].items()}, flush=True)
        try: dumps['end'] = await mem_dump()
        except Exception as e: dumps['end'] = str(e)
        # what happens when the system runs short of memory (Android sends this signal): the cache must be given back
        try:
            await cdp.send('Memory.simulatePressureNotification', {'level': 'critical'}); await pg.wait_for_timeout(3000)
            dumps['after_memory_pressure'] = await mem_dump(); rows.append(await sample(len(rows), 'after a critical memory-pressure signal'))
        except Exception as e: dumps['after_memory_pressure'] = str(e)
        await b.close()
    def growth(key, sub=None, a=1, z=None):
        z = z or len(rows) - 1
        g = lambda r: (r['processes'].get(key, {}).get(sub) if sub else r[key])
        return (g(rows[z]) or 0) - (g(rows[a]) or 0)
    half = len(rows) // 2
    summary = {'cycles': CYCLES, 'parts': os.environ.get('PARTS', 'lesson,shop,closet,game'), 'audio': not os.environ.get('NOAUDIO'), 'minutes': round((time.time() - t_start) / 60, 1), 'errors': errs[:5],
               'scope': 'desktop Chromium on Linux; per-process USS = memory unique to that process. Not Android app memory.',
               'growth_first_half': {k: growth(k, None, 1, half) for k in ('js_heap_mb', 'dom_nodes', 'listeners', 'decoded_pictures_mb_est')} | {f'{p}_uss_mb': growth(p, 'uss_mb', 1, half) for p in ('renderer', 'gpu', 'audio', 'browser')},
               'growth_second_half': {k: growth(k, None, half, None) for k in ('js_heap_mb', 'dom_nodes', 'listeners', 'decoded_pictures_mb_est')} | {f'{p}_uss_mb': growth(p, 'uss_mb', half, None) for p in ('renderer', 'gpu', 'audio', 'browser')}}
    json.dump({'summary': summary, 'chrome_memory_breakdown': dumps, 'rows': rows}, open(OUT, 'w'), indent=1)
    print(json.dumps(summary, indent=1))

asyncio.run(main())
