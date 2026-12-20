"""Preserve original Jannick eye geometry and separate its relief layers."""
import re
def fix_eyes(rig):
    decl="const faceStart=pos.length"
    assert rig.count(decl)==1
    # Studio has a metadata declaration following faceStart; insert helper before faceSurface.
    anchor=" function faceSurface(x,y){"
    assert rig.count(anchor)==1
    rig=rig.replace(anchor,""" const eyeLayerRanges=[];
 function stableEyeLayer(center,depth,render){
  const first=pos.length;render();
  for(let i=first;i<pos.length;i++){
   const v=pos[i];v[2]=faceSurface(v[0],v[1])+depth+(v[2]-center)*.5;
  }
  eyeLayerRanges.push([first,pos.length]);
 }
"""+anchor,1)
    layers=[
      ("ell([x,y,z-.004]", "z-.004", "-.007"),
      ("ell([x,y,z+.016]", "z+.016", ".014"),
      ("ell([ix,iy,iz]", "iz", ".028"),
      ("ell([ix,iy,iz+.006]", "iz+.006", ".035"),
      ("ell([ix,iy,iz+.014]", "iz+.014", ".043"),
      ("ell([ix-.009,iy+.012,iz+.020]", "iz+.020", ".049"),
      ("ell([ix+.011,iy-.010,iz+.019]", "iz+.019", ".048")]
    for prefix,z,d in layers:
        pattern=re.escape(prefix)+r"[^;]*;"
        m=list(re.finditer(pattern,rig))
        assert len(m)==1,(prefix,len(m))
        old=m[0].group()
        rig=rig.replace(old,f"stableEyeLayer({z},{d},()=>{old[:-1]});",1)
    old="for(let j=faceStart;j<faceEnd;j++){const v=pos[j]"
    assert rig.count(old)==1
    rig=rig.replace(old,"for(let j=faceStart;j<faceEnd;j++){if(eyeLayerRanges.some(r=>j>=r[0]&&j<r[1]))continue;const v=pos[j]",1)
    return rig
