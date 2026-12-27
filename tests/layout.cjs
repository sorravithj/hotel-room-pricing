// Local QA only. Install playwright-core in the QA folder before running.
const {chromium}=require(process.env.TEMP+'/hotel-phase5-qa/node_modules/playwright-core')
const fs=require('node:fs')
;(async()=>{
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
for(const [width,height] of [[1440,960],[390,844]]){
 const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:1})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 for(const path of ['','preparation','patterns','evidence','drivers','performance','simulator','recommendations']){
  const t=Date.now()
  await p.goto('http://127.0.0.1:8765/'+path)
  await p.getByText(path=='recommendations'?'Return to Overview':/^Next · /).last().waitFor({state:'attached',timeout:30000})
  if(['','patterns','evidence','drivers','performance'].includes(path))
      await p.locator('.js-plotly-plot .main-svg').first().waitFor({state:'attached'})
  await p.waitForTimeout(500)
  const body=await p.locator('body').innerText()
  if(body.includes('could not load')||body.includes('Traceback'))throw Error(body.slice(-500))
  const overflow=await p.evaluate(()=>[document.documentElement.scrollWidth-innerWidth,...Array.from(document.querySelectorAll('.js-plotly-plot')).map(x=>Math.round(x.getBoundingClientRect().right-innerWidth))])
  console.log(width,path||'overview',Date.now()-t,overflow,errors.slice(-1))
  if(Math.max(...overflow)>2)throw Error('horizontal overflow')
  await p.screenshot({path:'outputs/private/'+width+'-'+(path||'overview')+'.png',fullPage:true})
  if(['','patterns','drivers','performance','simulator'].includes(path)){
    const target=path=='simulator'?p.getByText('Scenario B compared with A'):p.locator('.js-plotly-plot').nth(path=='drivers'?1:0)
    await target.evaluate(node=>node.scrollIntoView({block:'center'}))
    await p.waitForTimeout(300)
    await p.screenshot({path:'outputs/private/'+width+'-'+(path||'overview')+'-detail.png'})
  }
  if(errors.length)throw Error(errors.join(' '))
 }
 await p.close()
}
}finally{await browser.close()}
})().catch(e=>{console.log(e);process.exitCode=1})
