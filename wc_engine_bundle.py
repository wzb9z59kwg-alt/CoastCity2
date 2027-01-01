"""Content-addressed post-core script bundles; preserve each original script execution."""
import gzip,hashlib,json,re
PATTERN=re.compile(rb'<script\b([^>]*)>(.*?)</script\s*>',re.S|re.I)
def _bundleable(code):
    # Ordinary guarded adapters and self-contained IIFEs only. The original
    # script element's identity/URL must not be observable by bundled code.
    s=re.sub(rb'^\s*(?:/\*.*?\*/\s*)+',b'',code,flags=re.S).lstrip()
    if not s.startswith((b'if(window.ccReady===true){',b'(function(',b'(()=>{')):return False
    return not any(x in code for x in (b'currentScript',b'document.scripts',b'document.write',b'import.meta',b'sourceURL='))
def encode_members(members):
    if len(members)==1:return members[0]
    # Append independent classic script elements synchronously during the
    # deferred bundle. Every exact body retains its own top-level semantics,
    # strict directives and native exception isolation. No eval or remote text.
    body=json.dumps([s.decode('utf-8') for s in members],ensure_ascii=True,separators=(',',':')).encode()
    return (b'/* wc immutable post-core scripts; original execution boundaries */\n'
            b'(function(){const scripts='+body+b';for(const code of scripts){'
            b'const script=document.createElement("script");script.textContent=code;'
            b'document.head.appendChild(script);script.remove();}})();\n')
def split(source,prefix):
    matches=list(PATTERN.finditer(source))
    main=next((i for i,m in enumerate(matches) if len(m[2])>100000 and b'function makeRegion(' in m[2]),None)
    if main is None:raise RuntimeError('Engine script missing')
    rows=matches[main:]
    if any(m[1].strip() for m in rows):raise RuntimeError('Unexpected engine script attributes')
    groups=[[rows[0]]];pending=[]
    for m in rows[1:]:
        if _bundleable(m[2]):pending.append(m)
        else:
            if pending:groups.append(pending);pending=[]
            groups.append([m])
    if pending:groups.append(pending)
    assets={};members={};paths=[];edits=[]
    for group in groups:
        originals=tuple(m[2] for m in group);code=encode_members(originals)
        path=prefix+hashlib.sha256(code).hexdigest()+'.js'
        assets[path]=(code,gzip.compress(code,compresslevel=6,mtime=0));members[path]=originals;paths.append(path)
        for i,m in enumerate(group):
            tag=('<script defer src="'+path+'"></script>').encode() if i==0 else b''
            edits.append((m.start(),m.end(),tag))
    for a,b,tag in sorted(edits,reverse=True):source=source[:a]+tag+source[b:]
    return source,paths,assets,members
def verified_member(guarded,source,shell,paths,assets,members,prefix=''):
    """Require one exact original guarded body, and verified hashed delivery."""
    if source.count(b'<script>'+guarded+b'</script>')!=1:return False
    matches=[p for p,rows in members.items() for row in rows if row==guarded]
    if len(matches)!=1:return False
    path=matches[0];code=encode_members(members[path]);digest=hashlib.sha256(code).hexdigest()
    tag=('<script defer src="'+prefix+path+'"></script>').encode()
    return (path.endswith('/'+digest+'.js') and paths.count(path)==1
            and path in assets and assets[path][0]==code and shell.count(tag)==1)

def remove_dead_radio(source):
    """Drop only local audio literals that are synchronously overwritten.
    The active existing URL list remains byte-identical; no audio is loaded.
    """
    pattern=re.compile(rb'music=(\[\s*""(?:\s*,\s*"data:audio/wav;base64,[A-Za-z0-9+/=]+"){3}\s*\]);music\.splice\(0,music\.length,\.\.\.(\[\s*""(?:\s*,\s*"[^"\\]+"){3}\s*\])\);')
    rows=list(pattern.finditer(source))
    if len(rows)!=1:raise RuntimeError('Dead radio initializer anchor '+str(len(rows)))
    m=rows[0];old=json.loads(m[1]);active=json.loads(m[2])
    if len(old)!=4 or len(active)!=4 or old[0] or active[0] or any(not v.startswith('data:audio/wav;base64,') for v in old[1:]) or any(not v.startswith('https://') for v in active[1:]):
        raise RuntimeError('Radio initializer identity')
    return source[:m.start()]+b'music='+m[2]+b';'+source[m.end():]
