#!/usr/bin/env python3
"""Full audio play-through, in batches (the single-run version in phase1b.py exceeds 15 minutes).

Plays every lesson of every topic as Shatour, and the greetings topic again as Shatoura, through the real game code
with the real audio files, one topic per batch, and checks that nothing the game asks to say is missing.
  python3 tests/audio_full.py            BATCH="0-5" to run some topics only
  -> tests/audio_full_report.json
Desktop Chromium with the app bridge simulated (same stand-in as phase1b.py); not a phone.
"""
import asyncio, ast, os, sys, json, time
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
src = open(os.path.join(ROOT, 'tests', 'phase1b.py')).read()
NATIVE_MOCK = next(n.value.value for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'NATIVE_MOCK')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
RUN = """async([g,ti])=>{const said=[];const o=AUDIO.say.bind(AUDIO);AUDIO.say=(t,op={})=>{said.push((op.ids||[]).join('+')||t);return o(t,op)};AUDIO.missing=[];let lessons=0,steps=0,stuck=[];
  QA.fresh(g);S.noMic=true;const t=TOPICS[ti];
  for(let j=0;j<t.seq.length;j++){lesson(ti,j);lessons++;let k=0;for(;k<400&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}
     for(let w=0;w<40&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(r=>setTimeout(r,25));steps++}
     if(k>=400)stuck.push(t.id+'#'+j)}
  AUDIO.say=o;return {topic:t.id,lessons,steps,requests:said.length,said:[...new Set(said)],missing:AUDIO.missing.slice(),stuck}}"""
async def main():
    t0 = time.time(); out = []; allsaid = set(); errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(NATIVE_MOCK)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function("typeof S!=='undefined'&&typeof TOPICS!=='undefined'", timeout=30000); await pg.add_script_tag(content=HELPERS)
        await pg.wait_for_function("AUDIO.state!=='loading'", timeout=20000)
        n = await pg.evaluate("()=>TOPICS.length"); ids = await pg.evaluate("()=>TOPICS.map(t=>t.id)")
        lo, hi = (map(int, os.environ['BATCH'].split('-')) if 'BATCH' in os.environ else (0, n - 1))
        jobs = [('boy', i) for i in range(lo, hi + 1)] + ([('girl', ids.index('hello'))] if 'BATCH' not in os.environ else [])
        for g, ti in jobs:
            s = time.time(); r = await pg.evaluate(RUN, [g, ti]); r['g'] = g; r['secs'] = round(time.time() - s, 1); allsaid |= set(r.pop('said')); out.append(r)
            print(f"{'ok  ' if not r['missing'] and not r['stuck'] else 'FAIL'} {g:4} {r['topic']:10} {r['lessons']} lessons {r['steps']} steps {r['requests']} speech requests  {r['secs']} s  missing={r['missing'][:3]} stuck={r['stuck']}", flush=True)
        await b.close()
    tot = sum(r['lessons'] for r in out if r['g'] == 'boy'); bad = [r for r in out if r['missing'] or r['stuck']]
    rep = {'when': time.strftime('%Y-%m-%d %H:%M'), 'minutes': round((time.time() - t0) / 60, 1), 'lessons_boy': tot, 'plays': sum(r['lessons'] for r in out),
           'speech_requests': sum(r['requests'] for r in out), 'different_lines': len(allsaid), 'failing_batches': len(bad), 'page_errors': errs[:5], 'batches': out}
    json.dump(rep, open(os.path.join(ROOT, 'tests', 'audio_full_report.json'), 'w'), indent=1, ensure_ascii=False)
    print(f"\n{rep['plays']} lesson plays ({tot} lessons as Shatour + greetings as Shatoura), {rep['speech_requests']} speech requests, {rep['different_lines']} different lines, "
          f"{len(bad)} failing batches, {len(errs)} page errors, {rep['minutes']} min"); return 1 if bad or errs else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
