import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const scene=new T.Scene(), camera=new T.PerspectiveCamera(50,innerWidth/innerHeight,.001,1e6);
const renderer=new T.WebGLRenderer({antialias:true}); renderer.setSize(innerWidth,innerHeight); renderer.setPixelRatio(Math.min(devicePixelRatio,2)); document.body.append(renderer.domElement);
camera.position.set(0,25,45); const controls=new OrbitControls(camera,renderer.domElement); controls.enableDamping=true;
scene.add(new T.AmbientLight(0xffffff,.12)); const sun=new T.PointLight(0xffffff,3,0,0);scene.add(sun);
const loader=new T.TextureLoader(), sphere=new T.SphereGeometry(1,48,32), AU=149597870700;
const maps={Sun:'sun',Mercury:'mercury',Venus:'venus_atmosphere',Earth:'earth_daymap',Mars:'mars',Jupiter:'jupiter',Saturn:'saturn',Uranus:'uranus',Neptune:'neptune',Moon:'moon'};
const radii={Sun:696340000,Mercury:2439700,Venus:6051800,Earth:6371000,Mars:3389500,Jupiter:69911000,Saturn:58232000,Uranus:25362000,Neptune:24622000,Moon:1737400};
let data=null, objects=[], trails=[], playing=true, cursor=0, last=performance.now();
const status=document.querySelector('#status'), focus=document.querySelector('#focus');
function saturnRings(){
 const geometry=new T.RingGeometry(1.12,2.33,128,4);
 const pos=geometry.attributes.position, uv=geometry.attributes.uv;
 for(let i=0;i<pos.count;i++){
  const x=pos.getX(i),y=pos.getY(i);
  uv.setXY(i,(Math.hypot(x,y)-1.12)/(2.33-1.12),.5);
 }
 uv.needsUpdate=true;
 const material=new T.MeshStandardMaterial({color:0xffffff,side:T.DoubleSide,transparent:true,depthWrite:false,roughness:1});
 loader.load('../textures/2k_saturn_ring_alpha.png',map=>{map.colorSpace=T.SRGBColorSpace;material.map=map;material.needsUpdate=true},undefined,()=>{status.textContent='Missing Saturn ring texture'});
 const ring=new T.Mesh(geometry,material);ring.rotation.x=T.MathUtils.degToRad(26.7);return ring;
}
function texture(name,mat){loader.load('../textures/2k_'+name+'.jpg',t=>{t.colorSpace=T.SRGBColorSpace;mat.map=t;mat.needsUpdate=true},undefined,()=>{status.textContent='Missing texture: '+name+'; check textures/manifest.json'})}
function load(d){
 if(!Array.isArray(d.names)||!Array.isArray(d.frames)||!d.frames.length||!d.names.length||d.names.length>10000||!d.frames.every(f=>Array.isArray(f)&&f.length===d.names.length&&f.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))))throw Error('Invalid trajectory');
 for(const o of objects){scene.remove(o);o.traverse(mesh=>{if(mesh.material){mesh.material.map?.dispose();mesh.material.dispose()}if(mesh.geometry&&mesh.geometry!==sphere){mesh.geometry.dispose()}})}for(const l of trails){scene.remove(l);l.geometry.dispose();l.material.dispose()}
 objects=[];trails=[];focus.replaceChildren(new Option('System','-1'));data=d;cursor=0;
 d.names.forEach((name,i)=>{const mat=name==='Sun'?new T.MeshBasicMaterial({color:0xffffff}):new T.MeshStandardMaterial({color:0xffffff,roughness:1});if(maps[name])texture(maps[name],mat);const o=new T.Mesh(sphere,mat);o.scale.setScalar(Math.max(.025,(radii[name]||1000000)/AU*30));if(name==='Saturn')o.add(saturnRings());scene.add(o);objects.push(o);focus.add(new Option(name,String(i)));
 const pts=d.frames.filter((_,k)=>k%Math.max(1,Math.ceil(d.frames.length/4096))===0).map(f=>new T.Vector3(...f[i]).divideScalar(AU));const line=new T.Line(new T.BufferGeometry().setFromPoints(pts),new T.LineBasicMaterial({color:0x6688aa,transparent:true,opacity:.45}));scene.add(line);trails.push(line);
 });status.textContent='Loaded '+d.frames.length+' frames; body radii exaggerated';
}
document.querySelector('#file').onchange=async e=>{try{load(JSON.parse(await e.target.files[0].text()))}catch(err){status.textContent=err.message}};
document.querySelector('#play').onclick=e=>{playing=!playing;e.target.textContent=playing?'Pause':'Play'};
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight)});
renderer.setAnimationLoop(()=>{const now=performance.now(),dt=Math.min(.1,(now-last)/1000);last=now;if(data){if(playing)cursor=(cursor+dt*30)%data.frames.length;const k=Math.floor(cursor),j=Math.min(k+1,data.frames.length-1),a=cursor-k;objects.forEach((o,i)=>{o.position.fromArray(data.frames[k][i]).lerp(new T.Vector3(...data.frames[j][i]),a).divideScalar(AU);if(data.names[i]==='Sun')sun.position.copy(o.position)});const n=Number(focus.value);if(n>=0&&objects[n]){const delta=objects[n].position.clone().sub(controls.target);camera.position.add(delta);controls.target.copy(objects[n].position)}}controls.update();renderer.render(scene,camera)});
