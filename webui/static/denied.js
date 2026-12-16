(async()=>{let c="en";try{c=localStorage.getItem("ps_lang")||"en"}catch{}if(c==="en")return;
try{const d=await(await fetch(`/i18/${encodeURIComponent(c)}.json`)).json(),h=document.documentElement;h.lang=c;h.dir=d._meta.dir;
for(const e of document.querySelectorAll("h1,p,a")){const v=d.strings[e.textContent];if(v)e.textContent=v}}catch{}})();
