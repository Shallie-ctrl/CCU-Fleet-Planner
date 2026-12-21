const webext=globalThis.browser||chrome
const host='com.clin.fleet'
const byId=id=>document.getElementById(id)
const info=msg=>{byId('info').textContent=msg}
async function request(data){
 let reply
 try{reply=await webext.runtime.sendNativeMessage(host,{v:1,...data})}
 catch{throw Error('Connector nicht erreichbar. Beta 4.3 installieren und in Mein Hangar aktivieren.')}
 if(!reply?.ok)throw Error(reply?.error||'Connector aktualisieren.')
 return reply
}
async function main(){
 const [tab]=await webext.tabs.query({active:true,currentWindow:true})
 const u=new URL(tab?.url||'about:blank')
 if(u.origin!=='https://robertsspaceindustries.com')throw Error('Öffne zuerst deinen RSI-Hangar.')
 if(u.pathname.includes('/pledge/'))return shop(tab)
 if(!/^\/(?:[a-z]{2}\/)?account\/(pledges|hangar|buy-back-pledges|buyback)\/?$/i.test(u.pathname))
  throw Error('Bitte Hangar oder Buybacks bei RSI öffnen.')
 const root=document.querySelector('main'),btn=byId('save')
 const {account,session,pending}=await request({op:'hello'})
 if(pending)return info('Erst die offene Vorschau im Planer abschließen.')
 info('Profil '+account+' · Markiere auf der Seite den Titel des gewünschten Eintrags. Öffne dann die Erweiterung und prüfe die Auswahl. Keine automatische Seitensuche.')
 btn.hidden=false
 btn.textContent='Markierte Einträge prüfen'
 btn.onclick=async()=>{
  btn.disabled=true
  try{
   const [{result}]=await webext.scripting.executeScript({target:{tabId:tab.id},func:scan,args:[true]})
   if(!result?.length)throw Error('Keine markierten Einträge erkannt. Titel markieren oder manuell im Planer eintragen.')
   root.replaceChildren()
   const selected=[]
   for(const r of result){
    const box=document.createElement('div')
    const use=document.createElement('input');use.type='checkbox'
    const label=document.createElement('label')
    label.append(use, r.kind+' · '+(r.src?r.src+' → ':'')+r.dst+' · '+r.insurance+(r.wb?' · WB':'')+
      (r.melt!=null?' · Melt '+(r.melt/100).toFixed(2)+' USD':'')+(r.cents?' · Rückkauf '+(r.cents/100).toFixed(2)+' USD':''))
    const id=document.createElement('input')
    id.value=r.id;id.placeholder='Stabile Kennung';id.maxLength=64
    box.append(label,document.createElement('br'),'ID ',id)
    root.append(box);selected.push({use,id,r})
   }
   info('Profil '+account+' · Nur korrekte Einträge anhaken. Fehlt die ID, vergib dauerhaft dieselbe eindeutige Kennung pro Exemplar. Pakete bitte manuell prüfen.')
   btn.textContent='Auswahl an Planer senden'
   btn.onclick=async()=>{
    btn.disabled=true
    try{
     const rows=selected.filter(x=>x.use.checked).map(({r,id})=>({...r,id:id.value.trim()}))
     if(!rows.length||rows.some(r=>!/^[-a-zA-Z0-9_]{1,64}$/.test(r.id)))throw Error('Auswahl und Kennungen prüfen.')
     await request({op:'send',session,rows})
     root.replaceChildren();btn.hidden=true
     info('Im Planer unter Mein Hangar die Vorschau bestätigen.')
    }catch(e){info(e.message)}finally{btn.disabled=false}
   }
  }catch(e){info(e.message)}finally{btn.disabled=false}
 }
}
main().catch(e=>info(e.message))
