// The window in a browser nobody sees, with Playwright installed globally: a firmware running, its model in three dimensions, and back.
//   node scripts/test-window.mjs PICTURES_FOLDER
import { spawn, execSync } from 'node:child_process'; import { globSync, readFileSync } from 'node:fs'; import os from 'node:os'; import { createRequire } from 'node:module';
const S=process.argv[2], R=new URL('..',import.meta.url).pathname, off='--no-browser --rigctld 0 --kenwood 0 --rtl 0 --airspyhf 0 --airspymini 0 --zbitx 0'.split(' ');
const { chromium } = createRequire(`${execSync('npm root -g').toString().trim()}/`)('playwright');
const e=spawn(process.execPath,[R+'simulator/server/cli.mjs','--port','8478',...off],{stdio:'inherit'});
const b=await chromium.launch({executablePath:globSync(os.homedir()+'/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell').sort().at(-1)});
const p=await b.newPage({locale:'en-US',viewport:{width:1280,height:900}}); p.setDefaultTimeout(25000);
p.on('pageerror',(x)=>console.log('NO  page',x.message)); p.on('response',(r)=>{if(r.status()>=400)console.log('NO ',r.status(),r.url())});
let bad=0; const ok=(w,x,n='')=>{if(!x)bad=1;console.log(x?'ok  ':'NO  ',w,n)};
try{
for(let i=0;i<40;i++){try{await p.goto('http://127.0.0.1:8478/');break}catch{await new Promise(r=>setTimeout(r,250))}}
ok('version',(await (await p.request.get('http://127.0.0.1:8478/about')).json()).version===JSON.parse(readFileSync(R+'package.json','utf8')).version);
await p.getByRole('tab',{name:/T-Embed$/}).first().click(); await p.locator('.bench-start').click();
await p.waitForFunction(()=>{const c=document.querySelector('.bench-stage canvas');if(!c)return false;const d=c.getContext('2d')?.getImageData(0,0,c.width,c.height).data;return d&&d.some((v,i)=>i%4!==3&&v>120)},null,{timeout:45000});
await p.locator('[data-view=round]').click(); await p.waitForSelector('.bench-round canvas'); await p.waitForFunction(()=>!document.querySelector('.hw-stage').classList.contains('waiting')); await p.waitForTimeout(1500);
await p.screenshot({path:S+'/window.png'}); ok('3D open',await p.locator('.hw-parts li').count()>2);
await p.locator('[data-view=device]').click(); ok('back',await p.locator('.bench-round').count()===0);
for(const n of ['round','board','round'])await p.locator(`[data-view=${n}]`).click(); await p.getByRole('tab',{name:'Etere Dial'}).click(); await p.waitForTimeout(500); ok('another device closes it',await p.locator('.bench-round').count()===0);
}catch(x){bad=1;console.log('NO ',x.message);await p.screenshot({path:S+'/window.png'})} await b.close(); e.kill(); process.exitCode=bad;
