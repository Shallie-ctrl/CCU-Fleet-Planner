const vm=require('node:vm'),assert=require('node:assert/strict')
const text=require('node:fs').readFileSync('HangarImport/scan.js','utf8')
const title={innerText:'Ship Upgrades - Galaxy to Ironclad - Warbond'}
const entry={dataset:{pledgeId:'52'},getClientRects:()=>[1],contains:()=>false,querySelector:()=>title,innerText:title.innerText+'\n12 Month Insurance\nBuyback $45.50'}
const location={origin:'https://robertsspaceindustries.com',pathname:'/en/account/buy-back-pledges'}
const selection={containsNode:node=>node===title}
const scan=vm.runInNewContext('('+text+')',{location,window:{getSelection:()=>selection},document:{querySelectorAll:()=>[entry,{...entry,querySelector:()=>({})}]}})
;(async()=>{
 const rows=await scan(true)
 assert.deepEqual(JSON.parse(JSON.stringify(rows)),[{id:'52',src:'Galaxy',dst:'Ironclad',kind:'Buyback',wb:true,insurance:'12 Monate',cents:4550,melt:null}])
 selection.isCollapsed=true
 assert.equal((await scan(true)).length,0)
 selection.isCollapsed=false
 location.origin='https://invalid.example'
 assert.equal((await scan(true)).length,0)
 console.log('Auswahl, CCU, Laufzeit, Buyback und Herkunft OK')
})().catch(e=>{console.error(e);process.exitCode=1})
