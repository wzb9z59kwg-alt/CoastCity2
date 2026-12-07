"""One shared lobby; Python 3.10+, standard library only."""
import base64, gzip, hashlib, json, math, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML=Path(__file__).with_name('peaceful.html').read_bytes()
# The sole supported edition is peaceful. The checked-in HTML is already compiled.
PEACEFUL_HTML=HTML
PEACEFUL_GZIP=gzip.compress(PEACEFUL_HTML,compresslevel=6,mtime=0)
PEACEFUL_ETAG='"'+hashlib.sha256(PEACEFUL_HTML).hexdigest()+'"'
PEACEFUL_GZIP_ETAG='"'+hashlib.sha256(PEACEFUL_GZIP).hexdigest()+'"'
HTML,HTML_GZIP,HTML_ETAG,HTML_GZIP_ETAG=PEACEFUL_HTML,PEACEFUL_GZIP,PEACEFUL_ETAG,PEACEFUL_GZIP_ETAG

LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=30; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0
ISLAND_WORLDS={}
def island_leader(region):
    return next((k for k,p in PLAYERS.items() if not p.get('agent') and p['state']['region']==region),None)

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(airY=num(d.get('airY'),0,100),airPitch=num(d.get('airPitch'),-100,100),airRoll=num(d.get('airRoll'),-100,100),id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,MAX_PLAYERS)))
LOOK_LIMITS={'skin':5,'hair':6,'shirt':8,'pants':5}
LOOK_OPTIONS={'haircut':('short','long','curl','bun','bald'),'wear':('tee','hoodie','jacket','coat'),'cap':('0','1'),'glasses':('0','1'),'pack':('0','1'),'shorts':('0','1'),'build':('0.88','1','1.14')}
LOOK_DEFAULT={'skin':2,'hair':0,'shirt':0,'pants':0,'haircut':'short','wear':'tee','cap':'0','glasses':'0','pack':'0','shorts':'0','build':'1'}
def clean_look(d):
    if not isinstance(d,dict):return None
    out=LOOK_DEFAULT.copy()
    for k,n in LOOK_LIMITS.items():
        v=d.get(k)
        if type(v) is int and 0<=v<n:out[k]=v
    for k,options in LOOK_OPTIONS.items():
        v=d.get(k)
        if isinstance(v,str) and v in options:out[k]=v
    return out
def state(d):
    d=d if isinstance(d,dict) else {}
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),seatIndex=int(num(d.get('seatIndex'),-1,3,-1)),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=0,meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear(); ISLAND_WORLDS.clear(); DAMAGE_WORLDS.clear(); SEAT_BOOK.clear(); NPC_WORLDS.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None


DAMAGE_WORLDS={}
def sync_damage(token,p,region,d,now):
    world=DAMAGE_WORLDS.setdefault(region,{'rev':0,'objects':{},'hits':{}})
    objects=world['objects'];hits=world['hits']
    for k,v in list(hits.items()):
        if now-v['at']>12:del hits[k]
    incoming=d.get('damage')
    for item in incoming[:48] if isinstance(incoming,list) else []:
        if not isinstance(item,dict):continue
        key=txt(item.get('id'),60);gen=int(num(item.get('g'),1,1000000000));claim=item.get('claim') is True
        if not key or not gen:continue
        kind=key[0];old=objects.get(key)
        if kind in ('g','h'):continue
        row={'id':key,'g':gen,'owner':p['slot'],'at':now}
        if kind in ('p','s'):
            if not key[1:].isdigit() or int(key[1:])>100000:continue
            if old and old['token']==token and gen<old['g']:continue
            if not claim and (not old or old['token']!=token or old['g']!=gen):continue
            if kind=='p':
                v=item.get('values')
                if not isinstance(v,list) or len(v)!=12:continue
                row.update(values=[num(x,-1000,1000) for x in v],moving=item.get('moving') is True,knocked=item.get('knocked') is True)
            else:
                if old:continue
                row.update(fallA=num(item.get('fallA'),-100,100))
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='e' and claim:
            cid=txt(item.get('carId'),29);phase=int(num(item.get('phase'),1,2))
            if not cid or key!='e'+cid or old and old['phase']>=phase:continue
            row.update(carId=cid,phase=phase,x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000),a=num(item.get('a'),-100,100),wet=item.get('wet') is True,launched=item.get('launched') is True,panels=[num(v,0,100) for v in item['panels']] if isinstance(item.get('panels'),list) and len(item['panels'])==4 else [65,35,30,30],flight={k:num(item['flight'].get(k),-1000 if k in ('x','z') else -20,1000 if k in ('x','z') else 20) for k in ('x','z','a','vx','vz','vy','spin','roll','pitch')} if isinstance(item.get('flight'),dict) else None)
            if len(objects)>=5000 and not old:continue
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='h' and claim:
            if old or len(objects)>=5000:continue
            cid=txt(item.get('carId'),29);prop=int(num(item.get('prop'),-1,100000,-1))
            if not cid and prop<0:continue
            row.update(carId=cid,prop=prop,u=num(item.get('u'),-3,3),v=num(item.get('v'),-3,3),y=num(item.get('y'),-1,4),tire=int(num(item.get('tire'),-1,3,-1)),glass=int(num(item.get('glass'),-1,3,-1)))
            world['rev']+=1;row.update(rev=world['rev'],token=token);objects[key]=row
        elif kind=='g' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            row.update(x=num(item.get('x'),-1000,1000),z=num(item.get('z'),-1000,1000));world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
        elif kind=='c' and claim:
            hitkey=(token,gen)
            if hitkey in hits:continue
            target=int(num(item.get('target'),1,MAX_PLAYERS));cid=txt(item.get('carId'),29)
            if not cid or not any(q['slot']==target and q['state']['region']==region for q in PLAYERS.values()):continue
            row.update(target=target,carId=cid,amount=num(item.get('amount'),0,100),zone=int(num(item.get('zone'),0,3)))
            world['rev']+=1;row['rev']=world['rev'];hits[hitkey]=row
    cursor=int(num(d.get('damageCursor'),0,world['rev']))
    changes=sorted((v for v in [*objects.values(),*hits.values()] if v['rev']>cursor),key=lambda v:v['rev'])[:100]
    out=[dict({k:x for k,x in v.items() if k not in ('token','at')},age=max(0,now-v['at'])) for v in changes]
    return out, changes[-1]['rev'] if changes else world['rev']


SEAT_BOOK={}
def latest_player(p):
    return p.get('motion',p['state']) if p.get('motionAt',0)>=p['last'] else p['state']
def seat_cleanup(now):
    for key,res in list(SEAT_BOOK.items()):
        token,region,cid,idx=res['token'],key[0],key[1],key[2]
        p=PLAYERS.get(token)
        if p is None:
            del SEAT_BOOK[key];continue
        s=latest_player(p)
        if s['region']==region and s['seat']=='passenger' and s['carId']==cid and s.get('seatIndex')==idx and not s['dead']:
            res['until']=now+5
        elif now>res['until']:
            del SEAT_BOOK[key]
def seat_request(token,p,d,now):
    seat_cleanup(now)
    cid=txt(d.get('carId'),29);region=int(num(d.get('region'),0,3))
    if d.get('op')=='leave':
        for k,r in list(SEAT_BOOK.items()):
            if r['token']==token and k[:2]==(region,cid):del SEAT_BOOK[k]
        return 200,{'ok':True}
    if not cid or d.get('op')!='board':return 400,{'error':'Ungültiger Sitzplatz.'}
    s=latest_player(p)
    if s['region']!=region or s['dead'] or s['room'] or s['seat']!='foot':return 409,{'error':'Du musst neben dem Auto stehen.'}
    driver=next((v for k,q in PLAYERS.items() if k!=token and (v:=latest_player(q))['region']==region and v['visible'] and not v['dead'] and v['seat']=='driver' and v['carId']==cid),None)
    if driver is None:return 409,{'error':'Fahrer nicht verfügbar.'}
    pose=driver['drive'] or driver
    if math.hypot(s['x']-pose['x'],s['z']-pose['z'])>9 or abs(pose.get('v',0))>4 or pose.get('airY',0)>.7:return 409,{'error':'Das Auto muss in deiner Nähe stehen.'}
    for k,r in list(SEAT_BOOK.items()):
        if r['token']==token:
            if k[:2]==(region,cid):return 200,{'seatIndex':k[2]}
            del SEAT_BOOK[k]
    taken={k[2] for k in SEAT_BOOK if k[:2]==(region,cid)}
    for q in PLAYERS.values():
        v=latest_player(q)
        if v['region']==region and v['seat']=='passenger' and v['carId']==cid and not v['dead']:taken.add(v.get('seatIndex',-1))
    idx=next((i for i in (1,2,3) if i not in taken),None)
    if idx is None:return 409,{'error':'Auto voll (4/4).'}
    SEAT_BOOK[(region,cid,idx)]={'token':token,'until':now+5}
    return 200,{'seatIndex':idx}


NPC_WORLDS={}
def sync_npcs(token,p,region,d,now):
    w=NPC_WORLDS.setdefault(region,{'rev':0,'rows':{},'shots':[],'seq':0})
    rows=w['rows'];host=island_leader(region)
    incoming=d.get('npcRows')
    if token==host and isinstance(incoming,list):
        nxt={}
        for r in incoming[:140]:
            if not isinstance(r,list) or len(r)!=16:continue
            key=txt(r[0],40)
            if not key:continue
            h=num(r[5],0,100)
            if key in rows:h=min(h,rows[key][5])
            nxt[key]=[key,num(r[1],-1000,1000),num(r[2],-1000,1000),num(r[3],-100,100),int(num(r[4],0,100)),h,int(num(r[6],0,100)),num(r[7],-100,100),num(r[8],0,1),num(r[9],-2,2),num(r[10],0,20),int(num(r[11],0,10000)),num(r[12],0,1000),-1 if r[13]==-1 else 1,num(r[14],-100,100),int(h<=0)]
        w['rows']=rows=nxt;w['rev']+=1
    ev=[] # Peaceful edition: reject NPC hit and shot events, including old clients.
    for e in ev[:32] if isinstance(ev,list) else []:
        if not isinstance(e,list) or len(e)!=4 or type(e[0]) is not int or e[0]<=p.get('npcSeq',0):continue
        p['npcSeq']=e[0]
        if e[1]=='hit' and token!=host:
            key=txt(e[2],40);r=rows.get(key);s=p.get('motion',p['state'])
            if r is not None and math.hypot(s['x']-r[1],s['z']-r[2])<70:
                r[5]=max(0,r[5]-num(e[3],0,25));r[15]=int(r[5]<=0);w['rev']+=1
        elif e[1]=='shot':
            s=p.get('motion',p['state']);x=num(e[2],-1000,1000);z=num(e[3],-1000,1000)
            if math.hypot(s['x']-x,s['z']-z)<8:
                w['seq']+=1;w['shots'].append([w['seq'],p['slot'],x,z,now])
    w['shots']=[v for v in w['shots'][-100:] if now-v[4]<3]
    return {'npcRev':w['rev'],'npcRows':list(rows.values()) if d.get('npcKnown')!=w['rev'] else None,'npcShots':[v[:4] for v in w['shots'] if v[0]>num(d.get('npcShotAt'),0,1e12)]}

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':f'Die gemeinsame Welt ist voll ({MAX_PLAYERS}/{MAX_PLAYERS}).'}
            slot=next(i for i in range(1,MAX_PLAYERS+1) if all(p['slot']!=i for p in PLAYERS.values()))
            token=secrets.token_urlsafe(32);PLAYERS[token]={'slot':slot,'seen':now,'state':state({}),'events':[],'last':0,'agent':agent,'legacy':legacy,'follow':False,'stepAt':now,'chatSeq':0,'chatAt':-1e9}
            if LEADER is None:LEADER=token
            if legacy: dot_spawn(PLAYERS[token])
            return 200,{'token':token,'slot':slot,'leader':PLAYERS[LEADER]['slot']}
        token=d.get('token');p=PLAYERS.get(token) if isinstance(token,str) else None
        if p is None:return 403,{'error':'Sitzung beendet. Erneut Online spielen drücken.'}
        if action=='leave':del PLAYERS[token];tidy(now);return 200,{'ok':True}
        if action=='dot/step':
            if not p.get('legacy'):return 403,{'error':'Nur Dot-Client'}
            if now-p['last']<.18:return 429,{'error':'Bitte langsamer.'}
            p['last']=p['seen']=now
            return 200,dot_step(p,d,now)
        if p.get('legacy'):return 403,{'error':'Dot verwendet die Agentensteuerung.'}
        if action=='seat':return seat_request(token,p,d,now)
        if action=='motion':
            if now-p.get('motionAt',0)<.035:return 429,{'error':'Zu viele Bewegungsanfragen'}
            p['motionAt']=p['seen']=now;p['motion']=state(d.get('state'))
            region=p['motion']['region']; peers=[]
            for k,q in PLAYERS.items():
                if k==token:continue
                stamp=q.get('motionAt',0);s=q.get('motion') if stamp>=q['last'] else q['state']
                if s is None:s=q['state'];stamp=q['last']
                if s['region']!=region:continue
                peers.append(dict(slot=q['slot'],netAt=max(stamp,q['last']),x=s['x'],z=s['z'],a=s['a'],region=s['region'],room=s['room'],seat=s['seat'],drive=s['drive']))
            damage,cursor=sync_damage(token,p,region,d,now)
            return 200,{'players':peers,'damage':damage,'damageCursor':cursor,**sync_npcs(token,p,region,d,now)}
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        region=p['state']['region']
        regional_leader=island_leader(region)
        # Agents initially meet the lobby host; human players stay on their own island.
        if regional_leader is None and p.get('agent'):
            regional_leader=LEADER
            region=PLAYERS[LEADER]['state']['region']
        if regional_leader is None: regional_leader=LEADER
        if token==regional_leader:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                world={'region':region,'netAt':now,'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
                ISLAND_WORLDS[region]=(token,world)
                if token==LEADER:
                    if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],region)
                    WORLD=world
        cached=ISLAND_WORLDS.get(region)
        regional_world=cached[1] if cached and cached[0]==regional_leader else None
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','mealInvite','mealAccept'):continue
            if target['state']['region']!=p['state']['region']:continue
            if typ in ('claim','release') and target is not PLAYERS[regional_leader]:continue
            if typ=='claimResult' and token!=regional_leader:continue
            event={'type':typ,'from':p['slot'],'id':txt(e.get('id'),29),'ok':e.get('ok') is True,'kind':e.get('kind') if e.get('kind') in ('shot','punch') else '', 'seq':int(num(e.get('seq'),0,1e9))}
            if len(target['events'])<80:target['events'].append(event)
        # At-least-once delivery with per-session duplicate suppression.
        msg=d.get('chat')
        if isinstance(msg,dict):
            seq=msg.get('seq'); body=' '.join(txt(msg.get('text'),400).split())
            if type(seq) is int and p['chatSeq']<seq<=1000000000 and body and now-p['chatAt']>=.5:
                p['chatSeq']=seq;p['chatAt']=now;CHAT_ID+=1
                CHAT.append({'id':CHAT_ID,'slot':p['slot'],'agent':bool(p['agent']),'text':body})
                del CHAT[:-80]
        since=int(num(d.get('chatSince'),0,1000000000))
        events=p['events'];p['events']=[]
        return 200,{'leader':PLAYERS[regional_leader]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent')),netAt=q['last']) for k,q in PLAYERS.items() if k!=token],'world':({k:v for k,v in regional_world.items() if k!='cars'} if regional_world and d.get('knownWorld')==regional_world.get('netAt') else regional_world),'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

DOT_HTML=Path(__file__).with_name('dot.html').read_bytes()

def clean_nav(n,region):
    def rows(key,size,limit):
        a=n.get(key,[])
        return [[num(v,-1000,1000) for v in x] for x in a[:limit] if isinstance(x,list) and len(x)==size] if isinstance(a,list) else []
    return {'region':region,'blocks':rows('blocks',5,1800),'roads':rows('roads',4,1800)}

def dot_clear(x,z):
    if not NAV or not WORLD or NAV['region']!=WORLD['region'] or not (-360<x<174 and abs(z)<360):return False
    obstacles=NAV['blocks']+[[c['x'],c['z'],2.3,4.7,c['a']] for c in WORLD['cars']]
    for X,Z,w,d,a in obstacles:
        dx=x-X;dz=z-Z;u=math.cos(a)*dx-math.sin(a)*dz;v=math.sin(a)*dx+math.cos(a)*dz
        if math.hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))<.4:return False
    return True

def dot_spawn(p):
    leader=PLAYERS.get(LEADER,{}).get('state',{})
    if not leader.get('visible') or leader.get('room') or not WORLD or not NAV or NAV['region']!=WORLD['region']:return False
    x,z=leader['x'],leader['z']
    for r in (3,5,8,12,20,35):
        for i in range(24):
            a=i*math.tau/24;X=x+math.sin(a)*r;Z=z+math.cos(a)*r
            if dot_clear(X,Z):
                p['state']=state({'x':X,'z':Z,'a':leader['a'],'region':leader['region'],'visible':True,'hp':100,'color':[.65,.3,.9]});return True
    return False

def dot_step(p,d,now):
    dt=min(.65,max(0,now-p['stepAt']));p['stepAt']=now
    q=p['state'];host=PLAYERS.get(LEADER,{}).get('state',{});cmd=d.get('cmd','idle');message='Bereit'
    if cmd=='follow':p['follow']=True
    elif cmd in ('stop','north','south','east','west'):p['follow']=False
    if not WORLD or not NAV or NAV['region']!=WORLD['region']:
        q['visible']=False;message='Warte auf die Spielwelt.'
    else:
        if not q['visible'] or q['region']!=WORLD['region']:
            if not dot_spawn(p):message='Warte auf einen Mitspieler im Freien.'
            q=p['state']
        if q['visible']:
            dx,dz={'north':(0,1),'south':(0,-1),'east':(1,0),'west':(-1,0)}.get(cmd,(0,0))
            if p['follow'] and host.get('visible') and not host.get('room') and host.get('region')==q['region']:
                dx=host['x']-q['x'];dz=host['z']-q['z']
                if math.hypot(dx,dz)<4:dx=dz=0;message='Beim Mitspieler.'
            elif p['follow']:message='Warte auf deinen Mitspieler im Freien.'
            length=math.hypot(dx,dz)
            if length>0:
                a=math.atan2(dx,dz);step=min(3.2*dt,length);moved=0
                for _ in range(max(1,math.ceil(step/.25))):
                    ds=step/max(1,math.ceil(step/.25));found=False
                    for da in ([0,.65,-.65,1.3,-1.3] if p['follow'] else [0]):
                        b=a+da;X=q['x']+math.sin(b)*ds;Z=q['z']+math.cos(b)*ds
                        if dot_clear(X,Z):q['x']=X;q['z']=Z;q['a']=b;moved+=ds;found=True;break
                    if not found:break
                q['phase']=(q['phase']+moved*3.1)%math.tau
                message='Unterwegs' if moved else 'Hindernis – andere Richtung wählen.'
    return {'self':dict(q,slot=p['slot']),'players':[dict(a['state'],slot=a['slot'],agent=bool(a.get('agent'))) for a in PLAYERS.values() if a is not p], 'follow':p['follow'],'message':message,'roads':NAV['roads'] if NAV else [],'region':WORLD['region'] if WORLD else None,'weather':WORLD['weather'] if WORLD else None}

class LobbyServer(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def game_html(self, peaceful=True):
        # Precompressed once at process start; API responses remain uncached.
        accepted={}
        for value in self.headers.get('Accept-Encoding','').lower().split(','):
            parts=value.strip().split(';'); coding=parts[0].strip(); q=1.0
            for param in parts[1:]:
                key,sep,val=param.strip().partition('=')
                if sep and key.strip()=='q':
                    try:q=float(val.strip())
                    except ValueError:q=0.0
            accepted[coding]=q
        zipped=accepted.get('gzip',accepted.get('*',0))>0
        body,etag=(PEACEFUL_GZIP,PEACEFUL_GZIP_ETAG) if zipped else (PEACEFUL_HTML,PEACEFUL_ETAG)
        validators=[v.strip().removeprefix('W/') for v in self.headers.get('If-None-Match','').split(',')]
        unchanged=etag in validators or '*' in validators
        self.send_response(304 if unchanged else 200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path.split('?')[0] in ('/dot','/dot/'):self.send_header('X-Robots-Tag','noindex')
        if zipped:self.send_header('Content-Encoding','gzip')
        if not unchanged:self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if not unchanged:
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        zipped=mime.startswith('application/json') and len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding','').lower()
        if zipped:body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
        if zipped:self.send_header('Content-Encoding','gzip');self.send_header('Vary','Accept-Encoding')
        if self.path.split('?')[0] in ('/dot','/dot/','/dot-map','/dot-map/','/health'):self.send_header('X-Robots-Tag','noindex')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def allowed(self):
        pw=os.environ.get('LOBBY_PASSWORD','')
        if not pw or self.path=='/health':return True
        try:given=base64.b64decode(self.headers.get('Authorization','').split(' ',1)[1],validate=True).split(b':',1)[1]
        except (IndexError,ValueError):given=b''
        if secrets.compare_digest(given,pw.encode()):return True
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Coast City", charset="UTF-8"');self.send_header('Content-Length','0');self.end_headers();return False
    def do_GET(self):
        if not self.allowed():return
        path=self.path.split('?')[0]
        if path=='/robots.txt':return self.respond(200,"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: https://coast-city.onrender.com/sitemap.xml\n".encode('utf-8'),'text/plain; charset=utf-8')
        if path=='/sitemap.xml':return self.respond(200,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\"><url><loc>https://coast-city.onrender.com/</loc></url><url><loc>https://coast-city.onrender.com/spielinfo</loc></url></urlset>\n".encode('utf-8'),'application/xml; charset=utf-8')
        if path in ('/spielinfo','/spielinfo/'):return self.respond(200,"<!doctype html>\n<html lang=\"de\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Über Coast City OneWorld – 3D-Browserspiel</title><meta name=\"description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta name=\"robots\" content=\"index,follow,max-snippet:-1\"><link rel=\"canonical\" href=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"Über Coast City OneWorld – 3D-Browserspiel\"><meta property=\"og:description\" content=\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\"><meta property=\"og:url\" content=\"https://coast-city.onrender.com/spielinfo\"><meta property=\"og:site_name\" content=\"Coast City OneWorld\"><meta name=\"twitter:card\" content=\"summary\">\n<style>\n*{box-sizing:border-box}body{margin:0;background:#101b27;color:#edf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:800px;margin:auto;padding:36px 22px 60px}header{border-bottom:1px solid #53677a;padding-bottom:24px}h1{font-size:clamp(34px,7vw,64px);line-height:1.1;margin:8px 0 16px}h2{font-size:23px;margin-top:30px}a{color:#a8defa}.play{display:inline-block;background:#a5e6ca;color:#10271f;border-radius:10px;padding:12px 20px;text-decoration:none;font-weight:700}small,footer{color:#aabfce}footer{margin-top:32px;border-top:1px solid #53677a;padding-top:16px}li{margin:6px 0}\n</style>\n<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"VideoGame\",\"name\":\"Coast City OneWorld\",\"alternateName\":\"Coast City – OneWorld\",\"url\":\"https://coast-city.onrender.com/\",\"description\":\"Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.\",\"genre\":[\"Open World\",\"Action\",\"Driving\"],\"gamePlatform\":\"Web browser\",\"inLanguage\":\"de\",\"isAccessibleForFree\":true,\"applicationCategory\":\"GameApplication\",\"operatingSystem\":\"Web browser\",\"offers\":{\"@type\":\"Offer\",\"price\":\"0\",\"priceCurrency\":\"EUR\",\"url\":\"https://coast-city.onrender.com/\"}}</script>\n</head><body><main><header><small>Eigenständiges Browser-Spiel · In Entwicklung</small><h1>Coast City OneWorld</h1><p>Coast City OneWorld ist ein eigenständiges 3D-Open-World-Browserspiel mit Autos, Missionen, Charaktereditor, Multiplayer für bis zu 30 Spieler und Dot-Koop. Direkt im Browser spielen.</p><a class=\"play\" href=\"/\">Kostenlos spielen</a></header>\n<section><h2>Was ist Coast City OneWorld?</h2><p>Coast City OneWorld ist ein selbst entwickeltes, von urbanen Open-World-Spielen inspiriertes 3D-Spiel. Die fiktive Welt bietet Straßen, Wohnviertel, ein Stadtzentrum, Küstenbereiche und weitere Regionen. Spieler können die Umgebung erkunden, Fahrzeuge fahren, Aufgaben erledigen und ihre Figur gestalten.</p></section>\n<section><h2>Spielfunktionen</h2><ul><li>Freies Spiel, Story und Missionen.</li><li>Autos, Rennen und dynamisches Wetter mit Tag-Nacht-Wechsel.</li><li>Charaktereditor, Gebäude und Innenräume sowie Freizeitaktivitäten.</li><li>Mehrere Kameraperspektiven und Touch-Steuerung.</li><li>Eine gemeinsame Online-Lobby für bis zu 30 Spieler mit Live-Chat und einem Dot-Koop-Modus.</li></ul></section>\n<section><h2>So spielst du</h2><p>Öffne die <a href=\"/\">Spielseite</a> in einem Browser mit WebGL-Unterstützung. Wähle freies Spiel, Story oder Multiplayer. Auf Mobilgeräten ist das Querformat empfehlenswert. Die Leistung hängt vom Gerät ab.</p></section>\n<section><h2>Entwicklungsstand</h2><p>Das Projekt wird laufend weiterentwickelt. Version 7.4 ergänzt umfahrbare Ampeln und lokale Störungen der Verkehrssteuerung. Einige Funktionen und Effekte sind noch experimentell.</p></section>\n<footer>Coast City OneWorld ist ein unabhängiges Spiel und steht in keiner Verbindung zu Rockstar Games oder DC Comics. Es ist nicht die gleichnamige Stadt aus dem DC-Universum. <a href=\"/\">Zur Spielseite</a>.</footer></main></body></html>".encode('utf-8'),'text/html; charset=utf-8')
        if path in ('/peaceful','/peaceful/'):self.game_html(peaceful=True)
        elif path in ('/','/index.html','/dot','/dot/'):self.game_html(peaceful=True)
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif path=='/health':self.respond(200,{'ok':True,'version':'10.4','edition':'peaceful','maxPlayers':MAX_PLAYERS,'htmlBytes':len(PEACEFUL_HTML),'gzipBytes':len(PEACEFUL_GZIP)})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/motion','/api/seat','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);LobbyServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
