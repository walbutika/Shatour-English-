#!/usr/bin/env python3
"""Uncle Salem speaks his English lines in his own recorded voice (owner decision 16 Dec 2026).

Salem speaks English only (16 Dec 2026). Checks, with simulated recordings (the real ones live only in the private repository):
  - each of Salem's 10 English lines plays his human take (i_adv_en_*_ar-salem) when that recording exists
  - without a human take, the provisional AI voice chosen on 16 Dec (am_puck, s_salem_*) plays
  - the child's answers never use Salem's voice
  - the game's lines match the recording site, apart from the one known, approved difference: "Great job!" moved to
    Mum (the site still lists it; its recording stays archived) and "Can I have the money, please?" is new (added to
    the site only when the owner approves the site change)
Run: python3 tests/salem_voice.py
"""
import json, os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
H = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
RES = []
def rec(name, ok, info=''):
    RES.append(ok); print(('ok  ' if ok else 'FAIL'), name, ('-- ' + str(info)[:200]) if info else '')

lines = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
site = {L['n']: L['line'] for L in lines['adult_lines'] if L['voice'] == 'salem' and L.get('lang') == 'en'}

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + os.path.join(ROOT, 'index.html')); pg.wait_for_function("typeof TOPICS!=='undefined'", timeout=20000)
    pg.add_script_tag(content=H)
    game = pg.evaluate("()=>SALEM_EN")
    diff = sorted(set(game) ^ set(site))
    rec('the game and the recording site share 9 Salem lines; the only difference is the known one (Great job! on the site only, Can I have the money, please? in the game only)',
        len(game) == 10 and diff == sorted(['Great job!', 'Can I have the money, please?']) and all(game[k] == site[k] for k in set(game) & set(site)), diff)

    pg.evaluate("""()=>{window.__said=[];AUDIO.say=(t,o)=>{__said.push({t,ids:(o&&o.ids)||null,lang:(o&&o.lang)||'en'});return Promise.resolve({ok:true})}}""")
    before = pg.evaluate("""()=>{QA.fresh('boy');__said=[];Object.keys(SALEM_EN).forEach(t=>advSay(t));return __said}""")
    rec("without Salem's human recordings, his 10 lines use the provisional AI voice (am_puck), no error",
        [(x['ids'] or [''])[0] for x in before] == [pg.evaluate("l=>SALEM_AI[l]", l) for l in game.values()], before[:2])

    pg.evaluate("""()=>{Object.values(SALEM_EN).forEach(l=>AUDIO.clips['i_'+l+'_ar-salem']={p:'en',k:'instr',t:'x'})}""")
    after = pg.evaluate("""()=>{__said=[];return Object.entries(SALEM_EN).map(([t,l])=>{advSay(t);return [l,(__said[__said.length-1].ids||[])[0]]})}""")
    rec('with recordings, each of the 10 lines plays Salem\'s own take', all(c == f'i_{l}_ar-salem' for l, c in after), after[:3])

    # the real adventure: Salem asks "How are you?" in his voice; the child's answer stays in the learning voice
    r = pg.evaluate("""()=>{QA.fresh('girl');adventure('shop');const A=AV.A;
       const iQ=A.steps.findIndex(s=>s.t==='choose'&&s.en==='How are you?');AV.i=iQ;__said=[];advStep();
       const q=__said.map(x=>(x.ids||[])[0]||x.t);__said=[];
       const k=[...document.querySelectorAll('.advOpt')].findIndex(e=>e.textContent.trim()==="I'm fine, thank you.");
       document.querySelectorAll('.advOpt')[k].click();
       return {question:q,kid:__said.map(x=>(x.ids||[])[0]||x.t)}}""")
    rec('in the adventure, Salem asks "How are you?" in his voice; the child answering stays in the learning voice',
        'i_adv_en_howareyou_ar-salem' in r['question'] and r['kid'] and not any(str(x).endswith('_ar-salem') or str(x).startswith('s_salem') for x in r['kid']), r)
    rec('no page errors', not errs, errs[:2])
    b.close()

print(f'{len(RES)} tests: {sum(RES)} PASS, {len(RES) - sum(RES)} FAIL')
sys.exit(0 if all(RES) else 1)
