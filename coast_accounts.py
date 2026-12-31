"""Coast City account service. All money is fictional."""
import os, re, secrets, hashlib, hmac, sqlite3, threading, time, unicodedata
from contextlib import contextmanager
LOCK=threading.RLock()
DB=os.environ.get('COAST_ACCOUNT_DB','/tmp/coast_accounts_v1.sqlite3')
SESSIONS={}
ATTEMPTS={}
ADMINS={}
NAME=re.compile(r'^[a-zA-Z0-9_-]{3,20}$')
def init():
    with sqlite3.connect(DB) as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt TEXT NOT NULL, password TEXT NOT NULL, coins INTEGER NOT NULL DEFAULT 10000, banned INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS payments(sender TEXT, request_id TEXT, recipient TEXT, amount INTEGER, stamp INTEGER, PRIMARY KEY(sender,request_id));
        CREATE TABLE IF NOT EXISTS garage(name TEXT, vehicle TEXT, PRIMARY KEY(name,vehicle));""")
@contextmanager
def db():
    c=sqlite3.connect(DB,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()
def digest(p,s):
    return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),240000).hex()
def session(d,c):
    token=d.get('account_token')
    r=SESSIONS.get(token) if isinstance(token,str) else None
    if not r or r[1]<time.time():return None
    user=c.execute('SELECT name,coins,banned FROM users WHERE name=?',(r[0],)).fetchone()
    return user if user and not user['banned'] else None
def profile(c,u):
    vehicles=[r[0] for r in c.execute('SELECT vehicle FROM garage WHERE name=?',(u['name'],))]
    return {'name':u['name'],'coins':u['coins'],'vehicles':vehicles,'admin':any(v[0]==u['name'] and v[1]>time.time() for v in ADMINS.values())}
def admin(d):
    k=os.environ.get('COAST_ADMIN_KEY','')
    supplied=d.get('admin_key')
    return len(k)>=24 and isinstance(supplied,str) and hmac.compare_digest(supplied.encode(),k.encode())
def account_name(d):
    name=d.get('name','')
    return name.lower() if isinstance(name,str) and NAME.fullmatch(name) else None
def allow_attempt(key,limit=8,period=300):
    now=time.time()
    if len(ATTEMPTS)>10000:
        for k,v in list(ATTEMPTS.items()):
            if now-v[0]>period:ATTEMPTS.pop(k,None)
        if len(ATTEMPTS)>10000:return False
    start,n=ATTEMPTS.get(key,(now,0))
    if now-start>period:start,n=now,0
    if n>=limit:return False
    ATTEMPTS[key]=(start,n+1)
    return True
def valid_new_password(p):
    return (isinstance(p,str) and 8<=len(p)<=128
            and any(unicodedata.category(c)=='Lu' for c in p)
            and any(unicodedata.category(c)=='Ll' for c in p)
            and any(unicodedata.category(c)[0] in ('P','S') for c in p))
def process(action,d,ip):
    with LOCK,db() as c:
        if action in ('register','login'):
            name=account_name(d);pw=d.get('password')
            if not name or not isinstance(pw,str) or not 8<=len(pw)<=128:return 400,{'error':'Spitzname: 3–20 Zeichen (A–Z, 0–9, _ oder -). Passwort: 8–128 Zeichen.'}
            if action=='register' and not valid_new_password(pw):
                return 400,{'error':'Passwort: mindestens 8 Zeichen, ein Großbuchstabe, ein Kleinbuchstabe und ein Sonderzeichen.'}
            if not allow_attempt(('auth',ip),30) or not allow_attempt(('name',name)):return 429,{'error':'Zu viele Anmeldeversuche.'}
            u=c.execute('SELECT * FROM users WHERE name=?',(name,)).fetchone()
            if action=='register':
                if u:return 409,{'error':'Spitzname bereits vergeben.'}
                salt=secrets.token_hex(16)
                c.execute('INSERT INTO users(name,salt,password) VALUES(?,?,?)',(name,salt,digest(pw,salt)))
                u=c.execute('SELECT * FROM users WHERE name=?',(name,)).fetchone()
            elif not u or not hmac.compare_digest(digest(pw,u['salt']),u['password']):return 403,{'error':'Anmeldung fehlgeschlagen.'}
            if u['banned']:return 403,{'error':'Dieses Konto wurde gesperrt.'}
            token=secrets.token_urlsafe(32)
            for k,v in list(SESSIONS.items()):
                if v[1]<time.time():SESSIONS.pop(k,None)
            SESSIONS[token]=(name,time.time()+86400*7)
            return 200,{'account_token':token,**profile(c,u)}
        if action=='admin':
            if not allow_attempt(('admin',ip),10):return 429,{'error':'Zu viele Versuche.'}
            cmd=d.get('cmd'); token=d.get('account_token'); u=session(d,c)
            if not u:return 403,{'error':'Bitte anmelden.'}
            now=time.time()
            for k,v in list(ADMINS.items()):
                if v[1]<=now or k not in SESSIONS:ADMINS.pop(k,None)
            code=os.environ.get('COAST_ADMIN_CODE') or os.environ.get('COAST_ADMIN_KEY',''); given=d.get('admin_key')
            good=bool(code) and isinstance(given,str) and hmac.compare_digest(code,given)
            if cmd=='claim':
                if not good:return 403,{'error':'Admin-Code falsch.'}
                if token not in ADMINS and len(ADMINS)>=2:return 409,{'error':'Beide Adminplätze sind belegt.'}
                ADMINS[token]=(u['name'],now+3600)
                return 200,{'ok':True,**profile(c,u)}
            if cmd=='release':
                ADMINS.pop(token,None)
                return 200,{'ok':True,**profile(c,u)}
            if token not in ADMINS or not good:return 403,{'error':'Admin-Anmeldung und Code erforderlich.'}
            ADMINS[token]=(u['name'],now+3600)
            if cmd=='grant':
                n=d.get('amount')
                if type(n)!=int or not 1<=n<=1000000000:return 400,{'error':'Betrag 1 bis 1 Milliarde C$.'}
                c.execute('UPDATE users SET coins=MIN(coins+?,1000000000000) WHERE name=?',(n,u['name']))
                return 200,profile(c,c.execute('SELECT * FROM users WHERE name=?',(u['name'],)).fetchone())
            if cmd=='tank':return 200,{'ok':True,'vehicle':'tank'}
            if cmd=='list':
                return 200,{'users':[dict(r) for r in c.execute('SELECT name,coins,banned FROM users ORDER BY name LIMIT 500')]}
            name=account_name(d)
            if not name:return 400,{'error':'Ungültiger Name.'}
            if cmd in ('ban','unban'):
                if not c.execute('UPDATE users SET banned=? WHERE name=?',(int(cmd=='ban'),name)).rowcount:return 404,{'error':'Konto nicht gefunden.'}
                if cmd=='ban':
                    for k,v in list(SESSIONS.items()):
                        if v[0]==name:SESSIONS.pop(k,None)
                return 200,{'ok':True}
            return 400,{'error':'Unbekannte Adminaktion.'}
        u=session(d,c)
        if not u:return 403,{'error':'Bitte anmelden. Gesperrte Konten haben keinen Zugriff.'}
        if action=='profile':return 200,profile(c,u)
        if action=='logout':
            SESSIONS.pop(d['account_token'],None)
            ADMINS.pop(d['account_token'],None)
            return 200,{'ok':True}
        if action=='pay':
            to=d.get('to','');to=to.lower() if isinstance(to,str) else ''
            n=d.get('amount');rid=d.get('request_id')
            if not NAME.fullmatch(to) or to==u['name'] or type(n)!=int or not 1<=n<=100000 or not isinstance(rid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,80}',rid):return 400,{'error':'Ungültige Überweisung.'}
            prior=c.execute('SELECT recipient,amount FROM payments WHERE sender=? AND request_id=?',(u['name'],rid)).fetchone()
            if prior:return (200,profile(c,u)) if prior['recipient']==to and prior['amount']==n else (409,{'error':'Doppelte Transaktions-ID.'})
            target=c.execute('SELECT * FROM users WHERE name=? AND banned=0',(to,)).fetchone()
            if not target:return 404,{'error':'Empfänger nicht verfügbar.'}
            if u['coins']<n:return 409,{'error':'Nicht genügend Coast-Dollar.'}
            c.execute('UPDATE users SET coins=coins-? WHERE name=?',(n,u['name']))
            c.execute('UPDATE users SET coins=coins+? WHERE name=?',(n,to))
            c.execute('INSERT INTO payments VALUES(?,?,?,?,?)',(u['name'],rid,to,n,int(time.time())))
            return 200,profile(c,c.execute('SELECT * FROM users WHERE name=?',(u['name'],)).fetchone())
        if action=='buy':
            item=d.get('vehicle')
            prices={'flyer':10000,'lambo':10000,'bolide':100000}
            if not isinstance(item,str) or item not in prices:return 400,{'error':'Fahrzeug unbekannt.'}
            if not c.execute('SELECT 1 FROM garage WHERE name=? AND vehicle=?',(u['name'],item)).fetchone():
                if u['coins']<prices[item]:return 409,{'error':'Nicht genügend Coast-Dollar.'}
                c.execute('UPDATE users SET coins=coins-? WHERE name=?',(prices[item],u['name']))
                c.execute('INSERT INTO garage VALUES(?,?)',(u['name'],item))
            return 200,profile(c,c.execute('SELECT * FROM users WHERE name=?',(u['name'],)).fetchone())
        return 404,{'error':'Unbekannte Aktion.'}
def identity(token):
    with LOCK,db() as c:
        u=session({'account_token':token},c)
        return u['name'] if u else None
init()
