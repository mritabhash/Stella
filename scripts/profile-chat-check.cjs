const {chromium}=require('../.runtime/chat-qa/node_modules/playwright');

(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.addInitScript(()=>localStorage.setItem('stella-profiles',JSON.stringify([{id:'fixture',name:'Fixture',date:'1999-12-02',time:'18:15',place:'Kolkata'}])));
  await page.goto('http://127.0.0.1:5173');
  await page.locator('.paper-question').click();
  await page.getByLabel('Share birth profile with this chat').selectOption('fixture');
  for(const [question,expected] of [['What Dasha am I in?','Mahadasha'],['When does it change?','Next Antardasha boundary'],['What about next year?','Mahadasha'],['Actually I was born at 6:40 PM, not 6:15','Before correction'],['আমার দশা কী?','মহাদশা']]){
   const count=await page.locator('.folio-msg.assistant').count();
   await page.getByLabel('Message Stella').fill(question);
   await page.getByRole('button',{name:'Send message'}).click();
   await page.locator('.folio-msg.assistant').nth(count).filter({hasText:expected}).waitFor({timeout:15000});
  }
  const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('stella-profiles')));
  if(saved[0].time!=='18:15')throw Error('Unexpected persistent correction');
  console.log('Five real profile consultation turns passed; saved time preserved.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
