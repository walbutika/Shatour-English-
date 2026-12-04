#!/usr/bin/env python3
"""Capture real save files from a given build of the game, for migration tests.

  python3 tests/make_fixtures.py <git-commit>   (default 1012531 = the Phase 0 baseline, same game as the live site)

Plays the OLD game with the normal test helpers and stores what it writes to localStorage in
tests/fixtures/<name>.json. These are the saves that existing players have today.
"""
import asyncio, os, sys, json, subprocess, tempfile, shutil
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMIT = sys.argv[1] if len(sys.argv) > 1 else '1012531'
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
SEED = "(()=>{let s=4242;Math.random=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646}})();"
FAST = "(()=>{const o=window.setTimeout;window.setTimeout=(f,ms,...a)=>o(f,ms>150?ms*0.1:ms,...a)})();"

async def play(pg, ti, j):
    await pg.evaluate(f"()=>{{S.noMic=true;lesson({ti},{j})}}")
    for _ in range(300):
        if await pg.evaluate("()=>!!document.getElementById('again')"): return True
        await pg.evaluate("()=>QA.act(true)"); await pg.wait_for_timeout(120)
    return False

async def main():
    tmp = tempfile.mkdtemp()
    for f in ['index.html', 'rig.js', 'skel.js', 'moves.css']:
        open(os.path.join(tmp, f), 'wb').write(subprocess.check_output(['git', 'show', f'{COMMIT}:{f}'], cwd=ROOT))
    url = 'file://' + tmp + '/index.html'
    out = os.path.join(ROOT, 'tests', 'fixtures'); os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        async def fresh_page():
            ctx = await b.new_context(); await ctx.add_init_script(SEED); await ctx.add_init_script(FAST)
            pg = await ctx.new_page(); await pg.goto(url); await pg.wait_for_function('typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1200)
            await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm"); await pg.evaluate("()=>{speak=()=>{};afterSpeech=(f,m)=>setTimeout(f,m)}")
            return ctx, pg
        saves = {}
        # 1. new player straight after choosing boy + name (real onboarding UI)
        ctx, pg = await fresh_page()
        await pg.click('#pb'); await pg.wait_for_timeout(300)
        await pg.fill('input', 'Ali'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(1500)
        saves['new_player_boy'] = await pg.evaluate("()=>localStorage.getItem(SK)"); await ctx.close()
        # 2. a girl who played 4 lessons, bought things, has mastery data, a PIN, a weekly goal and a backup date
        ctx, pg = await fresh_page()
        await pg.evaluate("()=>QA.fresh('girl')")
        for t in ['animals', 'food', 'colors', 'family']:
            ti = await pg.evaluate(f"()=>TOPICS.findIndex(x=>x.id==='{t}')")
            if ti >= 0: await play(pg, ti, 0)
        await pg.evaluate("""()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());
          const buy=ITEMS.filter(x=>x.price>0&&x.price<=60&&mine(x)).slice(0,2);buy.forEach(x=>{S.owned[x.cat+':'+x.id]=1;S.pts-=x.price;S.st.spent+=x.price});
          if(buy[0])S.look[buy[0].cat]=buy[0].id;S.pin='4826';S.goal={target:200,reward:'Ice cream'};S.bkAt=Date.now()-3*864e5;S.name='Mariam';save()}""")
        saves['girl_4_lessons_pin_goal'] = await pg.evaluate("()=>localStorage.getItem(SK)"); await ctx.close()
        # 3. the same kind of player with a family connected and a goal from a relative
        ctx, pg = await fresh_page()
        await pg.evaluate("()=>QA.fresh('boy')")
        ti = await pg.evaluate("()=>TOPICS.findIndex(x=>x.id==='animals')"); await play(pg, ti, 0)
        await pg.evaluate("""()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());
          S.fam={k:'k'.repeat(32),id:famIdOf('k'.repeat(32)),an:'Mum',ar:'mum',aph:'0912345678',ap:false,m:{},rev:{},g:[{id:'g1',m:'a',gt:'stars',v:100,rw:'Park trip',ts:Date.now(),st:'on'}],seen:{}};save()}""")
        saves['boy_family_goal'] = await pg.evaluate("()=>localStorage.getItem(SK)"); await ctx.close()
        await b.close()
    # 4. an older save, written before the v2 rules existed (no v2 flag, no streak saver, goal not halved)
    old = json.loads(saves['girl_4_lessons_pin_goal']); old.pop('v2', None); old['st'].pop('freeze', None); old['st'].pop('pstreak', None)
    old.pop('mast', None); old.pop('dq', None); old.pop('hist', None)
    saves['legacy_before_v2'] = json.dumps(old)
    for k, v in saves.items():
        json.dump({'from_commit': COMMIT, 'note': 'raw localStorage value of shatour-english-1', 'raw': v}, open(os.path.join(out, k + '.json'), 'w'), ensure_ascii=False, indent=1)
        print(k, len(v), 'bytes')
    shutil.rmtree(tmp)
asyncio.run(main())
