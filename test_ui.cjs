// Node 18+ integration check, no browser layout or native UI.
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const assert=require('node:assert/strict')
const home=fs.mkdtempSync(path.join(os.tmpdir(),'ccu-test-'))
async function session(round){
 const proc=spawn(process.env.PYTHON||'python',['planner.py','--test'],{env:{...process.env,CCU_HOME:home},stdio:['ignore','pipe','inherit']})
 try{
 const base=await new Promise((ok,fail)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.on('exit',()=>fail(Error('Start fehlgeschlagen')))})
 const fetch=(url,opts)=>global.fetch(base+url,{...opts,headers:{Origin:new URL(base).origin}})
 const html=await (await fetch('')).text()
 const elements={},window={},location={hash:''},document={querySelectorAll:()=>[],createElement:()=>({}),getElementById:id=>elements[id]??={value:'',checked:false,classList:{add(){},remove(){}},scrollIntoView(){},focus(){},reset(){},append(){}}}
 const js=html.split('<script>')[1].split('\nload().then(')[0]
 await eval('(async()=>{'+js+`
 await load()
 await boot()
 assert.equal(category({syncId:'id',kind:'Hangar',dst:'Luminalia Gift 2956'}),'Prüfen')
 assert.equal(category({syncId:'id',kind:'Hangar',dst:'Galaxy'}),'Schiff')
 assert.equal(category({kind:'Hangar',dst:'Eigenes Modell'}),'Schiff')
 const html44=releaseNotes({tag:'v44',notes:['## Neu','- <script>','## Alt','Eintrag'].join(String.fromCharCode(10)),url:'https://github.com/'})
 assert.ok(html44.includes('<details>')&&html44.includes('&#60;script&#62;')&&!html44.includes('<script>'))
 if(!round){
   $('edit').hidden=true
   await fleet()
   assert.ok($('bridge').textContent.includes('Getrennt'))
   const cx=await api('connector',{op:'connect',account:'main'})
   assert.equal(cx.active,'main')
   await load()
   await fleet()
   assert.ok($('bridge').textContent.includes('Warte auf Erweiterung'))
   await api('connector',{op:'disconnect'})
 }
 {
 const oldRate=m.rate,oldStamp=m.stamp
 m.rate=[1,new Date().toISOString().slice(0,10)];m.stamp=Date.now()
 const x={name:'Galaxy',offers:[{stock:true,p:100,hk:'Galaxy',k:'ships'}]}
 const data={rows:[{price:90,currency:'EUR',state:'gelistet',variant:'<test>',insurance:'LTI',source:'Test',time:m.stamp}]}
 const cardText=priceCards(x,data)
 assert.ok(cardText.includes('29,00')&&cardText.includes('MMOPIXEL rechnerisch günstiger')&&!cardText.includes('<test>'))
 assert.ok(!priceCards(x,{...data,offline:true}).includes('günstiger'))
 data.rows[0].state='ausverkauft'
 assert.ok(!priceCards(x,data).includes('günstiger'))
 m.rate=oldRate;m.stamp=oldStamp
 }
 if(!round){
   assert.ok($('tour').innerHTML.includes('Willkommen'))
   for(let j=1;j<10;j++){tour(j);assert.ok($('tour').innerHTML.includes((j+1)+' / 10'));await new Promise(r=>setTimeout(r,25))}
   tour(-1)
   await new Promise(r=>setTimeout(r,100))
   assert.equal(currentPage,8)
 }
 assert.equal(entries.length,12)
 assert.deepEqual(entries.slice(-3).map(e=>e[1]),['Hilfe','Meldungen','Einstellungen'])
 assert.ok(!html.includes('Prüfzettel für Browser-Erweiterung'))
 const asgard=archive.find(x=>x.name==='Asgard')
 assert.equal(refPrice(asgard),350)
 assert.ok(asgard.market.endsWith('/asgard-standalone-ship'))
 addCompare('Asgard');addCompare('Galaxy')
 assert.ok($('compareGrid').innerHTML.includes('Galaxy'))
 assert.ok($('compareGrid').innerHTML.includes('Asgard'))
 $('helpQuery').value='Store Credit';helpList()
 assert.ok($('topics').innerHTML.includes('Warbond'))
 $('helpLang').value='en';helpList();assert.ok($('topics').innerHTML.includes('fresh money'))
 const slot={}
 await fillHistory(slot,'Galaxy')
 assert.ok(slot.innerHTML.includes('Historischer Tiefstpreis'))
 assert.equal((await api('updateStatus')).available,false)
 assert.ok((await api('install')).error)
 assert.ok((await api('pref',{key:'tour',value:55})).error)
 if(round){assert.equal(m.prefs.fold,true);assert.equal(m.prefs.tour,-1)}
 if(!round){
   await changePref('fold',true);await changePref('tour',-1)
   assert.equal(archive.length,328)
   $('findProduct').value='Galaxy';browseList()
   assert.equal($('hitCount').textContent,'11 Treffer')
   productDetail(archive.findIndex(x=>x.name==='Galaxy'))
   assert.ok($('detail').innerHTML.includes('Galaxy - Cargo Module'))
   assert.ok($('detail').innerHTML.includes('Galaxy - Candor Paint'))
   assert.ok($('detail').innerHTML.includes('https://www.mmopixel.com/de/star-citizen/galaxy-standalone-ship'))
   assert.equal(archive[chosen].offers.length,2)
   for(const offer of archive[chosen].offers){
     assert.ok($('detail').innerHTML.includes('href="'+offer.u+'"'))
     assert.ok($('detail').innerHTML.includes(usd(offer.p*100)))
   }
   assert.ok($('detail').innerHTML.includes('€'))
   assert.ok($('detail').innerHTML.includes('RSI Explore'))
   await bookmark()
   assert.deepEqual(s.targets,[])
   backToList()
   resetBrowse();pickGroup(2)
   assert.ok($('productGrid').innerHTML.includes('Ursa Medivac'))
   assert.ok(!$('productGrid').innerHTML.includes('Galaxy'))
   const simulated={syncId:'1'.repeat(64),src:'',dst:'Ursa',wb:false,kind:'Hangar',cents:0,insurance:'Unbekannt',lti:false,melt:null,notes:'Test'}
   assert.equal((await api('visible',[simulated])).added,1)
   assert.equal((await api('visible',[simulated])).added,0)
   await load()
   assert.equal(s.items.length,1)
   $('kind').value='Schiff';editItem(-1)
   $('dst').value='Galaxy';hangarReference()
   $('policy').value='keep';$('units').value='1';$('currency').value='EUR';$('cost').value='288';$('ilti').checked=true
   await item()
   assert.equal(s.items.length,2)
   s.targets=['Ironclad'];await draw()
   await strategy(latestPlan,seq)
   assert.ok($('result').innerHTML.includes('future42'))
   assert.ok($('future42').innerHTML.includes('Angebot abwarten'))
   assert.ok($('future42').innerHTML.includes('Ironclad'))
   for(const mode of ['Sofortkauf','Geduldig sammeln','Maximales Sparpotenzial','Theoretische Planung'])
     assert.ok($('strategy').innerHTML.includes(mode))
   assert.ok($('strategy').innerHTML.includes('LTI vorausgesetzt'))
   assert.ok(reviewRows.every(x=>['Basis','CCU geschätzt'].includes(x.kind)))
   assert.ok(!latestPlan.best)
   console.log('Ironclad: vier Strategien und getrennte Prüfliste OK')
   s.targets=['Galaxy'];await draw()
   assert.ok($('result').innerHTML.includes('Speichern & teilen'))
   fromPlan(0)
   for(let j=0;j<100&&!currentRoute;j++)await new Promise(r=>setTimeout(r,20))
   assert.ok(currentRoute);assert.ok(currentRoute.lti)
   await saveRoute()
   assert.equal(savedRoutes.length,1)
   fs.writeFileSync(path.join(home,'shared'),currentRoute.code)
 }else{
   assert.deepEqual(marks,['Galaxy'])
   assert.equal(s.items[0].policy,'keep')
   assert.equal(s.items[0].dst,'Ursa')
   assert.equal(s.items.length,2)
   const manual=s.items[1]
   assert.ok(manual.kind==='Hangar' && manual.dst==='Galaxy' && manual.policy==='keep' && !manual.syncId && manual.lti && manual.eur===28800)
   console.log('Manueller Hangar mit EUR und LTI nach Neustart OK')
   await library()
   assert.equal(savedRoutes[0].name,'Galaxy')
   assert.equal(s.targets[0],'Galaxy')
   await reviewRoute({code:fs.readFileSync(path.join(home,'shared'),'utf8')})
   assert.deepEqual(currentRoute.rows,savedRoutes[0].rows)
   await optimize()
   assert.ok($('altRoute').textContent.includes('Galaxy'))
   await snapshot()
   assert.ok($('saved').textContent.includes('Geprüfte'))
   console.log('Galaxy: Speichern, Teilen, Neustart, Import, Alternative, Backup OK')
 }
 await new Promise(r=>setTimeout(r,250))
 })()`)
 }finally{proc.kill()}
}
session(0).then(()=>session(1)).catch(e=>{console.error(e);process.exitCode=1}).finally(()=>fs.rmSync(home,{recursive:true,force:true}))
