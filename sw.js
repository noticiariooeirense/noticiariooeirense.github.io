/* Noticiário Oeirense: funciona como app e abre sem internet com as últimas notícias guardadas */
const V="no-v35";
const SHELL=["./","./index.html","./dados.json","./icone.png","./icone-192.png","./icone-512.png","./manifest.webmanifest"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const put=(key,res)=>{if(res&&res.ok){const cp=res.clone();caches.open(V).then(c=>c.put(key,cp))}return res};
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET")return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    const nav=r.mode==="navigate"||u.pathname.endsWith("/")||u.pathname.endsWith("index.html");
    const dados=u.pathname.endsWith("dados.json");
    if(nav||dados){const key=nav?"./index.html":"./dados.json";e.respondWith(fetch(r).then(res=>put(key,res)).catch(()=>caches.match(key)));return}
    e.respondWith(caches.match(r,{ignoreSearch:true}).then(m=>m||fetch(r).then(res=>put(r,res))));return}
  if(/(^|\.)fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>put(r,res))))}
});
