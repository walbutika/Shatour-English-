#!/usr/bin/env python3
"""Rig measurement + automated elbow acceptance test.

For every top on both characters, both arms:
  * measures shoulder / elbow / wrist pivots, limb lengths, widths and line weight (art pixels, 495x830 frame)
  * composites the arm exactly as the game layers it (outline pass, joint, upper fill, forearm fill)
    at elbow angles 0..150 degrees in both directions, and checks:
      A1 joint closed   - every pixel inside the elbow circle is opaque (no gap)
      A2 no inner lines - bending adds no dark (outline) pixels inside the elbow compared with the straight arm
      (dark fabric and printed designs are present at 0 degrees, so only NEW dark pixels count)
Writes tests/rig_report.json.
"""
import asyncio, os, json
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
HELPERS = open(os.path.join(ROOT, 'tests', 'helpers.js')).read()

JS = r"""async()=>{
 const load=src=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.src=src});
 const out=[];
 for(const g of ['boy','girl']){QA.fresh(g);
  for(const t of ITEMS.filter(x=>x.cat==='top'&&mine(x))){const A=ART[g].top[t.id]||ART[g].top[TEE_TINT[t.id]?'tee_white':'x'];if(!A)continue;
   const tint=TEE_TINT[t.id]||null;
   for(const side of ['L','R']){const a=side==='L'?A.aL:A.aR;SKREC[a[0]]=a;SKNEED=true;const B=skBuild(a[0],tint,side);SKNEED=false;if(!B){out.push({g,top:t.id,side,err:'no build'});continue}
    const M=B.M,Q=B.Q,P=B.P,W=B.W,H=B.H,E=[(M.E[0]+P)*Q,(M.E[1]+P)*Q],r=M.rE*Q,tw=M.t*Q;
    const [lU,lF,fU,fF,jE]=await Promise.all([B.line.U,B.line.F,B.fill.U,B.fill.F,B.joint.E].map(load));
    let base0=null;const res={g,top:t.id,side,shoulder:[+a[5].toFixed(1),+a[6].toFixed(1)],elbow:[+(a[1]+M.E[0]).toFixed(1),+(a[2]+M.E[1]).toFixed(1)],wrist:[+(a[1]+M.Wr[0]).toFixed(1),+(a[2]+M.Wr[1]).toFixed(1)],
     upper:+Math.hypot(M.E[0]-M.S[0],M.E[1]-M.S[1]).toFixed(1),fore:+Math.hypot(M.Wr[0]-M.E[0],M.Wr[1]-M.E[1]).toFixed(1),rElbow:+M.rE.toFixed(1),rWrist:+M.rW.toFixed(1),line:M.t,fails:[]};
    for(const ang of [0,-150,-120,-90,-60,-30,30,60,90,120,150]){
     const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');
     const rot=img=>{x.save();x.translate(E[0],E[1]);x.rotate(ang*Math.PI/180);x.translate(-E[0],-E[1]);x.drawImage(img,0,0);x.restore()};
     x.drawImage(lU,0,0);rot(lF);x.drawImage(jE,0,0);x.drawImage(fU,0,0);rot(fF);
     const d=x.getImageData(0,0,W,H).data;let holes=0,inner=0,n=0;
     for(let yy=Math.floor(E[1]-r);yy<=E[1]+r;yy++)for(let xx=Math.floor(E[0]-r);xx<=E[0]+r;xx++){const dd=Math.hypot(xx+.5-E[0],yy+.5-E[1]);if(dd>r-2)continue;const k=(yy*W+xx)*4;n++;
      if(d[k+3]<200)holes++;
      if(dd<r-tw-3&&d[k+3]>200&&Math.max(d[k],d[k+1],d[k+2])<95)inner++}
     if(holes/n>0.005)res.fails.push(`A1 gap ${ang}°: ${(holes/n*100).toFixed(1)}% of elbow open`);
     if(ang===0){base0=inner;res.darkFabric=+(inner/n*100).toFixed(1)}
     else if((inner-base0)/n>0.01)res.fails.push(`A2 new line inside elbow ${ang}°: +${((inner-base0)/n*100).toFixed(1)}%`)}
    out.push(res)}}}
 return out}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--allow-file-access-from-files'])
        pg = await b.new_page(); await pg.goto(URL); await pg.wait_for_timeout(2500)
        await pg.add_script_tag(content=HELPERS); await pg.evaluate("()=>window.__artWarm"); await pg.wait_for_timeout(500)
        r = await pg.evaluate(JS)
        await b.close()
    json.dump(r, open(os.path.join(ROOT, 'tests', 'rig_report.json'), 'w'), indent=1)
    bad = [x for x in r if x.get('fails') or x.get('err')]
    print(f'{len(r)} arms measured, 11 angles each; {len(bad)} with failures')
    for x in bad[:12]: print(' ', x['g'], x['top'], x['side'], x.get('err') or x['fails'][:3])
asyncio.run(main())
