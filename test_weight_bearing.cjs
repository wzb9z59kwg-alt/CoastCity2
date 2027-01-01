// The original procedural gait test is superseded by measured-contact tests for
// every actual appearance/LOD. The analytic fallback remains for the old sneak clip.
const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const R=require('./wc_human_v3_runtime.js'),raw=zlib.gunzipSync(fs.readFileSync(__dirname+'/human-v3/motion.whv.gz')),o=R.decode(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)),c=o.meta.clips.find(x=>x.name==='sneak');
for(let f=0;f<c.frames;f++){const mat=new Float32Array(o.buffer,o.base+c.offset+f*288*4,288).slice();R.weightLegs(mat,f/(c.frames-1),1.2,false);assert(mat.every(Number.isFinite));}console.log('PASS',c.frames,'analytic sneak fallback poses');require('./test_captured_motion.cjs');
