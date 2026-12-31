const assert=require('node:assert/strict'),vm=require('node:vm'),{execFileSync}=require('node:child_process');
for(const mode of ['HTML','PEACEFUL_HTML']){
  const html=execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.'+mode+')'],{encoding:'utf8',maxBuffer:10*1024*1024});
  const js=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
  const start=js.indexOf('function wcFinishBoot(){'),end=js.indexOf('\nlet last=performance.now()',start);
  assert.ok(start>=0&&end>start,'boot function is present');
  const boot=js.slice(start,end),tail=js.trimEnd().slice(-100);
  assert.match(tail,/wcFinishBoot\(\);\s*requestAnimationFrame\(frame\);$/);
  assert.equal((js.match(/\bwcFinishBoot\(\);/g)||[]).length,1);
  assert.ok(js.indexOf('const wcPad=')>end&&js.indexOf('const wcPad=')<js.lastIndexOf('wcFinishBoot();'));
  assert.ok(js.indexOf('var wcGeoRules=null;')>end&&js.indexOf('var wcGeoRules=null;')<js.lastIndexOf('wcFinishBoot();'));
  const detect=js.slice(js.indexOf('function wcDetectSoftwareGraphics('),js.indexOf('const wcSoftwareGraphics='));
  const check=vm.createContext({assert});
  vm.runInContext(detect+`
    const fake=renderer=>({getExtension:()=>({UNMASKED_RENDERER_WEBGL:1}),getParameter:()=>renderer});
    assert.equal(wcDetectSoftwareGraphics(fake('ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device))'),true),true);
    assert.equal(wcDetectSoftwareGraphics(fake('llvmpipe'),true),true);
    assert.equal(wcDetectSoftwareGraphics(fake('NVIDIA GeForce RTX'),true),false);
    assert.equal(wcDetectSoftwareGraphics(fake('SwiftShader'),false),false);
    assert.equal(wcDetectSoftwareGraphics({getExtension(){throw Error('unsupported')}},true),false);
  `,check);
  assert.match(js,/scale=wcSoftwareGraphics\?\.55:1,quality=wcSoftwareGraphics\?1:2/);
  // Evaluate the actual boot body. Render depends on late controller state;
  // the ready signal must remain false until both rendering and menu work.
  for(const failure of [null,'render','menu']){
    const window={ccReady:false,ccSignal:s=>{assert.equal(s,'ready');assert.ok(window.ccReady);events.push('ready')}},events=[];
    const elements=new Map(),$=id=>{if(!elements.has(id))elements.set(id,{style:{}});return elements.get(id)};
    const ctx=vm.createContext({window,events,$,assert,failure,wcSoftwareGraphics:false,performance:{now:()=>123},cv:{addEventListener(){}},ivBaseFeatures:{},ivRevision:'r',
      init:free=>{assert.ok(free);events.push('init')},ccChatSetup:()=>events.push('chat'),ivInstall:()=>events.push('install'),dotSetup:()=>events.push('dot'),releaseMenu:()=>{assert.equal(window.ccReady,false);events.push('menu');if(failure==='menu')throw Error('menu')}});
    vm.runInContext(boot+'\nlet last=0,scene="play";const wcPad={wall:null};function render(){assert.equal(wcPad.wall,null);assert.equal(window.ccReady,false);events.push("render");if(failure==="render")throw Error("render");}',ctx);
    if(failure){assert.throws(()=>vm.runInContext('wcFinishBoot()',ctx),new RegExp(failure));assert.equal(window.ccReady,false)}else{
      vm.runInContext('wcFinishBoot();assert.equal(scene,"menu");assert.equal(last,123)',ctx);
      assert.deepEqual(events,['init','render','chat','install','dot','menu','ready']);assert.equal($('bootmsg').style.display,'none');
    }
  }
  console.log('PASS: '+mode+' late startup and readiness ordering');
}
