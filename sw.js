const C="mandarin-v1",P="pages-v3";
self.addEventListener("install",e=>{e.waitUntil((async()=>{const c=await caches.open(P);for(const u of ["/","/manifest.json","/lessons.json","/icon-192.png","/icon-512.png"]){try{const r=await fetch(u,{cache:"no-cache"});if(r.ok)await c.put(u,r)}catch(x){}}self.skipWaiting()})())});
self.addEventListener("activate",e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k!==P&&k!==C)await caches.delete(k);await self.clients.claim()})()));
function key(u){let p=u.pathname;if(p!=="/"&&!p.endsWith(".html")&&!/\.[a-z0-9]+$/.test(p))p+=".html";return p}
self.addEventListener("fetch",e=>{
 const req=e.request;if(req.method!=="GET")return;
 const u=new URL(req.url);if(u.origin!==location.origin)return;
 if(u.search.indexOf("__stage=1")>=0)return;
 if(/\.(mp4|mp3|webp)$/i.test(u.pathname)){
  e.respondWith((async()=>{
   try{const c=await caches.open(C);const hit=await c.match(u.pathname);
    if(hit){
     const rg=req.headers.get("range");
     if(!rg)return hit;
     const b=await hit.blob(),n=b.size,m=/bytes=(\d*)-(\d*)/.exec(rg);
     if(!m)return hit;
     let s,t;
     if(m[1]===""){s=Math.max(0,n-(+m[2]||0));t=n-1}else{s=+m[1];t=m[2]===""?n-1:Math.min(+m[2],n-1)}
     if(s>=n)return new Response(null,{status:416,headers:{"Content-Range":"bytes */"+n}});
     return new Response(b.slice(s,t+1),{status:206,headers:{"Content-Type":hit.headers.get("Content-Type")||"application/octet-stream","Content-Range":"bytes "+s+"-"+t+"/"+n,"Content-Length":String(t-s+1),"Accept-Ranges":"bytes"}});
    }
   }catch(x){}
   return fetch(req);
  })());
  return;
 }
 e.respondWith((async()=>{
  const c=await caches.open(P);const k=key(u);const hit=await c.match(k);
  const net=Promise.race([fetch(u.href,{cache:"no-cache"}),new Promise((_,j)=>setTimeout(()=>j(0),hit?5000:30000))]).then(r=>{if(r&&r.ok&&r.status===200)c.put(k,r.clone());return r}).catch(()=>null);
  const r=await net;if(r&&r.ok)return r;
  if(hit)return hit;
  return new Response('<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:Georgia,serif;background:#f6efdf;color:#4a2f1f;padding:24px;line-height:1.55"><h1 style="font-size:22px;margin:0 0 10px">This page is not saved on the phone yet</h1><p style="font-size:16px;margin:0 0 14px">The last download did not finish, so this lesson has not arrived. Nothing you already had was removed.</p><p style="font-size:16px;margin:0 0 14px">Go back to the menu and tap Update: it carries on from where it stopped.</p><p><a href="/" style="color:#c0623f;font-size:16px">Back to the menu</a></p>',{status:503,headers:{"Content-Type":"text/html; charset=utf-8"}});
 })());
});
