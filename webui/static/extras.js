/* Glass look: an optional stylesheet, off by default, switched from Settings > General */
(()=>{
  const KEY="ps_glass",OFF="/app.css",ON="/app-glass.css";
  const links=()=>[...document.querySelectorAll('link[rel=stylesheet][href^="/app"]')];
  let next=null;
  window.psGlass={
    on(){try{return localStorage.getItem(KEY)==="1"}catch{return false}},
    load(v){return new Promise(done=>{
      const l=document.createElement("link");l.rel="stylesheet";l.href=v?ON:OFF;l.media="not all";
      l.onload=()=>{next=l;done(true)};l.onerror=()=>{l.remove();done(false)};
      links().pop().after(l)})},
    apply(v){if(!next)return;const keep=next;next=null;keep.media="all";links().forEach(l=>l!==keep&&l.remove());
      try{localStorage.setItem(KEY,v?"1":"0")}catch{}}
  };
  if(window.psGlass.on())window.psGlass.load(true).then(ok=>ok&&window.psGlass.apply(true));
})();

/* Workspace title as plain HTML text: SVG per-letter text could vanish after a stylesheet swap */
(()=>{new MutationObserver(()=>{document.querySelectorAll("svg.isl-morph[data-word]").forEach(s=>{
  const h=s.parentElement;if(!s.dataset.word||h.querySelector(".ws-word"))return;
  if(getComputedStyle(h).position==="static")h.style.position="relative";
  const w=document.createElement("span");w.className="ws-word";w.textContent=s.dataset.word;
  w.style.top="0";w.style[s.dataset.side==="end"?"right":"left"]="13px";
  h.appendChild(w)})}).observe(document.documentElement,{childList:true,subtree:true})})();
