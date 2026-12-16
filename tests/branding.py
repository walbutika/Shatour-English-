#!/usr/bin/env python3
"""JAWNA studio startup logo and branding (owner + ChatGPT, 16 Dec 2026). Headless Chrome, real game page.

  python3 tests/branding.py                     -> tests/branding_report.json
  BASELINE=/path/to/older/checkout python3 tests/branding.py   also compares start-up time with that checkout

Checks: white from the first frame; the logo layers reveal in the reference order and end as the exact logo; the sonic
logo plays and a tap stops it at once without pressing the game underneath; voices and effects wait for the logo;
Music off = silent logo; less motion = still logo; leaving the app ends it; never shown again on return; no network;
main menu and parents marks; and the real start-up time (game ready) measured apart from the 3.2 s animation.
A desktop Chrome with a slowed CPU is not a phone: the phone check is in docs/DEVICE-CHECKLIST-RC2.md (I1-I5).
"""
import json, os, statistics, time, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
RES = []
def rec(name, ok, info=''):
    RES.append({'test': name, 'status': 'PASS' if ok else 'FAIL', 'detail': str(info)[:300]})
    print(('ok  ' if ok else 'FAIL'), name, ('-- ' + str(info)[:200]) if info else '')

# records every Web Audio buffer source (start/stop) so the test can see the sonic logo play and stop
AUDIO_SPY = """(()=>{window.__src=[];const P=AudioBufferSourceNode.prototype,s0=P.start,t0=P.stop;
 P.start=function(){__src.push({node:this,dur:this.buffer&&this.buffer.duration,started:performance.now(),stopped:null});return s0.apply(this,arguments)};
 P.stop=function(){const r=__src.find(x=>x.node===this);if(r&&r.stopped==null)r.stopped=performance.now();return t0.apply(this,arguments)};
 window.__ready=null;new MutationObserver(()=>{const a=document.getElementById('app');if(a&&a.children.length&&!__ready)__ready=performance.now()}).observe(document,{childList:true,subtree:true})})();"""
SAVE = """(()=>{localStorage.setItem('shatour-english-1',JSON.stringify(%s))})();"""

def open_page(b, url, init='', cpu=1, rm=False, viewport=(390, 844)):
    ctx = b.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, reduced_motion='reduce' if rm else 'no-preference')
    ctx.add_init_script(AUDIO_SPY + init)
    pg = ctx.new_page(); pg._errs = []; pg._net = []
    pg.on('pageerror', lambda e: pg._errs.append(str(e)))
    pg.on('request', lambda r: pg._net.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
    if cpu > 1:
        cdp = ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': cpu})
    pg.goto(url)
    return ctx, pg

FRESH = {}
def player(**kw):
    s = dict(FRESH); s.update(kw); return SAVE % json.dumps(s)

URL = 'file://' + os.path.join(ROOT, 'index.html')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])

    # a saved player (made by the game itself), so starts go straight to the main menu
    ctx, pg = open_page(b, URL); pg.wait_for_function("typeof TOPICS!=='undefined'")
    pg.add_script_tag(content=open(os.path.join(ROOT, 'tests', 'helpers.js')).read())
    FRESH.update(pg.evaluate("()=>{QA.fresh('boy');S.welcomed=1;save();return JSON.parse(localStorage.getItem('shatour-english-1'))}")); ctx.close()

    # 1. first frames, order of the reveal, sound, end state
    ctx, pg = open_page(b, URL, player())
    first = pg.evaluate("()=>({jwS:document.documentElement.classList.contains('jwS'),bg:getComputedStyle(document.body).backgroundColor,"
                        "sp:!!document.getElementById('jwSplash'),spBg:getComputedStyle(document.getElementById('jwSplash')).backgroundColor,first:document.body.firstElementChild.id})")
    rec('white from the very first frame: the startup screen is the first element of the page and the page background is white while it shows',
        first['jwS'] and first['sp'] and first['first'] == 'jwSplash' and first['bg'] == 'rgb(255, 255, 255)' and first['spBg'] == 'rgb(255, 255, 255)', first)
    pg.wait_for_function("()=>window.__startup&&__startup.animStart", timeout=5000)
    lay = pg.evaluate("""()=>[...document.querySelectorAll('#jwSplash .jwL img')].map(i=>{const c=getComputedStyle(i);return {src:i.getAttribute('src'),name:c.animationName,delay:parseFloat(c.animationDelay)}})""")
    order = [x['delay'] for x in lay]
    rec('six layers of the one supplied logo, revealed in the reference video order (stripes, ribbon, play-mark, جوّنا, JAWNA STUDIOS, tagline)',
        len(lay) == 6 and all(x['src'] == 'assets/studio/jawna_logo.webp' for x in lay) and order == sorted(order) and order == [0, .4, .9, 1.4, 1.8, 2.2]
        and [x['name'] for x in lay] == ['jwWipe', 'jwWipe', 'jwFade', 'jwFade', 'jwFade', 'jwFade'], order)
    pg.wait_for_timeout(2650)
    box = pg.locator('#jwSplash .jwBox'); shot = Image.open(io.BytesIO(box.screenshot())).convert('RGB')
    ref = Image.open(os.path.join(ROOT, 'assets', 'studio', 'jawna_logo.webp')).convert('RGB').resize(shot.size, Image.LANCZOS)
    diff = ImageStat.Stat(ImageChops.difference(shot, ref)).mean
    rec('at the end of the reveal the screen shows exactly the supplied logo (every region present, nothing added)', max(diff) < 2.0, [round(d, 2) for d in diff])
    pg.wait_for_function("()=>!document.getElementById('jwSplash')", timeout=3000)
    st = pg.evaluate("()=>({s:__startup,src:__src.filter(x=>Math.abs(x.dur-2.8)<.05).map(x=>({dur:x.dur,ran:(x.stopped||performance.now())-x.started})),jwS:document.documentElement.classList.contains('jwS'),bg:getComputedStyle(document.body).backgroundColor,app:!!document.querySelector('#app .sbNav')})")
    rec('the official sonic logo (2.8 s) plays with the animation, once', st['s'].get('sound') and len(st['src']) == 1 and abs(st['src'][0]['dur'] - 2.8) < .05, st['src'])
    rec('about 3.2 s in all, then the game is on screen with its own colours', 2.7 < (st['s']['splashEnd'] - st['s']['animStart']) / 1000 < 3.0 and not st['jwS'] and st['bg'] != 'rgb(255, 255, 255)' and st['app'], st['s'])
    rec('no page errors, no network requests', not pg._errs and not pg._net, (pg._errs + pg._net)[:3])
    # never again on return from the background
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
    pg.wait_for_timeout(300)
    rec('returning from the background never shows the logo again', pg.evaluate("()=>!document.getElementById('jwSplash')&&__src.filter(x=>Math.abs(x.dur-2.8)<.05).length===1"))
    ctx.close()

    # 2. tap to skip: sound stops at once, the tap never presses the game underneath
    ctx, pg = open_page(b, URL, player())
    pg.wait_for_function("()=>__src.length===1&&document.querySelector('#app #hShop')", timeout=8000)
    pg.wait_for_timeout(500)
    r0 = pg.evaluate("()=>{const r=document.getElementById('hShop').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
    t_tap = pg.evaluate("()=>performance.now()"); pg.mouse.click(*r0)
    pg.wait_for_timeout(400)
    sk = pg.evaluate("()=>({gone:!document.getElementById('jwSplash'),skipped:__startup.skipped,stop:__src[0].stopped,home:!!document.getElementById('hShop'),jwS:document.documentElement.classList.contains('jwS')})")
    rec('a tap skips the logo and stops its sound at once (within 0.1 s)', sk['gone'] and sk['skipped'] and sk['stop'] is not None and sk['stop'] - t_tap < 100, sk)
    rec('the skipping tap does not press the game button underneath it (still on the main menu)', sk['home'] and not sk['jwS'], sk)
    ctx.close()

    # 3. voices and sound effects wait for the logo; only the last voice line plays after it
    ctx, pg = open_page(b, URL, player())
    pg.wait_for_function("()=>window.JW&&JW.on&&typeof AUDIO!=='undefined'", timeout=5000)
    w = pg.evaluate("""()=>{window.__calls=[];const s0=AUDIO.say;window.__said=[];
      const el=AUDIO.el||(AUDIO.el=new Audio());const pl=el.play.bind(el);el.play=()=>{__said.push(el.src.split('/').pop());return Promise.resolve()};
      window.__tones=0;const o=AudioContext.prototype.createOscillator;AudioContext.prototype.createOscillator=function(){__tones++;return o.apply(this,arguments)};
      const id=Object.keys(AUDIO.clips).find(k=>k.startsWith('w_'));const id2=Object.keys(AUDIO.clips).filter(k=>k.startsWith('w_'))[1];
      const p1=AUDIO.say('',{ids:[id]});AUDIO.say('',{ids:[id2]});sGood();return {id2,on:JW.on,saidNow:__said.length,tones:__tones}}""")
    pg.wait_for_function("()=>!document.getElementById('jwSplash')", timeout=5000); pg.wait_for_timeout(700)
    after = pg.evaluate("()=>({said:__said,tones:__tones})")
    rec('while the logo shows, no voice and no sound effect plays; afterwards only the last voice line asked for plays',
        w['on'] and w['saidNow'] == 0 and w['tones'] == 0 and after['tones'] == 0 and after['said'] == [w['id2'] + '.m4a'], [w, after])
    ctx.close()

    # 4. Music off -> silent logo (no sound file loaded); less motion -> still logo
    ctx, pg = open_page(b, URL, player(music='off'))
    pg.wait_for_function("()=>__startup.animStart", timeout=5000); pg.wait_for_timeout(400)
    rec('Music off in the parents area: the logo animates silently (sound not even loaded)', pg.evaluate("()=>__src.filter(x=>Math.abs(x.dur-2.8)<.05).length===0&&!performance.getEntriesByType('resource').some(e=>/sonic_logo/.test(e.name))"))
    ctx.close()
    ctx, pg = open_page(b, URL, player(motion='auto'), rm=True)
    pg.wait_for_function("()=>__startup.animStart", timeout=5000)
    pg.wait_for_timeout(150)   # the game's less-motion mode turns every change into a 1 ms transition
    rec('less motion (phone setting): the still logo shows for the same time, no animation',
        pg.evaluate("()=>document.getElementById('jwSplash').classList.contains('still')&&getComputedStyle(document.querySelector('.jw6 img')).opacity==='1'"))
    ctx.close()
    ctx, pg = open_page(b, URL, player(motion='less'))
    pg.wait_for_function("()=>__startup.animStart", timeout=5000)
    rec('less motion (game setting) is respected too', pg.evaluate("()=>document.getElementById('jwSplash').classList.contains('still')"))
    ctx.close()

    # 5. leaving the app while the logo shows ends it and its sound
    ctx, pg = open_page(b, URL, player())
    pg.wait_for_function("()=>__src.length===1", timeout=5000)
    pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
    pg.wait_for_timeout(300)
    rec('switching away during the logo stops its sound and goes straight to the game', pg.evaluate("()=>__src[0].stopped!=null&&!document.getElementById('jwSplash')"))
    ctx.close()

    # 6. branding marks
    ctx, pg = open_page(b, URL, player())
    pg.wait_for_function("()=>!document.getElementById('jwSplash')&&document.querySelector('#app .sbNav')", timeout=8000)
    m = pg.evaluate("""()=>{const i=document.querySelector('.jwMark img'),nav=[...document.querySelectorAll('#app button')].pop();
      const r=i.getBoundingClientRect(),q=nav.getBoundingClientRect();return {src:i.getAttribute('src'),w:r.width,below:r.top>=q.bottom,click:getComputedStyle(i.parentNode).pointerEvents}}""")
    rec('main menu: small exact logo (60 px) below every button, not tappable', m['src'] == 'assets/studio/jawna_logo_s.webp' and m['w'] == 60 and m['below'] and m['click'] == 'none', m)
    pa = pg.evaluate("()=>{gPass();dash();const i=document.querySelector('.jwPar img');const a=[...document.querySelectorAll('a[href=\"privacy.html\"]')][0];return {src:i&&i.getAttribute('src'),w:i&&i.getBoundingClientRect().width,before:!!i&&!!(i.compareDocumentPosition(a)&4)}}")
    rec('parents area: the full logo (120 px) just above the privacy link', pa['src'] == 'assets/studio/jawna_logo.webp' and pa['w'] == 120 and pa['before'], pa)
    nolog = pg.evaluate("""()=>{const r={};lesson(0,0);r.lesson=!document.querySelector('.jwMark,.jwPar');map();r.map=!document.querySelector('.jwMark,.jwPar');games();r.games=!document.querySelector('.jwMark,.jwPar');return r}""")
    rec('no studio logo in lessons, the map or games', all(nolog.values()), nolog)
    ctx.close()

    # 7. start-up time, measured apart from the animation (CPU slowed 4x; new browser profile each run)
    def ready_times(url, n=7):
        out = []
        for _ in range(n):
            ctx, pg = open_page(b, url, player(), cpu=4)
            pg.wait_for_function("()=>window.__ready", timeout=30000)
            out.append(pg.evaluate("()=>({ready:__ready,first:window.__startup&&__startup.firstFrame,anim:window.__startup&&__startup.animStart})")); ctx.close()
        return out
    now = ready_times(URL)
    med = statistics.median(x['ready'] for x in now)
    rec('start-up recorded apart from the animation: first white frame, game ready underneath, animation start',
        all(x['first'] and x['anim'] for x in now), {'first_frame_ms': round(statistics.median(x['first'] for x in now)), 'game_ready_ms': round(med),
                                                    'animation_start_ms': round(statistics.median(x['anim'] for x in now))})
    perf = {'cpu_slowdown': 4, 'runs': len(now), 'game_ready_ms_median': round(med), 'first_frame_ms_median': round(statistics.median(x['first'] for x in now)),
            'animation_start_ms_median': round(statistics.median(x['anim'] for x in now)), 'animation_length_s': 3.2}
    base = os.environ.get('BASELINE')
    if base:
        old = ready_times('file://' + os.path.join(base, 'index.html')); bmed = statistics.median(x['ready'] for x in old)
        perf['baseline_game_ready_ms_median'] = round(bmed); perf['change_pct'] = round((med - bmed) / bmed * 100, 1)
        rec('game ready (first screen built) within 10% of the build without branding (+30 ms measuring noise)', med <= bmed * 1.10 + 30, perf)
    b.close()

json.dump({'results': RES, 'startup': perf}, open(os.path.join(ROOT, 'tests', 'branding_report.json'), 'w'), indent=1, ensure_ascii=False)
n = sum(r['status'] == 'PASS' for r in RES); print(f'{len(RES)} tests: {n} PASS, {len(RES) - n} FAIL'); raise SystemExit(0 if n == len(RES) else 1)
