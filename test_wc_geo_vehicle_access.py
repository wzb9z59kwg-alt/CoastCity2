"""Regression on actual emitted geographic car finder and driver action."""
import json,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeographicVehicleAccess(unittest.TestCase):
    def test_real_generated_vehicle_actions(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            lines=s.splitlines()
            start=s.index('/* New City parked-car interaction.')
            end=s.index('function geoFindCar(){if(wcNewCity)',start)
            data={'module':s[start:end],'find':next(l for l in lines if l.startswith('function geoFindCar(){if(wcNewCity)')),'action':next(l for l in lines if l.startswith('action=function(){if(!activated||roomAt)return oldActionGeo()'))}
            self.assertIn('if(geoRide){geoLeaveSeat();return;}',data['action'])
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'geo.json';f.write_text(json.dumps(data))
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_vehicle_access.cjs')),str(f)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'const WCGeoVehicleAccess=' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
