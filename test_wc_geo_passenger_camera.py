"""Check actual emitted seat snapshots, look handling and chase camera both modes."""
import json,os,re,subprocess,tempfile,unittest
from pathlib import Path
import server

class GeoPassengerCamera(unittest.TestCase):
    def test_passenger_view_and_snapshot(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            s=html.decode()
            a=s.index("let geoRide=null,geoOwnVehicle=''");b=s.index('function geoNearbyDriver()',a)
            c=s.index('function lookMove(dx,dy)');d=s.index('let mouseAuto=',c)
            e=s.index('camera=function(){if(!activated||roomAt)');f=s.index('\n',e)
            p=s.index('const wcPad={id:null');q=s.index('function wcClimbStep(dt)',p)
            v=s.index('physics=function(dt){if(!activated||roomAt)');w=s.index('releaseTick=function',v)
            cabin='\n'.join(l for l in s.splitlines() if l.startswith(('const wcTrafficCabins=','function wcTrafficCabinKey(')))
            data={'cabin':cabin,'seat':s[a:b],'look':s[c:d],'camera':s[e:f],'pad':s[p:q],'physics':s[v:w],'baseline':'wcGeoRideYaw' not in s[a:b]}
            self.assertIn('soloButton.disabled=false;onlineButton.disabled=wcLocalWorld;',s)
            self.assertEqual(data['baseline'],os.environ.get('WC_RIDE_CAMERA_BASELINE')=='1')
            with tempfile.TemporaryDirectory() as d:
                file=Path(d)/'seat.json';file.write_text(json.dumps(data));subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_passenger_camera.cjs')),str(file)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'function geoAcceptSeat(row)' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
