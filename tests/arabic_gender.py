#!/usr/bin/env python3
"""Arabic addressed to the right child: Shatoura (girl) sees feminine instructions, Shatour (boy) masculine ones.

  python3 tests/arabic_gender.py   -> tests/arabic_gender_report.json

Plays through every child-facing screen in Arabic as a girl and as a boy (home, journey map, every kind of lesson
step in the first lesson of every topic, sounds, games, shop, badges, daily quests, celebrations, onboarding,
the shop adventure) and reads all visible text, including speech bubbles and button labels. The parents page,
PIN and family-invite screens address adults (plural) and are not part of this check.
"""
import os, sys, json, re
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()
L = 'ء-غـ-ٟ'; TOK = re.compile(f'[{L}]+')
MASC = {'اسمع', 'قول', 'اختار', 'دوس', 'اضغط', 'العب', 'كمّل', 'اكتب', 'اقرا', 'رتّب', 'عاود', 'انتبه', 'وصّل', 'جرّب', 'سكّر', 'شوف', 'جاوب', 'اجمع', 'اعرف', 'البس',
        'كمّلت', 'وصلت', 'جمعت', 'وقفت', 'اسمعها', 'قولها', 'اكتبها', 'ركّبها', 'تشوفها', 'تلبسها', 'تاخذها', 'واسمع', 'واختار', 'وقول', 'واجمع', 'ودوس', 'وافتح', 'بطلك', 'تتعلّم', 'تقرّب'}
FEM = {'اسمعي', 'قولي', 'اختاري', 'دوسي', 'اضغطي', 'العبي', 'كمّلي', 'اكتبي', 'اقري', 'رتّبي', 'عاودي', 'انتبهي', 'وصّلي', 'جرّبي', 'سكّري', 'شوفي', 'جاوبي', 'اجمعي', 'كمّلتي', 'وصلتي', 'جمعتي', 'اسمعيها', 'قوليها', 'بطلتك'}
GRAB = "()=>{const t=[...document.querySelectorAll('#app, .modal, [id$=Bub], #mgB')].map(e=>e.innerText).join('\\n');const a=[...document.querySelectorAll('[aria-label]')].map(e=>e.getAttribute('aria-label')).join('\\n');return t+'\\n'+a}"
SCREENS = [('home', "home()"), ('map', "map()"), ('games', "games()"), ('shop', "S.pts=500;shop('top')"), ('shop-moves', "shop('move')"), ('badges', "badges()"),
           ('finished', "lesson(TOPICS.findIndex(t=>t.id==='food'),0);LS.earned=26;finishLesson()"), ('onboarding', "onboard&&onboard()")]
def run(pg, g):
    found = {}; seen = 0
    def look(where):
        nonlocal seen
        txt = pg.evaluate(GRAB); seen += 1
        bad = MASC if g == 'girl' else FEM
        for w in set(TOK.findall(txt)) & bad: found.setdefault(w, set()).add(where)
    pg.evaluate(f"()=>{{QA.fresh('{g}');S.lang='ar';applyLang&&applyLang()}}")
    for name, js in SCREENS:
        try: pg.evaluate(f"()=>{{document.querySelectorAll('.modal').forEach(m=>m.remove());MQ=[];MOPEN=false;{js}}}"); pg.wait_for_timeout(250); look(name)
        except Exception as e: found.setdefault('ERROR ' + str(e)[:80], set()).add(name)
    n = pg.evaluate("()=>TOPICS.length")
    for ti in range(n):
        pg.evaluate(f"()=>{{document.querySelectorAll('.modal').forEach(m=>m.remove());MQ=[];MOPEN=false;lesson({ti},0)}}"); pg.wait_for_timeout(150)
        tid = pg.evaluate(f"()=>TOPICS[{ti}].id")
        for k in range(60):
            look(f'lesson {tid} step {k}')
            if not pg.evaluate("()=>LS&&LS.i<LS.q.length&&!document.getElementById('again')"): break
            i0 = pg.evaluate("()=>LS.i"); pg.evaluate("()=>{try{QA.act(true)}catch(e){}}")
            for _ in range(20):
                pg.wait_for_timeout(40)
                if pg.evaluate(f"()=>!LS||LS.i!=={i0}||!!document.getElementById('again')"): break
        look(f'lesson {tid} end')
    # the shop adventure, step by step
    if pg.evaluate("()=>typeof ADV!=='undefined'&&typeof advStart==='function'"):
        pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());advStart(Object.keys(ADV)[0])}")
        for k in range(20):
            pg.wait_for_timeout(200); look(f'adventure {k}')
            if not pg.evaluate("()=>{const b=document.querySelector('.advNext:not([disabled]),.advOpts button');if(!b)return false;b.click();return true}"): break
    return found, seen
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files']); out = {}; errs = []
    for g in ('girl', 'boy'):
        pg = b.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('file://' + os.path.join(ROOT, 'index.html')); pg.wait_for_function("typeof TOPICS!=='undefined'", timeout=20000); pg.add_script_tag(content=H)
        pg.evaluate("()=>{speak=()=>{};window.confetti=()=>{};if(window.AUDIO)AUDIO.say=async()=>({ok:true})}")
        f, n = run(pg, g); out[g] = {'screens_read': n, 'wrong_gender_words': {k: sorted(v)[:6] for k, v in f.items()}}
        print(f"{g}: {n} screens read, {'OK' if not f else 'wrong-gender words: ' + json.dumps({k: sorted(v)[:3] for k, v in f.items()}, ensure_ascii=False)}")
        pg.close()
    b.close()
json.dump({'results': out, 'page_errors': errs[:5]}, open(os.path.join(ROOT, 'tests', 'arabic_gender_report.json'), 'w'), ensure_ascii=False, indent=1)
bad = any(out[g]['wrong_gender_words'] for g in out) or errs
print('PASS' if not bad else 'FAIL', '| page errors:', errs[:2]); sys.exit(1 if bad else 0)
