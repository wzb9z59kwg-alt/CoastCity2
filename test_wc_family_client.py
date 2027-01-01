"""Generated actual family/client isolation and fail-closed regression checks."""
import re, subprocess
import server

def main():
    family,full=server._FAMILY_FULL_HTML,server.HTML
    assert b'const prefix=\'wurst-peaceful-v1:' in family and b'const prefix=\'wurst-peaceful-v1:' not in full
    assert b'wcFamilySanitize' in family and b'wcFamilySanitize' not in full
    assert b'const mpConnected=()=>false;' in family
    assert b'function ccLoadoutOn(){return false;}' in family
    assert b'function npcHit(p,amount=25,kind=\'impact\'){return false;' in family
    assert b'function wcVehicleImpact(p,c,next){if(c)c.v=0;return true;' in family
    assert b'function cc93Start(c,wet=false){if(c)c.v=0;return;' in family
    assert b'function ivMilitaryStart(kind){return false;' in family
    assert b'function onlineConnect(create){return false;' in family
    assert b"window.wcFamilySanitize?.();if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){if(scene==='play'){const used=wcOriginalColdFrame(" in family
    assert b"node.getAttribute('href')!=='/assets/wc-newcar-credits.txt'" in family
    assert b'const onlineB=button' not in family and b'const onlineB=button' in full
    assert b'What the fuck machst du?' not in family and b'What the fuck machst du?' in full
    assert b'CROWN CITY: SV' not in family and b'CROWN CITY: SV' in full
    assert b'/ccsv/' not in family and b'/assets/crown-menu-v1/' not in family
    assert b'/assets/wurst-family-menu/' in family and b'/ccsv/assets/crown-menu-v1/' in full
    assert b'function phNavigate(id){if([\'messages\',\'chat\',\'story\'].includes(id))return false;' in family
    assert b'function ccPeaceStartJob' in family and b'function sportHit' in family and b'function lifeBuyOffer' in family
    assert b'FOTO AUFNEHMEN' in family and b'function ccPeaceTourTick' in family
    scripts=re.findall(rb'<script(?:\s[^>]*)?>(.*?)</script>',family,re.S)
    for i,body in enumerate(scripts):
        result=subprocess.run(['node','--check','-'],input=body,capture_output=True)
        assert result.returncode==0,(i,result.stderr.decode())
    print('PASS generated actual Peaceful family guards, local mode, separate full client and JS syntax')
if __name__=='__main__':main()
