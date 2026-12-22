#!/usr/bin/env python3
"""End-to-end test of the V3 online recording site (cloudflare/shatour-voice/worker.js).

Runs the real Worker code locally (Node) with an in-memory stand-in for R2 (tests/voice_online/local_server.mjs), and
drives it with separate Chrome profiles (separate storage, like separate phones) using Chrome's simulated microphone.
  python3 tests/voice_online.py   -> tests/voice_online_report.json
Not covered here: Cloudflare's real runtime and R2, Safari/iPhone, Firefox, real microphones (see DEPLOY.md checks).
"""
import asyncio, json, os, sys, subprocess, socket, time, zipfile, urllib.request
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CHROME = '/usr/bin/google-chrome'
INV, REV, ADM = 'inv_T3st0nly_' + 'a' * 20, 'rev_T3st0nly_' + 'b' * 20, 'adm_T3st0nly_' + 'c' * 20
RES = []
def rec(n, ok, d=''):
    RES.append({'test': n, 'status': 'PASS' if ok else 'FAIL', 'detail': str(d)[:500]}); print(('ok   ' if ok else 'FAIL ') + n + ' -- ' + str(d)[:250])
def port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
async def api(pg, path, key=None, method='GET', body=None, owner=None, form=None):
    return await pg.evaluate("""async([p,k,m,b,o,f])=>{const h={};if(k)h['X-Key']=k;if(o)h['X-Owner']=o;let body;
      if(f){body=new FormData();for(const[x,y]of Object.entries(f)){if(x==='audio')body.append('audio',new File([new Uint8Array(3000)],'a.webm',{type:'audio/webm'}));else body.append(x,y)}}
      else if(b){h['Content-Type']='application/json';body=JSON.stringify(b)}
      const r=await fetch(p,{method:m,headers:h,body});let j=null;try{j=await r.clone().json()}catch(e){}return{s:r.status,j,ct:r.headers.get('content-type'),n:(await r.arrayBuffer()).byteLength}}""", [path, key, method, body, owner, form])
async def take(pg, it, kind='main', ms=1300):
    p = 'a' if kind == 'alt' else ''
    await pg.click(f'#it-{it} [data-a={p}rec]'); await pg.wait_for_timeout(ms); await pg.click(f'#it-{it} [data-a={p}stop]'); await pg.wait_for_timeout(800)
async def send(pg, it, kind='main'):
    await pg.click(f'#it-{it} [data-snd={kind}]'); await pg.wait_for_selector('#dlg.on'); txt = await pg.inner_text('#dlgP'); await pg.click('#dlgYes'); await pg.wait_for_timeout(900); return txt
async def main():
    P = port(); base = f'http://127.0.0.1:{P}'
    srv = subprocess.Popen(['node', os.path.join(ROOT, 'tests/voice_online/local_server.mjs'), str(P)], env={**os.environ, 'INVITE_KEY': INV, 'REVIEW_KEY': REV, 'ADMIN_KEY': ADM, 'NODE_NO_WARNINGS': '1'}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for _ in range(50):
        try: urllib.request.urlopen(base + '/'); break
        except Exception: time.sleep(0.2)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'])
        errs, ext = [], []
        async def phone(w=390):
            c = await b.new_context(viewport={'width': w, 'height': 844}, permissions=['microphone'], accept_downloads=True); pg = await c.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith((base, 'blob:', 'data:')) else None); return pg
        S1 = 'i_adv_choose_b_ar-salem'; S2 = 'i_adv_build_b_ar-salem'; K1 = 'i_welcome_ar-shatour'
        # --- phone A: a V2 take recorded before V3 (same site, same storage), then the invitation link
        A = await phone(); await A.goto(base + '/#salem'); await A.wait_for_timeout(800)
        rec('Without the invitation link: page works, says the private link is needed, nothing is listed', await A.is_visible('#noKey') and not await A.is_visible('.srv'))
        await take(A, S2)
        rec('Recording on the phone still works before joining (kept locally, as in V2)', await A.evaluate(f"()=>!!__VR.REC['{S2}']"))
        await A.goto(base + f'/#k={INV}'); await A.wait_for_timeout(1000)
        rec('Invitation link: key kept on the phone and removed from the address bar', await A.evaluate("()=>location.hash===''&&localStorage.getItem('shatour-key')!==null") and await A.evaluate("()=>__VR.ONLINE"), await A.evaluate("()=>location.href"))
        await A.click('#who [data-v=salem]'); await A.wait_for_timeout(600)
        await A.click(f'#it-{S2} [data-snd=main]'); await A.wait_for_timeout(400)
        rec('Sending needs a name or family code first', 'اسمك' in await A.inner_text('#msg') and not await A.is_visible('#dlg.on'))
        await A.fill('#nick', 'أبو علي'); await A.check('#share')
        t = await send(A, S2)
        rec('A take recorded before V3 is sent after an explicit confirmation naming the contributor and who can hear it', 'أبو علي' in t and 'باقي المشاركين' in t and await A.evaluate(f"()=>(__VR.SRV['{S2}']||[]).length")==1, t)
        await take(A, S1); await A.fill(f'#p-{S1}', 'شن تبي تشري يا بطل؟'); await take(A, S1, 'alt', 1800); await A.fill(f'#n-{S1}', 'بصوت فرحان')
        await send(A, S1, 'main'); await send(A, S1, 'alt')
        ent = await A.evaluate(f"()=>__VR.SRV['{S1}']")
        rec('Original and suggestion are sent separately; suggestion keeps its written text; notes kept', len(ent) == 2 and {e['kind'] for e in ent} == {'main', 'alt'} and [e for e in ent if e['kind'] == 'alt'][0]['proposal'].startswith('شن') and all(e['notes'] == 'بصوت فرحان' for e in ent), [(e['kind'], e['proposal']) for e in ent])
        rec('Sent takes are marked on the phone and the send button disappears', await A.is_visible(f'#it-{S1} .sentok') and not await A.is_visible(f'#it-{S1} [data-snd=main]'))
        rec('Shared recordings show beside the sentence with the contributor name', 'أبو علي' in await A.inner_text(f'#it-{S1} .srv') and 'قيد المراجعة' in await A.inner_text(f'#it-{S1} .srv'))
        # --- phone B: another device, another contributor, same sentence, private
        B = await phone(); await B.goto(base + f'/#k={INV}'); await B.wait_for_timeout(700); await B.goto(base + '/#salem'); await B.wait_for_timeout(1000)
        srvB = await B.evaluate(f"()=>__VR.SRV['{S1}']")
        rec('Another phone (separate browser storage) sees what A sent, with name and status', len(srvB) == 2 and all(e['by'] == 'أبو علي' and not e['mine'] for e in srvB), [(e['by'], e['kind']) for e in srvB])
        mainA = [e for e in srvB if e['kind'] == 'main'][0]
        await B.click(f'#it-{S1} [data-sp="{mainA["key"]}"]'); await B.wait_for_timeout(700)
        pb = await api(B, '/api/audio?key=' + mainA['key'], INV)
        rec("B can play A's recording because A allowed group playback (real audio comes back)", pb['s'] == 200 and pb['n'] > 1000 and 'audio' in pb['ct'], pb)
        await B.fill('#nick', 'أم سارة'); await take(B, S1); await send(B, S1)
        await A.reload(); await A.wait_for_timeout(1200)
        srvA = await A.evaluate(f"()=>__VR.SRV['{S1}']"); bEnt = [e for e in srvA if e['by'] == 'أم سارة']
        rec('Several contributors can record the same sentence; each kept as its own recording', len(srvA) == 3 and len(bEnt) == 1, [(e['by'], e['kind']) for e in srvA])
        pr = await api(A, '/api/audio?key=' + bEnt[0]['key'], INV, owner='f' * 64)
        rec("B did not allow group playback: A sees B's entry but cannot play it (no play button, server refuses)", not bEnt[0]['canPlay'] and pr['s'] == 403 and not await A.is_visible(f'#it-{S1} [data-sp="{bEnt[0]["key"]}"]'), pr['s'])
        ownB = await B.evaluate("()=>localStorage.getItem('shatour-owner')")
        rec('B can still play their own private recording', (await api(B, '/api/audio?key=' + bEnt[0]['key'], INV, owner=ownB))['s'] == 200)
        # --- protection
        ownA = await A.evaluate("()=>localStorage.getItem('shatour-owner')")
        r1 = await api(B, '/api/withdraw', INV, 'POST', {'key': mainA['key']}, owner=ownB)
        r2 = await api(B, '/api/admin/delete', INV, 'POST', {'key': mainA['key']}, owner=ownB)
        r3 = await api(B, '/api/admin/status', INV, 'POST', {'key': mainA['key'], 'status': 'approved'}, owner=ownB)
        r4 = await api(B, '/api/audio?key=' + mainA['key'])
        r5 = await api(B, '/api/list?voice=salem', 'wrong_key_aaaaaaaaaaaaaaaa')
        r6 = await api(B, '/api/list?voice=all', INV)
        rec("Nobody can delete, withdraw or approve another person's recording; no key or a wrong key gets nothing", [r1['s'], r2['s'], r3['s'], r4['s'], r5['s'], r6['s']] == [403, 403, 403, 401, 401, 400], [r1['s'], r2['s'], r3['s'], r4['s'], r5['s'], r6['s']])
        keys1 = json.load(urllib.request.urlopen(base + '/__r2'))['keys']
        r7 = await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': S1, 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1, 'key': mainA['key']})
        keys2 = json.load(urllib.request.urlopen(base + '/__r2'))['keys']
        rec('A new upload never overwrites: it always gets a new storage name', r7['s'] == 200 and r7['j']['key'] not in keys1 and set(keys1) < set(keys2), r7['j'])
        await api(B, '/api/withdraw', INV, 'POST', {'key': r7['j']['key']}, owner=ownB)
        r8 = await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': 'i_not_a_line', 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1})
        r9 = await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': S1, 'kind': 'main', 'by': 'x', 'audio': 1})
        rec('Only the 103 script lines are accepted, and only with explicit confirmation', r8['s'] == 400 and r9['s'] == 400 and r9['j']['error'] == 'not_confirmed', [r8['j'], r9['j']])
        # --- children: closed until the owner opens it; then reviewers only
        await B.click('#who [data-v=shatour]'); await B.wait_for_timeout(700)
        closed = await B.evaluate(f"()=>({{msg:!document.getElementById('childClosed').classList.contains('hide'),btn:document.querySelector('#it-{K1} [data-a=rec]').disabled}})")
        r10 = await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': K1, 'kind': 'main', 'by': 'x', 'confirm': '1', 'guardian': '1', 'audio': 1})
        rec('Child recording is closed by default: buttons disabled, message shown, server refuses', closed['msg'] and closed['btn'] and r10['s'] == 403 and r10['j']['error'] == 'child_recording_closed', [closed, r10['j']])
        AD = await phone(1000); await AD.goto(base + '/admin'); await AD.fill('#key', 'wrong'); await AD.click('#go'); await AD.wait_for_timeout(500)
        bad = await AD.is_visible('#login') and 'غلط' in await AD.inner_text('#msg')
        await AD.fill('#key', ADM); await AD.click('#go'); await AD.wait_for_timeout(900)
        rec('Admin panel: wrong key refused; admin key opens it and lists every recording', bad and await AD.is_visible('#app') and await AD.evaluate("()=>__AD.ALLR.length") == 4, await AD.evaluate("()=>__AD.ALLR.length"))
        await AD.click('#childOpen'); await AD.click('#dlgYes'); await AD.wait_for_timeout(500)
        await B.reload(); await B.wait_for_timeout(1000)
        await B.click(f'#it-{K1} [data-a=rec]'); await B.wait_for_timeout(300)
        gate = await B.evaluate("()=>!__VR.CUR") and 'ولي الأمر' in await B.inner_text('#msg')
        await B.check('#gateOk'); await take(B, K1); t = await send(B, K1)
        rec('After the owner opens child recording: guardian confirmation still required, then the take can be sent', gate and 'المراجعين' in t and len(await B.evaluate(f"()=>__VR.SRV['{K1}']")) == 1, t)
        r11 = await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': K1, 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1})
        rec('Server also refuses a child take without the guardian confirmation', r11['s'] == 403 and r11['j']['error'] == 'guardian_needed', r11['j'])
        await A.click('#who [data-v=shatour]'); await A.wait_for_timeout(1000)
        kA = await A.evaluate(f"()=>__VR.SRV['{K1}']")
        r12 = await api(A, '/api/audio?key=' + kA[0]['key'], INV, owner=ownA)
        rec("Other contributors see only that a child recording exists: no name, no notes, no playback", len(kA) == 1 and 'by' not in kA[0] and 'notes' not in kA[0] and not kA[0]['canPlay'] and r12['s'] == 403 and '🔒' in await A.inner_text(f'#it-{K1} .srv'), kA)
        R = await phone(); await R.goto(base + f'/#r={REV}'); await R.wait_for_timeout(700); await R.goto(base + '/#shatour'); await R.wait_for_timeout(1000)
        kR = await R.evaluate(f"()=>__VR.SRV['{K1}']"); ownR = await R.evaluate("()=>localStorage.getItem('shatour-owner')")
        r13 = await api(R, '/api/audio?key=' + kR[0]['key'], REV, owner=ownR); r14 = await api(R, '/api/submit', REV, 'POST', owner=ownR, form={'id': S1, 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1})
        rec('Reviewer link: hears child recordings (with name), cannot send or change anything', kR[0].get('by') == 'أم سارة' and kR[0]['canPlay'] and r13['s'] == 200 and r14['s'] == 403 and await R.evaluate("()=>__VR.ROLE") == 'reviewer', [r13['s'], r14['s']])
        # --- owner withdraws own pending; review decisions
        aAlt = [e for e in srvA if e['kind'] == 'alt'][0]
        await A.click('#who [data-v=salem]'); await A.wait_for_timeout(900)
        await A.click(f'[data-sw="{aAlt["key"]}"]'); await A.click('#dlgYes'); await A.wait_for_timeout(800)
        rec('A contributor can withdraw their own recording (until it is approved); the take on the phone stays', aAlt['key'] not in json.load(urllib.request.urlopen(base + '/__r2'))['keys'] and await A.evaluate(f"()=>!!__VR.REC['{S1}#alt']"))
        await AD.click('#reload'); await AD.wait_for_timeout(700)
        L = await AD.evaluate("()=>__AD.ALLR"); bk = [e for e in L if e['by'] == 'أم سارة' and e['voice'] == 'salem'][0]['key']; ak = mainA['key']; s2k = [e for e in L if e['id'] == S2][0]['key']
        await AD.click(f'[data-s=approved][data-k="{ak}"]'); await AD.wait_for_timeout(400)
        await AD.click(f'[data-s=rejected][data-k="{bk}"]'); await AD.wait_for_timeout(400)
        await AD.click(f'[data-d="{s2k}"]'); await AD.click('#dlgYes'); await AD.wait_for_timeout(500)
        await AD.click(f'[data-p="{ak}"]'); await AD.wait_for_timeout(500)
        L2 = {e['key']: e['status'] for e in (await api(AD, '/api/list?voice=all', ADM))['j']['items']}
        rec('Admin: listen, approve, reject, delete', L2.get(ak) == 'approved' and L2.get(bk) == 'rejected' and s2k not in L2, L2)
        r15 = await api(A, '/api/withdraw', INV, 'POST', {'key': ak}, owner=ownA)
        await A.reload(); await A.wait_for_timeout(1000); seenA = [e['key'] for e in await A.evaluate(f"()=>__VR.SRV['{S1}']")]
        rec('Approved recordings cannot be withdrawn; rejected ones disappear for others but the contributor still sees theirs', r15['s'] == 409 and bk not in seenA and 'مرفوض' in await B.evaluate(f"async()=>{{await __VR.choose('salem');return document.querySelector('#it-{S1} .srv').innerText}}"), r15['j'])
        async with AD.expect_download() as dl: await AD.click('#zipAll')
        d = await dl.value; import shutil; shutil.copy(await d.path(), '/tmp/vo_all.zip'); z = zipfile.ZipFile(await d.path()); names = z.namelist(); man = json.loads(z.read('manifest.json'))
        aud = [n for n in names if n.endswith('.webm')]; open('/tmp/vo.webm', 'wb').write(z.read(aud[0]))
        probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', '/tmp/vo.webm'], capture_output=True, text=True).stdout.strip()
        rec('Admin downloads everything in one ZIP: audio per character, manifest with contributor and status, notes.csv; audio valid',
            z.testzip() is None and 'notes.csv' in names and len(man['recordings']) == len(L2) and any(n.startswith('shatour/audio/') for n in names) and any(n.startswith('salem/audio/') for n in names) and probe == 'opus', f'{len(names)} files, codec {probe}')
        async with AD.expect_download() as dl: await AD.click('#zipOk')
        z2 = zipfile.ZipFile(await (await dl.value).path()); m2 = json.loads(z2.read('manifest.json'))
        rec('Admin can download only the approved recordings', [r['status'] for r in m2['recordings']] == ['approved'], len(m2['recordings']))
        # --- a fresh browser: everything is there
        C = await phone(320); await C.goto(base + f'/#k={INV}'); await C.wait_for_timeout(700); await C.goto(base + '/#salem'); await C.wait_for_timeout(1000)
        rec('A brand-new browser with the link sees the shared recordings (stored centrally, not on the phone)', len(await C.evaluate(f"()=>__VR.SRV['{S1}']")) == 1)
        ow = await C.evaluate("()=>document.documentElement.scrollWidth-innerWidth"); small = await C.evaluate("()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&Math.min(b.offsetWidth,b.offsetHeight)<44).length")
        rec('Fits a 320 px phone; buttons at least 44 px', ow <= 0 and small == 0, f'overflow {ow}, small {small}')
        h = await api(C, '/'); hd = await C.evaluate("async()=>{const r=await fetch('/');return Object.fromEntries(r.headers)}")
        rec('Security headers: same-site connections only, microphone for this site only, not indexed, nothing cached', "connect-src 'self'" in hd.get('content-security-policy', '') and 'microphone=(self)' in hd.get('permissions-policy', '') and 'noindex' in hd.get('x-robots-tag', '') and hd.get('cache-control') == 'no-store', hd.get('content-security-policy'))
        # --- re-record requests (owner, 17 Dec 2026): the owner writes a note on /admin, everyone sees it on the recording page
        await AD.click('#reload'); await AD.wait_for_timeout(700)
        await AD.click(f'#list [data-rd="{S1}"]'); await AD.wait_for_selector('#rdlg.on'); await AD.fill('#rdN', '<b>الصوت واطي</b>، عاودها بشوية'); await AD.click('#rdYes'); await AD.wait_for_timeout(700)
        ro = await api(AD, '/api/admin/status', ADM, 'POST', {'key': ak, 'status': 'approved'})   # re-approving the OLD take must not clear it
        rq = (await api(A, '/api/redo', INV))['j']['redo']
        rec('Admin asks for a line to be re-recorded, with a note; everyone with the link can read it; re-approving the old take keeps the request',
            S1 in rq and 'الصوت واطي' in rq[S1]['note'] and not ro['j'].get('redoCleared') and 'مطلوب إعادتها' in await AD.inner_text('#sum'), rq)
        await A.reload(); await A.wait_for_timeout(1000); await A.click('#who [data-v=salem]'); await A.wait_for_timeout(900)
        ban = await A.evaluate(f"()=>{{const e=document.querySelector('#it-{S1} .redoB');return e?[e.innerText,!!e.querySelector('b'),document.querySelector('#it-{S1}').classList.contains('redo')]:null}}")
        top = await A.evaluate("()=>(document.querySelector('#list > .redoB')||{}).innerText||''")
        await A.click('.chips [data-f=redo]'); await A.wait_for_timeout(300); shown = await A.evaluate("()=>[...document.querySelectorAll('.it')].map(a=>a.id)")
        rec('The recording page shows the request and its note on that line (as plain text, never as HTML), a count at the top, and «🔁 للإعادة» lists only those lines',
            bool(ban) and 'الصوت واطي' in ban[0] and '<b>' in ban[0] and not ban[1] and ban[2] and 'جملة' in top and shown == [f'it-{S1}'], [ban, top[:80], shown])
        r16 = await api(A, '/api/admin/redo', INV, 'POST', {'id': S1, 'clear': True}); r17 = await api(AD, '/api/admin/redo', ADM, 'POST', {'id': 'i_not_a_line', 'note': 'x'})
        rec('Only the admin key can change requests; unknown lines are refused', r16['s'] == 403 and r17['s'] == 400, [r16['s'], r17['s']])
        nk = (await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': S1, 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1}))['j']['key']
        await AD.click('#reload'); await AD.wait_for_timeout(700); await AD.click(f'[data-s=approved][data-k="{nk}"]'); await AD.wait_for_timeout(600)
        rec('Approving a new original take recorded after the request clears it, on the site and on the admin page',
            S1 not in (await api(A, '/api/redo', INV))['j']['redo'] and not await AD.evaluate(f"()=>!!__AD.REDO['{S1}']"), await AD.evaluate("()=>__AD.REDO"))
        await AD.select_option('#rl', 'i_q_pic_ar-shatoura'); await AD.click('#rlGo'); await AD.wait_for_selector('#rdlg.on'); await AD.fill('#rdN', 'عاوديها بهدوء'); await AD.click('#rdYes'); await AD.wait_for_timeout(600)
        await AD.select_option('#fs', 'redo'); await AD.wait_for_timeout(300)
        rec('Admin can ask for a re-record on any line from a list, even one with no take on the site; the 🔁 filter shows it',
            'i_q_pic_ar-shatoura' in await AD.evaluate("()=>__AD.REDO") and 'i_q_pic_ar-shatoura' in await AD.inner_text('#list'), await AD.evaluate("()=>Object.keys(__AD.REDO)"))
        # --- lines still to do (owner, 18 Dec): not recorded at all / no approved take yet
        await AD.select_option('#fv', 'salem'); await AD.select_option('#fs', 'none'); await AD.wait_for_timeout(300)
        none_ids = await AD.evaluate("()=>[...document.querySelectorAll('#list .aid')].map(x=>x.textContent.split(' ')[0])")
        await AD.select_option('#fs', 'noapp'); await AD.wait_for_timeout(300)
        noapp_ids = await AD.evaluate("()=>[...document.querySelectorAll('#list .aid')].map(x=>x.textContent.split(' ')[0])")
        rec('Admin: «⚪ ما تسجّلتش» lists the lines with no take on the site, «⏳ ما عندهاش تسجيل مقبول» those without an approved one (archived lines left out); counts in the summary',
            'i_adv_en_welcome_ar-salem' in none_ids and S1 not in none_ids and 'i_adv_en_welcome_ar-salem' in noapp_ids and S1 not in noapp_ids
            and len(noapp_ids) >= len(none_ids) and all('salem' in x for x in none_ids) and 'ما تسجّلتش' in await AD.inner_text('#sum'), [len(none_ids), len(noapp_ids), none_ids[:3]])
        # an accepted suggestion completes the line even when the original was rejected (owner, 21 Dec)
        L9 = 'i_adv_en_bye_ar-salem'
        k_main = (await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': L9, 'kind': 'main', 'by': 'x', 'confirm': '1', 'audio': 1}))['j']['key']
        k_alt = (await api(B, '/api/submit', INV, 'POST', owner=ownB, form={'id': L9, 'kind': 'alt', 'by': 'x', 'confirm': '1', 'proposal': 'Bye bye!', 'audio': 1}))['j']['key']
        await api(AD, '/api/admin/status', ADM, 'POST', {'key': k_main, 'status': 'rejected'}); await api(AD, '/api/admin/status', ADM, 'POST', {'key': k_alt, 'status': 'approved'})
        await AD.click('#reload'); await AD.wait_for_timeout(700); await AD.select_option('#fv', 'salem'); await AD.select_option('#fs', 'noapp'); await AD.wait_for_timeout(300)
        left = await AD.evaluate("()=>[...document.querySelectorAll('#list .aid')].map(x=>x.textContent.split(' ')[0])")
        await AD.select_option('#fs', 'none'); await AD.wait_for_timeout(300)
        left2 = await AD.evaluate("()=>[...document.querySelectorAll('#list .aid')].map(x=>x.textContent.split(' ')[0])")
        rec('Admin: a line whose suggestion is accepted counts as done, even with the original rejected', L9 not in left and L9 not in left2 and 'i_adv_en_welcome_ar-salem' in left, [len(left), len(left2)])
        # accepted suggestions (owner, 22 Dec): listed with what they say, and a final wording saved for the game
        await AD.select_option('#fs', 'altok'); await AD.wait_for_timeout(300)
        shown = await AD.evaluate("()=>[...document.querySelectorAll('#list .aid')].map(x=>x.textContent.split(' ')[0])")
        pre = await AD.evaluate(f"()=>document.getElementById('fx-{L9}').value")
        await AD.fill(f'#fx-{L9}', 'Bye bye! See you!'); await AD.click(f'[data-fx="{L9}"]'); await AD.wait_for_timeout(500)
        fx = (await api(AD, '/api/admin/fixtext', ADM))['j']['fix']; nf = await api(A, '/api/admin/fixtext', INV)
        rec('Admin: «💬 اقتراحات مقبولة» lists lines with an accepted suggestion, prefilled with what it says; the final text is saved (admin only); copy button shown',
            shown == [L9] and pre == 'Bye bye!' and fx.get(L9, {}).get('text') == 'Bye bye! See you!' and nf['s'] == 403 and await AD.is_visible('#fxCopy'), [shown, pre, fx, nf['s']])
        # the owner records from /admin (22 Dec): private to the admin, approved at once if chosen
        M1 = 'i_adv_mum_b_ar-mum'
        await AD.select_option('#fv', ''); await AD.select_option('#fs', ''); await AD.wait_for_timeout(200)
        await AD.select_option('#rl', M1); await AD.click('#rlRec'); await AD.wait_for_selector('#mdlg.on')
        await AD.click('#rcGo'); await AD.wait_for_timeout(1300); await AD.click('#rcStop'); await AD.wait_for_timeout(500); await AD.click('#rcSave'); await AD.wait_for_timeout(1200)
        mine = [e for e in (await api(AD, '/api/list?voice=all', ADM))['j']['items'] if e['id'] == M1]
        badge = await AD.evaluate(f"()=>[...document.querySelectorAll('.ln')].some(l=>l.innerText.includes('{M1}')&&l.innerText.includes('خاص بيك'))")
        rec('Admin records a line from /admin: saved as the owner\'s private take, approved at once, marked «🔒 خاص بيك»',
            len(mine) == 1 and mine[0]['private'] and mine[0]['status'] == 'approved' and mine[0]['dur'] > 0 and badge, mine)
        seenA = [e for e in (await api(A, '/api/list?voice=mum', INV))['j']['items'] if e['id'] == M1]
        seenR = [e for e in (await api(R, '/api/list?voice=mum', REV, owner=ownR))['j']['items'] if e['id'] == M1]
        pA = await api(A, '/api/audio?key=' + mine[0]['key'], INV); pR = await api(R, '/api/audio?key=' + mine[0]['key'], REV, owner=ownR)
        pAD = await AD.evaluate("async k=>{const r=await fetch('/api/audio?key='+encodeURIComponent(k),{headers:{'X-Key':'%s'}});return r.status}" % ADM, mine[0]['key'])
        rec('Nobody but the admin sees or hears it: contributors and reviewers get neither the entry nor the audio; the admin can play it',
            not seenA and not seenR and pA['s'] == 403 and pR['s'] == 403 and pAD == 200, [len(seenA), len(seenR), pA['s'], pR['s'], pAD])
        await AD.select_option('#fv', ''); await AD.select_option('#fs', '')
        rec('No connection to any other website', not ext, ext[:3])
        rec('No page errors', not errs, errs[:3])
        await b.close()
    srv.terminate(); out = srv.stderr.read()
    rec('Worker raised no errors (including R2 2 KB metadata limit)', 'WORKER ERROR' not in out, out[-300:])
    json.dump(RES, open(os.path.join(ROOT, 'tests', 'voice_online_report.json'), 'w'), ensure_ascii=False, indent=1)
    f = [x for x in RES if x['status'] != 'PASS']; print(f'{len(RES)} tests: {len(RES)-len(f)} PASS, {len(f)} FAIL'); return 1 if f else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
