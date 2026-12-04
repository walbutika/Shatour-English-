/* ---- arm rig: split each arm picture at the elbow so the forearm can bend; extra hand pictures ---- */
const HANDS={fist:{src:'hands/fist.webp',w:66,r:154/145,ax:.46,ay:.04},thumb:{src:'hands/thumb.webp',w:80,r:220/189,ax:.04,ay:.80},clap:{src:'hands/clap.webp',w:92,r:220/168}};
const AGEO={};
function armGeo(rec,side){const k=rec[0]+side;if(AGEO[k])return AGEO[k];const ready=!!AIMG[rec[0]];const W=rec[3],H=rec[4];let e=[side==='L'?.48*W:.52*W,.45*H],w=[side==='L'?.3*W:.7*W,.66*H],col='#f3a571';
 const im=AIMG[rec[0]];if(im){try{const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0);const d=x.getImageData(0,0,c.width,c.height).data,sx=W/im.width,sy=H/im.height;
  const ctr=fr=>{const y=Math.round(im.height*fr);let a=-1,b=-1;for(let i=0;i<im.width;i++){if(d[(y*im.width+i)*4+3]>60){if(a<0)a=i;b=i}}return a<0?null:[(a+b)/2,y]};
  const E=ctr(.45),Wr=ctr(.66);if(E)e=[E[0]*sx,E[1]*sy];if(Wr)w=[Wr[0]*sx,Wr[1]*sy];
  const E2=ctr(.45);if(E2){const p=(Math.round(E2[1])*im.width+Math.round(E2[0]))*4;col=`rgb(${d[p]},${d[p+1]},${d[p+2]})`}}catch(err){}}
 const ex=rec[1]+e[0],ey=rec[2]+e[1],wx=rec[1]+w[0],wy=rec[2]+w[1],dx=wx-ex,dy=wy-ey;
 const g={ex,ey,wx,wy,ang:Math.atan2(-dx,dy)*180/Math.PI,dir:Math.atan2(dy,dx)*180/Math.PI,wid:Math.abs(rec[3])*.42,col};if(ready)AGEO[k]=g;return g} /* measured geometry is kept only once the picture is decoded */

/* (Phase 1B: unused forearm pose pictures FORE/foreImgs removed — never called since the limb engine; 42 KB) */
function skinCol(c){const m=/rgb\((\d+),(\d+),(\d+)\)/.exec(c);if(!m)return false;const r=+m[1],g=+m[2],b=+m[3];return r>190&&g>110&&g<200&&b<150&&r-b>70}

function armRig(cls,side,items,a,im,px,C){
 const G=armGeo(a,side),P=(x,y)=>`${px(x,C.w,C.x)} ${px(y,C.h,C.y)}`,yp=v=>(v-C.y)/C.h*100,cE=yp(G.ey),cW=yp(G.wy);
 const imgs=items.map(im).join('');
 const hand=(id,cl,rot,flip)=>{const h=HANDS[id],w=h.w,ht=w*h.r,l=G.wx-w*h.ax,t=G.wy-ht*h.ay;
  return`<img class="hn ${cl}" src="${h.src}" alt="" style="left:${px(l,C.w,C.x)};top:${px(t,C.h,C.y)};width:${(w/C.w*100).toFixed(3)}%;transform-origin:${(h.ax*100).toFixed(1)}% ${(h.ay*100).toFixed(1)}%;transform:rotate(${rot.toFixed(1)}deg)${flip?' scaleX(-1)':''}">`};
 const thumbRot=side==='R'?G.dir-180:G.dir;
 const cap=G.wid,rr=G.wid*.5,J=`radial-gradient(ellipse ${(rr/C.w*100).toFixed(2)}% ${(rr/C.h*100).toFixed(2)}% at ${P(G.ex,G.ey)},#000 98%,transparent 100%)`,M=l=>{const v=J+','+l;return`-webkit-mask-image:${v};mask-image:${v};-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat`};
 const hp=skinCol(G.col);
 return`<div class="g ${cls}${hp?' hp':''}" style="transform-origin:${P(a[5],a[6])};${typeof skVars==='function'?skVars(side,a,items):''}"><i class="ecap" style="left:${px(G.ex-cap*.49,C.w,C.x)};top:${px(G.ey-cap*.49,C.h,C.y)};width:${(cap*.98/C.w*100).toFixed(3)}%;background:radial-gradient(circle closest-side,${G.col} 80%,#321423 82%,#321423 95%,transparent 100%)"></i>`+
  `<div class="g up" style="${M(`linear-gradient(#000 ${cE.toFixed(2)}%,transparent ${cE.toFixed(2)}%)`)}">${imgs}</div>`+
  `<div class="g fo" style="transform-origin:${P(G.ex,G.ey)}"><div class="g fa" style="${M(`linear-gradient(transparent ${cE.toFixed(2)}%,#000 ${cE.toFixed(2)}%)`)}">${imgs}</div><div class="g fw" style="${M(`linear-gradient(transparent ${cE.toFixed(2)}%,#000 ${cE.toFixed(2)}%,#000 ${(cW+1).toFixed(2)}%,transparent ${(cW+1).toFixed(2)}%)`)}">${imgs}</div>`+
  hand('fist','hf',G.ang)+hand('thumb','ht',thumbRot,side==='R')+`</div>`+(typeof skHTML==='function'?skHTML(side,a,items,px,C):'')+`</div>`}
const CLAPY=407.7;
function clapImgs(px,C){return['l','r'].map(k=>`<img class="hn hc ${k}" src="${HANDS.clap.src}" alt="" style="left:${px(245.9-HANDS.clap.w/2,C.w,C.x)};top:${px(CLAPY,C.h,C.y)};width:${(HANDS.clap.w/C.w*100).toFixed(3)}%">`).join('')}
