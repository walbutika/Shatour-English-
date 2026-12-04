#!/usr/bin/env python3
"""Startup with all files on the device (what a store app would do): no network, CPU slowed down.
   python3 tests/startup_local.py  -> tests/evidence/startup_local.json
   An estimate only: a desktop CPU slowed by DevTools is not a phone. Real phones must be timed (device script step 1)."""
import asyncio, os, json, time, statistics
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
async def main():
    rows = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--allow-file-access-from-files'])
        for cpu in [1, 4, 6]:
            times = []
            for run in range(3):
                ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
                await cdp.send('Emulation.setCPUThrottlingRate', {'rate': cpu})
                t0 = time.time(); await pg.goto('file://' + ROOT + '/index.html')
                await pg.wait_for_function("document.getElementById('app')&&document.getElementById('app').innerText.length>20", timeout=120000)
                times.append(round(time.time() - t0, 2))
                nav = await pg.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];return {domInteractive:Math.round(n.domInteractive),load:Math.round(n.loadEventEnd)}}")
                await ctx.close()
            rows.append({'cpu_slowdown': cpu, 'first_screen_s': times, 'median_s': statistics.median(times), 'last_run_ms': nav})
            print(rows[-1])
        ver = b.version; await b.close()
    json.dump({'browser': 'Chromium ' + ver, 'how': 'file:// load, no network, viewport 390x844, CPU slowed with DevTools; 3 runs each', 'index_html_bytes': os.path.getsize(os.path.join(ROOT, 'index.html')), 'rows': rows},
              open(os.path.join(ROOT, 'tests', 'evidence', 'startup_local.json'), 'w'), indent=1)
asyncio.run(main())
