"""Repair phase 1: suspend road automobiles and remove their emitted visual meshes.
The original patch pipeline/configuration remains as recovery source until new authored
automobiles are ready. Airport aircraft/boats and road infrastructure remain intact.
"""
def apply(source):
    def one(a,b,n=1):
        nonlocal source
        a,b=a.encode(),b.encode()
        if source.count(a)!=n:raise RuntimeError('automobile removal anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b)
    def span(a,b,replacement):
        nonlocal source
        a,b=a.encode(),b.encode()
        if source.count(a)!=1:raise RuntimeError('automobile span '+repr(a[:100]))
        x=source.index(a);y=source.index(b,x+len(a))
        source=source[:x]+replacement.encode()+source[y:]
    # Remove procedural fallback body generation from final emitted game. Keep
    # original source only for reversible pipeline anchors.
    span('function carMesh(suv,levels=null,entryOpen=false,flat=0,burn=false){','function subdivideCarBody','function carMesh(){return null;}\n')
    one('const carModels=[carMesh(false),carMesh(true)],carDamageCache=new Map();','const carModels=[null,null],carDamageCache=new Map();')
    span('function wcLuxuryModel(){','function cc12SportModel(id){','function wcLuxuryModel(){return null;}\n')
    span('function cc12SportModel(id){',"if(!releaseCatalog.some(c=>c.id==='coast-luxury'))",'function cc12SportModel(){return null;}\n')
    span('function modelForCar(o){let levels=damageLevels(o);','function contactZone(c,other=null){','function modelForCar(){return null;}\n')
    one('function draw(m,x=0,y=0,z=0,a=0,t=white,s=unit,tilt=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){','function draw(m,x=0,y=0,z=0,a=0,t=white,s=unit,tilt=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){if(!m)return;')
    # No fetch/preload of deliberately deleted source geometry or texture files.
    span('function wcRefCarLoad(kind){','function wcRefCarFrame(){','function wcRefCarLoad(){return;}\n')
    one('function wcRefCarModel(c){','function wcRefCarModel(c){if(true)return null;')
    span('function wcMoreGet(key,level,priority){','function wcMoreVehicleFrame(){','function wcMoreGet(){return null;}\n')
    span('function wcMoreVehicleFrame(){','function wcMoreVehicleModel(c){','function wcMoreVehicleFrame(){return;}\n')
    span('function wcMoreVehicleModel(c){','function modelForCar(){return null;}','function wcMoreVehicleModel(){return null;}\n')
    span('function wcMorePump(){','function wcMoreGet(){return null;}','function wcMorePump(){return;}\n')
    one('function wcTexCarQueueMid(key){','function wcTexCarQueueMid(key){if(true)return;')
    span('function wcTexCarAtlas(key){','async function wcTexCarFetch(key,level){','function wcTexCarAtlas(){return Promise.resolve(null);}\n')
    span('async function wcTexCarFetch(key,level){','function wcTexCarDecode(pack,key,level=', 'async function wcTexCarFetch(){return null;}\n')
    # Disable all road car spawn paths and static parking collision rectangles.
    one('parked.push(o);blocks.push(o);','/* automobile parking temporarily cleared */')
    one('function trafficSpawn(center,minDist,maxDist,reuse=null){','function trafficSpawn(center,minDist,maxDist,reuse=null){if(true)return false;')
    one('function cc40ParkSpawn(center,minDist,maxDist){','function cc40ParkSpawn(center,minDist,maxDist){if(true)return false;')
    one('function populateTraffic(center){','function populateTraffic(center){if(true)return;')
    one('function refreshTraffic(dt){','function refreshTraffic(dt){if(true)return;')
    one('let e=nodes[6].links.find(e=>e.v.i===7),q=sample(e,12,4);carMission=makeCar(q.x,q.z,q.a);cars=cars.filter(c=>D(c,carMission)>7);cars.push(carMission);','carMission=null;',2)
    span('let ce=nodes[6].links.find(e=>e.v.i===7);if(ce){let cp=sample(ce,12,4);carMission=makeCar','for(let i=0;i<68;i++)','carMission=null;')
    span('geoCar=null;for(const road of tile.roads){','geoLastSafe={x:player.x','geoCar=null;')
    one('function wcAirportSourceTraffic(t,v){','function wcAirportSourceTraffic(t,v){if(true)return;')
    one('function wcHarborSourceTraffic(t,v){','function wcHarborSourceTraffic(t,v){if(true)return;')
    one('const addCar=(q,seed)=>{','const addCar=(q,seed)=>{if(true)return false;')
    one('if(people.length>=ordinaryLimit&&traffic.length>=78)break;','if(people.length>=ordinaryLimit)break;')
    one('if(n%2===0&&!q.airport){const c=makeCar','if(false){const c=makeCar')
    one('for(const c of v.traffic){if(c!==car&&D(c,p)>trafficRange)continue;','for(const c of v.traffic){continue;if(c!==car&&D(c,p)>trafficRange)continue;')
    # Vehicle interactions, purchases, vehicle-only jobs and remote cars are disabled
    # while normal walking, map, NPCs and airport/boat systems remain available.
    one('function launchRace(){','function launchRace(){if(true){raceOffer=null;notice("Automodelle werden ersetzt.");return;}')
    one('function releaseBuy(id){','function releaseBuy(id){if(true){phNotify("Automodelle werden ersetzt.");return false;}')
    one('function releaseCollect(id){','function releaseCollect(id){if(true)return "Automodelle werden ersetzt.";')
    one('function spawnAt(key,slot,p,record){','function spawnAt(key,slot,p,record){if(true)return "Automodelle werden ersetzt.";')
    one('function expStart(id){','function expStart(id){if(id==="taxi"||id==="repair"){phNotify("Auto-Auftraege voruebergehend deaktiviert.");return false;}')
    one('function mpValidCar(d){','function mpValidCar(d){if(true)return false;')
    one('function geoNearbyDriver(){','function geoNearbyDriver(){if(true)return null;')
    one('async function geoBoard(d){','async function geoBoard(d){if(true)return;')
    one('function wcGeoEntryBegin(c){','function wcGeoEntryBegin(c){if(true)return false;')
    one('function wcGeoEntryFinish(c){','function wcGeoEntryFinish(c){if(true)return;')
    one('function wcCabinRenderBody(c,lift,pitch,roll){','function wcCabinRenderBody(c,lift,pitch,roll){if(!c||c.geoOwned!=="flyer")return;')
    one('function wcCabinRenderRemote(c){','function wcCabinRenderRemote(c){if(true)return;')
    one('function spawnGeoTank(){','function spawnGeoTank(){if(true){notice("Strassenfahrzeuge voruebergehend deaktiviert.");return;}')
    # Tanks use the road-car system; leave the old model source inactive rather
    # than create an invisible vehicle. Nothing changes in separate aircraft/boat code.
    one('function spawnTank(at=player){','function spawnTank(at=player){if(true)throw Error("Strassenfahrzeuge voruebergehend deaktiviert.");')
    return source
