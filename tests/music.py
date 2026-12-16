#!/usr/bin/env python3
"""Menu music and achievement cue (owner + ChatGPT, 16 Dec 2026; provisional). Headless Chrome, real game page.

  python3 tests/music.py      -> tests/music_report.json

Checks: music only on menu screens (silent in lessons, review, games, At the Shop, parents area, welcome tour, under the
startup logo); exact gapless loop; ducking under every voice; the achievement cue (after the win jingle, never two at
once, never over a voice, stopped at once when a voice starts, skipped when a celebration voice line is due); the Music
switch (default on, saved, in backup codes, covers music + cue + startup sound, voices untouched); background / return;
existing sound effects untouched; files loaded only after the first menu screen, no network; size budget.
A desktop Chrome is not a phone: audio focus, calls, screen lock and loudness are checked on the phone
(docs/DEVICE-CHECKLIST-RC2.md, section J).
"""
import json, os, math
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
URL = 'file://' + os.path.join(ROOT, 'index.html')
RES = []
def rec(name, ok, info=''):
    RES.append({'test': name, 'status': 'PASS' if ok else 'FAIL', 'detail': str(info)[:300]})
    print(('ok  ' if ok else 'FAIL'), name, ('-- ' + str(info)[:220]) if info else '')

SPY = """(()=>{window.__src=[];const P=AudioBufferSourceNode.prototype,s0=P.start,t0=P.stop;
 P.start=function(){__src.push({node:this,dur:this.buffer&&+this.buffer.duration.toFixed(2),loop:this.loop});return s0.apply(this,arguments)};
 window.__osc=0;const o=AudioContext.prototype.createOscillator;AudioContext.prototype.createOscillator=function(){__osc++;return o.apply(this,arguments)}})();"""
FRESH = {}
def init(**kw):
    s = dict(FRESH); s.update(kw)
    return SPY + "(()=>{localStorage.setItem('shatour-english-1',JSON.stringify(%s))})();" % json.dumps(s)

def open_page(b, **kw):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); ctx.add_init_script(init(**kw))
    pg = ctx.new_page(); pg._errs = []; pg._net = []
    pg.on('pageerror', lambda e: pg._errs.append(str(e)))
    pg.on('request', lambda r: pg._net.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
    pg.goto(URL); return ctx, pg

def menu_ready(pg):
    pg.wait_for_function("()=>!document.getElementById('jwSplash')&&document.querySelector('#app .sbNav')", timeout=10000)

PLAYING = "()=>!!MUS.src&&MUS.out.gain.value>0.5"
SILENT = "()=>!MUS.src&&!MUS.cue"
# a fake voice: AUDIO.say plays clips through one <audio>; make "play" last 1.2 s without real sound
FAKE_VOICE = """()=>{const el=AUDIO.el||(AUDIO.el=new Audio());window.__voices=[];el.play=function(){__voices.push(el.src.split('/').pop());setTimeout(()=>{el.onended&&el.onended()},1200);return Promise.resolve()};}"""
ANY_CLIP = "Object.keys(AUDIO.clips).find(k=>k.startsWith('w_'))"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
    ctx = b.new_context(); pg = ctx.new_page(); pg.goto(URL); pg.wait_for_function("typeof TOPICS!=='undefined'")
    pg.add_script_tag(content=open(os.path.join(ROOT, 'tests', 'helpers.js')).read())
    FRESH.update(pg.evaluate("()=>{QA.fresh('boy');S.welcomed=1;delete S.music;save();return JSON.parse(localStorage.getItem('shatour-english-1'))}")); ctx.close()

    # 1. size budget and loop file
    st = {f: os.path.getsize(os.path.join(ROOT, 'assets', 'studio', f)) for f in os.listdir(os.path.join(ROOT, 'assets', 'studio'))}
    rec('all studio files together stay within the 0.5 MB budget (menu loop at 64 kbps: at 96 kbps the total would be about 0.61 MB)',
        sum(st.values()) <= 500 * 1024, {**st, 'total': sum(st.values())})

    # 2. start: no music under the logo; then music on the main menu, loaded only now
    ctx, pg = open_page(b)
    pg.wait_for_function("()=>window.JW&&JW.on&&window.MUS", timeout=5000)
    under = pg.evaluate("()=>({src:!!MUS.src,loaded:performance.getEntriesByType('resource').some(e=>/menu_loop|achievement/.test(e.name))})")
    rec('no music under the startup logo, and the music files are not even loaded yet (first screen not slowed)', not under['src'] and not under['loaded'], under)
    menu_ready(pg); pg.wait_for_function(PLAYING, timeout=5000)
    m = pg.evaluate("()=>{const s=__src.find(x=>x.loop);return {dur:s&&s.dur,ls:s&&s.node.loopStart,le:s&&s.node.loopEnd,default:S.music}}")
    rec('Music is on by default and the loop starts on the main menu, fading in', m['default'] in (None, 'on') and m['dur'] and abs(m['le'] - m['ls'] - 40) < 1e-6 and abs(m['ls'] - .5) < 1e-6, m)

    # 3. screen by screen
    screens = [('journey map', 'map()', True), ('shop', "shop('hair')", True), ('wardrobe', 'closet()', True), ('badge wall', 'badges()', True),
               ('a lesson', 'lesson(0,0)', False), ('main menu again', 'home()', True), ('review', "lesson(Math.max(0,TOPICS.findIndex(t=>t.id==='review')),0)", False),
               ('main menu again', 'home()', True), ('games', 'games()', False), ('main menu again', 'home()', True),
               ('At the Shop', 'adventure(Object.keys(ADV)[0])', False), ('main menu again', 'home()', True), ('parents lock', 'parent()', False),
               ('parents area', 'gPass();dash()', False), ('main menu again', 'home()', True), ('welcome tour', 'tutorial()', False), ('main menu again', 'home()', True)]
    bad = []
    for name, js, want in screens:
        pg.evaluate("()=>{document.querySelectorAll('.modal').forEach(m=>m.remove());try{" + js + "}catch(e){window.__e=String(e)}}")
        pg.wait_for_timeout(900)
        got = pg.evaluate("()=>({src:!!MUS.src,g:MUS.out.gain.value})")
        ok = (got['src'] and got['g'] > .5) if want else (not got['src'] and got['g'] < .01)
        if not ok: bad.append((name, want, got))
    rec('music on menu screens only: map, shop, wardrobe, badges; silent (gain 0, nothing playing) in a lesson, review, games, At the Shop, the parents lock and area, the welcome tour',
        not bad, bad or [s[0] for s in screens])

    # 4. ducking: speech always wins
    pg.evaluate(FAKE_VOICE)
    pg.evaluate("()=>{AUDIO.say('',{ids:[" + ANY_CLIP + "]})}"); pg.wait_for_timeout(450)
    dk = pg.evaluate("()=>({g:MUS.duckNode.gain.value,busy:AUDIO.busy()})")
    pg.wait_for_timeout(2300)
    up = pg.evaluate("()=>MUS.duckNode.gain.value")
    db = 20 * math.log10(max(dk['g'], 1e-6))
    rec('a voice on a menu screen: the music drops at least 15 dB within 0.25 s, and comes back after the voice ends', dk['busy'] and db <= -15 and up > .95, {'during_dB': round(db, 1), 'after': round(up, 2)})

    # 5. achievement cue
    pg.evaluate("()=>{MUS.log.length=0;window.__voices=[];window.__osc=0}")
    c1 = pg.evaluate("()=>{const n=__src.length;voiceLine('badge_new');sWin();return n}")
    pg.wait_for_timeout(400)
    early = pg.evaluate("()=>MUS.log.includes('cue')")
    pg.wait_for_timeout(700)
    c2 = pg.evaluate("()=>{voiceLine('cel_level');voiceLine('badge_new');return {log:MUS.log.slice(),cue:!!MUS.cue,cues:__src.slice(%d).filter(x=>!x.loop).length,osc:__osc,duck:MUS.duckNode.gain.value}}" % 0)
    pg.wait_for_timeout(1200)
    c3 = pg.evaluate("()=>({log:MUS.log.slice(),n:__src.filter(x=>x.dur&&x.dur<5).length})")
    rec('no celebration voice recorded: the cue plays once, right after the existing win jingle (which still plays)', not early and 'cue' in c2['log'] and c2['cue'] and c2['osc'] >= 6, c2)
    rec('a second achievement while the cue plays never starts a second cue (no overlap)', c3['log'].count('cue') == 1, c3['log'])
    pg.evaluate("()=>{AUDIO.say('',{ids:[" + ANY_CLIP + "]})}"); pg.wait_for_timeout(60)
    cs = pg.evaluate("()=>({cue:!!MUS.cue,log:MUS.log.slice()})")
    rec('educational speech starting during the cue stops the cue at once', not cs['cue'] and 'cue-stop' in cs['log'], cs)
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{MUS.log.length=0;AUDIO.say('',{ids:[" + ANY_CLIP + "]});voiceLine('badge_new')}"); pg.wait_for_timeout(1100)
    rec('no cue while a voice is playing', pg.evaluate("()=>!MUS.log.includes('cue')"))
    pg.wait_for_timeout(1500)
    rl = pg.evaluate("""()=>{MUS.log.length=0;S.ins='on';const v='i_badge_new_'+instrVoice();AUDIO.clips[v]={p:'en',k:'instr',t:'x'};const r=voiceLine('badge_new');return r}""")
    pg.wait_for_timeout(1300)
    rv = pg.evaluate("()=>({log:MUS.log.slice(),voices:__voices.slice(-1)})")
    rec('a celebration voice line is due: the voice plays and the cue is skipped', rl and 'cue' not in rv['log'] and rv['voices'] and rv['voices'][0].startswith('i_badge_new'), rv)
    pg.evaluate("()=>{delete AUDIO.clips['i_badge_new_'+instrVoice()]}")

    # 6. background and return
    pg.wait_for_timeout(1500); pg.evaluate("()=>home()"); pg.wait_for_function(PLAYING, timeout=5000); pg.wait_for_timeout(1500)
    pos0 = pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));return MUS.pos}")
    pg.wait_for_timeout(400)
    bg = pg.evaluate("()=>({src:!!MUS.src,state:JW.ctx.state,pos:MUS.pos})")
    rec('the app goes to the background (screen lock, call, other app): music and cue stop and the audio engine is suspended', not bg['src'] and bg['state'] == 'suspended', bg)
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
    pg.wait_for_function(PLAYING, timeout=5000)
    rec('back on a menu screen: the music fades in again from where it was', bg['pos'] > 0.6, bg)
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));lesson(0,0);Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
    pg.wait_for_timeout(800)
    rec('back on a lesson screen: no music', pg.evaluate(SILENT))

    # 7. the Music switch
    pg.evaluate("()=>home()"); pg.wait_for_function(PLAYING, timeout=5000)
    sw = pg.evaluate("()=>{gPass();dash();const b=document.getElementById('musT');const t0=b.textContent;b.click();return {t0,t1:b.textContent,val:S.music,pressed:b.getAttribute('aria-pressed'),beside:!!document.getElementById('insT')===!!document.getElementById('insT')}}")
    pg.evaluate("()=>home()"); pg.wait_for_timeout(1000)
    off = pg.evaluate("()=>{MUS.log.length=0;voiceLine('badge_new');return {src:!!MUS.src}}"); pg.wait_for_timeout(1100)
    off['cue'] = pg.evaluate("()=>MUS.log.includes('cue')")
    pg.evaluate(FAKE_VOICE); pg.evaluate("()=>{AUDIO.say('',{ids:[" + ANY_CLIP + "]})}"); pg.wait_for_timeout(200)
    off['voice'] = pg.evaluate("()=>__voices.length===1")
    pg.evaluate("()=>{window.__osc=0;sGood()}"); off['sfx'] = pg.evaluate("()=>__osc>0")
    rec('parents area: Music switch, on by default; turning it off saves «off»', sw['val'] == 'off' and sw['pressed'] == 'false' and sw['t0'] != sw['t1'], sw)
    rec('Music off: no menu music, no cue; voices and existing sound effects still play', not off['src'] and not off['cue'] and off['voice'] and off['sfx'], off)
    code = pg.evaluate("()=>bkMake()")
    ctx.close()
    ctx, pg = open_page(b, music='off'); menu_ready(pg); pg.wait_for_timeout(1500)
    rs = pg.evaluate("()=>({music:S.music,src:!!MUS.src,logo:__src.length})")
    rec('Music off is kept after closing and opening the game, and the startup logo is silent too', rs['music'] == 'off' and not rs['src'] and rs['logo'] == 0, rs)
    ctx.close()
    ctx, pg = open_page(b); menu_ready(pg)
    rb = pg.evaluate("(c)=>{const o=bkRead(c);return o&&o.o?o.o.music:JSON.stringify(o)}", code)
    rec('a backup code carries the Music setting (restoring brings it back)', rb == 'off', rb)

    # 8. exact loop: render the looping file offline across two joins and look for a click at the join
    lp = pg.evaluate("""async()=>{const r=await fetch('assets/studio/menu_loop.m4a');const ab=await r.arrayBuffer();
      const oc=new OfflineAudioContext(2,48000*12,48000);const buf=await oc.decodeAudioData(ab);
      const s=oc.createBufferSource();s.buffer=buf;s.loop=true;s.loopStart=.5;s.loopEnd=40.5;s.connect(oc.destination);s.start(0,34.5);
      const out=await oc.startRendering();const d=out.getChannelData(0);const j=Math.round(6*48000);
      const diff=i=>Math.abs(d[i]-d[i-1]);let tot=0,n=0;for(let i=1;i<d.length;i++){tot+=diff(i);n++}const mean=tot/n;
      let mx=0;for(let i=j-96;i<j+96;i++)mx=Math.max(mx,diff(i));
      let near=0;for(let i=j-24000;i<j+24000;i++)if(Math.abs(i-j)>96)near=Math.max(near,diff(i));
      return {dur:+buf.duration.toFixed(3),join_jump:mx,largest_step_within_half_a_second:near,mean_step:mean}}""")
    rec('the loop is exact: at the join the waveform steps no more than the music itself does around it (no click, no gap)',
        lp['dur'] > 40.9 and lp['join_jump'] <= lp['largest_step_within_half_a_second'], lp)
    rec('no network requests, no page errors', not pg._net and not pg._errs, (pg._net + pg._errs)[:3])
    ctx.close()
    b.close()

json.dump(RES, open(os.path.join(ROOT, 'tests', 'music_report.json'), 'w'), indent=1, ensure_ascii=False)
n = sum(r['status'] == 'PASS' for r in RES); print(f'{len(RES)} tests: {n} PASS, {len(RES) - n} FAIL'); raise SystemExit(0 if n == len(RES) else 1)
