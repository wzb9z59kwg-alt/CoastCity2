"""Verify actual New City geographic source routes and emitted map behavior in both modes."""
import json,re,subprocess,tempfile,unittest
from pathlib import Path
import server
import wc_new_city_tiles
from wc_world_data import size_for

class NewCityNavigation(unittest.TestCase):
    def test_real_overview_and_generated_map_handlers(self):
        world=wc_new_city_tiles.world()
        bounds=world.meta()['range'];size=size_for(11)
        tiles=[]
        for x in range(bounds[0]//size,bounds[1]//size+1):
            for z in range(bounds[2]//size,bounds[3]//size+1):
                roads=[{'points':[a[:2],b[:2]],'heights':[a[2],b[2]],'w':w,'bridge':k==1,'airport':k==2,'water':False} for a,b,w,k in world.tile(11,x,z)['roads']]
                tiles.append({'roads':roads})
        n=world.layout['nodes']
        district_points=[]
        for _,x,z in world.layout['districtLabels']:
            q=min(n,key=lambda v:(v['x']-x)**2+(v['z']-z)**2)
            district_points.append([q['x'],q['z']])
        points=[m['access'] for m in world.layout['missions']]+district_points
        fixture={'tiles':tiles,'spawn':world.spawn,'destinationAccesses':points}
        for html in [server.HTML,server.PEACEFUL_HTML]:
            s=html.decode()
            lines=s.splitlines()
            def line(prefix):return next(l for l in lines if l.startswith(prefix))
            a=s.index('/* New City GPS:')
            b=s.index('const wcGeoNavOldStart=geoStart;',a)
            clear=s[s.index("$g('clear').addEventListener('click',e=>{if(!activated||!wcNewCity"):]
            clear=clear[:clear.index("const hint=$g('bigmap')")]
            emitted={'module':s[a:b],'wrapper':line('const wcGeoNavOldStart='),'fit':line('function mapFit('),'reset':line('function mapReset('),'zoom':line('function mapZoom('),'pos':line('function pos(e){const r=mapCanvas'),'gesture':line('function gesture(){const a=[...pointers.values()]'),'pointer':line("for(const type of ['pointerdown','pointermove','pointerup','pointercancel','lostpointercapture'"),'clear':clear}
            self.assertIn('if(wcNewCity)wcGeoNavPaint(g,pr,p,mini);function dot(o,col)',s)
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'roads.json';f.write_text(json.dumps(fixture))
                e=Path(d)/'handlers.json';e.write_text(json.dumps(emitted))
                subprocess.run(['node',str(Path(__file__).with_name('test_wc_geo_navigation.cjs')),str(f),str(e)],check=True)
                script=next(x for x in re.findall(r'<script(?: [^>]*)?>(.*?)</script>',s,re.S) if 'const wcGeoNavOldStart=geoStart;' in x)
                js=Path(d)/'game.js';js.write_text(script);subprocess.run(['node','--check',str(js)],check=True)

if __name__=='__main__':unittest.main()
