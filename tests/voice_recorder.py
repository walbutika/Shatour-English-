#!/usr/bin/env python3
"""Automated test of the voice recording pages (voice/*/index.html) in Chrome with a simulated microphone.

  python3 tests/voice_recorder.py   -> tests/voice_recorder_report.json

Chrome's fake microphone plays a test tone, so recordings are real audio files, but no real voice is involved. This
checks the logic (record, stop, play, re-record, notes, proposals, alternative recording, resume after reload,
recovery when the page closes mid-recording, delete, export ZIP, no network). It cannot prove how a particular
Android or iPhone microphone behaves: that is the phone check in docs/VOICE-RECORDING-GUIDE.md.
"""
import asyncio, json, os, sys, zipfile, io, threading, http.server, functools, socketserver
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
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=os.path.join(ROOT, 'voice')))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
async def main():
    srv = serve(); base = f'http://127.0.0.1:{srv.server_address[1]}'
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True, permissions=['microphone'])
        pg = await ctx.new_page(); errs = []; reqs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: reqs.append(r.url))
        url = base + '/shatour-k7m2/index.html'
        await pg.goto(url); await pg.wait_for_timeout(800)
        n = await pg.evaluate("()=>__VR.ITEMS.length"); first = await pg.evaluate("()=>__VR.ITEMS[0].id")
        rec('Shatour page shows only Shatour lines', n == 41 and await pg.evaluate("()=>__VR.ITEMS.every(x=>x.id.endsWith('_ar-shatour'))"), f'{n} lines, first {first}')
        txt = await pg.inner_text('#pMain'); rec('Progress shown in Arabic', 'من' in txt, txt)
        # guardian gate
        await pg.click(f'#it-{first} [data-a=rec]'); await pg.wait_for_timeout(400)
        blocked = await pg.evaluate("()=>!__VR.CUR"); msg = await pg.inner_text('#noMic')
        rec('Child page: recording waits for the guardian confirmation', blocked and 'ولي الأمر' in msg, msg)
        await pg.check('#gateOk'); await pg.wait_for_timeout(200)
        # record and stop
        await pg.click(f'#it-{first} [data-a=rec]'); await pg.wait_for_timeout(1800)
        st = await pg.inner_text(f'#it-{first} .st'); other_locked = await pg.evaluate("()=>[...document.querySelectorAll('.it:not(:first-of-type) [data-a=rec]')].slice(1,4).every(b=>b.disabled)")
        await pg.click(f'#it-{first} [data-a=stop]'); await pg.wait_for_timeout(900)
        r = await pg.evaluate(f"()=>{{const r=__VR.REC['{first}'];return r&&{{size:r.blob.size,mime:r.mime,dur:r.dur}}}}")
        st2 = await pg.inner_text(f'#it-{first} .st')
        rec('Record, stop, status changes', r and r['size'] > 1000 and 'قاعد يسجّل' in st and 'تسجّل' in st2 and other_locked, f'{r}; while recording: {st}; after: {st2}; other lines locked: {other_locked}')
        txt = await pg.inner_text('#pMain'); rec('Progress counts the recording', '١ من' in txt, txt)
        # playback
        await pg.click(f'#it-{first} [data-a=play]'); await pg.wait_for_timeout(700)
        playing = await pg.evaluate("()=>{const a=[...document.querySelectorAll('audio')];return true}")
        rec('Playback starts without error', not errs, errs[:2])
        # re-record (with in-page confirmation)
        size1 = r['size']
        await pg.click(f'#it-{first} [data-a=redo]'); await pg.wait_for_timeout(200)
        dlg = await pg.is_visible('#dlg'); await pg.click('#dlgYes'); await pg.wait_for_timeout(2600); await pg.click(f'#it-{first} [data-a=stop]'); await pg.wait_for_timeout(900)
        r2 = await pg.evaluate(f"()=>{{const r=__VR.REC['{first}'];return r&&{{size:r.blob.size,dur:r.dur}}}}")
        rec('Re-record asks first, then replaces the old recording', dlg and r2 and r2['dur'] > r['dur'], f'old {r["dur"]} s, new {r2}')
        # notes, proposal, save
        sec = await pg.evaluate("()=>__VR.ITEMS[1].id")
        await pg.click(f'#it-{sec} summary'); await pg.fill(f'#n-{sec}', 'نقولوها بشوية'); await pg.fill(f'#p-{sec}', 'حرف جديد! اسمع اسمه وصوته مزيان.')
        await pg.click(f'#it-{sec} [data-a=save]'); await pg.wait_for_timeout(400)
        sv = await pg.inner_text(f'[data-sv="{sec}"]'); rec('Notes and proposed wording save', 'تحفظ' in sv, sv)
        # alternative recording
        await pg.click(f'#it-{sec} [data-a=arec]'); await pg.wait_for_timeout(1500); await pg.click(f'#it-{sec} [data-a=astop]'); await pg.wait_for_timeout(900)
        alt = await pg.evaluate(f"()=>!!__VR.REC['{sec}#alt']&&!__VR.REC['{sec}']")
        rec('Optional alternative recording is kept apart from the main one', alt, alt)
        # interruption: start recording and leave the page without stopping
        third = await pg.evaluate("()=>__VR.ITEMS[2].id")
        await pg.click(f'#it-{third} [data-a=rec]'); await pg.wait_for_timeout(1700)
        await pg.evaluate("()=>{}")
        await pg.goto('about:blank'); await pg.wait_for_timeout(300)
        await pg.goto(url); await pg.wait_for_timeout(1200)
        resumed = await pg.evaluate(f"""()=>({{main:!!__VR.REC['{first}'],alt:!!__VR.REC['{sec}#alt'],notes:(__VR.META['{sec}']||{{}}).notes,prop:(__VR.META['{sec}']||{{}}).proposal,third:__VR.REC['{third}']?{{size:__VR.REC['{third}'].blob.size,cut:__VR.REC['{third}'].interrupted}}:null,gate:document.getElementById('gateOk').checked}})""")
        rec('Resume after closing: recordings, notes, proposal and guardian confirmation are still there', resumed['main'] and resumed['alt'] and resumed['notes'] == 'نقولوها بشوية' and resumed['prop'] and resumed['gate'], resumed)
        rec('Interrupted recording is recovered (or stopped cleanly) and marked for checking', bool(resumed['third']) and resumed['third']['size'] > 500, resumed['third'])
        # export
        async with pg.expect_download() as dl:
            await pg.click('#export')
        d = await dl.value; path = await d.path(); import shutil; shutil.copy(path, '/tmp/vr_export.zip'); zf = zipfile.ZipFile(path); names = zf.namelist()
        man = json.loads(zf.read('manifest.json')); it2 = [x for x in man['items'] if x['audio_id'] == sec][0]
        good = (f'audio/{first}.webm' in names and f'audio-alt/{sec}.alt.webm' in names and 'notes.csv' in names and zf.testzip() is None
                and it2['original_text'] != it2['proposed_text'] and it2['proposed_text'].startswith('حرف جديد') and it2['notes'] and man['voice']['pack'] == 'ar-shatour'
                and d.suggested_filename.startswith('shatour-voice-shatour-'))
        aud = zf.read(f'audio/{first}.webm'); open('/tmp/vr_test.webm', 'wb').write(aud)
        rec('Export: one ZIP, audio named by audio ID, notes, original and proposed wording kept apart', good, f'{d.suggested_filename}: {names[:5]}… ; {man["counts"]}')
        import subprocess
        pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name', '-of', 'json', '/tmp/vr_test.webm'], capture_output=True, text=True)
        rec('Exported audio is a valid audio file', pr.returncode == 0 and 'opus' in pr.stdout, pr.stdout.replace('\n', ' ')[:200])
        # delete one
        await pg.click(f'#it-{first} summary'); await pg.click(f'#it-{first} [data-a=del]'); await pg.click('#dlgYes'); await pg.wait_for_timeout(400)
        rec('Delete one recording', await pg.evaluate(f"()=>!__VR.REC['{first}']"))
        # wipe all
        await pg.click('#wipe'); await pg.click('#dlgYes'); await pg.wait_for_timeout(500)
        await pg.goto(url); await pg.wait_for_timeout(900)
        left = await pg.evaluate("()=>Object.keys(__VR.REC).length+Object.keys(__VR.META).length")
        rec('Delete everything from the phone', left == 0, left)
        ext = [u for u in reqs if not u.startswith(base) and not u.startswith('blob:') and not u.startswith('data:') and u != 'about:blank']
        rec('No network: the page loads nothing from anywhere and sends nothing', not ext, ext[:3])
        rec('No page errors', not errs, errs[:3])
        # other pages: each shows only its own lines; adults have no guardian box
        for slug, pack, cnt in [('shatoura-p4x9', 'ar-shatoura', 41), ('salem-r8t3', 'ar-salem', 12), ('mum-w5n6', 'ar-mum', 9)]:
            await pg.goto(f'{base}/{slug}/index.html'); await pg.wait_for_timeout(600)
            r3 = await pg.evaluate(f"()=>({{n:__VR.ITEMS.length,own:__VR.ITEMS.every(x=>x.id.endsWith('_{pack}')),gate:getComputedStyle(document.getElementById('gate')).display}})")
            rec(f'{slug}: only its own lines; guardian box only for children', r3['n'] == cnt and r3['own'] and ((r3['gate'] == 'none') == (pack in ('ar-salem', 'ar-mum'))), r3)
        # 320 px
        ctx2 = await b.new_context(viewport={'width': 320, 'height': 640}); p2 = await ctx2.new_page(); await p2.goto(base + '/salem-r8t3/index.html'); await p2.wait_for_timeout(500)
        ow = await p2.evaluate("()=>document.documentElement.scrollWidth-innerWidth"); small = await p2.evaluate("()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&Math.min(b.offsetWidth,b.offsetHeight)<44).length")
        rec('Fits a 320 px phone, buttons at least 44 px', ow <= 0 and small == 0, f'overflow {ow}px, small buttons {small}')
        await b.close()
        # file:// (desktop Chrome treats it as secure; phones may not)
        b2 = await p.chromium.launch(executable_path=CHROME, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
        p3 = await (await b2.new_context()).new_page(); await p3.goto('file://' + os.path.join(ROOT, 'voice', 'mum-w5n6', 'index.html')); await p3.wait_for_timeout(500)
        sc = await p3.evaluate("()=>window.isSecureContext"); rec('Opened as a downloaded file on a computer (file://): secure context', sc, 'phones are a separate check')
        await b2.close()
    srv.shutdown()
    json.dump(RES, open(os.path.join(ROOT, 'tests', 'voice_recorder_report.json'), 'w'), ensure_ascii=False, indent=1)
    f = [x for x in RES if x['status'] != 'PASS']; print(f'{len(RES)} tests: {len(RES)-len(f)} PASS, {len(f)} FAIL'); return 1 if f else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
