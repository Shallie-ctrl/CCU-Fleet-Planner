async function main(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
 const u=new URL(tab.url)
 if(u.hostname==='robertsspaceindustries.com'&&u.protocol==='https:'&&u.pathname.includes('/pledge/'))return shop(tab)
 const root=document.querySelector('main'),info=document.querySelector('#info'),btn=document.querySelector('#save')
 document.querySelector('h3').textContent='Hangar und Buybacks'
 const state=await chrome.storage.local.get(['key','report'])
 info.textContent=state.report||'Noch kein Abgleich.'
 root.innerHTML='<p>Nur den lokalen Verbindungscode aus „Mein Hangar“ eintragen. Kein RSI-Passwort. Nach dem Verbinden werden offene RSI-Hangarseiten bei Seitenaufruf und alle zehn Minuten lokal abgeglichen.</p><input type=password placeholder="Verbindungscode" autocomplete=off><button id="connect">Verbinden</button><button id="off">Trennen</button><button id="now">Jetzt abgleichen</button>'
 const input=root.querySelector('input')
 if(state.key)input.placeholder='Code gespeichert'
 const sync=async()=>{info.textContent='Abgleich läuft …';info.textContent=await chrome.runtime.sendMessage('sync')}
 document.querySelector('#connect').onclick=async()=>{
  if(!/^[a-zA-Z0-9_-]{32}$/.test(input.value.trim())){info.textContent='Verbindungscode prüfen.';return}
  await chrome.storage.local.set({key:input.value.trim()});input.value='';await sync()
 }
 document.querySelector('#now').onclick=sync
 document.querySelector('#off').onclick=async()=>{await chrome.storage.local.remove(['key','report']);info.textContent='Getrennt.'}
 btn.textContent='Alternativ · offene Seite als JSON exportieren'
 btn.onclick=async()=>{
  let [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:scan})
  if(!result?.length){info.textContent='Keine Einträge auf dieser Seite erkannt.';return}
  let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(result)]));a.download='Hangar-Seite.json';a.click()
 }
}
main().catch(e=>document.getElementById('info').textContent=e.message)
