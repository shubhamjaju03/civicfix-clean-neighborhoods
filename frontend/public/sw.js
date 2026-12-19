const version='civicfix-shell-v4'
self.addEventListener('install',event=>event.waitUntil((async()=>{
  const cache=await caches.open(version)
  await cache.addAll(['/','/manifest.webmanifest','/favicon.svg'])
  const html=await (await cache.match('/')).text()
  await cache.addAll([...html.matchAll(/(?:href|src)="(\/assets\/[^"]+)"/g)].map(m=>m[1]))
  await self.skipWaiting()
})()))
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const key of await caches.keys()) if(key.startsWith('civicfix-shell-') && key!==version) await caches.delete(key)
  await self.clients.claim()
})()))
self.addEventListener('fetch',event=>{
  const req=event.request,url=new URL(req.url)
  if(req.method!=='GET'||url.origin!==location.origin||url.pathname.startsWith('/api/'))return
  if(req.mode==='navigate')event.respondWith(fetch(req).catch(()=>caches.match('/')))
  else if(url.pathname.startsWith('/assets/'))event.respondWith((async()=>{
    const hit=await caches.match(req)
    if(hit)return hit
    const result=await fetch(req)
    if(result.ok)await (await caches.open(version)).put(req,result.clone())
    return result
  })())
})
