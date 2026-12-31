// One local browser for the whole build. DevTools pipe, no debugging port or npm packages.
import {spawn} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {once} from 'node:events'
const [chrome,folder]=process.argv.slice(2)
const jobs=JSON.parse(readFileSync(0,'utf8'))
const proc=spawn(chrome,['--headless','--disable-gpu','--no-first-run','--disable-background-networking',
 '--disable-dev-shm-usage','--remote-debugging-pipe','--user-data-dir='+folder+'/profile','about:blank'],
 {stdio:['ignore','ignore','inherit','pipe','pipe']})
let seq=0,sessionId,pending='',queue=new Map()
proc.stdio[4].setEncoding('utf8')
proc.stdio[4].on('data',chunk=>{
 const packets=(pending+chunk).split('\0')
 pending=packets.pop()
 for(const packet of packets){
  const msg=JSON.parse(packet)
  if(queue.has(msg.id)){queue.get(msg.id)(msg);queue.delete(msg.id)}
 }
})
function call(method,params={}){
 const id=++seq
 return new Promise((resolve,reject)=>{
  queue.set(id,msg=>msg.error?reject(new Error(msg.error.message)):resolve(msg.result))
  proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0')
 })
}
try{
 const {targetId}=await call('Target.createTarget',{url:'about:blank'})
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await call('Emulation.setDeviceMetricsOverride',{width:1200,height:630,deviceScaleFactor:1,mobile:false})
 await call('Page.navigate',{url:new URL('cover.html',import.meta.url).href})
 for(let i=0;i<100;i++){
  const ready=await call('Runtime.evaluate',{expression:'document.readyState==="complete" && typeof draw==="function"'})
  if(ready.result.value)break
  await new Promise(resolve=>setTimeout(resolve,30))
 }
 for(const [i,job] of jobs.entries()){
  const draw=await call('Runtime.evaluate',{expression:'draw('+JSON.stringify(job)+')',awaitPromise:true})
  if(draw.result.value!==true)throw new Error(draw.result.description||'Cover render failed')
  const {data}=await call('Page.captureScreenshot',{format:'png'})
  writeFileSync(folder+'/'+i+'.png', Buffer.from(data,'base64'))
 }
}finally{
 if(proc.exitCode===null && proc.signalCode===null){proc.kill();await once(proc,'exit')}
}
