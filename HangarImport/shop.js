// Only inspect the visible text of the active RSI tab on an explicit click.
// Do not collect cookies, credentials, form data, account IDs or page contents.
function shop(tab){
 document.querySelector('h3').textContent='RSI-Angebot vergleichen'
 document.querySelector('#info').textContent='Lade den Prüfzettel aus Strategien. Wähle das passende Angebot bei RSI. Die Textsuche liefert Hinweise. Prüfe Auswahl, Betrag und Versicherung selbst.'
 document.querySelector('#save').hidden=true
 let root=document.querySelector('main')
 root.innerHTML='<input type=file accept=".json"><select style="max-width:460px"></select><p></p><button>Aktuelle Ansicht vergleichen</button><div></div>'
 let file=root.querySelector('input'),sel=root.querySelector('select'),log=root.querySelector('div'),items=[]
 function change(){
 let x=items[sel.selectedIndex]
 if(!x)return
 root.querySelector('p').textContent=x.qty+' × '+(x.src||'Basis')+' → '+x.dst+' · '+(x.cents/100).toFixed(2)+' USD netto pro Stück · '+(x.wb?'Warbond':'Standard')+(x.lti?' · LTI':'')
 log.textContent=''
 }
 function fill(){
 sel.replaceChildren()
 items.forEach((x,i)=>sel.add(new Option((x.src||'Basis')+' → '+x.dst+' '+(x.wb?'WB':''),i)))
 change()
 }
 file.onchange=async()=>{
 try{
 let d=JSON.parse(await file.files[0].text())
 if(!Array.isArray(d.review)||!d.review.length||d.review.length>500||!d.review.every(x=>typeof x.src==='string'&&typeof x.dst==='string'&&Number.isInteger(x.cents)))throw Error()
 items=d.review
 await webext.storage.local.set({items})
 fill()
 }catch{log.textContent='Bitte einen gültigen Prüfzettel wählen.'}
 }
 webext.storage.local.get('items').then(d=>{if(d.items){items=d.items;fill()}})
 sel.onchange=change
 root.querySelector('button').onclick=async()=>{
 let x=items[sel.selectedIndex]
 if(!x)return
 try{
 let [{result}]=await webext.scripting.executeScript({target:{tabId:tab.id},args:[x],func:(x)=>{
 if(location.hostname!=='robertsspaceindustries.com'||!location.pathname.includes('/pledge/'))return []
 let text=document.body.innerText.toLowerCase().replace(/\s+/g,' ')
 let words=[x.src,x.dst,x.wb?'Warbond':'',x.lti?'LTI':''].filter(Boolean)
 let labels=words.map(w=>[w,text.includes(w.toLowerCase())])
 let prices=Array.from(text.matchAll(/(?:usd\s*|\$\s*)(\d+(?:[.,]\d{2})?)(?!\d)/g),m=>Math.round(Number(m[1].replace(',','.'))*100))
 labels.push(['USD-Betrag',prices.includes(x.cents)])
 return labels
 }})
 log.innerText=result.map(([w,ok])=>w+' · '+(ok?'Text gefunden':'nicht erkannt')).join('\n')+'\nTreffer können aus verschiedenen Angeboten stammen. Nur im Planer selbst bestätigen.'
 }catch{log.textContent='Ansicht nicht lesbar.'}
 }
 let clear=document.createElement('button')
 clear.textContent='Prüfzettel löschen'
 clear.onclick=async()=>{await webext.storage.local.remove('items');root.replaceChildren()}
 root.append(clear)
}
