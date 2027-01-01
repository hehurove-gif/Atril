// Permite instalar Atril y abrirlo sin conexión. Los libros ya viven en IndexedDB.
const CACHE='atril-11';
const LIBS=['pdf.js/3.11.174/pdf.min.js','pdf.js/3.11.174/pdf.worker.min.js','jszip/3.10.1/jszip.min.js'].map(r=>'https://cdnjs.cloudflare.com/ajax/libs/'+r);
const PROPIOS=['./','manifest.webmanifest','icono.svg','icono-192.png','icono-512.png','sync.js','dic-en.json'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll([...PROPIOS,...LIBS])).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('atril-')&&n!==CACHE).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
const guardar=async(req,res)=>{if(res.ok)await (await caches.open(CACHE)).put(req,res.clone());return res};
self.addEventListener('fetch',e=>{
 const req=e.request;if(req.method!=='GET'||new URL(req.url).pathname.startsWith('/api/'))return;
 // Librerías con versión fija: primero la copia guardada.
 if(LIBS.includes(req.url))e.respondWith(caches.match(req.url).then(c=>c||fetch(req).then(r=>guardar(req,r))));
 // Lo propio: primero la red, para que las actualizaciones lleguen.
 else if(new URL(req.url).origin===location.origin)e.respondWith(fetch(req).then(r=>guardar(req,r)).catch(()=>caches.match(req,{ignoreSearch:true}).then(c=>c||Response.error())));
});
