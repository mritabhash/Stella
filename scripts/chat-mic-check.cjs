const {chromium}=require('../.runtime/chat-qa/node_modules/playwright');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-audio-capture='+path.resolve('.runtime/chat-fixture.wav')]});
 try{
  const page=await browser.newPage({permissions:['microphone']});
  await page.goto('http://127.0.0.1:5173');
  await page.locator('.paper-question').click();
  await page.getByRole('button',{name:'Voice input'}).click();
  const finish=page.getByRole('button',{name:'Finish recording'});
  await finish.waitFor();
  await page.waitForTimeout(4300);
  await finish.click();
  await page.waitForFunction(()=>/birth chart/i.test(document.querySelector('.folio-paper textarea')?.value),null,{timeout:120000});
  console.log(await page.getByRole('textbox',{name:'Message Stella'}).inputValue());
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
