const {chromium}=require('../.runtime/chat-qa/node_modules/playwright');
const fs=require('node:fs');
const path=require('node:path');
const out=path.resolve('output/chat');
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
  for(const [label,width,height] of [['desktop',1440,900],['mobile',390,844]]){
   const page=await browser.newPage({viewport:{width,height},...(label==='desktop'&&process.env.RECORD?{recordVideo:{dir:out,size:{width:960,height:600}}}:{})});
   page.on('pageerror',e=>console.error(e.message));
   await page.goto('http://127.0.0.1:5173/');
   await page.locator('.paper-question').click();
   await page.locator('.stella-pose-in').evaluate(img=>img.decode());
   await page.waitForTimeout(350);
   await page.screenshot({path:path.join(out,label+'.png')});
   if(await page.locator('.folio-main').evaluate(e=>e.scrollWidth>e.clientWidth+1))throw Error('Horizontal overflow');
   await page.getByRole('button',{name:'Wave to Stella'}).click();
   await page.locator('[data-state=greeting]').waitFor();
   await page.waitForTimeout(500);
   await page.getByRole('button',{name:'Kolkata’s Panjika today'}).click();
   await page.getByText(/Drik · Lahiri/).last().waitFor();
   await page.locator('[data-state=panjika]').waitFor();
   await page.waitForTimeout(300);
   await page.screenshot({path:path.join(out,label+'-conversation.png')});
   console.log(label,'wave and live daily result passed');
   if(label==='desktop'){
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.locator('.stella-perch[data-motion=off][data-state=idle]').waitFor();
    await page.getByText('Tools',{exact:true}).click();
    await page.getByLabel('Show miniature').uncheck();
    if(await page.locator('.stella-perch').count())throw Error('Visibility preference failed');
   }
   const video=page.video();await page.close();if(video)await video.saveAs(path.join(out,'stella-transitions.webm'));
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
