"""Route already-delivered fictional terminal NPC events to the active map roster only."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Geo incident context anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'''function wcLethalWitness(p){
 // The geographic engine does not yet deliver the existing pedestrian hit
 // event to its isolated source population. Do not mix in legacy actors.
 if(roomAt||window.wcV3GeoActive?.()||!cc91Sim())return null;
 const world=wcV2World(people),event=wcNpcV2.eventBus.emit('LETHAL_NPC',p,18,'jannick',{},clock,world.scope);''',b'''function wcLethalWitness(p,world){
 const event=wcNpcV2.eventBus.emit('LETHAL_NPC',p,18,'jannick',{},clock,world.scope);''')
    one(b'''function registerIncident(p,kind='impact'){
 if(!p.dead||p.incidentReported)return;p.incidentReported=true;if(kind==='vehicle')return;
 const witness=wcLethalWitness(p);if(!witness)return;''',b'''// This is an event consumer: the original lifecycle must already have
// delivered the terminal state. Never register off-roster, stale or remote actors.
function wcIncidentWorld(p){
 if(!p||p.cc91Remote||roomAt||scene!=='play'||!cc91Sim())return null;
 if(window.wcV3GeoActive?.())return window.wcGeoNpcWitnessContext?.(p)||null;
 return people.includes(p)||guards.includes(p)?wcV2World(people):null;
}
function registerIncident(p,kind='impact'){
 if(!p?.dead||p.incidentReported)return;
 const world=wcIncidentWorld(p);if(!world)return;
 p.incidentReported=true;if(kind==='vehicle')return;
 const witness=wcLethalWitness(p,world);if(!witness)return;''')
    one(b'let wcGeoPedestrians=[];',b'''let wcGeoPedestrians=[];
// Exact identity membership in the active streamed actor roster, not a
// coordinate lookup into the unrelated Classic actors or unloaded tile state.
window.wcGeoNpcWitnessContext=function(victim){
 if(!activated||roomAt||scene!=='play'||!cc91Sim()||!wcGeoPedestrians.includes(victim)||victim.cc91Remote)return null;
 return wcV2GeoWorld(wcGeoPedestrians,geoClear,wetAt);
};''')
    one(b'cars=[];people=[];guards=[];geoCar=null;',b'cars=[];people=[];guards=[];wcGeoPedestrians=[];window.wcV3GeoPeople=[];geoCar=null;')
    one(b'activated=false;scene=\'menu\';menu.style.display=\'flex\';',b"activated=false;wcGeoPedestrians=[];window.wcV3GeoPeople=[];scene='menu';menu.style.display='flex';")
    # The existing call pose is shared with Classic. Keep its brief animation
    # on the actual source sidewalk, then resume the already existing route.
    one(b'function wcGeoNpcEscape(q,dt,world){\n if(!wcNpcReactionActive(q)',b'''function wcGeoNpcEscape(q,dt,world){
 if(wcNpcReactionLive(q)&&q.wcWitnessCallUntil>clock&&!q.stun){q.wcNpcReactionSpeed=0;q.wcV3GeoSpeed=0;return true;}
 if(!wcNpcReactionActive(q)''')
    return source
