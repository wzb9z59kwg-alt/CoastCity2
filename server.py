"""One shared lobby; Python 3.10+, standard library only."""
import base64, json, math, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML=Path(__file__).with_name('index.html').read_bytes()
LOCK=threading.Lock(); PLAYERS={}; MAX_PLAYERS=8; TTL=60
WORLD=None; LEADER=None; NAV=None; CHAT=[]; CHAT_ID=0

def num(v,lo,hi,default=0):
    return max(lo,min(hi,v)) if type(v) is int or (type(v) is float and math.isfinite(v)) else default

def txt(v,n): return v[:n] if isinstance(v,str) else ''
def color(v): return [num(x,0,1,.5) for x in v] if isinstance(v,list) and len(v)==3 else [.18,.52,.78]
def car(d):
    if not isinstance(d,dict) or not txt(d.get('id'),29): return None
    return dict(id=txt(d['id'],29),x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),v=num(d.get('v'),-95,95),kind=int(num(d.get('kind'),0,1)),t=color(d.get('t')),damage=num(d.get('damage'),0,100),panels=[num(x,0,100) for x in d.get('panels',[])[:4]] if isinstance(d.get('panels'),list) and len(d['panels'])==4 else [0]*4,driver=int(num(d.get('driver'),0,8)))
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
    return dict(x=num(d.get('x'),-999,999),z=num(d.get('z'),-999,999),a=num(d.get('a'),-1e6,1e6)%(2*math.pi),region=int(num(d.get('region'),0,3)),visible=d.get('visible') is True,car=d.get('car') is True,kind=int(num(d.get('kind'),0,1)),color=color(d.get('color')),phase=num(d.get('phase'),-1e7,1e7),room=txt(d.get('room'),120),seat=d.get('seat') if d.get('seat') in ('driver','passenger','foot') else 'foot',carId=txt(d.get('carId'),29),hp=num(d.get('hp'),0,100,100),dead=d.get('dead') is True,weapon=int(num(d.get('weapon'),0,3)),meal=d.get('meal') is True,look=clean_look(d.get('look')),avatar=int(num(d.get('avatar'),0,5)),drive=car(d.get('drive')))
def tidy(now):
    global LEADER,WORLD,NAV
    for token,p in list(PLAYERS.items()):
        if now-p['seen']>TTL: del PLAYERS[token]
    if LEADER not in PLAYERS:
        LEADER=next((k for k,p in PLAYERS.items() if not p.get('agent')),None)
        if LEADER is None:
            WORLD=None; NAV=None; CHAT.clear()
            for k,q in list(PLAYERS.items()):
                if q.get('agent'): del PLAYERS[k]
        else: NAV=None

def process(action,d):
    global WORLD,LEADER,NAV,CHAT_ID
    now=time.monotonic()
    with LOCK:
        tidy(now)
        if action in ('join','dot/join','dot3d/join'):
            agent=action!='join'; legacy=action=='dot/join'
            if agent and (LEADER is None or WORLD is None or (legacy and NAV is None) or not PLAYERS[LEADER]['state']['visible']):return 409,{'error':'Zuerst muss ein Mensch im 3D-Spiel online sein.'}
            if len(PLAYERS)>=MAX_PLAYERS:return 409,{'error':'Die gemeinsame Welt ist voll (8/8).'}
            slot=next(i for i in range(1,9) if all(p['slot']!=i for p in PLAYERS.values()))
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
        if LEADER is None: return 409,{'error':'Kein aktiver menschlicher Spieler.'}
        if action!='state':return 404,{'error':'Unbekannte Aktion'}
        if now-p['last']<.06:return 429,{'error':'Zu viele Anfragen'}
        p['last']=p['seen']=now;p['state']=state(d.get('state'))
        if token==LEADER:
            w=d.get('world')
            if isinstance(w,dict):
                weather=w.get('weather');weather=weather if isinstance(weather,dict) else {}
                if isinstance(w.get('nav'),dict):NAV=clean_nav(w['nav'],p['state']['region'])
                WORLD={'region':p['state']['region'],'weather':{'time':num(weather.get('time'),0,1e10),'mode':int(num(weather.get('mode'),0,3,3))},'cars':[c for a in w.get('cars',[])[:160] if (c:=car(a))] if isinstance(w.get('cars'),list) else []}
        for e in (d.get('events',[])[:12] if isinstance(d.get('events'),list) else []):
            if not isinstance(e,dict):continue
            target=next((q for q in PLAYERS.values() if q['slot']==e.get('to') and q is not p),None)
            typ=e.get('type')
            if target is None or target.get('legacy') or typ not in ('claim','claimResult','release','hit','mealInvite','mealAccept'):continue
            if typ in ('claim','release') and target is not PLAYERS[LEADER]:continue
            if typ=='claimResult' and token!=LEADER:continue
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
        return 200,{'leader':PLAYERS[LEADER]['slot'],'players':[dict(q['state'],slot=q['slot'],agent=bool(q.get('agent'))) for k,q in PLAYERS.items() if k!=token],'world':WORLD,'events':events,'count':len(PLAYERS),'chatAck':p['chatSeq'],'chat':[m for m in CHAT if m['id']>since][:40]}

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

class Handler(BaseHTTPRequestHandler):
    def respond(self,status,body,mime='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers()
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
        if self.path.split('?')[0] in ('/','/index.html'):self.respond(200,HTML,'text/html; charset=utf-8')
        elif self.path.split('?')[0] in ('/dot','/dot/'):self.respond(200,HTML,'text/html; charset=utf-8')
        elif self.path.split('?')[0] in ('/dot-map','/dot-map/'):self.respond(200,DOT_HTML,'text/html; charset=utf-8')
        elif self.path=='/health':self.respond(200,{'ok':True,'version':'7.0'})
        else:self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        if not self.allowed():return
        if self.path not in ('/api/join','/api/state','/api/leave','/api/dot/join','/api/dot/step','/api/dot3d/join'):return self.respond(404,{'error':'Nicht gefunden.'})
        try:
            n=int(self.headers.get('Content-Length','0'));self.connection.settimeout(8)
            if not 0<n<=131072:raise ValueError()
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError()
        except (ValueError,OSError):return self.respond(400,{'error':'Ungültige Anfrage.'})
        status,body=process(self.path[5:],d);self.respond(status,body)
    def log_message(self,*args):pass
if __name__=='__main__':
    port=int(os.environ.get('PORT','8080'));print(f'COAST CITY OneWorld: port {port}',flush=True);ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'),port),Handler).serve_forever()
