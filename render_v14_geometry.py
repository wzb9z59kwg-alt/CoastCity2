"""Offline Cycles rendering of exported, actual V14 runtime geometry."""
import bpy, json, numpy as np, gzip, struct, pathlib, math, sys, os
from mathutils import Vector
ROOT=pathlib.Path(__file__).parent;R=ROOT/'v14_render_meshes';q=json.loads((R/'index.json').read_text());p=np.array(q['camera']);f=np.array(q['direction'])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def srgb(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def mat(name,rough=.8,bump=.015,metal=0,mode=None):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nd=nt.nodes;ln=nt.links;bs=nd.get('Principled BSDF');bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 col=nd.new('ShaderNodeVertexColor');col.layer_name='SourceColor';base=col.outputs['Color'];geo=nd.new('ShaderNodeNewGeometry');pos=geo.outputs['Position']
 def noise(scale,detail=2):
  n=nd.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;ln.new(pos,n.inputs['Vector']);return n.outputs['Fac']
 def mix(color,fac,lo=.75,hi=1.15):
  ramp=nd.new('ShaderNodeMapRange');ramp.inputs['To Min'].default_value=lo;ramp.inputs['To Max'].default_value=hi;ln.new(fac,ramp.inputs['Value'])
  mul=nd.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;ln.new(color,mul.inputs[1]);ln.new(ramp.outputs[0],mul.inputs[2]);return mul.outputs[0]
 if mode=='brick':
  sep=nd.new('ShaderNodeSeparateXYZ');ln.new(pos,sep.inputs[0]);ns=nd.new('ShaderNodeSeparateXYZ');ln.new(geo.outputs['Normal'],ns.inputs[0]);absx=nd.new('ShaderNodeMath');absx.operation='ABSOLUTE';ln.new(ns.outputs['X'],absx.inputs[0]);test=nd.new('ShaderNodeMath');test.operation='GREATER_THAN';test.inputs[1].default_value=.65;ln.new(absx.outputs[0],test.inputs[0])
  mixx=nd.new('ShaderNodeMixRGB');ln.new(test.outputs[0],mixx.inputs[0]);ln.new(sep.outputs['X'],mixx.inputs[1]);ln.new(sep.outputs['Y'],mixx.inputs[2])
  uv=nd.new('ShaderNodeCombineXYZ');ln.new(mixx.outputs[0],uv.inputs['X']);ln.new(sep.outputs['Z'],uv.inputs['Y'])
  brick=nd.new('ShaderNodeTexBrick');ln.new(uv.outputs[0],brick.inputs['Vector']);brick.inputs['Scale'].default_value=1;brick.inputs['Brick Width'].default_value=.245;brick.inputs['Row Height'].default_value=.079;brick.inputs['Mortar Size'].default_value=.009;brick.inputs['Mortar Smooth'].default_value=.002;brick.inputs['Mortar'].default_value=(.24,.23,.20,1);ln.new(mix(base,noise(7),.67,1.1),brick.inputs['Color1']);ln.new(mix(base,noise(13),.79,1.22),brick.inputs['Color2']);base=brick.outputs['Color'];height=brick.outputs['Fac'];invert=nd.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1;ln.new(height,invert.inputs[1]);height=invert.outputs[0]
 elif mode=='ground':
  base=mix(base,noise(1.9),.67,1.36);height=noise(34,3)
 elif mode=='asphalt':
  base=mix(base,noise(1.5),.69,1.25);base=mix(base,noise(78,2),.78,1.29);height=noise(72,3)
 elif mode=='plaster':
  base=mix(base,noise(3),.86,1.10);height=noise(42,3)
 elif mode=='bark':
  base=mix(base,noise(20),.65,1.24);height=noise(35)
 else:height=noise(19)
 ln.new(base,bs.inputs['Base Color'])
 if bump>0:
  bu=nd.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.5;bu.inputs['Distance'].default_value=bump;ln.new(height,bu.inputs['Height']);ln.new(bu.outputs[0],bs.inputs['Normal'])
 if mode=='glass':bs.inputs['Coat Weight'].default_value=.45
 if mode=='lamp':bs.inputs['Emission Color'].default_value=(.8,.66,.42,1);bs.inputs['Emission Strength'].default_value=.25
 return m
materials=[
 mat('Source colour',.8,.008),
 mat('Masonry / real joints',.91,.013,mode='brick'),
 mat('Stucco, concrete and stone',.78,.013,mode='plaster'),
 mat('Glass / reflected sky',.17,0,.16,'glass'),
 mat('Painted metal',.36,.002,.45),
 mat('Asphalt aggregate',.88,.013,mode='asphalt'),
 mat('Concrete paving',.85,.012,mode='plaster'),
 mat('Ground vegetation',.88,.019,mode='ground'),
 mat('Individual grass blades',.83,0),
 mat('Tree foliage',.86,0),
 mat('Bark',.87,.022,mode='bark'),
 mat('Lamp diffuser',.31,0,mode='lamp'),
 mat('Water',.18,.003,.15),
]
def mesh(name,data,world=False):
 v=np.asarray(data,dtype=np.float32).reshape(-1,10);n=len(v);faces=n//3
 if not n:return None
 coords=v[:,:3].copy()
 if world:coords[:,0]-=p[0];coords[:,2]-=p[1]
 coords=coords[:,[0,2,1]];coords[:,1]*=-1
 # vertex order remains unchanged by the right-handed coordinate conversion
 geo=bpy.data.meshes.new(name);geo.vertices.add(n);geo.vertices.foreach_set('co',coords.ravel());geo.loops.add(n);geo.loops.foreach_set('vertex_index',np.arange(n,dtype=np.int32));geo.polygons.add(faces);geo.polygons.foreach_set('loop_start',np.arange(0,n,3,dtype=np.int32));geo.polygons.foreach_set('loop_total',np.full(faces,3,dtype=np.int32));geo.update()
 c=geo.color_attributes.new(name='SourceColor',type='FLOAT_COLOR',domain='POINT');rgb=np.ones((n,4),dtype=np.float32);rgb[:,:3]=srgb(np.clip(v[:,6:9],0,1));c.data.foreach_set('color',rgb.ravel())
 for m in materials:geo.materials.append(m)
 tag=v[::3,9];mi=np.zeros(faces,np.int32)
 for low,high,k in [(33.19,33.41,1),(33.41,33.61,2),(4.05,4.45,3),(33.61,33.81,4),(31.5,32.5,5),(9.4,9.85,6),(5.5,6.25,7),(6.25,6.5,8),(35.05,35.25,9),(35.25,35.44,10),(4.5,5.5,11),(6.5,7.5,12)]:mi[(tag>low)&(tag<high)]=k
 geo.polygons.foreach_set('material_index',mi);return geo
def link(name,geo,location=(0,0,0),angle=0,scale=(1,1,1)):
 if geo is None:return
 o=bpy.data.objects.new(name,geo);bpy.context.collection.objects.link(o);o.location=location;o.rotation_euler[2]=angle;o.scale=scale;return o
for file in q['meshList']:link(file,mesh(file,np.fromfile(R/file,dtype='<f4'),True))
# Exact original named meshes plus actual trees from the original asset pack.
raw=gzip.decompress((ROOT/'wc_original_assets.pack.gz').read_bytes());l=struct.unpack_from('<I',raw)[0];meta=json.loads(raw[4:4+l]);start=4+l;original={}
def orig(a):
 if a['name'] in original:return original[a['name']]
 dt=np.dtype([('pos','<u2',(3,)),('normal','i1',(3,)),('rgb','u1',(3,)),('tag','u1')]);v=np.frombuffer(raw,dt,count=a['count'],offset=start+a['offset']);d=np.empty((len(v),10),np.float32);d[:,:3]=v['pos']/65535*np.array(a['span'])-np.array(a['span'])*[.5,0,.5];d[:,3:6]=v['normal']/127
 lin=v['rgb']/255.;d[:,6:9]=np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055);d[:,9]=np.array([0,35.15,35.35,4.12,33.7])[v['tag']];geo=mesh(a['name'],d);original[a['name']]=geo;return geo
for t in q['trees']:
 dist=math.hypot(t['x']-p[0],t['z']-p[1]);a=meta[0 if dist<15 else 1 if dist<48 else 2];s=t['h']/a['span'][1];link('Original tree',orig(a),(t['x']-p[0],-(t['z']-p[1]),t['y']),t['a'],(s,s,s))
assets={};exact={a['name']:a for a in meta if a['kind']=='house'}
for o in q['buildings']:
 id=o['id'];a=q['assets'][id]
 # Use restored exact source geometry for the full offline camera view.
 # Game uses this same source in the nearby streaming LOD.
 if id not in assets:
  detail=R/('detail_%s.bin'%id);source=detail if detail.exists() else R/('asset_%s.bin'%id);assets[id]=mesh(a[0],np.fromfile(source,dtype='<f4'))
 geo=assets[id];w,H,d=a[2:5]
 link(a[0],geo,(o['x']-p[0],-(o['z']-p[1]),0),o['a'],(o['w']/w,o['d']/d,o['h']/H))
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(0,0,1.94));cam=bpy.context.object;scene.camera=cam
target=Vector((f[0]*35,-f[1]*35,2.4));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=26;cam.data.clip_end=650
bpy.ops.object.light_add(type='SUN',location=(0,0,30));sun=bpy.context.object;sun.rotation_euler=(math.radians(33),math.radians(-38),math.radians(-25));sun.data.energy=2.8;sun.data.angle=math.radians(4)
scene.world.use_nodes=True;nt=scene.world.node_tree;bg=nt.nodes.get('Background');sky=nt.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(42);sky.sun_rotation=math.radians(135);sky.sun_disc=False;nt.links.new(sky.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=.40
scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=False;scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.20
scene.render.filepath=str(ROOT/'Wurst_City_V14_Originalmodelle_Strassenansicht.png')
if not os.environ.get('WC_RENDER_AIR_ONLY'):bpy.ops.render.render(write_still=True)
cam.location=(-f[0]*104+f[1]*82, f[1]*104+f[0]*82,240);target=Vector((f[0]*25,-f[1]*25,0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=38;scene.render.filepath=str(ROOT/'Wurst_City_V14_Originalmodelle_Oben.png');scene.cycles.samples=32;bpy.ops.render.render(write_still=True)
