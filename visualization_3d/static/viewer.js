'use strict';
const $=id=>document.getElementById(id);
let vol,yaw=-.47,pitch=-.78,delay,frame;
function parse(buffer){
 const n=new DataView(buffer).getUint32(0,true),m=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,n)));
 const [X,Y,Z]=m.grid,N=X*Y*Z;
 const a=new Uint8Array(buffer,4+n,N),b=m.mask?new Uint8Array(buffer,4+n+N,N):null;
 const size=m.spacing.map((s,i)=>s*m.rate*m.grid[i]), L=Math.max(...size);
 const peaks=[new Uint32Array(X),new Uint32Array(Y),new Uint32Array(Z)];
 if(b) for(let k=0;k<N;k++)if(b[k]){peaks[0][k%X]++;peaks[1][Math.floor(k/X)%Y]++;peaks[2][Math.floor(k/(X*Y))]++}
 return {m,a,b,X,Y,Z,size,L,peaks};
}
function raycast(v,side,yaw,pitch,zoom,opacity,fast,axis=2,sectionAt=101,planeOn=true){
 const {a,b,X,Y,Z,L,size}=v,xy=X*Y;
 const out=new Uint8ClampedArray(side*side*4);
 const cx=Math.cos(yaw),sx=Math.sin(yaw),cy=Math.cos(pitch),sy=Math.sin(pitch);
 const scale=[X,Y,Z].map((n,i)=>n*L/size[i]);
 const right=[cx,sx,0],up=[-sx*sy,cx*sy,cy],depth=[-sx*cy,cx*cy,-sy];
 const steps=fast?100:Math.min(490,Math.max(220,Math.ceil(1.85*Math.max(...scale))));
 const d=depth.map((s,i)=>s*scale[i]*1.8/steps);
 const px=1.23/(side*zoom);
 for(let j=0;j<side;j++)for(let i=0;i<side;i++){
   const u=(i-side/2)*px,t=(side/2-j)*px;
   let x=X*.5+(right[0]*u+up[0]*t-depth[0]*.9)*scale[0];
   let y=Y*.5+(right[1]*u+up[1]*t-depth[1]*.9)*scale[1];
   let z=Z*.5+(up[2]*t-depth[2]*.9)*scale[2];
   let brightness=0,light=1,red=0,hit=0,edge=0,prev=0;
   let sliceVal=0;
   const step=d[axis];
   if(planeOn && Math.abs(step)>.0001){
     const tt=(sectionAt+.5-[x,y,z][axis])/step;
     const xx=x+d[0]*tt,yy=y+d[1]*tt,zz=z+d[2]*tt;
     if(tt>=0&&tt<steps&&xx>=0&&yy>=0&&zz>=0&&xx<X&&yy<Y&&zz<Z){
       const fx=Math.max(0,Math.min(X-1.001,xx-.5)),fy=Math.max(0,Math.min(Y-1.001,yy-.5)),fz=Math.max(0,Math.min(Z-1.001,zz-.5));
       const n=(fx|0)+(fy|0)*X+(fz|0)*xy,rx=fx%1,ry=fy%1,rz=fz%1;
       const lo=((1-rx)*a[n]+rx*a[n+1])*(1-ry)+((1-rx)*a[n+X]+rx*a[n+X+1])*ry;
       const hi=((1-rx)*a[n+xy]+rx*a[n+xy+1])*(1-ry)+((1-rx)*a[n+X+xy]+rx*a[n+X+xy+1])*ry;
       sliceVal=lo*(1-rz)+hi*rz;
     }
   }
   for(let k=0;k<steps;k++,x+=d[0],y+=d[1],z+=d[2]){
     if(x<0||x>=X||y<0||y>=Y||z<0||z>=Z)continue;
     let idx=(x|0)+X*(y|0)+xy*(z|0);
     if(b&&b[idx]){if(!red)hit=k;red++}
     const q=a[idx];
     if(q<10){prev=0;continue}
     edge+=Math.abs(q-prev);prev=q;
     const weight=opacity*5.4/steps*(q/180)**2;
     brightness+=light*weight*q*(1.30-.65*k/steps);
     light*=1-weight;
   }
   const planeWeight=sliceVal>3?Math.min(.96,opacity*2.15):0;
   const haze=brightness*1.32+Math.min(53,edge*.068)*opacity;
   const lum=haze*(1-.77*planeWeight)+sliceVal*planeWeight;
   const p=4*(i+side*j),f=red?Math.min(.89,.18+Math.sqrt(red/steps)*2):0;
   const glow=Math.min(1,red/steps*12);
   out[p]=(3+.94*lum)*(1-f)+f*(211+46*glow);
   out[p+1]=(7+lum)*(1-f)+f*(22+32*glow);
   out[p+2]=(12+1.05*lum)*(1-f)+f*(39+38*glow);
   out[p+3]=255;
 }
 return out;
}
function draw(fast=false){
 if(!vol)return;
 const el=$('view'),n=fast?140:500;
 el.width=el.height=n;
 const data=raycast(vol,n,yaw,pitch,Number($('zoom').value)/100,1-Number($('alpha').value)/100,fast,2-$('plane').selectedIndex,Number($('index').value),$('linkSlice').checked);
 el.getContext('2d').putImageData(new ImageData(data,n,n),0,0);
}
function preview(){
 cancelAnimationFrame(frame);clearTimeout(delay);
 frame=requestAnimationFrame(()=>draw(true));delay=setTimeout(()=>draw(),180);
}
function section(){
 const {m,X,Y,Z,size,a,b}=vol,axis=2-$('plane').selectedIndex,j=+$('index').value;
 const w=axis===0?Y:X,h=axis===2?Y:Z,el=$('slice');
 const work=document.createElement('canvas');work.width=w;work.height=h;
 const ctx=work.getContext('2d'),im=ctx.createImageData(w,h);
 for(let row=0;row<h;row++)for(let col=0;col<w;col++){
    const k=axis===2?col+X*row+X*Y*j:axis===1?col+X*j+X*Y*(Z-1-row):j+X*col+X*Y*(Z-1-row);
    const p=4*(row*w+col),q=a[k],r=b&&b[k];
    im.data.set(r?[255,Math.round(q*.32),Math.round(q*.35),255]:[q,q,q,255],p);
 }
 ctx.putImageData(im,0,0);
 const sw=size[axis===0?1:0],sh=size[axis===2?1:2],s=490/Math.max(sw,sh);
 el.width=el.height=512;
 el.getContext('2d').drawImage(work,256-sw*s/2,256-sh*s/2,sw*s,sh*s);
 $('position').textContent='Display section '+(j+1)+' / '+m.grid[axis];
 $('axes').textContent=m.demo?'Illustrative anatomy only.':['Left of image = anterior · Top = superior','Left of image = patient right · Top = superior','Left of image = patient right · Top = anterior'][axis];
}
function focusSection(){
 if(!vol)return;
 const axis=2-$('plane').selectedIndex,counts=vol.peaks[axis];
 $('index').max=counts.length-1;
 $('index').value=vol.b?counts.indexOf(Math.max(...counts)):Math.floor(counts.length/2);
 section();
}
function reset(){$('plane').selectedIndex=0;focusSection();yaw=-.47;pitch=-.78;$('zoom').value=116;$('alpha').value=68;$('linkSlice').checked=true;draw()}
async function load(form){
 $('panels').style.visibility='hidden';vol=null;
 $('demo').disabled=$('load').disabled=true;$('status').textContent='Preparing volume…';
 try{
 const res=await fetch(form?'/volume':'/demo',form?{method:'POST',body:form}:{});
 if(!res.ok)throw Error((await res.json()).detail);
 vol=parse(await res.arrayBuffer());const m=vol.m;
 $('status').textContent='';$('title').textContent=m.demo?'Illustration · synthetic brain':'Uploaded scan · 3D volume';
 $('info').textContent=m.demo?'Example only · No patient data':m.size.join(' × ')+' voxels · '+m.spacing.map(s=>s.toFixed(2)).join(' × ')+' mm';
 $('badge').textContent=m.demo?'Red · simulated region, unrelated to any 2D prediction.':m.mask?'Red = supplied mask · '+m.volume+' mL marked':'Scan only · No mask supplied. Tumor location is unknown.';
 $('badge').style.borderColor=m.mask?'#ff4252':'#50cab4';
 $('focus').hidden=!m.mask;
 $('note').textContent=m.demo?'The red example stays fixed inside the model while you rotate it.':m.mask?'Volume uses the original marked voxel count and scan spacing. The mask must belong to this scan.':'Upload the matching binary mask to display its location.';
 $('plane').selectedIndex=0;focusSection();reset();$('panels').style.visibility='visible';
 }catch(e){$('status').textContent=e.message;vol=null}
 finally{$('demo').disabled=$('load').disabled=false}
}
if(typeof document!=='undefined'){
 const v=$('view');let last;
 v.onpointerdown=e=>{v.setPointerCapture(e.pointerId);last=[e.clientX,e.clientY]};
 v.onpointermove=e=>{if(last){yaw+=(e.clientX-last[0])*.011;pitch+=(e.clientY-last[1])*.011;last=[e.clientX,e.clientY];preview()}};
 v.onlostpointercapture=()=>last=null;
 v.onkeydown=e=>{if(e.key.startsWith('Arrow')){e.preventDefault();yaw+=e.key==='ArrowLeft'?-.1:e.key==='ArrowRight'?.1:0;pitch+=e.key==='ArrowUp'?-.1:e.key==='ArrowDown'?.1:0;preview()}};
 v.onwheel=e=>{e.preventDefault();$('zoom').value=Number($('zoom').value)-Math.sign(e.deltaY)*8;preview()};
 $('alpha').oninput=$('zoom').oninput=preview;$('index').oninput=()=>{section();preview()};
 $('linkSlice').onchange=()=>draw();
 $('plane').onchange=$('focus').onclick=()=>{focusSection();yaw=[1.28,-.24,-.25][2-$('plane').selectedIndex];pitch=[-.18,-.2,-1.06][2-$('plane').selectedIndex];draw()};$('reset').onclick=reset;
 $('demo').onclick=()=>load(null);
 $('scan').onchange=()=>{$('mask').value=''};
 document.querySelector('form').onsubmit=e=>{e.preventDefault();let form=new FormData();form.append('scan',$('scan').files[0]);if($('mask').files.length)form.append('mask',$('mask').files[0]);load(form)};
 load(null);
}
if(typeof module!=='undefined')module.exports={parse,raycast};
