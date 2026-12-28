/* One example field seen from above. The numbers come from the small model below, and the zones are found with
   k-means, the same method students use in lesson 2.4. */
(function(){
const root=document.querySelector('[data-fieldmap]');if(!root)return;
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const W=1000,H=758,bump=(x,y,a,b,r)=>Math.exp(-(((x-a)**2+(y-b)**2)/(r*r)));
let sd=5;const rnd=()=>(sd=sd*16807%2147483647)/2147483647;
const N=24,lat=Array.from({length:(N+1)*(N+1)},rnd),sm=t=>t*t*(3-2*t);
const noise=(x,y,f)=>{x=(x*f)%N;y=(y*f)%N;const i=x|0,j=y|0,u=sm(x-i),v=sm(y-j),q=(a,b)=>lat[(b%N)*(N+1)+a%N];return(q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v};
// the field: a sandy hill on the left, a low wet corner on the right
const wob=(x,y)=>(noise(x,y,6)-.5)+(noise(x+3,y+1,15)-.5)*.5;
const hill=(x,y)=>Math.min(1,1.15*bump(x+wob(x,y)*.06,y,.3,.4,.2)),low=(x,y)=>Math.min(1,1.2*bump(x,y+wob(y,x)*.06,.78,.7,.19));
const F={water:(x,y)=>23.5-11*hill(x,y)+10.5*low(x,y)+wob(x,y)*3,food:(x,y)=>1.15-.75*hill(x,y)+.12*low(x,y)+wob(y,x)*.18,leaf:(x,y)=>.86-.5*hill(x,y)-.46*low(x,y)+wob(x+1,y)*.16};
const P=[[.075,.13],[.6,.075],[.94,.16],[.925,.86],[.5,.93],[.09,.84]];
const inside=(x,y)=>{let c=false;for(let i=0,j=5;i<6;j=i++){const[a,b]=P[i],[d,e]=P[j];if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)c=!c}return c};
// k-means on three readings, each scaled the same
const pts=[];for(let j=0;j<60;j++)for(let i=0;i<80;i++){const x=(i+.5)/80,y=(j+.5)/60;if(inside(x,y))pts.push([(F.water(x,y)-23)/11,(F.food(x,y)-1)/.7,(F.leaf(x,y)-.7)/.5])}
let K=[[-1,-1,-1],[0,.1,.2],[1,.2,-.7]];const near=p=>{let b=0,m=9e9;K.forEach((k,i)=>{const d=(p[0]-k[0])**2+(p[1]-k[1])**2+(p[2]-k[2])**2;if(d<m){m=d;b=i}});return b};
let mean;for(let t=0;t<12;t++){const s=K.map(()=>[0,0,0,0]);pts.forEach(p=>{const z=s[near(p)];z[0]+=p[0];z[1]+=p[1];z[2]+=p[2];z[3]++});K=s.map((z,i)=>z[3]?[z[0]/z[3],z[1]/z[3],z[2]/z[3]]:K[i])}
mean=K.map(k=>({w:k[0]*11+23,f:k[1]*.7+1}));
const zone=(x,y)=>near([(F.water(x,y)-23)/11,(F.food(x,y)-1)/.7,(F.leaf(x,y)-.7)/.5]);
const mm=mean.map(m=>Math.max(0,Math.round((27-m.w)/100*150)));     // water that brings the top 15 cm of soil to 27 %
const ZC=[[232,150,52],[92,158,84],[62,140,176]],ZN=['Sandy hill','Middle ground','Low corner'];
const mix=(a,b,t)=>{t=Math.max(0,Math.min(1,t));return[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t]};
const ramp=(s,t)=>{t=Math.max(0,Math.min(.999,t))*(s.length-1);return mix(s[t|0],s[(t|0)+1],t%1)};
const paint={look:(x,y)=>ramp([[226,202,112],[182,190,88],[96,156,64],[62,130,56]],(F.leaf(x,y)-.25)/.65),
 water:(x,y)=>ramp([[236,196,120],[190,196,150],[74,150,170],[20,78,130]],(F.water(x,y)-11)/24),
 food:(x,y)=>ramp([[246,226,190],[214,150,160],[150,84,150],[92,44,120]],(F.food(x,y)-.35)/1),
 zones:(x,y)=>ZC[zone(x,y)]};
const cache={};
function plate(kind){if(cache[kind])return cache[kind];const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d'),im=g.createImageData(W,H),d=im.data,A=H/W;
 for(let j=0;j<H;j++)for(let i=0;i<W;i++){const x=i/W,y=j/H,k=(j*W+i)*4,gr=noise(x*1.7,y*1.3,23)-.5,fine=((i*7919+j*104729)%97)/97-.5;let q;
  if(inside(x,y)){const row=Math.sin((x*.985+y*A*.17)*Math.PI*2*62);q=paint[kind](x,y);if(kind==='look')q=mix([134,104,72],q,.7+row*.3);else q=q.map(v=>v*(1+row*.06));q=q.map(v=>v+gr*16+fine*12)}
  else{const a=x*.2+y;const o=a<.13?[104,120,66]:x>.9||a>1.02?[84,104,58]:[112,122,72];const row=Math.sin((x*.3+y)*Math.PI*2*44);q=o.map(v=>v*(.9+row*.04)+gr*20+fine*10)}
  d[k]=q[0];d[k+1]=q[1];d[k+2]=q[2];d[k+3]=255}
 g.putImageData(im,0,0);g.lineJoin='round';g.beginPath();P.forEach(([a,b],i)=>i?g.lineTo(a*W,b*H):g.moveTo(a*W,b*H));g.closePath();g.strokeStyle='#b9a27a';g.lineWidth=11;g.stroke();
 // trees along the top edge
 sd=77;for(let i=0;i<46;i++){const t=rnd(),X=(.02+t*.6)*W,Y=(.095-t*.06+rnd()*.03)*H,r=9+rnd()*13;g.fillStyle='rgba(20,30,16,.35)';g.beginPath();g.arc(X+5,Y+6,r,0,7);g.fill();g.fillStyle=`rgb(${38+rnd()*22},${72+rnd()*28},${34+rnd()*14})`;g.beginPath();g.arc(X,Y,r,0,7);g.fill()}
 if(kind==='zones'){g.fillStyle='#fff';for(let j=0;j<H;j+=2)for(let i=0;i<W;i+=2){const x=i/W,y=j/H;if(inside(x,y)&&inside(x+.004,y+.005)){const z=zone(x,y);if(z!==zone(x+.004,y)||z!==zone(x,y+.005))g.fillRect(i-1,j-1,4,4)}}}
 return cache[kind]=c}
const PIN=[[.17,.25],[.31,.4],[.2,.68],[.5,.2],[.52,.5],[.44,.8],[.78,.28],[.72,.6],[.86,.77]];
const SPOT=[[.3,.4],[.31,.8],[.8,.7]];
const S=[{b:'Look',k:'look',h:'Two patches look weak. Is it the same problem?',p:'From the road, both just look pale. Many farms would treat the whole field the same.',a:'A crop field from above with two pale patches'},
{b:'Water',k:'water',u:v=>Math.round(v)+'%',f:F.water,h:'One is thirsty. The other is drowning',p:'Soil sensors tell them apart. The hill on the left is sandy and dry. The low corner on the right stays too wet.',a:'The same field colored by soil moisture: dry on the left hill, wet in the right corner'},
{b:'Nutrients',k:'food',u:v=>v.toFixed(1),f:F.food,h:'The dry hill is hungry too',p:'Electrical conductivity, in dS/m, hints at how much fertilizer is dissolved in the soil. Sand lets it wash away.',a:'The same field colored by electrical conductivity: low on the left hill'},
{b:'Zones',k:'zones',h:'One field, three sets of needs',p:'Put the readings together and the computer groups the places that behave alike. Farmers call them management zones.',a:'The field divided into three zones'},
{b:'Plan',k:'zones',h:'Now each part gets what it needs',a:'The three zones with the water planned for each',plan:1}];
root.classList.add('fm');root.innerHTML='<div class="pic"><canvas role="img"></canvas></div><div class="say"><ol></ol><div aria-live="polite"></div><button class="go" type="button"></button><p class="eg">Example field. The numbers are made up to show the idea.</p></div>';
const cv=root.querySelector('canvas'),g=cv.getContext('2d'),ol=root.querySelector('ol'),txt=root.querySelector('[aria-live]'),go=root.querySelector('.go');let n=0,prev=null,raf=0,mixT=1;
S.forEach((s,i)=>{const l=document.createElement('li'),b=document.createElement('button');b.type='button';b.textContent=s.b;b.onclick=()=>to(i);l.append(b);ol.append(l)});
function draw(){const r=cv.getBoundingClientRect();if(!r.width)return;const dp=Math.min(2,devicePixelRatio||1);if(cv.width!==Math.round(r.width*dp)){cv.width=Math.round(r.width*dp);cv.height=Math.round(r.height*dp)}
 const w=cv.width,h=cv.height,s=S[n],u=w/760*(r.width<460?1.45:1);g.globalAlpha=1;if(prev&&mixT<1)g.drawImage(plate(prev),0,0,w,h);g.globalAlpha=prev?mixT:1;g.drawImage(plate(s.k),0,0,w,h);g.textAlign='center';g.textBaseline='middle';
 const tag=(x,y,t,sz)=>{g.font=`700 ${sz*u}px "Space Grotesk",Inter,system-ui,sans-serif`;const bw=g.measureText(t).width+sz*u*.9,bh=sz*u*1.6;g.fillStyle='#fbfcf8';g.beginPath();g.roundRect(x-bw/2,y-bh/2,bw,bh,7*u);g.fill();g.fillStyle='#15211b';g.fillText(t,x,y+u)};
 if(s.f)PIN.forEach(([x,y])=>{const X=x*w,Y=y*h;g.fillStyle='#15211b';g.beginPath();g.arc(X,Y,7*u,0,7);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(X,Y,4*u,0,7);g.fill();tag(X,Y-23*u,s.u(s.f(x,y)),17)});
 if(n===0)[[.3,.4],[.78,.7]].forEach(([x,y])=>{g.strokeStyle='#fff';g.lineWidth=3.5*u;g.setLineDash([11*u,8*u]);g.beginPath();g.ellipse(x*w,y*h,.17*w,.19*h,0,0,7);g.stroke();g.setLineDash([])});
 if(s.k==='zones')SPOT.forEach(([x,y],i)=>tag(x*w,y*h,s.plan?(mm[i]?mm[i]+' mm water':'No water'):ZN[i],s.plan?21:19));g.globalAlpha=1}
function to(i){if(i===n&&txt.innerHTML)return;prev=txt.innerHTML?S[n].k:null;n=i;const s=S[n];[...ol.querySelectorAll('button')].forEach((b,j)=>b.setAttribute('aria-pressed',j===n));cv.setAttribute('aria-label',s.a);
 txt.innerHTML='<h3>'+s.h+'</h3>'+(s.plan?'<table><tr><th>Zone</th><th>Water</th><th>Fertilizer</th></tr>'+ZN.map((z,k)=>`<tr><td><i style="background:rgb(${ZC[k]})"></i>${z}</td><td>${mm[k]?mm[k]+' mm':'None'}</td><td>${['More, in small doses','The usual rate','Hold until it drains'][k]}</td></tr>`).join('')+'</table><p>The same amount everywhere would leave the hill dry and drown the corner.</p>':'<p>'+s.p+'</p>');
 go.textContent=['Measure the water','Measure the nutrients','Find the zones','Make the plan','Start again'][n];cancelAnimationFrame(raf);plate(s.k);if(still||!prev||prev===s.k){mixT=1;draw();return}const t0=performance.now();const f=t=>{mixT=Math.min(1,(t-t0)/450);draw();if(mixT<1)raf=requestAnimationFrame(f)};raf=requestAnimationFrame(f)}
go.onclick=()=>to((n+1)%S.length);to(0);new ResizeObserver(draw).observe(cv);if(document.fonts)document.fonts.ready.then(draw);
})();
