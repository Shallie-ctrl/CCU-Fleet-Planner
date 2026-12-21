async function scan(selectedOnly=false){
 if(location.origin!=='https://robertsspaceindustries.com'||!/^\/(?:[a-z]{2}\/)?account\/(?:pledges|buy-back-pledges|buyback|hangar)(?:\/|$)/i.test(location.pathname))return []
 const kind=/buy-?back/i.test(location.pathname)?'Buyback':'Hangar'
 const clean=t=>t.replace(/\s+/g,' ').trim().slice(0,145)
 const selection=selectedOnly?window.getSelection():null
 if(selectedOnly&&(!selection||selection.isCollapsed))return []
 const entries=[...document.querySelectorAll('.list-items .pledge, .list-items .item, .pledge-list .pledge, .pledge-list .pledge-item, .list-items > li, .list-items > div[data-pledge-id], [data-pledge-id], .buyback-list > li')]
 const outer=entries.filter(e=>!entries.some(p=>p!==e&&p.contains(e))&&e.getClientRects().length)
 const result=[],counts=new Map()
 for(const e of outer){
  if(selectedOnly&&!selection.containsNode(e.querySelector('.pledge-title, .title, .name, h3, h4')||e,true))continue
  let raw=e.innerText||''
  if(selectedOnly&&!e.querySelector('.pledge-title, .title, .name, h3, h4'))continue
  let title=clean((e.querySelector('.pledge-title, .title, .name, h3, h4')?.innerText||raw).trim().split('\n')[0])
  if(!title)continue
  let t=title.replace(/^(?:standalone ships?|ship upgrades?|upgrades?|vehicles?)\s*[-–:]\s*/i,'').replace(/\s*[-–]\s*(?:warbond|WB|LTI)\s*$/i,'')
  let pair=t.match(/^(.+?)\s+to\s+(.+)$/i)
  let src=pair?pair[1]:'',dst=pair?pair[2]:t
  const lines=raw.split('\n').map(clean)
  let lti=lines.some(l=>/^(?:insurance\s*:?\s*)?(?:lifetime insurance|LTI|lebenslange versicherung)$/i.test(l))
  let duration=raw.match(/\b\d+\s*(?:months?|years?|monate|jahre)\s*(?:insurance|versicherung)?\b/i)
  const price=pattern=>{
   let line=lines.find(l=>pattern.test(l))
   let match=line?.match(/(?:USD\s*\$?|\$)\s*([0-9]+(?:\.\d{1,2})?)(?![0-9.,])/i)
   return match?Math.round(Number(match[1])*100):null
  }
  const id=e.dataset.pledgeId||e.querySelector('[data-pledge-id]')?.dataset.pledgeId||e.dataset.itemId||e.querySelector('input[name="pledge_id"]')?.value
  if(selectedOnly){
   const months=raw.match(/\b(\d{1,3})[ -]*(months?|years?|monate|jahre)\s+(?:insurance|versicherung)\b/i)
   const term=months?Number(months[1])*(/^(year|jahr)/i.test(months[2])?12:1):0
   result.push({id:String(id||''),src,dst,kind,wb:/\b(warbond|WB)\b/i.test(title),
    insurance:lti?'LTI':term&&term<=999?term+' Monate':'Unbekannt',
    cents:kind==='Buyback'?price(/^(buy back|buyback|price|rückkauf)/i)||0:0,
    melt:price(/^(melt value|exchange value|einschmelzwert)/i)})
   continue
  }
  let n=counts.get(title)||0;counts.set(title,n+1)
  let basis=kind+'|'+(id?'id:'+id:'title:'+title+'|'+n)
  let hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(basis))
  let syncId=Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('')
  let upgrades=lines.filter(l=>/^(?:upgrade|upgraded)\s+(?:from|to|[-–])/i.test(l)&&l!==title).slice(0,4)
  result.push({syncId,src,dst,kind,qty:1,policy:'keep',notes:[title,...upgrades].join(' · ').slice(0,500),
    wb:/\b(warbond|WB)\b/i.test(title),lti,insurance:lti?'LTI':duration?.[0]||'Unbekannt',
    cents:price(kind==='Buyback'?/^(buy back|buyback|price|rückkauf)/i:/^(purchase price|paid|kaufpreis)/i)||0,
    melt:price(/^(melt value|exchange value|einschmelzwert)/i)})
 }
 return result
}
