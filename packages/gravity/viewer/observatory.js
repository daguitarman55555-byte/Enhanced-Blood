'use strict';
(() => {
const $=id=>document.getElementById(id), canvas=$('sky'), ctx=canvas.getContext('2d',{alpha:false});
const AU=149597870700, planetNames=['Sun','Mercury','Venus','Earth','Moon','Mars','Jupiter','Saturn','Uranus','Neptune','Pluto'];
const radius=[696340000,2439700,6051800,6371000,1737400,3389500,69911000,58232000,25362000,24622000,1188300];
const marker=[18,4,6,7,3,5,13,11,9,9,3];
const colors=['#ffd57c','#b0a7a1','#e1b284','#6d9dea','#b1b7bf','#d08159','#c8af91','#d3be8b','#87c4d0','#7796e4','#a99b94'];
const maps=['sun','mercury','venus_atmosphere','earth_daymap','moon','mars','jupiter','saturn','uranus','neptune'];
let d=null, cursor=0, playing=false, selected=0, focus=-1, yaw=.22, pitch=.65, span=7.2, panX=0,panY=0,last=performance.now(), width=1,height=1, ratio=1;
let dirty=true,planetIndex=[];
let embedded={};try{embedded=JSON.parse($('embedded-data').textContent)}catch{}
const datasets=embedded.datasets||{}, textures=embedded.textures||{}, sprites=[], hits=[];
const format=(n,digits=3)=>Number(n).toLocaleString(undefined,{maximumFractionDigits:digits,minimumFractionDigits:0});
const controls=['play','back','forward','speed','scrub','focus','unfocus'];
function status(s,error=false){$('status').textContent=s;$('status').classList.toggle('error',error)}
function setBusy(b){$('loading').hidden=!b;for(const x of controls)$(x).disabled=b}
function loadTexture(i,name){
 const im=new Image();im.onload=()=>{
  const input=document.createElement('canvas');input.width=512;input.height=256;
  const g=input.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0,512,256);
  const src=g.getImageData(0,0,512,256).data, out=document.createElement('canvas');out.width=out.height=128;
  const o=out.getContext('2d'), img=o.createImageData(128,128);
  for(let y=0;y<128;y++)for(let x=0;x<128;x++){
   const u=(x+0.5-64)/63.5,v=(64-y-0.5)/63.5,r=u*u+v*v;if(r>=1)continue;
   const z=Math.sqrt(1-r), lon=Math.atan2(u,z),lat=Math.asin(v);
   const ix=Math.min(511,Math.max(0,Math.floor((lon/(2*Math.PI)+.5)*512))),iy=Math.min(255,Math.max(0,Math.floor((.5-lat/Math.PI)*256)));
   const j=(iy*512+ix)*4,k=(y*128+x)*4;const light=i===0?1:.64+.36*z;
   for(let q=0;q<3;q++)img.data[k+q]=src[j+q]*light;img.data[k+3]=255;
  }
  o.putImageData(img,0,0);sprites[i]=out;dirty=true;
 };
 im.src=textures[name]||'../textures/2k_'+name+'.jpg';
}
maps.forEach((m,i)=>loadTexture(i,m));
const stars=Array.from({length:300},(_,i)=>{const f=k=>{const x=Math.sin(k*12.9898+78.233)*43758.5453;return x-Math.floor(x)};return [f(i*3),f(i*3+1),f(i*3+2)]});
function validate(x){
 if(!x||!Array.isArray(x.names)||!Array.isArray(x.frames)||x.names.length<1||x.names.length>20000||x.frames.length<1||x.frames.length*x.names.length>1000000||
 !Number.isFinite(x.sample_seconds)||x.sample_seconds<=0||!x.names.every(n=>typeof n==='string')||!x.frames.every(f=>Array.isArray(f)&&f.length===x.names.length&&f.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))))throw Error('Invalid or oversized trajectory JSON');
 return x;
}
function setData(data){
 d=validate(data);planetIndex=d.names.map(n=>planetNames.indexOf(n));dirty=true;cursor=0;playing=false;selected=0;focus=-1;dirty=true;panX=panY=0;span=7.2;yaw=.22;pitch=.65;
 $('play').textContent='▶ Play';$('scrub').max=d.frames.length-1;$('scrub').value=0;
 $('count').textContent=format(d.integrated_body_count||d.names.length,0);$('visible').textContent=format(d.names.length,0);
 $('duration').textContent=format((d.frames.length-1)*d.sample_seconds/86400,2);$('steps').textContent=d.accepted_steps==null?'—':format(d.accepted_steps,0);
 $('model').textContent=d.model||'Imported trajectory';$('frame-label').textContent=d.frame||'Trajectory coordinates';$('body-search').value=d.names[0];
 const cat=d.catalog_body_count??Math.min(d.names.length,384),synthetic=d.synthetic_body_count??0;
 $('view-title').textContent=synthetic?'Extended N-body system':'Solar system';$('view-sub').textContent=format(d.names.length,0)+' rendered bodies · '+(d.sample_seconds/86400)+'-day samples';
 $('provenance').textContent=synthetic?format(cat,0)+' catalog bodies + '+format(synthetic,0)+(d.massless_tracers?' massless tracers (no backreaction).':' synthetic massive test bodies.')+' Extra objects are not measured asteroids.': 'Catalog trajectories; body display radii can be exaggerated.';
 const frag=document.createDocumentFragment();for(const name of d.names){const o=document.createElement('option');o.value=name;frag.append(o)}$('body-list').replaceChildren(frag);
 status('Ready • drag to explore');setBusy(false);updateInspector();
}
async function unpack(record){
 if(!record.gzip)return validate(record.data||record);
 const raw=Uint8Array.from(atob(record.gzip),c=>c.charCodeAt(0));
 const stream=new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'));
 return JSON.parse(await new Response(stream).text());
}
let loadToken=0;
async function switchData(key){
 let token=++loadToken;setBusy(true);playing=false;status('Loading trajectory…');
 try{
  const data=key==='initial'?await fetch('initial_preview.json').then(r=>{if(!r.ok)throw Error('Initial dataset unavailable');return r.json()}):await unpack(datasets[key]);
  if(token===loadToken)setData(data);
 }catch(e){if(token===loadToken){status(e.message,true);setBusy(false)}}
}
const keys=Object.keys(datasets);
for(const k of keys){const o=document.createElement('option');o.value=k;o.textContent=datasets[k].label;$('dataset').append(o)}
if(!keys.length){const o=document.createElement('option');o.value='initial';o.textContent='Initial state preview';$('dataset').append(o)}
$('dataset').onchange=()=>switchData($('dataset').value);
$('file').onchange=async e=>{const file=e.target.files[0];if(!file)return;const token=++loadToken;setBusy(true);playing=false;try{if(file.size>180e6)throw Error('File is too large');const data=JSON.parse(await file.text());if(token===loadToken){setData(data);let o=$('dataset').querySelector('[value=imported]');if(!o){o=document.createElement('option');o.value='imported';$('dataset').append(o)}o.textContent='Imported: '+file.name;datasets.imported={data,label:o.textContent};$('dataset').value='imported'}}catch(err){status(err.message,true);setBusy(false)}e.target.value=''};
function resize(){const r=canvas.getBoundingClientRect();ratio=Math.min(devicePixelRatio||1,2);width=Math.max(1,r.width);height=Math.max(1,r.height);canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);ctx.setTransform(ratio,0,0,ratio,0,0);dirty=true}
new ResizeObserver(resize).observe(canvas);resize();
function pos(i,t=cursor){const k=Math.floor(t),j=Math.min(k+1,d.frames.length-1),a=t-k,p=d.frames[k][i],q=d.frames[j][i];return [p[0]+(q[0]-p[0])*a,p[1]+(q[1]-p[1])*a,p[2]+(q[2]-p[2])*a]}
let projection={};
function project(p){const {cx,cy,cz,cp,sp,cyaw,syaw,scale}=projection;const x=(p[0]-cx)/AU,y=(p[1]-cy)/AU,z=(p[2]-cz)/AU;const x1=x*cyaw-y*syaw,y1=x*syaw+y*cyaw;return [width/2+panX+x1*scale,height/2+panY-(y1*sp+z*cp)*scale,y1*cp-z*sp]}
function setupProjection(){const c=focus<0?pos(0):pos(focus);projection={cx:c[0],cy:c[1],cz:c[2],cp:Math.cos(pitch),sp:Math.sin(pitch),cyaw:Math.cos(yaw),syaw:Math.sin(yaw),scale:Math.min(width,height)/(span*2)}}
function starfield(){ctx.fillStyle='#04070e';ctx.fillRect(0,0,width,height);for(const [x,y,z] of stars){ctx.fillStyle='rgba(164,192,223,'+(0.08+z*.42)+')';ctx.fillRect(x*width,y*height,z>.97?1.8:1,z>.97?1.8:1)}}
function path(i){const n=d.frames.length,skip=Math.max(1,Math.ceil(n/600));if(n<2)return;ctx.beginPath();for(let k=0;k<n;k+=skip){const p=project(d.frames[k][i]);if(k===0)ctx.moveTo(p[0],p[1]);else ctx.lineTo(p[0],p[1])}ctx.strokeStyle=colors[planetIndex[i]]||'#abbbd0';ctx.globalAlpha=i===selected?.58:.22;ctx.lineWidth=i===selected?1.3:0.7;ctx.stroke();ctx.globalAlpha=1}
function allowed(i){const major=planetIndex[i]>=0;return major||(i<(d.catalog_body_count??d.names.length)?$('minor').checked:$('synthetic').checked)}
function draw(){
 starfield();hits.length=0;if(!d)return;setupProjection();
 const unit=Math.pow(10,Math.floor(Math.log10(90/projection.scale)));$('scale').style.setProperty('--scale',Math.max(10,unit*projection.scale)+'px');$('scale').textContent=format(unit,8)+' AU';
 if($('trails').checked){for(let i=0;i<Math.min(d.names.length,11);i++){if(i!==0&&planetIndex[i]>=0)path(i)}if(selected>=11)path(selected)}
 const major=[], points=[[],[]];let shown=0;
 for(let i=0;i<d.names.length;i++){if(!allowed(i))continue;shown++;const p=project(pos(i));if(p[0]<-30||p[1]<-30||p[0]>width+30||p[1]>height+30)continue;const pi=planetIndex[i];if(pi>=0){major.push({i,p,pi});continue}const cat=i<(d.catalog_body_count??d.names.length)?0:1;points[cat].push(p[0],p[1]);if(i===selected)major.push({i,p,pi:-1});hits.push({i,x:p[0],y:p[1],r:5})}
 for(let j=0;j<2;j++){ctx.fillStyle=j===0?'#a8c5d9':'#d7a471';ctx.globalAlpha=j===0?.75:.48;const a=points[j];for(let k=0;k<a.length;k+=2)ctx.fillRect(a[k],a[k+1],j===0?1.75:1.35,j===0?1.75:1.35)}ctx.globalAlpha=1;
 const labels=[];major.sort((a,b)=>a.p[2]-b.p[2]);for(const {i,p,pi} of major){
  const [x,y]=p,r=pi<0?4:$('true-size').checked?Math.max(.65,radius[pi]/AU*projection.scale):Math.max(marker[pi]*Math.max(.38,Math.min(1.15,Math.sqrt(projection.scale/45))),Math.min(26,radius[pi]/AU*projection.scale));
  if(pi===0){ctx.shadowBlur=30;ctx.shadowColor='#ffac44'}
  if(sprites[pi]&&r>2)ctx.drawImage(sprites[pi],x-r,y-r,r*2,r*2);else{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=colors[pi]||'#ffdcaa';ctx.fill()}ctx.shadowBlur=0;
  if(pi===7&&r>3){ctx.strokeStyle='#c9b997';ctx.lineWidth=r*.28;ctx.globalAlpha=.75;ctx.beginPath();ctx.ellipse(x,y,r*1.9,r*.55,-.28,0,2*Math.PI);ctx.stroke();ctx.globalAlpha=1}
  if(i===selected){ctx.strokeStyle='#72d9e9';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,r+5,0,2*Math.PI);ctx.stroke()}
  if($('labels').checked||i===selected)labels.push({i,x,y,r});
  hits.push({i,x,y,r:Math.max(7,r+4)});
 }
 // Avoid overlapping text at system scale, preferring the selected body
 // and planets over subordinate objects. Positions themselves never move.
 const boxes=[];ctx.font='11px system-ui';ctx.fillStyle='#e3eef7';
 labels.sort((a,b)=>(a.i===selected?-100:a.i)-(b.i===selected?-100:b.i));
 for(const {i,x,y,r} of labels){
  const name=d.names[i],w=ctx.measureText(name).width;
  for(const [dx,dy] of [[r+5,-4],[r+5,12],[-r-5-w,-4],[-r-5-w,12],[-w/2,-r-6],[-w/2,r+15]]){
   const box=[x+dx,y+dy-11,x+dx+w,y+dy+2];
   if(box[0]<3||box[2]>width-3||box[1]<4||box[3]>height-4||boxes.some(b=>box[0]<b[2]+3&&box[2]>b[0]-3&&box[1]<b[3]+2&&box[3]>b[1]-2))continue;
   boxes.push(box);ctx.fillText(name,x+dx,y+dy);break;
  }
 }
 $('visible').textContent=format(shown,0);
}
function updateInspector(){if(!d)return;const p=pos(selected),s=pos(0);$('body-name').textContent=d.names[selected];$('body-r').textContent=format(Math.hypot(p[0]-s[0],p[1]-s[1],p[2]-s[2])/AU,6)+' AU';for(const [k,i] of [['x',0],['y',1],['z',2]])$('body-'+k).textContent=format(p[i]/AU,5)+' AU';const days=cursor*d.sample_seconds/86400;$('day').textContent='Day '+format(days,2)+' / '+format((d.frames.length-1)*d.sample_seconds/86400,2);$('scrub').value=cursor}
function seek(v){if(!d)return;cursor=Math.max(0,Math.min(d.frames.length-1,v));dirty=true;updateInspector()}
$('play').onclick=()=>{if(!d)return;if(cursor>=d.frames.length-1)seek(0);playing=!playing;$('play').textContent=playing?'❚❚ Pause':'▶ Play'};
$('back').onclick=()=>seek(Math.floor(cursor)-1);$('forward').onclick=()=>seek(Math.floor(cursor)+1);$('scrub').oninput=e=>seek(+e.target.value);
$('body-search').onchange=()=>{if(!d)return;const i=d.names.findIndex(n=>n.toLowerCase()===$('body-search').value.toLowerCase());if(i>=0){selected=i;dirty=true;updateInspector()}else status('Choose a body from the search list',true)};
$('focus').onclick=()=>{if(!d)return;$('body-search').onchange();focus=selected;dirty=true;panX=panY=0;span=selected===3||selected===4?.035:Math.min(span,2)};
$('unfocus').onclick=()=>{focus=-1;dirty=true;panX=panY=0;span=7.2};$('inner').onclick=()=>{focus=-1;dirty=true;span=4.1;panX=panY=0};$('outer').onclick=()=>{focus=-1;dirty=true;span=36;panX=panY=0};$('reset').onclick=()=>{focus=-1;dirty=true;yaw=.22;pitch=.65;span=7.2;panX=panY=0};
let drag=null;canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,ox:e.clientX,oy:e.clientY,pan:e.shiftKey||e.button===2}};
canvas.onpointermove=e=>{if(!drag)return;dirty=true;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;if(drag.pan){panX+=dx;panY+=dy}else{yaw+=dx*.006;pitch=Math.max(.12,Math.min(Math.PI/2, pitch+dy*.006))}};
canvas.onpointerup=e=>{if(drag&&Math.hypot(e.clientX-drag.ox,e.clientY-drag.oy)<5){const r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;let best=null,dist=Infinity;for(const h of hits){const z=Math.hypot(x-h.x,y-h.y);if(z<h.r&&z<dist){best=h;dist=z}}if(best){selected=best.i;dirty=true;$('body-search').value=d.names[selected];updateInspector()}}drag=null};canvas.onpointercancel=()=>drag=null;canvas.oncontextmenu=e=>e.preventDefault();
canvas.addEventListener('wheel',e=>{e.preventDefault();dirty=true;span=Math.max(.00001,Math.min(300,span*Math.exp(e.deltaY*.0012)))},{passive:false});
let lastInspector=0;function tick(now){const dt=Math.min(.1,(now-last)/1000);last=now;if(playing&&d){dirty=true;cursor+=dt*(+$('speed').value)*86400/d.sample_seconds;if(cursor>=d.frames.length-1){cursor=d.frames.length-1;playing=false;$('play').textContent='▶ Play'}}if(now-lastInspector>90){updateInspector();lastInspector=now}if(dirty){draw();dirty=false}requestAnimationFrame(tick)}
for(const id of ["labels","trails","minor","synthetic","true-size"])$(id).onchange=()=>{dirty=true};
requestAnimationFrame(tick);switchData(keys[0]||'initial');
})();
