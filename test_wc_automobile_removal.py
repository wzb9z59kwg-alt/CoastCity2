"""Repair phase 1 regression: no executable automobile models, fetches or ghost cars."""
import json,re,threading,unittest,urllib.request,urllib.error,subprocess
from pathlib import Path
import server

class AutomobileRemoval(unittest.TestCase):
    def test_removed_files_and_unmodified_world_pack(self):
        here=Path(__file__).parent
        for glob in ('wc_morecar_*.bin.gz','wc_texcar_*.bin.gz','wc_texcar_*.webp','wc_reference_sedan.bin.gz','wc_reference_suv.bin.gz'):
            self.assertEqual(list(here.glob(glob)),[])
        kinds=[r['kind'] for r in json.loads((here/'wc_original_assets_manifest.json').read_text())]
        self.assertFalse(any(k in ('car','automobile','vehicle','sedan','suv') for k in kinds))
        self.assertTrue((here/'wc_original_assets.pack.gz').is_file())
    def test_both_generated_modes(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            js=max(re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S),key=len)
            for forbidden in (b'/assets/wc-morecar-',b'/assets/wc-texcar-',b'/assets/wc-reference-sedan-',b'/assets/wc-reference-suv-',b'parked.push(o);blocks.push(o);'):
                self.assertNotIn(forbidden,js)
            self.assertIn(b'function carMesh(){return null;}',js)
            self.assertIn(b'const carModels=[null,null]',js)
            self.assertIn(b'function wcLuxuryModel(){return null;}',js)
            self.assertIn(b'function cc12SportModel(){return null;}',js)
            self.assertIn(b'function wcMoreVehicleFrame(){return;}',js)
            self.assertIn(b'geoCar=null;geoLastSafe=',js)
            self.assertIn(b'function airTraffic(){',js)
            self.assertIn(b'function returnAirport(',js)
            for f in ('carMesh','wcLuxuryModel','cc12SportModel','wcMoreGet','wcMoreVehicleModel','modelForCar','wcRefCarLoad','wcMoreVehicleFrame','wcMorePump'):
                m=re.search(rb'function '+f.encode()+rb'\(\)\{return (?:null;)?\}|function '+f.encode()+rb'\(\)\{return;\}',js)
                self.assertIsNotNone(m,f)
                code=m.group()+b'\nif('+f.encode()+b'()!=null)throw Error("unexpected model");'
                subprocess.run(['node','-e',code.decode()],check=True)
            subprocess.run(['node','--check'],input=js,check=True)
    def test_old_online_client_cannot_restore_road_car(self):
        self.assertIsNone(server.car({'id':'old','x':0,'z':0}))
        row=server.state({'car':True,'seat':'driver','carId':'old','seatIndex':0,'drive':{'id':'old'},'x':5,'z':6})
        self.assertEqual((row['car'],row['seat'],row['carId'],row['seatIndex'],row['drive']),(False,'foot','',-1,None))
        self.assertEqual((row['x'],row['z']),(5,6))
    def test_removed_asset_routes(self):
        class Quiet(server.Handler):
            def log_message(self,*args):pass
        http=server.LobbyServer(('127.0.0.1',0),Quiet)
        t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
        base='http://127.0.0.1:'+str(http.server_port)
        try:
            routes=['/assets/wc-reference-sedan-v1.bin','/assets/wc-reference-suv-v1.bin']
            for key in ('sedan','suv','black','classic','luxury','sport','hyper','van'):
                routes += ['/assets/wc-morecar-'+key+'-'+level+'-v1.bin' for level in ('near','mid','tiny')]
                routes += ['/assets/wc-texcar-'+key+'-'+l+'-v1.bin' for l in ('near','mid')]
                routes += ['/assets/wc-texcar-'+key+'-v1.webp']
            for route in routes:
                with self.assertRaises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(base+route,timeout=10)
                self.assertEqual(err.exception.code,410,route)
        finally:http.shutdown();http.server_close();t.join()

if __name__=='__main__':unittest.main()
