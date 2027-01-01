const {app,BrowserWindow,dialog,session}=require('electron');
const {spawn}=require('node:child_process');
const path=require('node:path');
const fs=require('node:fs');
app.commandLine.appendSwitch('disable-background-networking');
app.commandLine.appendSwitch('disable-component-update');
app.commandLine.appendSwitch('disable-domain-reliability');
app.commandLine.appendSwitch('no-proxy-server');
let child=null,win=null,closing=false;
function stop(){if(child&&!child.killed)child.kill();child=null}
function startLocal(){
  const resources=app.isPackaged?process.resourcesPath:path.join(__dirname,'stage');
  const program=path.join(resources,'python','python.exe');
  const game=path.join(resources,'game');
  const data=path.join(app.getPath('userData'),'save');
  fs.mkdirSync(data,{recursive:true});
  if(!fs.existsSync(program)||!fs.existsSync(path.join(game,'offline','start_local.py')))throw Error('Das lokale Spielpaket fehlt. Bitte den vollständigen Wurst-City-Installer erneut installieren.');
  return new Promise((resolve,reject)=>{
    child=spawn(program,['-u',path.join(game,'offline','start_local.py')],{
      cwd:game,windowsHide:true,stdio:['ignore','pipe','pipe'],
      env:{...process.env,PYTHONHOME:path.join(resources,'python'),PYTHONUTF8:'1',PYTHONDONTWRITEBYTECODE:'1',WC_DATA_DIR:data,WC_OFFLINE_STABLE_ORIGIN:'1'}
    });
    let text='',settled=false,ready=false;
    const finish=(err,port)=>{if(settled)return;settled=true;ready=!err;clearTimeout(timer);err?reject(err):resolve(port)};
    const timer=setTimeout(()=>{stop();finish(Error('Der lokale Spielserver konnte nicht gestartet werden.'));},120000);
    child.stdout.on('data',b=>{text=(text+b.toString()).slice(-8192);const failure=text.match(/(?:^|\n)WC_OFFLINE_ERROR ([^\r\n]+)(?:\r?\n)/);if(failure){finish(Error(failure[1]));return}const m=text.match(/(?:^|\n)WC_OFFLINE_READY (\d{1,5})(?:\r?\n)/);if(m){const port=Number(m[1]);if(port>=1024&&port<=65535)finish(null,port)}});
    child.stderr.on('data',b=>console.error(b.toString()));
    child.once('error',e=>finish(e));
    child.once('close',code=>{if(!settled)finish(Error('Lokaler Spielserver beendet: '+code));else if(ready&&!closing){dialog.showErrorBox('Wurst City','Der lokale Spielserver wurde beendet.');app.quit()}});
  });
}
async function run(){
  try{
    const port=await startLocal(),origin='http://127.0.0.1:'+port;
    const local=url=>{try{const u=new URL(url);return u.origin===origin||u.protocol==='data:'||u.protocol==='blob:'&&u.origin===origin}catch{return false}};
    session.defaultSession.webRequest.onBeforeRequest((d,cb)=>cb({cancel:!local(d.url)}));
    session.defaultSession.setPermissionRequestHandler((_wc,_p,cb)=>cb(false));
    win=new BrowserWindow({width:1280,height:800,minWidth:800,minHeight:500,autoHideMenuBar:true,title:'Wurst City – Offline',
      webPreferences:{nodeIntegration:false,contextIsolation:true,sandbox:true,webSecurity:true}});
    win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
    win.webContents.on('will-navigate',(e,url)=>{if(!local(url))e.preventDefault()});
    await win.loadURL(origin+'/?offline=1');
  }catch(e){dialog.showErrorBox('Wurst City – Startfehler',String(e.message||e));app.quit()}
}
if(!app.requestSingleInstanceLock()){app.quit()}else{
  app.on('second-instance',()=>{if(win){if(win.isMinimized())win.restore();win.focus()}});
  app.whenReady().then(run);
  app.on('before-quit',()=>{closing=true;stop()});
  app.on('window-all-closed',()=>app.quit());
}
