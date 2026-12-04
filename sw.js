const C="mandarin-v1",P="pages-v2";
self.addEventListener("install",e=>{e.waitUntil((async()=>{const c=await caches.open(P);for(const u of ["/","/manifest.json","/lessons.json","/icon-192.png","/icon-512.png"]){try{const r=await fetch(u,{cache:"no-cache"});if(r.ok)await c.put(u,r)}catch(x){}}self.skipWaiting()})())});
self.addEventListener("activate",e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k!==P)await caches.delete(k);await self.clients.claim()})()));
function key(u){let p=u.pathname;if(p!=="/"&&!p.endsWith(".html")&&!/\.[a-z0-9]+$/.test(p))p+=".html";return p}
self.addEventListener("fetch",e=>{
 const req=e.request;if(req.method!=="GET")return;
 const u=new URL(req.url);if(u.origin!==location.origin)return;
 if(/\.(mp4|mp3|webp)$/i.test(u.pathname))return;
 e.respondWith((async()=>{
  const c=await caches.open(P);const k=key(u);const hit=await c.match(k);
  const net=Promise.race([fetch(u.href,{cache:"no-cache"}),new Promise((_,j)=>setTimeout(()=>j(0),hit?5000:30000))]).then(r=>{if(r&&r.ok&&r.status===200)c.put(k,r.clone());return r}).catch(()=>null);
  const r=await net;if(r&&r.ok)return r;
  if(hit)return hit;
  const f=await c.match("/");return f||new Response("Offline. Open the app once online first.",{status:503,headers:{"Content-Type":"text/plain"}});
 })());
});
