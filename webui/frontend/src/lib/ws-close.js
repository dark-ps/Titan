(()=>{if(window.__wsClose)return;window.__wsClose=1;
const NS="http://www.w3.org/2000/svg",N=64,DUR=820,DRAW=760,PEN=600,END=DRAW+PEN+160;
const cl=v=>v<0?0:v>1?1:v,io=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2,seg=(t,a,b)=>io(cl((t-a)/(b-a))),mix=(a,b,t)=>a+(b-a)*t;
const el=(n,a)=>{const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);return e};
const mid=e=>{const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]};
function outline(p){if(!p?.getAttribute("d"))return null;const L=p.getTotalLength();if(L<40)return null;return Array.from({length:N},(_,i)=>{const q=p.getPointAtLength(L*i/N);return[q.x-19,q.y-19]})}
let MARK=[];fetch("/titan-logo.svg").then(r=>r.text()).then(t=>{MARK=[...new DOMParser().parseFromString(t,"image/svg+xml").querySelectorAll("path")].map(p=>p.getAttribute("d"))}).catch(()=>{});
const logo=()=>{const g=el("g",{fill:"currentColor",opacity:0});for(const d of MARK)g.append(el("path",{d}));return g};
const place=(g,x,y,size,turn,alpha)=>{g.setAttribute("transform",`translate(${x} ${y}) rotate(${turn}) scale(${size/512}) translate(-256 -256)`);g.setAttribute("opacity",size>.5?alpha:0)};
function run(isl){const btn=document.querySelector(".tbp-b.pj"),files=isl.querySelector(".isl-files"),word=isl.querySelector(".ws-word"),icon=btn?.parentElement.querySelector("svg.morph path"),open=files?.querySelector("svg");if(!icon||!open||!word||!MARK.length)return;const shape=outline(icon);if(!shape)return;
const home=mid(btn),from=mid(files),size=open.getBoundingClientRect().width,color=getComputedStyle(files).color,d="M"+shape.map(p=>`${(home[0]+p[0]).toFixed(2)} ${(home[1]+p[1]).toFixed(2)}`).join("L")+"Z",host=btn.parentElement;
const layer=document.createElement("div");layer.className="ws-merge";layer.setAttribute("aria-hidden","true");layer.style.color=color;
const svg=el("svg",{width:"100%",height:"100%"}),a=logo(),line=el("path",{d,fill:"none",stroke:"currentColor","stroke-width":1.55,"stroke-linejoin":"round","stroke-linecap":"round",opacity:0}),pen=el("circle",{r:0,fill:"currentColor"});
svg.append(a,line,pen);
const walker=open.cloneNode(true);walker.setAttribute("class","ws-walker");walker.style.cssText=`position:absolute;left:0;top:0;width:${size}px;height:${size}px`;
const text=word.cloneNode(true),wr=word.getBoundingClientRect();text.style.cssText=`position:fixed;left:${wr.left}px;top:${wr.top}px;width:${wr.width}px;height:${wr.height}px`;for(const i of text.children)i.style.cssText="opacity:1;transform:none;filter:none;transition:none";
layer.append(svg,walker,text);document.body.appendChild(layer);isl.dataset.merge="1";host.dataset.merge="1";const len=line.getTotalLength();line.style.strokeDasharray=`${len} ${len}`;
const done=()=>{layer.remove();delete host.dataset.merge};
const wc=[wr.left+wr.width/2,wr.top+wr.height/2],t0=performance.now();
const step=now=>{const ms=now-t0,t=cl(ms/DUR);
const w=seg(t,0,.34);text.style.transform=`translate(${(home[0]-wc[0])*w}px,${(home[1]-wc[1])*w}px) scale(${mix(1,.12,w)},${mix(1,.5,w)})`;text.style.opacity=1-seg(t,.18,.34);text.style.filter=`blur(${3*w}px)`;
const walk=seg(t,.06,.66),x=mix(from[0],home[0],walk),y=mix(from[1],home[1],walk)-Math.sin(Math.PI*walk)*3,into=seg(t,.54,.72);
walker.style.transform=`translate(${x-size/2}px,${y-size/2}px) scale(${mix(1,.35,into)}) rotate(${-14*Math.sin(Math.PI*walk)}deg)`;walker.style.opacity=1-into;
const swell=Math.sin(Math.PI*seg(ms,520,720))*5,gone=io(cl((ms-DRAW)/150));
place(a,home[0],home[1],(22*seg(t,.18,.42)+swell)*(1-gone),-120*(1-seg(t,.18,.72))+150*gone,1-gone*gone);
if(ms>=DRAW){const k=cl((ms-DRAW)/140),u=io(cl((ms-DRAW-110)/PEN)),tip=line.getPointAtLength(len*u),go=io(k);
pen.setAttribute("cx",u>0?tip.x:mix(home[0],tip.x,go));pen.setAttribute("cy",u>0?tip.y:mix(home[1],tip.y,go));pen.setAttribute("r",mix(0,1.7,go)*(1-cl((u-.92)/.08)));
line.setAttribute("opacity",u>0?1:0);line.style.strokeDashoffset=len*(1-u);
const pop=1+Math.sin(Math.PI*cl((ms-DRAW-110-PEN)/150))*.12;line.setAttribute("transform",`translate(${home[0]} ${home[1]}) scale(${pop}) translate(${-home[0]} ${-home[1]})`)}
const again=document.querySelector(".isl:not(.cl)");
if(ms<END&&!again&&host.isConnected)requestAnimationFrame(step);else done()};
step(t0)}
new MutationObserver(list=>{for(const m of list){const t=m.target;if(t.classList?.contains("isl")&&t.classList.contains("cl")&&!t.dataset.merge&&!matchMedia("(prefers-reduced-motion: reduce)").matches)run(t)}}).observe(document.documentElement,{subtree:true,attributes:true,attributeFilter:["class"]})})();
