#!/usr/bin/env python3
"""V1.0 scope: phonics OFF (owner decision 11 Dec 2026). Checks the default build and that the switch still works.

  python3 tests/phonics_off.py   -> tests/phonics_off_report.json

Phonics OFF (default): no letter-sound audio (ph_*) is ever requested while playing every lesson of every topic and
the daily review; no letter-sound steps (aP, mpI, mp, ph*); Letters has 6 lessons (no "Hear the difference");
new-letter screens show the name and example word only; no Sounds 1 card, no Sound pop; 58 lessons in total; city
unlocking, parents' lesson count, mastery badges, rewards and an old save that finished phonics lessons all behave.
Phonics ON (window.SHATOUR_FEATURES={phonics:true}): everything is back (59 lessons, sound steps, Sounds 1, Sound pop).
"""
import os, sys, json
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = open(os.path.join(ROOT, 'tests', 'helpers.js')).read(); RES = []
def rec(n, ok, d=''):
    RES.append({'test': n, 'status': 'PASS' if ok else 'FAIL', 'detail': str(d)[:500]}); print(('ok   ' if ok else 'FAIL ') + n + (' -- ' + str(d)[:250] if d else ''))
PLAY = """async()=>{const said=[];const o=AUDIO.say.bind(AUDIO);AUDIO.say=(t,op={})=>{(op.ids||[]).forEach(i=>said.push(i));return Promise.resolve({ok:true})};
  const kinds=new Set();let lessons=0;
  for(let ti=0;ti<TOPICS.length;ti++){for(const j of TOPICS[ti].seq){QA.fresh('boy');S.noMic=true;lesson(ti,j);lessons++;LS.q.forEach(q=>kinds.add(q.k));
    for(let k=0;k<300&&LS&&LS.i<LS.q.length&&!document.getElementById('again');k++){const i0=LS.i;try{QA.act(true)}catch(e){}for(let w=0;w<20&&LS&&LS.i===i0&&!document.getElementById('again');w++)await new Promise(r=>setTimeout(r,5))}}}
  // daily review with letters and words due, including words from the Sounds 1 track and minimal pairs if they were ever learned
  QA.fresh('boy');S.mast=S.mast||{};const now=Date.now();Object.values(allWords()).slice(0,40).forEach(w=>S.mast[mKey(w)]={l:2,d:now-1000});
  (SND_W||[]).forEach(w=>S.mast[mKey(w)]={l:2,d:now-1000});const rq=reviewLesson();rq.forEach(q=>kinds.add(q.k));
  AUDIO.say=o;return {lessons,kinds:[...kinds],ph:said.filter(i=>/^ph_/.test(i)).length,says:said.filter(i=>i==='p_says').length,total:said.length,reviewKinds:[...new Set(rq.map(q=>q.k))],reviewWords:rq.map(q=>q.w&&q.w.t)}}"""
def page(b, feats=None):
    pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    if feats is not None: pg.add_init_script(f"window.SHATOUR_FEATURES={json.dumps(feats)}")
    pg.goto('file://' + os.path.join(ROOT, 'index.html')); pg.wait_for_function("typeof TOPICS!=='undefined'&&AUDIO&&AUDIO.state!=='loading'", timeout=30000); pg.add_script_tag(content=H)
    pg.evaluate("()=>{window.confetti=()=>{}}"); return pg, errs
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
    pg, errs = page(b)
    f = pg.evaluate("()=>({F:FEATURES,abc:TOPICS.find(t=>t.id==='abc').seq,total:TOPICS.reduce((a,t)=>a+t.seq.length,0)})")
    rec('Default build: phonics off, At the Shop on (16 Dec decision pending)', f['F']['phonics'] is False and f['F']['adventure'] is True, f['F'])
    rec('Letters topic has 6 lessons (no "Hear the difference"); 58 lessons in total', f['abc'] == [0, 1, 2, 3, 4, 5] and f['total'] == 58, f)
    r = pg.evaluate(PLAY)
    bad = sorted(set(r['kinds']) & {'aP', 'mpI', 'mp', 'phI', 'phH', 'phB', 'phS', 'phR', 'phU', 'phV'})
    rec(f"Playing all {r['lessons']} lessons + the daily review: no letter-sound step", r['lessons'] == 58 and not bad, f"kinds {sorted(r['kinds'])}")
    rec('No letter-sound audio requested anywhere (0 of the 26 ph_ clips, no "A says…")', r['ph'] == 0 and r['says'] == 0 and r['total'] > 500, f"{r['total']} audio requests, ph_ {r['ph']}, says {r['says']}")
    rec('Daily review: letter steps by name/picture only; Sounds 1 words never come back', set(r['reviewKinds']) <= {'aS', 'aF', 'listen', 'word', 'pic', 'spell', 'sb', 'sl'} and 'ph' not in r['reviewWords'], r['reviewKinds'])
    pg.evaluate("()=>{QA.fresh('boy');lesson(0,0);LS.i=0;step()}"); pg.wait_for_timeout(300)
    t = pg.evaluate("()=>({txt:document.getElementById('app').innerText,s2:!!document.getElementById('s2')})")
    rec('New-letter screen: name and example word, no sound line or sound button', not t['s2'] and 'صوته' not in t['txt'] and 'اسمه' in t['txt'], t['txt'][:120].replace('\n', ' '))
    # letter-card help line (owner decision 12 Dec): pretend every essential line is recorded, then check q_aL is never offered
    FAKE = "()=>{for(const v of ['ar-shatour','ar-shatoura'])for(const l of ['q_aL','q_aS','q_phH','q_mpI','q_mp'])AUDIO.clips['i_'+l+'_'+v]={src:'x.m4a'}}"
    pg.evaluate(FAKE)
    hl = {}
    for g in ('boy', 'girl'):
        hl[g] = pg.evaluate(f"""()=>{{QA.fresh('{g}');lesson(0,0);LS.i=0;step();const h=document.querySelector('.learn div').innerText;
          return {{h,help:!!document.querySelector('.insB'),clip:instrClip('q_aL'),phH:instrClip('q_aP'),aS:instrClip('q_aS')}}}}""")
    rec('Letter card (phonics off): shows «حرف جديد! اسمع اسم الحرف» (girl: «اسمعي»), no help button, the q_aL recording is never offered; other help lines unaffected',
        'اسمع اسم الحرف' in hl['boy']['h'] and 'اسمعي اسم الحرف' in hl['girl']['h'] and not hl['boy']['help'] and not hl['girl']['help']
        and hl['boy']['clip'] is None and hl['girl']['clip'] is None and hl['boy']['phH'] is None and hl['boy']['aS'] and hl['girl']['aS'], hl)
    pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());QA.fresh('boy');map()}"); pg.wait_for_timeout(300)
    h = pg.evaluate("()=>({snd:!!document.getElementById('sndCard'),adv:!!document.getElementById('advCard')})")
    pg.evaluate("()=>games()"); pg.wait_for_timeout(300); g = pg.evaluate("()=>[...document.querySelectorAll('.gcard')].map(b=>b.dataset.g)")
    rec('No Sounds 1 card on the journey map, no Sound pop in games (memory, pop, speed stay)', not h['snd'] and g == ['mem', 'pop', 'spd'], f"{h} {g}")
    # progression: Letters done after 6 lessons opens the next city; parents' count; mastery badge
    u = pg.evaluate("""()=>{QA.fresh('boy');[0,1,2,3,4,5].forEach(j=>S.lessons['abc'+j]=3);['hello0'].forEach(k=>S.lessons[k]=0);
       const next=nextLesson();const un=unlockedTopic(2);checkBadges();const mabc=!!S.badges['m_abc'];
       // old save that also finished the phonics lessons
       S.lessons.abc6=3;S.lessons.ph0=3;S.lessons.ph1=2;gPass();dash();const stat=[...document.querySelectorAll('.stat')].map(s=>s.innerText).find(x=>/\\d+ \\/ \\d+/.test(x))||'';
       return {next:next&&next.t.id+next.j,un,mabc,stat}}""")
    rec('Finishing the 6 Letters lessons leads on to Greetings; mastery badge counted on lessons 1-3', u['next'] == 'hello0' and u['mabc'], u)
    rec("Parents' lesson count uses only lessons in this build, even for an old save with phonics lessons done", '6 / 58' in u['stat'].replace('\n', ' '), u['stat'][:80])
    q = pg.evaluate("""()=>{const n=[];const k=new Set();for(let j=0;j<5;j++){QA.fresh('boy');lesson(0,j);n.push(LS.q.length);LS.q.forEach(x=>k.add(x.k))}return {n,k:[...k]}}""")
    rz = pg.evaluate("""()=>{QA.fresh('boy');lesson(0,0);lsSnap();S.cur.j=6;S.cur.q=[{k:'mpI',a:'p',b:'b'}];save();const ok=lessonResume();return {resumed:ok,cur:!!S.cur}}""")
    rec('An unfinished "Hear the difference" lesson from an old save is not resumed', rz['resumed'] is False and not rz['cur'], rz)
    ap = pg.evaluate("""()=>{QA.fresh('boy');lesson(0,0);LS.q=[{k:'aP',w:ABC.w[1]}];LS.i=0;step();return document.getElementById('app').innerText.slice(0,60)}""")
    rec('A saved sound-choice step is shown as letter-name choice', 'اسمع' in ap or 'Listen' in ap, ap.replace('\n', ' '))
    rec('No page errors with phonics off', not errs, errs[:3])
    pg2, errs2 = page(b, {'phonics': True})
    f2 = pg2.evaluate("()=>({abc:TOPICS.find(t=>t.id==='abc').seq,total:TOPICS.reduce((a,t)=>a+t.seq.length,0)})")
    pg2.evaluate("()=>{QA.fresh('boy');map()}"); pg2.wait_for_timeout(300); snd2 = pg2.evaluate("()=>!!document.getElementById('sndCard')")
    pg2.evaluate(FAKE)
    on_aL = pg2.evaluate("""()=>{QA.fresh('boy');lesson(0,0);LS.i=0;step();return {h:document.querySelector('.learn div').innerText,help:!!document.querySelector('.insB'),clip:instrClip('q_aL')}}""")
    n2 = pg2.evaluate("""()=>{const n=[];for(let j=0;j<5;j++){QA.fresh('boy');lesson(0,j);n.push(LS.q.length)}return n}""")
    rec('Letters lessons 1-5 keep the same length with phonics off (sound step replaced by letter-name / first-letter steps)', q['n'] == n2 and 'aP' not in q['k'], f"off {q['n']} on {n2}")
    pg2.evaluate("()=>games()"); pg2.wait_for_timeout(300); g2 = pg2.evaluate("()=>[...document.querySelectorAll('.gcard')].map(b=>b.dataset.g)")
    k2 = pg2.evaluate("()=>{QA.fresh('boy');lesson(0,1);return LS.q.map(x=>x.k)}")
    pg2.evaluate("()=>{lesson(0,0);LS.i=0;step()}"); pg2.wait_for_timeout(200); s2 = pg2.evaluate("()=>!!document.getElementById('s2')")
    rec('Switch ON restores everything: 59 lessons, Hear the difference, sound steps and button, Sounds 1, Sound pop', f2['total'] == 59 and f2['abc'] == [0, 1, 2, 3, 4, 6, 5] and 'aP' in k2 and s2 and snd2 and 'snd' in g2 and not errs2, f"{f2} {g2} errs {errs2[:2]}")
    rec('Switch ON: letter card keeps the original heading and the original help recording «اسمع اسمه وصوته» (kept for the phonics update)', on_aL['clip'] == 'i_q_aL_ar-shatour' and on_aL['help'] and 'اسم الحرف' not in on_aL['h'], on_aL)
    pg3, _ = page(b, {'sounds1': True}); old = pg3.evaluate("()=>FEATURES.phonics")
    rec('The old switch name (sounds1) still works', old is True)
    b.close()
json.dump(RES, open(os.path.join(ROOT, 'tests', 'phonics_off_report.json'), 'w'), ensure_ascii=False, indent=1)
bad = [x for x in RES if x['status'] != 'PASS']; print(f'{len(RES)} tests: {len(RES) - len(bad)} PASS, {len(bad)} FAIL'); sys.exit(1 if bad else 0)
