"""Living Metropolis: additive shop and contextual soundtrack patches."""

PATCHES = [
  [
    "...expansionCatalog().map(d=>[d[0],d[1],d[2],d[6][0][0],d[6][0][1],d[6][0][2],d[3],d[4],d[5]])];",
    "...expansionCatalog().map(d=>[d[0],d[1],d[2],d[6][0][0],d[6][0][1],d[6][0][2],d[3],d[4],d[5]]),[\"life_shoes\",\"KAYA KICKS\",\"Schuhladen\",\"City Sneaker\",55,\"collect\",0.19,0.33,0.41]];"
  ],
  [
    "return {venues,finds,jobs,added};",
    "// CC50: additional shoe store; never replace existing shops.\n const shoePlot=chosen.filter(o=>!o.lifeType&&o.type==='explore'&&o.w>=7&&o.d>=7&&o.h>=4).sort((a,b)=>Math.hypot(a.x-35,a.z-25)-Math.hypot(b.x-35,b.z-25)||a.id-b.id)[0];\n if(shoePlot){let o=shoePlot;o.lifeType='life_shoes';o.lifeIndex=40;o.name=prefix+' KAYA KICKS';o.style='shop';o.offers=[[\"City Sneaker\",55,\"collect\",0],[\"Coast Runner\",80,\"collect\",0],[\"High Tops\",95,\"collect\",0],[\"Beach Slides\",25,\"collect\",0],[\"Classic Leather\",120,\"collect\",0]];venues.push(o);\n let b=new Mesh(),z=o.z+o.d/2+.36,y=Math.min(o.h-.85,3.8),w=Math.min(o.w*.83,6),word='KAYA KICKS',px=Math.min(.13,w/(word.length*4));b.box(o.x,y,z,w,.83,.09,[.19,.33,.41]);for(let k=0;k<word.length;k++){let g=glyph[word[k]];if(!g)continue;for(let r=0;r<5;r++)for(let j=0;j<3;j++)if(g[r]&(1<<(2-j)))b.box(o.x+(k*4+j-word.length*2)*px,y+.67-r*px,z+.07,px*.9,px*.9,.035,[.92,.94,.88],5);}chunks.push({x:o.x,z:o.z,m:b.upload()});}\n return {venues,finds,jobs,added};"
  ],
  [
    "function lifeVisitId(o){return o.lifeIndex<20?",
    "function lifeVisitId(o){if(o.lifeType==='life_shoes')return 160+regionIndex;return o.lifeIndex<20?"
  ],
  [
    "b.floor(-7.8,-6.8,7.8,6.8,.025,tag==='life_clinic'?[.77,.82,.79]:[.55,.47,.37],9.6);",
    "if(tag==='life_shoes'){\n const wallColors=[[.21,.28,.33],[.38,.29,.23],[.28,.34,.29]],floorColors=[[.68,.67,.63],[.57,.48,.39],[.76,.75,.70]],accent=wallColors[v]||wallColors[0],neutral=[.85,.85,.82];\n b.floor(-7.8,-6.8,7.8,6.8,.026,floorColors[v]||floorColors[0],9.6);\n b.box(0,1.9,6.80,6.8,1.25,.04,accent);b.box(0,2.1,6.75,4.5,.08,.04,[.82,.85,.84],5);\n prop(0,5.25,4.6,1.0,1.02,accent);b.box(0,1.02,5.25,4.6,.09,1.0,neutral);b.box(.9,1.11,5.15,.42,.3,.28,dark);\n // Each display cabinet has its actual footprint in obs. Merchandise stays within cabinet volume.\n const palette=[[.82,.83,.82],[.14,.18,.24],[.48,.21,.17],[.24,.40,.48],[.70,.57,.37]];\n for(let side of [-1,1])for(let row=0;row<2;row++){let x=side*5.45,z=-1.9+row*3.4;prop(x,z,1.15,2.75,1.84,accent);for(let y of [.40,.89,1.38]){b.box(x-side*.22,y,z,.72,.055,2.61,neutral);for(let j=0;j<3;j++){let zz=z-.82+j*.82,c=palette[(j+row+v+(side>0?1:0))%palette.length],xx=x-side*.24;for(let pair of [-1,1]){let pz=zz+pair*.115;b.box(xx,y+.06,pz,.49,.055,.19,neutral);b.ell(xx-side*.06,y+.15,pz,.23,.09,.092,c,8,4);b.box(xx+side*.11,y+.10,pz,.16,.15,.17,c);for(let k=0;k<2;k++)b.box(xx-side*.02+k*.065,y+.205,pz,.025,.014,.15,neutral);}}}}\n for(let x of [-2.85,2.85]){prop(x,-2.5,1.25,.68,.46,accent);b.box(x,.46,-2.5,1.25,.10,.68,neutral);}\n for(let side of [-1,1])b.box(side*7.82,.65,-3.0,.045,2.3,1.20,[.39,.48,.51],4);\n b.floor(-1.6,-4.4,1.6,4.4,.031,accent,1);return;\n }\n const cc50Floors={life_clinic:[.77,.82,.79],life_bakery:[.69,.55,.40],life_food:[.70,.72,.65],life_tech:[.33,.38,.43],life_fashion:[.72,.66,.63],life_music:[.37,.30,.39],life_sport:[.35,.44,.49],life_coffee:[.43,.30,.22],life_books:[.56,.42,.29],life_flowers:[.60,.69,.52],life_parts:[.40,.43,.45]};let cc50Floor=(cc50Floors[tag]||[.55,.47,.37]).map(c=>Math.min(.95,c*(.94+.06*v)));b.floor(-7.8,-6.8,7.8,6.8,.025,cc50Floor,9.6);"
  ],
  [
    "menu:{bpm:80,roots:[45,48,41,43]}};",
    "menu:{bpm:80,roots:[45,48,41,43]},chase:{bpm:132,roots:[40,38,43,41]},drive:{bpm:116,roots:[43,46,48,41]},boutique:{bpm:105,roots:[45,48,50,43]},recordshop:{bpm:110,roots:[48,43,46,41]},cafe:{bpm:68,roots:[48,45,50,43]},indoors:{bpm:76,roots:[48,43,45,41]},coast:{bpm:88,roots:[53,48,50,46]},industry:{bpm:98,roots:[40,43,45,38]}};"
  ],
  [
    "mode=race?'race':flying||scene==='boarding'||scene==='airbrief'?'flight':scene==='social'||scene==='activity'||scene==='sleep'?'relax':scene==='menu'?'menu':'city';",
    "mode=race?'race':flying||scene==='boarding'||scene==='airbrief'?'flight':scene==='menu'?'menu':scene==='social'||scene==='activity'||scene==='sleep'?'relax':wanted>0?'chase':indoor?(roomAt.lifeType==='life_music'?'recordshop':roomAt.lifeType==='life_shoes'||roomAt.lifeType==='life_fashion'?'boutique':['cafe','diner','harbor'].includes(roomAt.type)||roomAt.lifeType==='life_coffee'?'cafe':'indoors'):(driving&&v>24?'drive':realDistrict((car||player).x,(car||player).z)==='coast'?'coast':realDistrict((car||player).x,(car||player).z)==='industrial'?'industry':'city');"
  ],
  [
    "quiet=mode==='relax'||mode==='flight'||mode==='menu'",
    "quiet=['relax','flight','menu','cafe','indoors','coast'].includes(mode)"
  ],
  [
    "playing&&!race?(wanted?.36:.12):1",
    "playing&&!race?(wanted?.36:indoor?.24:.20):1"
  ]
]

def apply(html: bytes) -> bytes:
    changes = [(a.encode('utf-8'), b.encode('utf-8')) for a,b in PATCHES]
    if any(html.count(a) != 1 for a,b in changes):
        print('CC50 shops/audio disabled: incompatible anchors', flush=True)
        return html
    for a,b in changes:
        html=html.replace(a,b,1)
    return html
