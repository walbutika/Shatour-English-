#!/usr/bin/env python3
"""Uncle Salem speaks his English lines in his own recorded voice (owner decision 16 Dec 2026).

Salem speaks English only (16 Dec 2026). Checks, with simulated recordings (the real ones live only in the private repository):
  - each of Salem's 10 English lines plays his human take (i_adv_en_*_ar-salem) when that recording exists
  - without a human take, the provisional AI voice chosen on 16 Dec (am_puck, s_salem_*) plays
  - the child's answers never use Salem's voice
  - the game's 10 lines match the recording site's 10 current Salem English lines ("Great job!" moved to Mum on
    17 Dec and is archived on the site; "Can I have the money, please?" was added to the site that day)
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
site = {L['n']: L['line'] for L in lines['adult_lines'] if L['voice'] == 'salem' and L.get('lang') == 'en' and L['priority'] != 'later'}  # 'later' = archived

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + os.path.join(ROOT, 'index.html')); pg.wait_for_function("typeof TOPICS!=='undefined'", timeout=20000)
    pg.add_script_tag(content=H)
    game = pg.evaluate("()=>SALEM_EN")
    rec('the game and the recording site list the same 10 Salem English lines (Great job! archived on the site, 17 Dec)',
        game == site and len(site) == 10, sorted(set(game) ^ set(site)))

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
    # Mum speaks Libyan Arabic once recorded (17 Dec): start of the adventure and at home, then the hero's praise
    m = pg.evaluate("""async()=>{const W=ms=>new Promise(r=>setTimeout(r,ms));const out={};AV=null;await W(4000);  /* let the previous check's timers finish */
       for(const g of['boy','girl']){QA.fresh(g);S.ins='on';const s=g==='girl'?'g':'b';
         ['adv_mum','adv_done'].forEach(l=>AUDIO.clips[`i_${l}_${s}_ar-mum`]={p:'ar-mum',k:'instr',t:'x'});AUDIO.clips['i_adv_perfect_ar-mum']={p:'ar-mum',k:'instr',t:'x'};
         AUDIO.clips['i_cel_perfect_ar-'+(g==='girl'?'shatoura':'shatour')]={p:'x',k:'instr',t:'x'};
         __said=[];adventure('shop');await W(1200);const start=__said.map(x=>(x.ids||[])[0]||x.t);
         AV.i=AV.A.steps.length-1;AV.wrong=0;__said=[];advStep();await W(7000);out[g]={start,home:__said.map(x=>(x.ids||[])[0]||x.t)}}
       return out}""")
    rec('Mum, when recorded, sends the child off in Arabic and at home says «جبت كل شي» + «وبدون ولا غلطة» before the hero praises (boy and girl forms)',
        m['boy']['start'] == ['i_adv_mum_b_ar-mum'] and m['girl']['start'] == ['i_adv_mum_g_ar-mum']
        and m['boy']['home'][-3:] == ['i_adv_done_b_ar-mum', 'i_adv_perfect_ar-mum', 'i_cel_perfect_ar-shatour']
        and m['girl']['home'][-3:] == ['i_adv_done_g_ar-mum', 'i_adv_perfect_ar-mum', 'i_cel_perfect_ar-shatoura'], m)
    rec('no page errors', not errs, errs[:2])
    b.close()

print(f'{len(RES)} tests: {sum(RES)} PASS, {len(RES) - sum(RES)} FAIL')
sys.exit(0 if all(RES) else 1)
