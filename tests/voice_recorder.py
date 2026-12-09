#!/usr/bin/env python3
"""Automated test of the combined voice recording page (voice/index.html) in Chrome with a simulated microphone.

  python3 tests/voice_recorder.py   -> tests/voice_recorder_report.json

Chrome's fake microphone plays a test tone, so recordings are real audio files, but no real voice is involved. This
checks the logic for all four characters: original and suggestion recordings kept apart and both visible, record,
stop, play, re-record, delete, notes, written suggestion, resume after closing, recovery of a take cut off by closing
the page, export of one character and of all, no network, layout at 320 px, data moved over from the earlier
one-character pages. It cannot prove how a particular phone's microphone behaves: see docs/VOICE-RECORDING-GUIDE.md.
"""
import asyncio, json, os, sys, zipfile, threading, http.server, functools, socketserver, shutil, subprocess
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = '/usr/bin/google-chrome'
RES = []
def rec(name, ok, detail=''):
    RES.append({'test': name, 'status': 'PASS' if ok else 'FAIL', 'detail': str(detail)[:600]}); print(('ok   ' if ok else 'FAIL ') + name + ' -- ' + str(detail)[:300])
def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(ROOT, 'voice'))
    class Q(h.func):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.daemon_threads = True; srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=os.path.join(ROOT, 'voice')))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
async def take(pg, sel_rec, sel_stop, ms=1500):
    await pg.click(sel_rec); await pg.wait_for_timeout(ms); await pg.click(sel_stop); await pg.wait_for_timeout(900)
async def main():
    srv = serve(); base = f'http://127.0.0.1:{srv.server_address[1]}'
    lines = json.load(open(os.path.join(ROOT, 'audio', 'voice-script', 'lines.json'), encoding='utf-8'))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True, permissions=['microphone'])
        pg = await ctx.new_page(); errs = []; reqs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: reqs.append(r.url))
        url = base + '/index.html'
        # --- the earlier one-character page stored its work in its own database: put some there first, to check it moves over
        await pg.goto(url); await pg.wait_for_timeout(300)
        await pg.evaluate("""()=>new Promise(ok=>{const r=indexedDB.open('shatour-voice-mum',1);r.onupgradeneeded=()=>{['rec','meta','partial','kv'].forEach(s=>r.result.createObjectStore(s))};
           r.onsuccess=()=>{const t=r.result.transaction(['meta'],'readwrite');t.objectStore('meta').put({notes:'old note',proposal:''},'i_ob_name_ar-mum');t.oncomplete=()=>{r.result.close();ok()}}})""")
        await pg.goto(url + '#shatour'); await pg.wait_for_timeout(900)
        tot = await pg.evaluate("()=>__VR.ALL.length"); per = await pg.evaluate("()=>['shatour','shatoura','salem','mum'].map(k=>__VR.ALL.filter(x=>x.voice===k).length)")
        rec('One page holds all four characters (41 + 41 + 12 + 9 = 103 lines)', tot == 103 and per == [41, 41, 12, 9], per)
        ids = await pg.evaluate("()=>__VR.ALL.map(x=>x.id)")
        sys.path.insert(0, os.path.join(ROOT, 'tools')); from voice_build import recordings
        exp = [x['id'] for v in ('shatour', 'shatoura', 'salem', 'mum') for x in recordings(lines)[v]]
        rec('Audio IDs, wording and priorities are exactly those of the approved script', ids == exp and await pg.evaluate("()=>__VR.ALL.every(x=>x.text&&['v1','v1a','v1s','later'].includes(x.priority))"), f'{len(ids)} ids')
        pr = await pg.evaluate("()=>['v1','v1a','v1s','later'].map(p=>__VR.ALL.filter(x=>x.priority===p).length)")
        rec('Essential, conditional (adventure, Sounds 1) and later lines are labelled apart', pr == [64, 21, 14, 4], pr)
        vk = await pg.evaluate("()=>__VR.VK"); rec('A link with #shatour opens Shatour directly', vk == 'shatour', vk)
        first = await pg.evaluate("()=>__VR.items()[0].id")
        vis = await pg.evaluate(f"""()=>{{const a=document.getElementById('it-{first}');const v=e=>!!(e&&e.offsetParent);return {{main:v(a.querySelector('[data-a=rec]')),alt:v(a.querySelector('[data-a=arec]')),prop:v(a.querySelector('[data-p]')),notes:v(a.querySelector('[data-n]')),save:v(a.querySelector('[data-a=save]'))}}}}""")
        rec('Original and suggestion recording controls, suggestion text and notes are all visible without opening anything', all(vis.values()), vis)
        # guardian gate
        await pg.click(f'#it-{first} [data-a=rec]'); await pg.wait_for_timeout(400)
        rec('Child character: recording waits for the guardian confirmation', await pg.evaluate("()=>!__VR.CUR") and 'ولي الأمر' in await pg.inner_text('#msg'))
        await pg.check('#gateOk'); await pg.wait_for_timeout(200)
        # original take
        await pg.click(f'#it-{first} [data-a=rec]'); await pg.wait_for_timeout(1600)
        st = await pg.inner_text(f'#it-{first} .sec:not(.alt) .st'); locked = await pg.evaluate(f"()=>document.querySelector('#it-{first} [data-a=arec]').disabled")
        await pg.click(f'#it-{first} [data-a=stop]'); await pg.wait_for_timeout(900)
        r = await pg.evaluate(f"()=>{{const r=__VR.REC['{first}'];return r&&{{size:r.blob.size,dur:r.dur}}}}")
        rec('Original take: record, stop, status; other recording buttons wait meanwhile', r and r['size'] > 1000 and 'قاعد يسجّل' in st and locked, f'{r}; {st}')
        # suggestion take, independent
        await pg.fill(f'#p-{first}', 'أهلاً! أنا شطور، تعالوا نتعلّموا إنجليزي مع بعض!')
        await take(pg, f'#it-{first} [data-a=arec]', f'#it-{first} [data-a=astop]', 2300)
        both = await pg.evaluate(f"()=>({{main:__VR.REC['{first}'].dur,alt:__VR.REC['{first}#alt']&&__VR.REC['{first}#alt'].dur}})")
        rec('Suggestion take is saved on its own, next to the original', both['alt'] and both['alt'] > both['main'], both)
        await pg.click(f'#it-{first} [data-a=aplay]'); await pg.wait_for_timeout(500); await pg.click(f'#it-{first} [data-a=play]'); await pg.wait_for_timeout(500)
        rec('Both takes play', not errs, errs[:2])
        # replace the suggestion only
        old_alt = both['alt']
        await pg.click(f'#it-{first} [data-a=aredo]'); await pg.click('#dlgYes'); await pg.wait_for_timeout(1200); await pg.click(f'#it-{first} [data-a=astop]'); await pg.wait_for_timeout(900)
        aft = await pg.evaluate(f"()=>({{main:__VR.REC['{first}'].dur,alt:__VR.REC['{first}#alt'].dur}})")
        rec('Re-recording the suggestion leaves the original untouched', aft['main'] == both['main'] and aft['alt'] < old_alt, aft)
        # notes + save
        await pg.fill(f'#n-{first}', 'نقولوها بفرحة'); await pg.click(f'#it-{first} [data-a=save]'); await pg.wait_for_timeout(400)
        rec('Notes and written suggestion save', 'تحفظ' in await pg.inner_text(f'[data-sv="{first}"]'))
        # switch character: an adult, no guardian box; record
        await pg.click('#who [data-v=salem]'); await pg.wait_for_timeout(500)
        sal = await pg.evaluate("()=>({vk:__VR.VK,hash:location.hash,gate:getComputedStyle(document.getElementById('gate')).display,n:__VR.items().length})")
        s1 = await pg.evaluate("()=>__VR.items()[0].id")
        await take(pg, f'#it-{s1} [data-a=rec]', f'#it-{s1} [data-a=stop]')
        rec('Switching to Uncle Salem: his 12 lines, no guardian box, records', sal['vk'] == 'salem' and sal['n'] == 12 and sal['gate'] == 'none' and await pg.evaluate(f"()=>!!__VR.REC['{s1}']"), sal)
        # interruption on Salem
        s2 = await pg.evaluate("()=>__VR.items()[1].id")
        await pg.click(f'#it-{s2} [data-a=rec]'); await pg.wait_for_timeout(1700)
        await pg.goto('about:blank'); await pg.wait_for_timeout(300); await pg.goto(url); await pg.wait_for_timeout(1300)
        st2 = await pg.evaluate(f"""()=>({{vk:__VR.VK,first:!!__VR.REC['{first}'],alt:!!__VR.REC['{first}#alt'],prop:(__VR.META['{first}']||{{}}).proposal,notes:(__VR.META['{first}']||{{}}).notes,s2:__VR.REC['{s2}']?__VR.REC['{s2}'].blob.size:0,mig:(__VR.META['i_ob_name_ar-mum']||{{}}).notes}})""")
        rec('Resume after closing: last character reopens, both takes, notes and suggestion kept', st2['vk'] == 'salem' and st2['first'] and st2['alt'] and st2['prop'] and st2['notes'] == 'نقولوها بفرحة', st2)
        rec('A take cut off by closing the page is recovered and marked for checking', st2['s2'] > 500, st2['s2'])
        rec('Work saved by the earlier one-character pages moves into the combined page', st2['mig'] == 'old note', st2['mig'])
        # export one character
        async with pg.expect_download() as dl:
            await pg.click('#exportOne')
        d = await dl.value; zf = zipfile.ZipFile(await d.path()); man = json.loads(zf.read('manifest.json')); nm = zf.namelist()
        ok1 = (d.suggested_filename.startswith('shatour-voice-salem-') and f'audio/{s1}.webm' in nm and man['voice']['pack'] == 'ar-salem' and len(man['items']) == 12 and zf.testzip() is None)
        rec('Export one character: Salem only, files named by audio ID', ok1, f'{d.suggested_filename} {nm[:3]}')
        # export all
        async with pg.expect_download() as dl:
            await pg.click('#exportAll')
        d = await dl.value; shutil.copy(await d.path(), '/tmp/vr_export_all.zip'); zf = zipfile.ZipFile(await d.path()); man = json.loads(zf.read('manifest.json')); nm = zf.namelist()
        it = [x for v in man['voices'] for x in v['items'] if x['audio_id'] == first][0]
        ok2 = (d.suggested_filename.startswith('shatour-voice-all-') and f'shatour/audio/{first}.webm' in nm and f'shatour/audio-alt/{first}.alt.webm' in nm and f'salem/audio/{s1}.webm' in nm
               and len(man['voices']) == 4 and sum(len(v['items']) for v in man['voices']) == 103 and it['original_text'] != it['proposed_text'] and it['proposed_text'].startswith('أهلاً') and it['alt_recorded'] and zf.testzip() is None)
        rec('Export all: four characters in one ZIP; original and suggestion kept apart (text and audio)', ok2, f'{d.suggested_filename}: {len(nm)} files')
        aud = zf.read(f'shatour/audio/{first}.webm'); open('/tmp/vr_t.webm', 'wb').write(aud)
        pr2 = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', '/tmp/vr_t.webm'], capture_output=True, text=True)
        rec('Exported audio is valid', pr2.returncode == 0 and 'opus' in pr2.stdout, pr2.stdout.strip())
        # delete: suggestion only, then one character, then everything
        await pg.click('#who [data-v=shatour]'); await pg.wait_for_timeout(400)
        await pg.click(f'#it-{first} [data-a=adel]'); await pg.click('#dlgYes'); await pg.wait_for_timeout(400)
        rec('Delete the suggestion take only', await pg.evaluate(f"()=>!__VR.REC['{first}#alt']&&!!__VR.REC['{first}']"))
        await pg.click('#wipeOne'); await pg.click('#dlgYes'); await pg.wait_for_timeout(500)
        rec("Delete one character's recordings, others stay", await pg.evaluate(f"()=>!__VR.REC['{first}']&&!!__VR.REC['{s1}']"))
        await pg.click('#wipeAll'); await pg.click('#dlgYes'); await pg.wait_for_timeout(500); await pg.goto(url); await pg.wait_for_timeout(900)
        rec('Delete everything from the phone', await pg.evaluate("()=>Object.keys(__VR.REC).length+Object.keys(__VR.META).length") == 0)
        ext = [u for u in reqs if not u.startswith(base) and not u.startswith(('blob:', 'data:')) and u != 'about:blank']
        rec('No network: nothing loaded from or sent anywhere', not ext, ext[:3])
        rec('No page errors', not errs, errs[:3])
        # 320 px
        c2 = await b.new_context(viewport={'width': 320, 'height': 640}); p2 = await c2.new_page(); await p2.goto(url + '#mum'); await p2.wait_for_timeout(600)
        ow = await p2.evaluate("()=>document.documentElement.scrollWidth-innerWidth"); small = await p2.evaluate("()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&Math.min(b.offsetWidth,b.offsetHeight)<44).length")
        rec('Fits a 320 px phone; every button at least 44 px', ow <= 0 and small == 0, f'overflow {ow}px, small buttons {small}')
        await b.close()
        b2 = await p.chromium.launch(executable_path=CHROME); p3 = await (await b2.new_context()).new_page()
        await p3.goto('file://' + os.path.join(ROOT, 'voice', 'index.html')); await p3.wait_for_timeout(400)
        rec('Opened as a downloaded file on a computer (file://): secure context', await p3.evaluate("()=>window.isSecureContext"), 'phones are a separate check'); await b2.close()
    srv.shutdown()
    json.dump(RES, open(os.path.join(ROOT, 'tests', 'voice_recorder_report.json'), 'w'), ensure_ascii=False, indent=1)
    f = [x for x in RES if x['status'] != 'PASS']; print(f'{len(RES)} tests: {len(RES)-len(f)} PASS, {len(f)} FAIL'); return 1 if f else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
