import {JASExpansion} from './jas-expansion.mjs';
let checks=0;
function equal(actual,expected,label){checks++;if(actual!==expected)throw new Error(label+': expected '+expected+', got '+actual);}
const accepted=(partner,distance=1)=>({accepted:true,partner,distance});
for(const type of ['handshakeAccepted','fistbumpAccepted','patAccepted','rpsAccepted','selfieAccepted']){
 const jas=new JASExpansion();
 const first=jas.event('a',type,10,accepted('b'));
 equal(first.length,2,type+' initial pair');
 equal(first[0].partner,'b','first partner');
 equal(first[1].id,'b','second participant');
 equal(first[1].partner,'a','reciprocal partner');
 equal(jas.event('b',type,10,accepted('a')).length,0,'mirrored event');
 equal(jas.event('c',type,10.5,accepted('b')).length,0,'overlapping recipient');
 equal(jas.event('a',type,11,accepted('c')).length,0,'overlapping initiator');
 equal(jas.event('c',type,11,accepted('d')).length,2,'independent pair');
 equal(jas.event('b',type,12,accepted('a')).length,2,'cooldown expires');
 const invalid=new JASExpansion();
 for(const distance of [-1,1.81,Infinity,NaN])equal(invalid.event('a',type,10,accepted('b',distance)).length,0,'invalid distance');
 equal(invalid.event('a',type,10,{partner:'b',distance:1}).length,0,'missing acceptance');
 equal(invalid.event('a',type,10,accepted('a')).length,0,'self interaction');
 equal(invalid.event('a',type,10,{...accepted('b'),busy:true}).length,0,'busy');
 equal(invalid.event('a',type,10,accepted('b',1.8)).length,2,'valid boundary after rejection');
}
const solo=new JASExpansion();
equal(solo.event('a','sneeze',0).length,1,'solo animation');
equal(solo.event('a','sneeze',89).length,0,'solo cooldown');
equal(solo.event('b','sneeze',89).length,1,'independent solo');
equal(solo.event('a','sneeze',90).length,1,'solo cooldown expires');
equal(solo.event('a','unknown',100).length,0,'unknown event');
console.log(checks+' JAS regression checks passed');
