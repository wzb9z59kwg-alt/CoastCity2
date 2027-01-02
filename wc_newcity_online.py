"""Isolated San Velora multiplayer; only the selected real New City tile set.

The existing geographic renderer consumes validated peer poses and shared seats.
This room uses local metric game coordinates, never the Miami/Classic registries.
NPC traffic remains client-local, as in the original geographic multiplayer.
"""
from pathlib import Path
import functools, hashlib, math, os, re, secrets, threading, time

MAX_PLAYERS=30
TTL=45
JOIN_TTL=180  # cold source world/model startup may take two minutes before its first state
ROOT=Path(__file__).parent

@functools.lru_cache(maxsize=1)
def map_revision():
    digest=hashlib.sha256(b'ccsv-san-velora-online-v1\0')
    for name in ('wc_new_city_layout.json','wc_main_island_expansion.json.gz','wc_new_city_tiles.py'):
        digest.update(name.encode()+b'\0'+hashlib.sha256((ROOT/name).read_bytes()).digest())
    return digest.hexdigest()

def online_meta():
    return {'revision':map_revision(),'maxPlayers':MAX_PLAYERS,'available':os.environ.get('WC_OFFLINE')!='1'}

@functools.lru_cache(maxsize=1)
def map_settings():
    from wc_new_city_tiles import world
    meta=world().meta()
    return tuple(meta['range']),tuple(meta['spawn'])

def finite_number(value,lo,hi):
    if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError('invalid metric state')
    return float(value)

class Lobby:
    def __init__(self,identify,models,settings=map_settings,revision=map_revision,clock=time.monotonic):
        self.identify=identify;self.models=models;self.settings=settings;self.revision=revision;self.clock=clock
        self.lock=threading.Lock();self.players={}

    def driver(self,vid):
        return next((r for r in self.players.values() if r['seat']=='driver' and r['vehicleId']==vid),None) if vid else None

    @staticmethod
    def detach(r):
        r.update(seat='foot',seatIndex=-1,vehicleId='',drive=False,alt=0,v=0,carModel=None,carTint=None)

    def riders(self):
        for r in self.players.values():
            if r['seat']!='passenger':continue
            d=self.driver(r['vehicleId'])
            if d:r.update({k:d[k] for k in ('x','z','heading','v','alt')})
            else:self.detach(r)

    @staticmethod
    def public(r):
        return {k:r[k] for k in ('slot','name','x','z','heading','v','drive','alt','seat','seatIndex','vehicleId','avatar','carModel','carTint')}

    def joined(self,t,r):
        return {'token':t,'slot':r['slot'],'count':len(self.players),'max':MAX_PLAYERS,'world':'newcity','revision':self.revision()}

    def process(self,action,d):
        if os.environ.get('WC_OFFLINE')=='1':return 503,{'error':'Online ist ohne Internet nicht verfügbar.'}
        if not isinstance(d,dict):return 400,{'error':'Ungültige Anfrage.'}
        now=self.clock()
        with self.lock:
            for k,r in list(self.players.items()):
                if now-r['seen']>(TTL if r['sync'] else JOIN_TTL):del self.players[k]
            self.riders()
            if action=='join':
                if d.get('revision')!=self.revision():return 409,{'error':'Neue Kartenrevision verfügbar. Seite bitte neu laden.'}
                account=self.identify(d.get('account_token'))
                if not account:return 403,{'error':'Bitte zuerst ein Coast-Konto anmelden.'}
                nonce=d.get('joinNonce')
                if not isinstance(nonce,str) or not re.fullmatch(r'[0-9a-f]{32}',nonce):return 400,{'error':'Ungültiger Beitrittsversuch.'}
                for token,r in self.players.items():
                    if account!=r['name']:continue
                    if secrets.compare_digest(r['nonce'],nonce) and r['account_token']==d.get('account_token'):
                        r['seen']=now
                        return 200,self.joined(token,r)
                    return 409,{'error':'Konto bereits in San Velora online.'}
                if len(self.players)>=MAX_PLAYERS:return 409,{'error':'San Velora ist voll (30/30).'}
                slot=next(i for i in range(1,MAX_PLAYERS+1) if all(r['slot']!=i for r in self.players.values()))
                _,spawn=self.settings();x,z=spawn
                token=secrets.token_urlsafe(32)
                r={'account_token':d.get('account_token'),'nonce':nonce,'slot':slot,'name':account,'seen':now,'last':0.,'sync':False,'x':x,'z':z,'heading':0.,'v':0.,'drive':False,'alt':0.,'seat':'foot','seatIndex':-1,'vehicleId':'','avatar':None,'carModel':None,'carTint':None}
                self.players[token]=r
                return 200,self.joined(token,r)
            token=d.get('token');r=self.players.get(token) if isinstance(token,str) else None
            if not r:return 403,{'error':'Verbindung beendet. Bitte erneut online starten.'}
            if action=='leave':
                del self.players[token];self.riders();return 200,{'ok':True}
            if d.get('revision')!=self.revision():return 409,{'error':'Neue Kartenrevision verfügbar. Seite bitte neu laden.'}
            if self.identify(r['account_token'])!=r['name']:
                del self.players[token];self.riders();return 403,{'error':'Konto gesperrt oder Sitzung beendet.'}
            if action=='seat':return self.seat(r,d,now)
            if action!='state':return 404,{'error':'Unbekannte Aktion.'}
            if now-r['last']<.06:return 429,{'error':'Zu viele Anfragen.'}
            try:
                bounds,_=self.settings()
                x=finite_number(d.get('x'),bounds[0],bounds[1]);z=finite_number(d.get('z'),bounds[2],bounds[3])
                heading=finite_number(d.get('heading'),0,360)%360
                v=finite_number(d.get('v'),-70,120)
                alt=finite_number(d.get('alt'),0,250)
                if type(d.get('drive')) is not bool:raise ValueError('invalid drive')
            except (ValueError,TypeError,OverflowError):return 400,{'error':'Ungültige Position in San Velora.'}
            model=d.get('carModel');driving=d['drive'] and isinstance(model,str) and model in self.models
            tint=d.get('carTint')
            if driving:
                try:
                    if not isinstance(tint,list) or len(tint)!=3:raise ValueError('invalid tint')
                    tint=[finite_number(q,0,1) for q in tint]
                except (ValueError,TypeError,OverflowError):tint=None
            else:tint=None
            r['seen']=r['last']=now;r['sync']=True
            avatar=d.get('avatar')
            if type(avatar) is int and avatar in (3,4,6):r['avatar']=avatar
            if r['seat']!='passenger':
                if driving:
                    if r['seat']!='driver' or r['carModel']!=model:
                        r.update(seat='driver',seatIndex=0,vehicleId=secrets.token_hex(12))
                    r.update(carModel=model,carTint=tint)
                elif r['seat']=='driver':self.detach(r)
                r.update(x=x,z=z,heading=heading,v=v,drive=driving,alt=alt if driving else 0)
            self.riders()
            peers=[self.public(q) for t,q in self.players.items() if t!=token and q['sync']]
            return 200,{'self':self.public(r),'peers':peers,'count':len(self.players),'max':MAX_PLAYERS,'world':'newcity','revision':self.revision()}

    def seat(self,r,d,now):
        r['seen']=now
        if d.get('op')=='leave':
            if r['seat']=='passenger':
                if d.get('vehicleId')!=r['vehicleId']:return 409,{'error':'Sitzplatz nicht mehr aktuell.'}
                driver=self.driver(r['vehicleId'])
                if driver and (abs(driver['v'])>2 or driver['alt']>.5):return 409,{'error':'Warte, bis das Fahrzeug steht.'}
                self.detach(r)
            return 200,{'self':self.public(r)}
        if d.get('op')!='board':return 400,{'error':'Ungültige Sitzplatzanfrage.'}
        vid=d.get('vehicleId')
        if not isinstance(vid,str) or not re.fullmatch(r'[0-9a-f]{24}',vid):return 400,{'error':'Ungültiges Fahrzeug.'}
        if r['seat']=='passenger' and r['vehicleId']==vid:return 200,{'self':self.public(r)}
        driver=self.driver(vid)
        if not driver or not r['sync'] or r['seat']!='foot':return 409,{'error':'Fahrer oder Sitzplatz nicht verfügbar.'}
        if math.hypot(r['x']-driver['x'],r['z']-driver['z'])>9 or abs(driver['v'])>3 or driver['alt']>.5:
            return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
        used={q['seatIndex'] for q in self.players.values() if q['vehicleId']==vid}
        capacity=int(self.models[driver['carModel']].get('seatCount',2))
        index=next((i for i in range(1,min(4,capacity)) if i not in used),None)
        if index is None:return 409,{'error':'Dieses Fahrzeug ist voll.'}
        r.update(seat='passenger',seatIndex=index,vehicleId=vid,drive=False)
        self.riders();return 200,{'self':self.public(r)}


def apply(source):
    """Main edition only. Existing geo renderer/party controls remain authoritative."""
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('new-city online anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b"async function api(action,data){const r=await fetch('/api/miami/'+action,",b"""function wcNewcityOnlineReady(){return wcNewCity&&new URLSearchParams(location.search).get('offline')!=='1'&&wcLocalMetadata?.online?.available===true&&typeof wcLocalMetadata.online.revision==='string';}
function wcNewcityPeer(row){if(!row)return row;const [lon,lat]=ll(row.x,row.z);return {...row,lon,lat};}
async function api(action,data){if(wcNewCity){if(!wcNewcityOnlineReady())throw Error('Online ist momentan nicht verfuegbar.');data={...data,revision:wcLocalMetadata.online.revision};}const r=await fetch((wcNewCity?'/api/wc-new-city/online/':'/api/miami/')+action,""")
    one(b"err.status=r.status;throw err;}return d;}\nfunction leave(){",b"""err.status=r.status;throw err;}if(wcNewCity){if(action==='join'||action==='state'){if(d.world!=='newcity'||d.revision!==wcLocalMetadata.online.revision)throw Error('Die Online-Karte stimmt nicht mit der geladenen Karte ueberein.');}if(d.self)d.self=wcNewcityPeer(d.self);if(Array.isArray(d.peers))d.peers=d.peers.map(wcNewcityPeer);}return d;}
function leave(){""")
    one(b"if(t)fetch('/api/miami/leave',",b"if(t)fetch(wcNewCity?'/api/wc-new-city/online/leave':'/api/miami/leave',")
    one(b'if(netBusy||!readyGeo)return;netBusy=true;onlineButton.disabled=true;',b'if(netBusy||!readyGeo||(wcNewCity&&!wcNewcityOnlineReady()))return;netBusy=true;onlineButton.disabled=true;')
    one("stat('Verbindung zur Miami-Lobby …');".encode(),"stat(wcNewCity?'Verbindung zur San-Velora-Lobby …':'Verbindung zur Miami-Lobby …');".encode())
    one(b'net=d.token;netCount=d.count;netAt=0;geoStart();',b"net=d.token;netCount=d.count;netAt=0;if(!geoStart()){leave();throw Error('Start-Gehweg wird noch geladen. Bitte erneut versuchen.');}")
    one(b"api('state',{token:net,lon,lat,heading:",b"api('state',{token:net,...(wcNewCity?{x:p.x,z:p.z}:{lon,lat}),heading:")
    one(b'heading:(p.a*180/Math.PI+360)%360,v:car?',b'heading:((p.a*180/Math.PI)%360+360)%360,v:car?')
    one(b"if(e===netEpoch&&err.status===403){leave();notice(",b"if(e===netEpoch&&(err.status===403||wcNewCity&&err.status===409)){leave();notice(")
    one(b'onlineButton.disabled=wcLocalWorld;wcGeoSaveController?.refresh();',b'onlineButton.disabled=wcLocalWorld&&!wcNewcityOnlineReady();wcGeoSaveController?.refresh();')
    one("onlineButton.textContent=wcLocalWorld?'ONLINE - Gesamtkarte noch nicht freigegeben':'ONLINE SPIELEN · MIAMI';".encode(),"onlineButton.textContent=wcNewCity?'ONLINE SPIELEN · SAN VELORA':wcLocalWorld?'ONLINE - Gesamtkarte noch nicht freigegeben':'ONLINE SPIELEN · MIAMI';".encode())
    one("attr.textContent=wcNewCity?'Neue Stadt · Parks · Freies Spiel':".encode(),"attr.textContent=wcNewCity?'San Velora · Parks · Online & Freies Spiel':".encode())
    # The new city's public Online button must never fall back to Classic.
    one(b"const geoLocal=['newcity','wurst'].includes(new URLSearchParams(location.search).get('world'));",b"const geoLocal=['newcity','wurst'].includes(new URLSearchParams(location.search).get('world')),geoNewCity=new URLSearchParams(location.search).get('world')==='newcity';")
    one(b'if(geoLocal&&source.disabled){const classic=',b"if(geoNewCity&&source.disabled){openPanel('ONLINE SPIELEN','online');el('p','',sheet,new URLSearchParams(location.search).get('offline')==='1'?'Online braucht Internet.':'Die Karte oder der Online-Server wird vorbereitet.');button(sheet,'cc-panelbtn','ZURUECK',closePanel);return;}if(geoLocal&&source.disabled){const classic=")
    one(b'onlineB.disabled=!a||(!geoLocal&&a.disabled);',b'onlineB.disabled=!a||((!geoLocal||geoNewCity)&&a.disabled);')
    # Retain the passenger camera and input interpolation for the new online world.
    one(b'if(wcLocalWorld||!activated||roomAt||!geoRide)return false;',b'if((wcLocalWorld&&!wcNewCity)||!activated||roomAt||!geoRide)return false;')
    for a,b in [(b'if(!wcLocalWorld)wcGeoResetRideLook();',b'if(!wcLocalWorld||wcNewCity)wcGeoResetRideLook();'),(b'if(!wcLocalWorld&&geoRide?.vehicleId',b'if((!wcLocalWorld||wcNewCity)&&geoRide?.vehicleId')]:
        if not source.count(a):raise RuntimeError('new-city rider anchor '+repr(a))
        source=source.replace(a,b)
    one(b'a=!wcLocalWorld&&geoRide?',b'a=(!wcLocalWorld||wcNewCity)&&geoRide?')
    one(b'k=!wcLocalWorld&&geoRide?',b'k=(!wcLocalWorld||wcNewCity)&&geoRide?')
    return source
