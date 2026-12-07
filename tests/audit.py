#!/usr/bin/env python3
"""Design audit of the real game screens (not the concept boards).

  python3 tests/audit.py   -> tests/audit_report.json and a printed summary

For every visible text on every screen it finds the real background colour behind it (walking up the page) and
computes the WCAG contrast ratio. Target 4.5:1 (3:1 for large text: 24 px, or 19 px bold). Text that sits on a
picture or gradient is checked against the darkest and lightest pixels behind it in a screenshot.
It also lists tap targets smaller than 48 px (56 px for primary child controls marked .big / .sbGo / .advNext)
and child-facing instruction text (3 words or more) smaller than 15 px; short labels such as a rarity tag may be smaller. Sizes: 320 and 390 px wide.
"""
import asyncio, os, json, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from visual import SCREENS, SEED, CLOCK, URL, CHROME, HELPERS, ROOT

EXTRA = {
  'closet': "QA.fresh('boy');S.pts=500;closet()",
  'badges': "QA.fresh('boy');badges()",
  'sounds': "QA.fresh('boy');lesson('ph',0)",
  'adventure': "QA.fresh('boy');adventure('shop')",
  'adventure-pay': "QA.fresh('boy');adventure('shop');AV.i=ADV.shop.steps.findIndex(s=>s.t==='pay');advStep()",
}
JS = r"""()=>{
const L=c=>{c/=255;return c<=.03928?c/12.92:Math.pow((c+.055)/1.055,2.4)};
const lum=([r,g,b])=>.2126*L(r)+.7152*L(g)+.0722*L(b);
const ratio=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const rgba=s=>{const m=s.match(/[\d.]+/g);return m?m.map(Number):[0,0,0,0]};
const mix=(top,bot)=>{const a=top[3]===undefined?1:top[3];return [0,1,2].map(i=>top[i]*a+bot[i]*(1-a))};
const out=[],targets=[],small=[];const seen=new Set();
function bgOf(el){let layers=[];for(let e=el;e;e=e.parentElement){const cs=getComputedStyle(e);
  if(cs.backgroundImage&&cs.backgroundImage!=='none')return {img:true,layers};
  const c=rgba(cs.backgroundColor);if(c.length===3)c.push(1);if(c[3]>0){layers.push(c);if(c[3]>=.99)break}}
  let b=[255,255,255];for(let i=layers.length-1;i>=0;i--)b=mix(layers[i],b);return {img:false,bg:b}}
const vis=e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'&&+cs.opacity>0.05};
document.querySelectorAll('#app *').forEach(el=>{
  if(!vis(el)||el.closest('svg'))return;
  const own=[...el.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim()).map(n=>n.textContent.trim()).join(' ');
  const cs=getComputedStyle(el);
  if(own&&!el.closest('[aria-hidden="true"]')){
    const fs=parseFloat(cs.fontSize),fw=+cs.fontWeight;const large=fs>=24||(fs>=18.66&&fw>=700);
    const fg=rgba(cs.color);const B=bgOf(el);const r=el.getBoundingClientRect();
    const rec={t:own.slice(0,40),fs,large,cls:(el.className&&el.className.baseVal===undefined?el.className:'')+'',tag:el.tagName,box:[r.left+scrollX,r.top+scrollY,r.width,r.height]};
    if(B.img){rec.img=true;rec.fg=fg.slice(0,3)}else{rec.ratio=+ratio(mix(fg,B.bg),B.bg).toFixed(2);rec.fg=fg.slice(0,3);rec.bg=B.bg.map(Math.round)}
    out.push(rec);
    if(fs<15&&own.split(/\s+/).filter(w=>/[\p{L}]{2,}/u.test(w)).length>=3)small.push({t:own.slice(0,40),fs,cls:rec.cls});
  }
  const tap=el.matches('button,a,[onclick],.node,.it,[role=button],label,input,select');const box=el.matches('input[type=checkbox],input[type=radio]')?el.closest('label,.card'):null;
  if(tap&&!el.parentElement.closest('button,a,[role=button]')){const r=el.getBoundingClientRect();
    const prim=el.matches('.big,.sbGo,.advNext,#hCont');const need=prim?56:48;
    const rb=box?box.getBoundingClientRect():r;/* a checkbox counts with the row around it that the child can tap */if(Math.min(rb.width,rb.height)<need-0.5&&(!box||Math.min(r.width,r.height)<24))targets.push({id:el.id,cls:(el.className+'').slice(0,40),t:(el.innerText||el.getAttribute('aria-label')||'').trim().slice(0,30),w:Math.round(r.width),h:Math.round(r.height),need})}
});
return {texts:out,targets,small}}"""
async def main():
    res={}
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=CHROME,args=['--allow-file-access-from-files'])
        for W,H in [(320,640),(390,844)]:
            ctx=await b.new_context(viewport={'width':W,'height':H}); await ctx.add_init_script(SEED); await ctx.add_init_script(CLOCK)
            pg=await ctx.new_page(); await pg.goto(URL); await pg.wait_for_function('typeof TOPICS!=="undefined"'); await pg.wait_for_timeout(1200)
            await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>{speak=()=>{};window.confetti=()=>{};window.guideSay=()=>{}}")
            for scr,js in {**SCREENS,**EXTRA}.items():
                await pg.evaluate("()=>{document.querySelectorAll('.modal,.conf,.pop').forEach(m=>m.remove());MQ=[];MOPEN=false;window.scrollTo(0,0)}")
                try: await pg.evaluate(f"()=>{{{js}}}")
                except Exception as e: res[f'{scr}@{W}']={'error':str(e)[:200]}; continue
                await pg.wait_for_timeout(600)
                await pg.evaluate("()=>{document.getAnimations().forEach(a=>{try{a.finish()}catch(e){}})}")
                r=await pg.evaluate(JS)
                # text on pictures: measure from a full-page screenshot, darkest/lightest pixel behind the text box
                imgs=[t for t in r['texts'] if t.get('img')]
                if imgs:
                    # text on a picture or gradient: hide every text, take a screenshot of what is really behind it,
                    # and test the text colour against the 90% of background pixels it is most likely to sit on
                    from PIL import Image; import io
                    await pg.add_style_tag(content="#app *{color:transparent!important;text-shadow:none!important;-webkit-text-stroke:0!important;caret-color:transparent!important}")
                    await pg.wait_for_timeout(80)
                    shot=Image.open(io.BytesIO(await pg.screenshot(full_page=True))).convert('RGB')
                    await pg.evaluate("()=>document.head.lastElementChild.remove()")
                    def L(c):
                        c/=255; return c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4
                    lum=lambda c:.2126*L(c[0])+.7152*L(c[1])+.0722*L(c[2])
                    for t in imgs:
                        x,y,w,h=[int(v) for v in t['box']]
                        x0,y0,x1,y1=max(0,x+2),max(0,y+2),min(shot.width,x+w-2),min(shot.height,y+h-2)  # 2 px inside the box: rounded corners are not behind the text
                        if x1-x0<2 or y1-y0<2: continue
                        px=sorted(shot.crop((x0,y0,x1,y1)).resize((32,12)).getdata(),key=lum); fl=lum(t['fg'])
                        lo,hi=px[len(px)//20],px[-1-len(px)//20]
                        rr=lambda c:(max(lum(c),fl)+.05)/(min(lum(c),fl)+.05)
                        worst=min((lo,hi),key=rr)
                        t['ratio']=round(rr(worst),2); t['bg']=list(worst); t['measured']='behind text'
                res[f'{scr}@{W}']=r
            await ctx.close()
        await b.close()
    json.dump(res,open(os.path.join(ROOT,'tests','audit_report.json'),'w'),indent=1,ensure_ascii=False)
    bad=0
    for k,r in res.items():
        if 'error' in r: print('ERROR',k,r['error']); bad+=1; continue
        low=[t for t in r['texts'] if 'ratio' in t and t['ratio']<(3 if t['large'] else 4.5)]
        for t in low: print(f"CONTRAST {k}: {t['ratio']}:1 {t['t']!r} fg{t['fg']} bg{t.get('bg')} {t['fs']}px {t.get('measured','')} .{t['cls'][:30]}")
        for t in r['targets']: print(f"TARGET {k}: {t['w']}x{t['h']} < {t['need']} {t['t']!r} #{t['id']} .{t['cls']}")
        for t in (r['small'] if not k.startswith('parents') else []): print(f"SMALL {k}: {t['fs']}px {t['t']!r} .{t['cls'][:30]}")
        bad+=len(low)+len(r['targets'])+(0 if k.startswith('parents') else len(r['small']))
    print(f'{len(res)} screen x size checks, {bad} findings'); return bad
if __name__=='__main__': sys.exit(1 if asyncio.run(main()) else 0)
