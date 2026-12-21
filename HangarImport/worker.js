importScripts('scan.js')
const pattern=/^https:\/\/robertsspaceindustries\.com\/(?:[a-z]{2}\/)?account\/(?:pledges|buy-back-pledges|buyback|hangar)(?:[/?#]|$)/i
let busy=false
async function sync(){
 if(busy)return 'Abgleich läuft bereits'
 busy=true
 try{
  let {key}=await chrome.storage.local.get('key')
  if(!key)return 'Kein Code hinterlegt'
  let tabs=(await chrome.tabs.query({url:'https://robertsspaceindustries.com/*'})).filter(t=>pattern.test(t.url))
  let count=0,added=0
  for(let tab of tabs){
   if(tab.discarded)continue
   let [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:scan})
   if(!result?.length)continue
   let response=await fetch('http://127.0.0.1:47861/hangar-sync',{method:'POST',credentials:'omit',redirect:'error',headers:{'X-Fleet-Key':key,'Content-Type':'application/json'},body:JSON.stringify(result),signal:AbortSignal.timeout(8000)})
   if(!response.ok)throw Error('Planer starten und Verbindungscode prüfen.')
   let data=await response.json()
   if(data.error)throw Error(data.error)
   added+=data.added;count+=data.count
  }
  return count?count+' Zeilen gelesen · '+added+' neu':'Keine Einträge erkannt. RSI-Hangar öffnen und Details aufklappen.'
 }catch(e){return 'Fehler · '+e.message}finally{busy=false}
}
async function run(){
 const result=await sync()
 await chrome.storage.local.set({report:new Date().toLocaleString('de-DE')+' · '+result})
 return result
}
function schedule(){chrome.alarms.create('hangar',{periodInMinutes:10})}
chrome.runtime.onStartup.addListener(()=>{schedule();run()})
chrome.runtime.onInstalled.addListener(schedule)
chrome.alarms.onAlarm.addListener(a=>{if(a.name==='hangar')run()})
chrome.tabs.onUpdated.addListener((id,change,t)=>{if(change.status==='complete'&&pattern.test(t.url))setTimeout(run,2500)})
chrome.runtime.onMessage.addListener((msg,sender,answer)=>{
 if(msg==='sync'){schedule();run().then(answer);return true}
})
