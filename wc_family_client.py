"""Fail-closed, Peaceful-only family client hardening. Full edition is never passed here."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    if b'ccPeaceTakePhoto' not in source or b'ccPeaceProfile' not in source:
        raise RuntimeError('Family transform requires the actual Peaceful client')
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        n=source.count(a)
        if n!=1: raise RuntimeError('Family source anchor '+repr(a[:100])+': '+str(n))
        source=source.replace(a,b,1)
    def guard(anchor,branch):one(anchor,anchor+branch)
    # Active mechanics (including before any late wrapper or initial scene).
    guards={
        'function wcVehicleImpact(p,c,next){':'if(c)c.v=0;return true;',
        "function npcHit(p,amount=25,kind='impact'){":'return false;',
        'function damageCar(c,speed,other=null){':'return;',
        'function wcCrashImpact(c,speed,other,zone){':'return false;',
        'function wcCrashWreck(c,wet=false){':'return;',
        'function cc93Start(c,wet=false){':'if(c)c.v=0;return;',
        'function cc93Finish(c){':'if(c)c.v=0;return;',
        'function cc93Blast(x,z,power=1,legacyVisual=true){':'return;',
        'function cc93WaterStep(c,x,z,a){':'if(c===car&&!race&&!cc93Land(x,z)){c.v=0;return true;}',
        'function cc93Grenade(){':'return false;',
        'function cc94BlastImpact(g,local){':'return;',
        'function cc97HitLocal(c,hit){':'return;',
        'function cc93DrawFX(){':'return;',
        'function cc93Tick(now,dt){':'return;',
        'function ccSignalCrash(c,other){':'return;',
        'function ccSignalHit(c,test,impact){':'if(c!==car)return true;return !ccSignals().placed.some(p=>overlaps(test,p)&&!cc101Retreat(c,test,p));',
        'function hitStreetProps(c,test){':'return !propHits(test).some(p=>!overlaps(c,propShape(p))||ccPeaceDepth(test,propShape(p))>=ccPeaceDepth(c,propShape(p))-.00001);',
        'function knockProp(o,c,speed){':'return false;',
        'function applyIncidentReport(){':'return;',
        "function registerIncident(p,kind='impact'){":'return;',
        'function meleeTick(){':'return;',
        'function startCut(id){':'return;',
        'function campaignActive(){':'return false;',
        'function ivBaseAction(){':'return false;',
        'function ivBaseHint(){':'return;',
        'function ivMilitaryStart(kind){':'return false;',
        'function ivBaseOpen(kind,bakery,from){':'return false;',
        'function onlineConnect(create){':'return false;',
        'function onlineGoPlay(){':'return false;',
        'function mpJoinWorld(s){':'return false;',
        'function mpDown(){':'return false;',
        'function voiceRequest(text=\'\',name=\'player\',opts={}){':'return;',
        'function ccIVMusicUpdate(gesture=false){':'return;',
        'function radioStep(d){':'return;',
        'function ccPeacePhotoTick(){':'return;',
        'function ccChatSetup(){':'return;',
        'function ccChatShow(){':'return;',
        'function ivBase_ccChatShow(value){':'return;',
        'function ivBase_ccChatReceive(q){':'return;',
        'function ivBase_ccChatRefresh(){':'return;',
        'function alexShow(mode=\'player\'){':'return;',
        'function campaignPhone(){':"$('missiontext').textContent='Freies Spiel · freundliche Stadtaufgaben';return;",
        'function phNavigate(id){':"if(['messages','chat','story'].includes(id))return false;",
        'function joinOnline(){':'return false;',
    }
    for anchor,branch in guards.items():guard(anchor,branch)
    one('const mpConnected=()=>!!(onlineSession&&p2pConn?.open);','const mpConnected=()=>false;')
    one("function ccLoadoutOn(){return !/^\\/peaceful(?:\\/|$)/.test(location.pathname);}","function ccLoadoutOn(){return false;}")
    one('What the fuck machst du? Warum verfolgst du mich?','Bitte lass mir ein bisschen Platz.')
    # Real title UI: no online entry or account / edition switch in settings.
    one("const title=el('h1','cc-titleword',root,'CROWN CITY: SV');","const title=el('h1','cc-titleword',root,'WURST CITY');title.setAttribute('aria-label','Wurst City Peaceful');")
    one("const onlineB=button(nav,'cc-navbtn','ONLINE SPIELEN',()=>{highlight(onlineB);online();});",'')
    one('highlight(onlineB);','highlight(freeB);')
    one('onlineB.disabled=!a||(!geoLocal&&a.disabled);','')
    one("const account=by('wcCrownAccount');if(account)button(sheet,'cc-panelbtn','Konto / Pay-Coast',()=>{closePanel();invoke(account);});",'')
    one("const classic=by('wcCrownClassic');if(classic)button(sheet,'cc-panelbtn','Zur Classic-Welt',()=>invoke(classic));",'const classic=null;')
    one("else {const newer=[...nativeMenu.querySelectorAll('button')].find(x=>!root.contains(x)&&/NEUE STADT.*ORIGINALMODELLE/i.test(x.textContent));if(newer)button(sheet,'cc-panelbtn','Neue Stadt · Originalmodelle',()=>invoke(newer));}",'')
    one('ccChatSetup();ivInstall(ivBaseFeatures,ivRevision);dotSetup();','ivInstall(ivBaseFeatures,ivRevision);')
    # The current repair runtime measures actual frame completion and schedules
    # cold source uploads inside this render gate. Sanitize prior to that
    # gate, preserving both new hooks and their exact execution ordering.
    gate="if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){if(scene==='play'){const used=wcOriginalColdFrame("
    one(gate,"window.wcFamilySanitize?.();"+gate)
    one("button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);","button('FOTO AUFNEHMEN',()=>{ccPeaceClose();ccPeacePhotoMode=true;ccPeaceTakePhoto();ccPeacePhotoMode=false;aim=false;},!!car);button('FOTOGALERIE | '+lifeState.photos.length+' Bilder',ccPeaceGallery);")
    # Keep local game sound effects, not firearm/combat sounds or spoken/recorded dialogue.
    guard('function soundEvent(id){',"if(!['door','bump','step','jump','purchase','success','click','water','splash','pet','horn'].includes(id))return;")
    # Restore a neutral family-facing world label. Do not rewrite storage keys,
    # URL paths, source asset identifiers or generated module build revision.
    for a,b in [(b'CROWN CITY: SV',b'WURST CITY'),(b'Crown City: SV',b'Wurst City'),(b'Crown City: San Velora',b'Wurst City'),(b'CC :SV',b'WURST CITY')]:source=source.replace(a,b)
    source=source.replace(b'Keine Waffen, keine Kampfpunkte.',b'Entdecke die Stadt und ihre Freizeitangebote.').replace(b'COAST LIFE',b'STADTLEBEN').replace(b'Coast Life / Hauptstory',b'Stadtleben').replace(b'Coast Profi',b'Stadt-Profi')
    pre,tail=JS.split(b'// WC_FAMILY_RUNTIME\n',1);runtime,dom=tail.split(b'// WC_FAMILY_DOM\n',1)
    # This first script runs before every native storage access or networking hook.
    first=source.find(b'<script>')
    if first<0:raise RuntimeError('Family preboot script anchor')
    source=source[:first]+b'<script>'+pre+b'</script>'+source[first:]
    one(b'wcFinishBoot();\nwcStartupPrewarm();\nrequestAnimationFrame(frame);',runtime+b'\nwcFinishBoot();\nwcStartupPrewarm();\nrequestAnimationFrame(frame);')
    one(b'</body>',b'<script>'+dom+b'</script></body>')
    return source
