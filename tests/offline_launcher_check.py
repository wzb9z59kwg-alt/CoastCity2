"""Loopback-only smoke check of the actual offline Python entry point."""
from pathlib import Path
import tempfile,subprocess,sys,os,urllib.request
from urllib.error import HTTPError
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
    p=subprocess.Popen([sys.executable,'-u',str(root/'offline/start_local.py')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env={**os.environ,'WC_DATA_DIR':d,'WC_OFFLINE_STABLE_ORIGIN':'0'})
    try:
        log=[]
        for line in p.stdout:
            log.append(line)
            if line.startswith('WC_OFFLINE_READY '):
                port=int(line.split()[1]);break
        else:raise RuntimeError('offline server failed: '+''.join(log[-10:]))
        base=f'http://127.0.0.1:{port}'
        with urllib.request.urlopen(base+'/health',timeout=10) as r:assert r.status==200
        with urllib.request.urlopen(base+'/?offline=1',timeout=10) as r:
            assert r.status==200
            html=r.read()
            assert b'const wcOfflineMode' in html and b'geoSeatRevision' in html
        for path in ['/api/miami/buildings','/?world=miami','/miami']:
            try:urllib.request.urlopen(base+path,timeout=10)
            except HTTPError as e:assert e.code==503
            else:raise RuntimeError('online endpoint not blocked')
        print('PASS: offline launcher, real local game HTML, health, external map blocked')
    finally:
        p.terminate();p.wait(timeout=10)

# Also exercise stable installed-app origins before a Windows release is built.
subprocess.run([sys.executable,'-m','unittest','-v','test_offline_origin','test_offline_origin_integration'],cwd=root,check=True)
