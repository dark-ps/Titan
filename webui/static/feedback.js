/* Like / dislike feedback under assistant replies -> dark.ps:9102 -> Telegram */
(()=>{"use strict";
const URL_=()=>window.PS_FEEDBACK_URL||`${location.protocol==="https:"?"https":"http"}://dark.ps:9102/feedback/Titan`;
const UP=["Accurate","Helpful","Clear and well written","Followed my instructions"];
const DOWN=["Inaccurate","Not helpful","Didn't follow instructions","Too long","Bug or broken output"];
const SVG={up:'<path d="M7 10v12"/><path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>',down:'<path d="M17 14V2"/><path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/>',x:'<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',send:'<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',spin:'<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',check:'<path d="M20 6 9 17l-5-5"/>',warn:'<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>'};
const ic=(n,s=15,c="")=>`<svg class="${c}" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${SVG[n]}</svg>`;
let D={},lang="en";
const t=k=>D[k]||k;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function loadLang(){try{lang=localStorage.getItem("ps_lang")||"en"}catch{}if(lang==="en")return;try{const r=await fetch(`/i18/${encodeURIComponent(lang)}.json`);if(r.ok)D=(await r.json()).strings||{}}catch{}}
const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return(h>>>0).toString(36)};
const store={get:k=>{try{return localStorage.getItem("ps_fb_"+k)}catch{return null}},set:(k,v)=>{try{localStorage.setItem("ps_fb_"+k,v)}catch{}}};
const busyKeys=new Set;
function toast(){document.querySelector(".fb-toast")?.remove();const el=document.createElement("div");el.className="fb-toast";el.setAttribute("role","status");el.innerHTML=ic("check",14)+`<span>${esc(t("Thanks for your feedback"))}</span>`;document.body.appendChild(el);setTimeout(()=>el.remove(),2700)}
function info(msg){const md=msg.querySelector(".oc-markdown");const text=(md?.innerText||"").trim();const model=(msg.querySelector(".msg-actions .muted.small")?.textContent||"").split("·")[0].trim();const chat=(location.pathname.match(/^\/s\/([a-f0-9]+)/)||[])[1]||"";return{text,model,chat,key:hash(`${chat}|${text.slice(0,400)}`)}}
function mount(actions){if(actions.querySelector(".fb-thumbs"))return;const msg=actions.closest(".msg");if(!msg||!msg.classList.contains("assistant"))return;if(msg.querySelector(".msg-fail"))return;const d0=info(msg);if(!d0.text)return;
 const box=document.createElement("span");box.className="fb-thumbs";
 const panel=document.createElement("div");panel.className="fb-panel";panel.hidden=true;
 const st={vote:store.get(d0.key),sent:!!store.get(d0.key),picks:new Set,busy:0};
 const btn=v=>{const b=document.createElement("button");b.type="button";b.className="icon-btn sm fb-t";b.dataset.v=v;b.title=t(v==="up"?"Good response":"Bad response");b.innerHTML=ic(v);b.onclick=()=>choose(v);return b};
 const bu=btn("up"),bd=btn("down");box.append(bu,bd);
 const paint=()=>{for(const b of[bu,bd]){const v=b.dataset.v;b.hidden=!!st.vote&&st.vote!==v;b.classList.toggle("on",st.vote===v);b.setAttribute("aria-pressed",st.vote===v);b.disabled=st.sent}};
 const close=()=>{panel.hidden=true;panel.innerHTML=""};
 function choose(v){if(st.sent||st.busy)return;if(st.vote===v){st.vote=null;close();paint();return}st.vote=v;st.picks.clear();paint();open()}
 function open(){const opts=st.vote==="down"?DOWN:UP;
  panel.innerHTML=`<div class="fb-head"><b>${esc(t(st.vote==="up"?"What did you like?":"What went wrong?"))}</b><button type="button" class="icon-btn sm fb-x" aria-label="${esc(t("Close"))}">${ic("x",14)}</button></div><div class="fb-chips">${opts.map((o,i)=>`<button type="button" class="fb-chip" style="--i:${i}" data-o="${esc(o)}" aria-pressed="false">${esc(t(o))}</button>`).join("")}</div><textarea class="fb-note" rows="2" dir="auto" maxlength="1500" placeholder="${esc(t("Or write your own feedback"))}"></textarea><div class="fb-err" hidden></div><div class="fb-foot"><button type="button" class="fb-send" disabled>${ic("send",14)}<span class="fb-lbl">${esc(t("Send feedback"))}</span></button></div>`;
  panel.hidden=false;const note=panel.querySelector(".fb-note"),send=panel.querySelector(".fb-send");
  const ready=()=>{send.disabled=st.busy||!(st.picks.size||note.value.trim())};
  panel.querySelector(".fb-x").onclick=()=>{if(st.busy)return;st.vote=null;close();paint()};
  panel.querySelectorAll(".fb-chip").forEach(c=>c.onclick=()=>{if(st.busy)return;const o=c.dataset.o;st.picks.has(o)?st.picks.delete(o):st.picks.add(o);c.classList.toggle("on",st.picks.has(o));c.setAttribute("aria-pressed",st.picks.has(o));ready()});
  note.oninput=ready;send.onclick=()=>submit(note,send,ready)}
 function label(send,txt,spin){send.innerHTML=(spin?ic("spin",14,"spin"):ic("send",14))+`<span class="fb-lbl">${esc(t(txt))}</span>`}
 function err(m){const e=panel.querySelector(".fb-err");if(!m){e.hidden=true;return}e.hidden=false;const s=document.createElement("span");if(window.psErr){const p=window.psErr(m);if(p&&p.dangerouslySetInnerHTML)s.innerHTML=p.dangerouslySetInnerHTML.__html;else s.textContent=p?.children??t(m)}else s.textContent=t(m);e.innerHTML=ic("warn",14);e.appendChild(s)}
 async function submit(note,send,ready){const d=info(msg);if(busyKeys.has(d.key))return;err("");
  if(!navigator.onLine){err("wifi connection");return}
  st.busy=1;busyKeys.add(d.key);send.classList.add("busy");send.disabled=true;label(send,"Sending…",1);panel.querySelectorAll(".fb-chip,.fb-note").forEach(x=>x.disabled=true);
  const slow=setTimeout(()=>label(send,"Confirming…",1),1100);
  try{const ac=new AbortController,to=setTimeout(()=>ac.abort(),20000);
   const r=await fetch(URL_(),{method:"POST",headers:{"Content-Type":"application/json"},signal:ac.signal,body:JSON.stringify({id:d.key,rating:st.vote,reasons:[...st.picks],comment:note.value.trim().slice(0,1500),model:d.model,reply:d.text.slice(0,600),chat:d.chat,lang})});clearTimeout(to);
   const j=await r.json().catch(()=>({}));if(!r.ok||!j.ok)throw new Error("server");
   store.set(d.key,st.vote);st.sent=true;close();paint();toast()}
  catch(e){err(!navigator.onLine||e instanceof TypeError?"wifi connection":"Couldn't send feedback. Try again.");label(send,"Send feedback");panel.querySelectorAll(".fb-chip,.fb-note").forEach(x=>x.disabled=false)}
  finally{clearTimeout(slow);st.busy=0;busyKeys.delete(d.key);send.classList.remove("busy");if(!st.sent)ready()}}
 const after=actions.querySelector('button[title="Retry"],button[title="'+t("Retry")+'"]')||actions.querySelector("button");after?after.after(box):actions.prepend(box);actions.appendChild(panel);paint()}
function scan(){document.querySelectorAll(".msg.assistant .msg-actions").forEach(mount)}
loadLang().then(()=>{scan();let q=0;new MutationObserver(()=>{if(!q)q=requestAnimationFrame(()=>{q=0;scan()})}).observe(document.body,{childList:true,subtree:true})});
})();
