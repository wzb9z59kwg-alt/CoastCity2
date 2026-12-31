import test from 'node:test';
import assert from 'node:assert/strict';
import {sidewalkGeometry} from './wurst-city-sidewalks-v12.mjs';

const build=points=>sidewalkGeometry([{points,width:8}]);
test('unequal graded segments retain both offset distances through a bend',()=>{
 const {positions:p,indices}=build([[0,0,0],[30,1,0],[30,3,60]]);
 for(const [base,s] of [[12,-1],[48,1]]){
  assert.deepEqual(p.slice(base,base+3),[30-s*4,1,s*4]);
  assert.deepEqual(p.slice(base+9,base+12),[30-s*8,1.17,s*8]);
 }
 for(let i=0;i<indices.length;i+=3){
  const [a,b,c]=indices.slice(i,i+3).map(v=>3*v);
  const normalY=(p[b+2]-p[a+2])*(p[c]-p[a])-(p[b]-p[a])*(p[c+2]-p[a+2]);
  if(i%12>=6)assert.ok(normalY>0);
  else assert.equal(Math.abs(normalY),0);
 }
});
test('reject degenerate segments, reversals and folded inside corners',()=>{
 const start=[[0,0,0],[5,0,0]];
 for(const end of [[5,0,0],[0,0,0],[5,0,20],[NaN,0,0]])
  assert.throws(()=>build([...start,end]),RangeError);
});
