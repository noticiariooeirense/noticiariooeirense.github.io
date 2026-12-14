/* Noticiário Oeirense: funciona como app e abre sem internet com as últimas notícias guardadas */
const V="no-v59";
const SHELL=["./","./index.html","./dados.json","./leve.html","./privacidade.html","./enviar.html","./quem-somos.html","./moderacao.json","./app.js","./baixar.html","./404.html","./no-icone-180.png","./no-icone-192.png","./no-icone-512.png","./manifest.webmanifest"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V&&k!=="no-salvos").map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const put=(key,res)=>{if(res&&res.ok){const cp=res.clone();caches.open(V).then(c=>c.put(key,cp))}return res};
/* guarda as últimas 24 notícias (página + ilustração) para ler sem internet */
const guardar=res=>{try{res.clone().json().then(d=>{const urls=[];(d.noticias||[]).slice(0,24).forEach(n=>{if(n.p)urls.push("./"+n.p);if(n.sv)urls.push("./"+n.sv)});caches.open(V).then(c=>Promise.all(urls.map(u=>c.match(u).then(m=>m||fetch(u).then(r=>r.ok&&c.put(u,r)).catch(()=>{})))))}).catch(()=>{})}catch(x){}return res};
const OFF='<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sem internet</title><body style="font:17px Verdana,sans-serif;padding:24px;background:#e6ecf4;color:#1b2a3a"><h1 style="color:#0a2463">Sem internet</h1><p>Esta página ainda não foi guardada no aparelho.</p><p><a href="./">Abrir as notícias guardadas</a></p></body></html>';
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET")return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    if(r.mode==="navigate"){
      const key=u.pathname.endsWith("/")?u.pathname+"index.html":u.pathname;
      e.respondWith(fetch(r).then(res=>put(key,res)).catch(()=>caches.match(key,{ignoreSearch:true}).then(m=>m||(key.endsWith("/index.html")?caches.match("./index.html"):null)).then(m=>m||new Response(OFF,{headers:{"Content-Type":"text/html; charset=utf-8"}}))));return}
    if(u.pathname.endsWith("dados.json")){e.respondWith(fetch(r).then(res=>guardar(put("./dados.json",res))).catch(()=>caches.match("./dados.json")));return}
    if(u.pathname.endsWith(".mp3")||u.pathname.endsWith(".mp4"))return;
    if(/\.(js|json|css|html|webmanifest)$/.test(u.pathname)){e.respondWith(fetch(r).then(res=>put(r,res)).catch(()=>caches.match(r,{ignoreSearch:true})));return}
    e.respondWith(caches.match(r,{ignoreSearch:true}).then(m=>m||fetch(r).then(res=>put(r,res))));return}
  if(/(^|\.)fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>put(r,res))))}
});

/* notificação de notícia nova (mandada pelo robô do GitHub pelo Firebase) */
const mesmoSite=u=>{try{const x=new URL(u,self.location.origin);return x.origin===self.location.origin?x.href:self.location.origin+"/"}catch(e){return self.location.origin+"/"}};
self.addEventListener("push",e=>{let j={};try{j=e.data?e.data.json():{}}catch(x){j={}}
  const d=j.data||{},n=j.notification||{};
  const titulo=String(d.titulo||n.title||"Noticiário Oeirense").slice(0,120),corpo=String(d.corpo||n.body||"Tem notícia nova no site.").slice(0,240);
  e.waitUntil(self.registration.showNotification(titulo,{body:corpo,icon:"./no-icone-192.png",badge:"./no-icone-192.png",tag:String(d.id||"noticia"),data:{url:mesmoSite(d.url||"./")}}))});
self.addEventListener("notificationclick",e=>{e.notification.close();const url=(e.notification.data&&e.notification.data.url)||self.location.origin+"/";
  e.waitUntil(clients.matchAll({type:"window",includeUncontrolled:true}).then(cs=>{for(const c of cs){if(c.url===url&&"focus" in c)return c.focus()}return clients.openWindow(url)}))});
