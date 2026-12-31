// Original procedural luxury sedan; no imported/branded assets. All cabin materials retain their own colors.
const wcLuxuryCache=new Map();
function wcLuxuryModel(){
 if(wcLuxuryCache.has('sedan'))return wcLuxuryCache.get('sedan');
 const b=new Mesh(),paint=[.92,.94,.96],chrome=[.72,.76,.80],rubber=[.025,.027,.030],trim=[.07,.08,.09],leather=[.59,.43,.27],glass=[.18,.27,.33];
 const sections=[[-2.15,.84,.27,.74],[-2.03,1,.22,.85],[-1.55,1.02,.23,.95],[-1.05,1,.23,.94],[.30,1,.23,.92],[.78,1.02,.22,.96],[1.68,1.01,.22,.96],[2.14,.91,.26,.88]];
 const ring=([z,w,y,h])=>[[-w*.78,y,z],[w*.78,y,z],[w,y+.09,z],[w,h-.10,z],[w*.94,h-.025,z],[w*.76,h,z],[-w*.76,h,z],[-w*.94,h-.025,z],[-w,h-.10,z],[-w,y+.09,z]];
 const q=sections.map(ring);
 for(let i=0;i<q.length-1;i++)for(let j=0;j<10;j++){if(j===5&&i>=2&&i<=4)continue;const k=(j+1)%10,m=j===0||j===1||j===9?0:3;b.quad(q[i][j],q[i][k],q[i+1][k],q[i+1][j],m?paint:trim,m);}
 for(const a of [q[0],q[q.length-1]])for(let j=1;j<9;j++)b.tri(a[0],a[j],a[j+1],paint,3);
 const lo=[[-.84,.92,-1.47],[.84,.92,-1.47],[.82,.94,.78],[-.82,.94,.78]];
 const hi=[[-.70,1.49,-1.11],[.70,1.49,-1.11],[.68,1.49,.42],[-.68,1.49,.42]];
 const mix=(A,B,t)=>A.map((v,k)=>v+(B[k]-v)*t);
 for(let i=0;i<4;i++){const j=(i+1)%4;const panel=(a,c,color,mat)=>b.quad(mix(lo[i],lo[j],c),mix(lo[i],lo[j],a),mix(hi[i],hi[j],a),mix(hi[i],hi[j],c),color,mat);
  const mid=i===1||i===3;const material=[4.02,4.04,4.01,4.03][i];
  panel(0,.045,chrome,0);panel(.045,mid?.48:.955,glass,material);if(mid){panel(.48,.52,trim,0);panel(.52,.955,glass,material);}panel(.955,1,chrome,0);
 }
 b.quad(hi[3],hi[2],hi[1],hi[0],paint,3);
 b.box(0,.39,-.25,1.7,.08,2.4,trim);
 for(const x of [-.40,.40])for(const z of [-.97,.04]){b.box(x,.57,z,.56,.14,.56,leather);b.ell(x,.71,z,.28,.08,.28,leather,8,4);b.box(x,.70,z-.25,.53,.49,.15,leather);b.ell(x,1.20,z-.25,.16,.13,.09,leather,8,4);}
 b.box(0,.73,.60,1.59,.19,.28,trim);b.box(0,.46,.04,.22,.28,.94,chrome);b.ell(-.39,.96,.46,.19,.19,.036,trim,10,6);
 for(const side of [-1,1]){
  for(const z of [-1.46,1.46]){const cx=side*.98,cy=.35,r=.35;
   for(let k=0;k<24;k++){const a=k*TAU/24,d=(k+1)*TAU/24,pt=(x,t,R)=>[x,cy+Math.cos(t)*R,z+Math.sin(t)*R];b.quad(pt(cx-side*.19,a,r),pt(cx-side*.19,d,r),pt(cx+side*.07,d,r),pt(cx+side*.07,a,r),rubber);b.quad(pt(cx+side*.071,a,r),pt(cx+side*.071,d,r),pt(cx+side*.071,d,.24),pt(cx+side*.071,a,.24),rubber);b.tri([cx+side*.064,cy,z],pt(cx+side*.064,a,.24),pt(cx+side*.064,d,.24),trim);}
   for(let k=0;k<12;k++){const a=k*TAU/12;b.tri([cx+side*.076,cy,z], [cx+side*.076,cy+Math.cos(a)*.23,z+Math.sin(a)*.23],[cx+side*.076,cy+Math.cos(a+.13)*.23,z+Math.sin(a+.13)*.23],chrome);}
   b.ell(cx+side*.085,cy,z,.018,.065,.065,chrome,10,5);
  }
  b.box(side*.99,.28,.0,.035,.045,2.44,chrome);b.box(side*1.005,.83,.03,.032,.026,.13,chrome);b.box(side*1.005,.83,-1.00,.032,.026,.13,chrome);
  b.box(side*.98,.95,.56,.22,.10,.26,paint,3);b.box(side*.59,.78,2.14,.50,.095,.06,[.93,.98,1],5);b.box(side*.68,.69,-2.14,.29,.15,.06,[.86,.04,.03],5);
 }
 b.box(0,.39,2.16,.60,.39,.062,trim);b.box(0,.40,2.20,.69,.038,.045,chrome);b.box(0,.78,2.20,.69,.035,.045,chrome);
 for(let k=-8;k<=8;k++)b.box(k*.036,.435,2.20,.014,.34,.025,chrome);
 b.box(-.33,.435,2.20,.022,.34,.025,chrome);b.box(.33,.435,2.20,.022,.34,.025,chrome);
 b.box(0,.32,2.16,1.69,.06,.10,chrome);b.box(0,.30,-2.16,1.68,.06,.10,chrome);b.box(0,.47,-2.19,.47,.12,.02,trim);b.box(0,.96,2.0,.07,.07,.07,chrome);
 const m=wcVehicleUpload(b);wcLuxuryCache.set('sedan',m);return m;
}
