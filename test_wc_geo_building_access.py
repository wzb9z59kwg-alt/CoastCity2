"""Exercise actual emitted building lookup, action and shared door exit in both modes."""
import json,os,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeographicBuildingAccess(unittest.TestCase):
    def test_buildings_actual_runtime(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            a=s.index('function geoNearby(){');b=s.index('function geoInitRamps()',a)
            c=s.index('function ccIVDoorExitPoint(s){');d=s.index('function exit(){',c)
            m=s.find('/* Reach the actual doorway');mod=s[m:a] if m>=0 else ''
            self.assertEqual(not bool(mod),os.environ.get('WC_BUILDING_BASELINE')=='1')
            v=s.index('/* New City parked-car interaction.');w=s.index('function geoFindCar(){',v)
            action=next(l for l in s.splitlines() if l.startswith('action=function(){if(!activated||roomAt)return oldActionGeo()'))
            data={'building':mod+s[a:b],'exit':s[c:d],'vehicle':s[v:w],'action':action,'baseline':not bool(mod)}
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'test.json';p.write_text(json.dumps(data));subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_building_access.cjs')),str(p)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'function geoNearby(){' in x)
                js=Path(td)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
