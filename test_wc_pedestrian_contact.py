"""Exercise actual emitted gameplay contacts and persistence for both modes."""
import os,re,tempfile,subprocess
from pathlib import Path
import server
ROOT=Path(__file__).parent
for mode,raw,live in [('main',server.HTML,server._IV_MAIN_MODULE),('peace',server.PEACEFUL_HTML,server._IV_PEACE_MODULE)]:
 if os.getenv('WC_PED_OVERLAY')=='1':
  from wc_pedestrian_contact import apply,apply_live
  raw=apply(raw);live=apply_live(live)
 s=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',raw.decode(),re.S) if 'function wcTickRagdoll' in x)
 with tempfile.TemporaryDirectory() as td:
  path=Path(td)/'actual.js';path.write_text(s);mod=Path(td)/'actual.mjs';mod.write_bytes(live);assert live.count(b'wcPedContact(car,{x,z,a},[...people,...guards])')==1;assert b'contactNPC(p,car,{...car,x,z,a});' not in live;subprocess.run(['node','--check',str(mod)],check=True);subprocess.run(['node','--check',str(path)],check=True);subprocess.run(['node',str(ROOT/'test_wc_pedestrian_contact.cjs'),str(path)],check=True)
 print('PASS actual',mode,len(s),'emitted bytes',flush=True)
