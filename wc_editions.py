"""Separate Crown City full game and Wurst City family edition on one origin."""
import gzip,hashlib,json,re,urllib.parse

PREFIX='/ccsv'
PREFIX_BYTES=PREFIX.encode()

def full_namespace(data):
    """Namespace the existing complete edition without changing game state keys."""
    # Asset/API/live strings, including quoted HTML and template literals.
    data=re.sub(rb'(?<=[\'"\x60])/(?=(?:api/|assets/|engine/|iv-live/|app-sw\.js|app\.webmanifest|app-icon-))',PREFIX_BYTES+b'/',data)
    # Content-addressed engine/live regexes and SHA extraction in updater/SW.
    data=data.replace(rb'^\/engine\/',rb'^\/ccsv\/engine\/').replace(rb'^\/iv-live\/',rb'^\/ccsv\/iv-live\/')
    data=data.replace(b'path.slice(8,-3)',b'path.slice(13,-3)')
    # Full-game location comparisons still use original logical game paths.
    data=re.sub(rb'(?<![\w.])(?:window\.)?location\.pathname\b(?!\.replace\()',rb"((location.pathname.replace(/^\/ccsv(?=\/|$)/,'')||'/'))",data)
    # Explicit navigation URLs, without changing ordinary '/' path comparisons
    # or existing persistent keys.
    data=re.sub(rb'(?<=[\'"\x60])/(?=\?)',PREFIX_BYTES+b'/',data)
    data=re.sub(rb'((?:href|src)\s*=\s*[\'"])/(?!ccsv(?:/|[\'"])|/)',rb'\1/ccsv/',data)
    data=re.sub(rb"((?:location\.href|location|(?:developer|lab)\.href)\s*=\s*['\"])/(?!ccsv(?:/|['\"])|/)",rb'\1/ccsv/',data)
    data=data.replace(b"io.mode==='main'?'/ccsv/?app=1':'/peaceful'",b"io.mode==='main'?'/ccsv/?app=1':'/ccsv/peaceful'")
    data=data.replace(b"u.pathname==='/'",b"u.pathname==='/ccsv/'")
    data=data.replace(b"'wurst-app-v9'",b"'ccsv-app-v1'")
    data=re.sub(rb'https://wurst-city\.onrender\.com/(?!ccsv/)',b'https://wurst-city.onrender.com/ccsv/',data)
    return data

def full_manifest(manifest):
    out=dict(manifest)
    out.update(id='/ccsv/',start_url='/ccsv/?app=1',scope='/ccsv/')
    out['icons']=[dict(icon,src=PREFIX+icon['src']) for icon in manifest['icons']]
    return out

def family_manifest():
    return {'id':'/peaceful','name':'WURST CITY – Friedliche Ausgabe','short_name':'WURST CITY',
        'start_url':'/peaceful?app=1','scope':'/','display':'standalone',
        'background_color':'#121924','theme_color':'#121924',
        'icons':[{'src':'/app-icon-%d.png'%s,'sizes':'%dx%d'%(s,s),'type':'image/png','purpose':'any'} for s in (192,512)]}

FAMILY_SW=b"""const CACHE='wurst-family-v1',SHELL='/peaceful';
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
 const q=e.request,u=new URL(q.url);
 if(q.method!=='GET'||u.origin!==self.location.origin||u.pathname.startsWith('/ccsv'))return;
 const safe=r=>r.ok&&r.headers.get('X-Wurst-Peaceful')==='1';
 if(q.mode==='navigate'&&['/','/peaceful','/peaceful/'].includes(u.pathname)){
  e.respondWith((async()=>{const c=await caches.open(CACHE);try{const r=await fetch(q);if(safe(r))await c.put(SHELL,r.clone());return r}catch(_){return await c.match(SHELL)||new Response('<!doctype html><title>WURST CITY</title><p>Bitte zuerst mit dem Internet verbinden.</p>',{headers:{'Content-Type':'text/html; charset=utf-8'}})}})());return;
 }
 if(/^\\/family-engine\\/[a-f0-9]{64}\\.js$/.test(u.pathname)){
  e.respondWith((async()=>{const c=await caches.open(CACHE),hit=await c.match(u.pathname);if(hit&&safe(hit))return hit;const r=await fetch(q);if(safe(r))await c.put(u.pathname,r.clone());return r})());
 }
});"""

def family_split(source):
    """Separate immutable engine assets; no full/online quick-start injection."""
    pattern=re.compile(rb'<script\b([^>]*)>(.*?)</script\s*>',re.S|re.I)
    matches=list(pattern.finditer(source))
    main=next((i for i,m in enumerate(matches) if len(m[2])>100000 and b'function makeRegion(' in m[2]),None)
    if main is None:raise RuntimeError('Family engine script missing')
    rows=matches[main:]
    if any(m[1].strip() for m in rows):raise RuntimeError('Family script attributes')
    assets={}
    for m in reversed(rows):
        code=m[2];path='/family-engine/'+hashlib.sha256(code).hexdigest()+'.js'
        assets[path]=(code,gzip.compress(code,compresslevel=6,mtime=0))
        tag=('<script defer src="'+path+'"></script>').encode()
        source=source[:m.start()]+tag+source[m.end():]
    return source,assets

def body_headers(body):
    zipped=gzip.compress(body,compresslevel=6,mtime=0)
    return (body,zipped,'"'+hashlib.sha256(body).hexdigest()+'"','"'+hashlib.sha256(zipped).hexdigest()+'"')

def family_respond(handler,payload,mime,immutable=False):
    """Use only the separate family bytes; never serve a full cached shell."""
    body,zipped,etag,gzip_etag=payload
    compress='gzip' in handler.headers.get('Accept-Encoding','').lower()
    data,tag=(zipped,gzip_etag) if compress else (body,etag)
    status=304 if handler.headers.get('If-None-Match')==tag else 200
    handler.send_response(status);handler.send_header('Content-Type',mime)
    handler.send_header('ETag',tag);handler.send_header('Vary','Accept-Encoding')
    handler.send_header('X-Wurst-Peaceful','1')
    if mime.startswith('text/html'):
        handler.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; worker-src 'self' blob:; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
        handler.send_header('Referrer-Policy','no-referrer')
    handler.send_header('Cache-Control','public, max-age=31536000, immutable' if immutable else 'no-cache')
    if compress:handler.send_header('Content-Encoding','gzip')
    if status==200:handler.send_header('Content-Length',str(len(data)))
    handler.end_headers()
    if status==200:
        try:handler.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass

def family_query(query):
    """Accept only benign local-launch flags. Never preserve a mode selector."""
    rows=urllib.parse.parse_qsl(query,keep_blank_values=True)
    return urllib.parse.urlencode([(k,v) for k,v in rows if k in ('app','offline','legacy') and v=='1'])

FAMILY_INFO=b'<!doctype html><html lang="de"><head><meta charset="utf-8"><title>WURST CITY</title></head><body style="font:18px system-ui;background:#17242c;color:white;padding:2rem"><h1>WURST CITY</h1><p>Entdecke die Stadt, gehe spazieren, fahre Auto und erlebe friedliche Aufgaben.</p><p>Diese Ausgabe ist ein Einzelspiel ohne offenen Chat und ohne Kampf.</p><a style="color:#a7e4ff" href="/peaceful">Spielen</a></body></html>'
