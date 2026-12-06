#!/usr/bin/env python3
"""Visual regression for Shatour English.

  python3 tests/visual.py baseline   -> saves reference screenshots to tests/visual/baseline/
  python3 tests/visual.py check      -> takes new screenshots, compares with the baseline,
                                        writes diff images to tests/visual/diff/ and a summary

Screens x phone sizes. Random parts (shuffled answers, animations) are frozen:
Math.random is seeded, the clock is frozen (FROZEN) and animations are paused at time 0, so the same build gives
the same pixels on any day. Baseline history: baseline-phase0 (Phase 0), baseline-phase1a (approved Phase 1A
candidate, unfrozen clock), baseline (6 Dec 2026, frozen clock; taken after confirming that the only differences
from baseline-phase1a were the date-dependent daily tasks and time-of-day badge).
"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
OUT = os.path.join(ROOT, 'tests', 'visual')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
SIZES = {'small-360x640': (360, 640), 'phone-390x844': (390, 844), 'large-412x915': (412, 915), 'tablet-768x1024': (768, 1024)}
SEED = "(()=>{let s=12345;Math.random=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646}})();"
# the clock is frozen too: daily tasks, the time-of-day badge and greetings depend on the date and hour
FROZEN = "2026-12-02T10:00:00"   # a Wednesday morning
CLOCK = "(()=>{const T=new Date('%s').getTime(),D=Date;class F extends D{constructor(...a){if(a.length)super(...a);else super(T)}static now(){return T}}window.Date=F})();" % FROZEN
SCREENS = {
  'home': "QA.fresh('boy');home()",
  'home-girl': "QA.fresh('girl');home()",
  'map': "QA.fresh('boy');map()",
  'letter': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='abc'),0)",
  'word-quiz': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.i=LS.q.findIndex(q=>q.k==='pic');step()",
  'spelling': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),1);LS.i=LS.q.findIndex(q=>q.k==='spell');step()",
  'sentence': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),3);LS.i=LS.q.findIndex(q=>q.k==='sb');step()",
  'finished': "QA.fresh('boy');lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.earned=26;finishLesson()",
  'shop': "QA.fresh('boy');S.pts=500;shop('top')",
  'games': "QA.fresh('boy');games()",
  'parents': "QA.fresh('boy');if(window.gPass)gPass();dash()",
}
TOL = 0.5  # percent of pixels allowed to differ

async def shoot(dest):
    os.makedirs(dest, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        for sname, (w, h) in SIZES.items():
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
            await ctx.add_init_script(SEED); await ctx.add_init_script(CLOCK)
            pg = await ctx.new_page(); await pg.goto(URL)
            await pg.wait_for_function('typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1500)
            await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm")
            await pg.evaluate("()=>{speak=()=>{};window.confetti=()=>{};window.guideSay=()=>{}}")
            for scr, js in SCREENS.items():
                await pg.evaluate("()=>{document.querySelectorAll('.modal,.conf,.pop').forEach(m=>m.remove());MQ=[];MOPEN=false;window.scrollTo(0,0)}")
                await pg.evaluate(f"()=>{{{js}}}")
                await pg.wait_for_timeout(700)
                await pg.evaluate("()=>{document.querySelectorAll('.modal,.conf,.pop').forEach(m=>m.remove());document.getAnimations().forEach(a=>{try{a.pause();a.currentTime=0}catch(e){}});window.scrollTo(0,0)}")
                await pg.wait_for_timeout(150)
                await pg.screenshot(path=os.path.join(dest, f'{scr}@{sname}.png'))
            await ctx.close()
        await b.close()

def compare():
    base, new, diff = (os.path.join(OUT, d) for d in ('baseline', 'current', 'diff'))
    os.makedirs(diff, exist_ok=True); rows = []
    for f in sorted(os.listdir(base)):
        a = Image.open(os.path.join(base, f)).convert('RGB'); n = os.path.join(new, f)
        if not os.path.exists(n): rows.append((f, 'MISSING', 100)); continue
        b = Image.open(n).convert('RGB')
        if a.size != b.size: rows.append((f, 'SIZE CHANGED', 100)); continue
        d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 24 else 0)
        pct = sum(d.histogram()[255:]) / (a.size[0] * a.size[1]) * 100
        if pct > TOL: Image.composite(Image.new('RGB', a.size, (255, 0, 80)), b, d).save(os.path.join(diff, f))
        rows.append((f, 'CHANGED' if pct > TOL else 'same', round(pct, 2)))
    json.dump(rows, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)
    changed = [r for r in rows if r[1] != 'same']
    print(f'{len(rows)} screenshots compared, {len(changed)} changed')
    for r in changed: print('  ', *r)
    return not changed

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if mode == 'baseline': asyncio.run(shoot(os.path.join(OUT, 'baseline'))); print('baseline saved')
    else: asyncio.run(shoot(os.path.join(OUT, 'current'))); sys.exit(0 if compare() else 1)
