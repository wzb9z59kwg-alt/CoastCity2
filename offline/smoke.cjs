const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
(async()=>{
  let browser;
  for(let n=0;n<120;n++){try{browser=await chromium.connectOverCDP('http://127.0.0.1:9222');if(browser)break}catch{}await new Promise(r=>setTimeout(r,1000))}
  assert.ok(browser,'installed app CDP connection');
  try{
    const context=browser.contexts()[0];
    const page=context.pages().find(p=>p.url().startsWith('http://127.0.0.1:'))||context.pages()[0]||await context.waitForEvent('page',{timeout:120000});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.waitForURL(/http:\/\/127\.0\.0\.1:\d+\/\?offline=1/,{timeout:120000});
    const origin=new URL(page.url()).origin;
    await context.route('**/*',route=>{const url=route.request().url();return url.startsWith(origin+'/')||url.startsWith('data:')||url.startsWith('blob:'+origin)?route.continue():route.abort()});
    await page.locator('#game').waitFor({state:'visible',timeout:120000});
    await page.locator('#bootmsg').waitFor({state:'hidden',timeout:180000});
    assert.equal(await page.locator('#onlineMenu').isDisabled(),true);
    await page.locator('#free').click({timeout:60000});
    await page.waitForFunction(()=>typeof scene!=='undefined'&&scene==='play'&&typeof player!=='undefined'&&player&&Number.isFinite(player.x),{},{timeout:120000});
    await page.locator('#hud').waitFor({state:'visible',timeout:120000});
    const before=await page.evaluate(()=>({x:player.x,z:player.z,render:!!document.querySelector('#game').getContext('webgl2')||!!document.querySelector('#game').getContext('webgl')}));
    assert.ok(before.render,'real WebGL context');
    await page.screenshot({path:'game-before.png'});
    for(const key of ['w','d','s']){await page.keyboard.down(key);await page.waitForTimeout(1000);await page.keyboard.up(key);const p=await page.evaluate(()=>({x:player.x,z:player.z}));if(Math.hypot(p.x-before.x,p.z-before.z)>.1)break;}
    const after=await page.evaluate(()=>({x:player.x,z:player.z}));
    assert.ok(Math.hypot(after.x-before.x,after.z-before.z)>.1,'player moves in free play');
    await page.screenshot({path:'game-after.png'});
    assert.deepEqual(errors,[],'no unhandled page errors');
    console.log('PASS: installed Windows game, loopback-only, original WebGL, free play and motion');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
