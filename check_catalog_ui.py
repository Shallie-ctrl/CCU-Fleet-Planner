from playwright.sync_api import sync_playwright, expect
import subprocess,sys,tempfile,os

def has_item(state, name, qty):
 return any(x.get("dst")==name and x.get("qty")==qty for x in state.get("items", []))

def saved_plan(response, name, qty):
 return (response.url.endswith("/plan") and response.request.method=="POST"
         and has_item(response.request.post_data_json, name, qty))

def verify_saved(response):
 assert response.ok, response.status
 result=response.json()
 assert not result.get("stale") and not result.get("error"), result

for stream in (sys.stdout, sys.stderr):
 if hasattr(stream, "reconfigure"):
  stream.reconfigure(encoding="utf-8", errors="backslashreplace")
with tempfile.TemporaryDirectory() as h,sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),ignore_default_args=['--hide-scrollbars'])
 for i in range(2):
  p=subprocess.Popen([sys.executable,'planner.py','--test'],env=dict(os.environ,CCU_HOME=h),stdout=subprocess.PIPE,text=True)
  try:
   url=p.stdout.readline().strip()
   page=b.new_page(viewport=dict(width=1400,height=950))
   page.route('https://**/*',lambda r:r.abort())
   page.route('**/market',lambda route:route.fulfill(json=dict(offline=False,rows=[
      dict(price=249.50,currency='EUR',variant='Galaxy',insurance='LTI',state='gelistet',source='Test',time=1),
      dict(price=180,currency='USD',variant='Galaxy',insurance='24 Monate',state='ausverkauft',source='Test',time=1)])))
   errors=[]
   page.on('pageerror',lambda e: errors.append(str(e)))
   page.set_default_timeout(4000)
   page.add_init_script('window.chrome = window.chrome || {}; window.chrome.webview = {addEventListener:(k,fn)=>window.receive=fn, postMessage:msg=>window.lastNativeMessage=msg}')
   page.goto(url)
   page.wait_for_function('() => !!m && !!latestPlan')
   if not i:
    page.get_by_text('Überspringen',exact=True).click()
    page.locator('#tabs [data-page="3"]').click()
    page.locator('#list button[aria-expanded]').nth(35).scroll_into_view_if_needed()
    pos=page.evaluate('scrollY')
    page.locator('#list button[aria-expanded]').nth(35).click()
    page.locator('#list .historyBox h2').wait_for()
    assert abs(page.evaluate('scrollY')-pos)<2
    page.locator('#list button[aria-expanded]').nth(36).click()
    assert page.locator('#list .historyBox').count()==2
    page.locator('#list button[aria-expanded]').nth(35).click()
    assert page.locator('#list .historyBox').count()==1
    assert page.evaluate("getComputedStyle(document.documentElement).scrollbarWidth==='none'")
    page.locator('#tabs [data-page="8"]').click()
   page.locator('#findProduct').fill('Galaxy')
   page.screenshot(path=h+'/list.png')
   print(page.locator('#hitCount').inner_text(),page.locator('#productGrid').inner_text()[:100])
   if not i:
    page.locator('#productGrid .product').first.click()
    detail=page.locator('#detail')
    expect(detail.locator('h1')).to_have_text('Galaxy')
    expect(detail.locator('.product').filter(has_text='Galaxy - Cargo Module')).to_be_visible()
    expect(detail.locator('.product').filter(has_text='Galaxy - Candor Paint')).to_be_visible()
    for label, path, price in [
     ('Warbond','Galaxy-2-Year-Warbond','360,00'),
     ('Standard','Galaxy','400,00')]:
     offer=detail.locator('.offer').filter(has_text='RSI · '+label+' · Galaxy')
     expect(offer).to_have_count(1)
     expect(offer.locator('a')).to_have_attribute('href','https://robertsspaceindustries.com/pledge/Standalone-Ships/'+path)
     expect(offer.locator('b')).to_contain_text(price+' $')
     expect(offer.locator('b')).to_contain_text('€')
    third=detail.locator('.offer').filter(has_text='MMOPIXEL · Drittanbieter')
    expect(third.locator('#marketValue')).to_contain_text('249,50')
    expect(third.locator('#marketValue')).to_contain_text('Lifetime Insurance (LTI)')
    expect(third.locator('#marketValue')).to_contain_text('ausverkauft')
    expect(third.locator('a')).to_have_attribute('href','https://www.mmopixel.com/de/star-citizen/galaxy-standalone-ship')
    if page.evaluate('!!window.chrome?.webview'):
     expect(detail.get_by_role('button',name='RSI Explore · 3D')).to_be_visible()
     detail.get_by_role('button',name='RSI Explore · 3D').click()
     assert page.evaluate('window.lastNativeMessage')=='galaxy'
    else:
     expect(detail.get_by_role('link',name='RSI Explore')).to_have_attribute('href','https://robertsspaceindustries.com/en/pledge/ships/galaxy/Galaxy')
    page.get_by_text('☆ Merken').click()
    page.get_by_text('★ Gemerkt',exact=True).wait_for()
    page.screenshot(path=h+'/detail.png')
    if os.getenv('PREVIEW'):
     import shutil
     for name in ['list','detail']:shutil.copy(h+'/'+name+'.png',os.getenv('PREVIEW'))
    detail.locator('.product').filter(has_text='Galaxy - Cargo Module').click()
    page.get_by_text('Zu Galaxy',exact=True).click()
    page.get_by_text('← Katalog').click()
    page.locator('#findProduct').fill('')
    page.locator('#groups').get_by_text('Bodenfahrzeuge').click()
    assert 'Ursa Medivac' in page.locator('#productGrid').inner_text()
    for w in [860,1080,1920,3440]:
     page.set_viewport_size(dict(width=w,height=850))
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
    page.evaluate("""receive({data:[{syncId:'1'.repeat(64),src:'',dst:'Galaxy',wb:false,kind:'Hangar',cents:0,insurance:'LTI',lti:true,melt:null,notes:'Test'}]})""")
    with page.expect_response(lambda r:saved_plan(r,'Galaxy',1)) as imported:
     page.get_by_text('Auswahl übernehmen').click()
    verify_saved(imported.value)
    expect(page.locator('#stock')).to_contain_text('Galaxy')
    page.get_by_text('+ Schiff oder CCU',exact=True).click()
    page.locator('#dst').fill('Asgard')
    page.locator('#units').fill('2')
    with page.expect_response(lambda r:saved_plan(r,'Asgard',2)) as saved:
     page.locator('#edit button.primary').click()
    verify_saved(saved.value)
    expect(page.locator('#stock')).to_contain_text('Asgard')
    persisted=page.evaluate("async () => (await api('get')).state")
    assert len(persisted['items'])==2 and has_item(persisted,'Asgard',2), persisted['items']
   else:
    persisted=page.evaluate("async () => (await api('get')).state")
    assert len(persisted['items'])==2 and has_item(persisted,'Asgard',2), persisted['items']
    page.locator('#groups').get_by_text('Gemerkt').click()
    expect(page.locator('#productGrid .product')).to_have_count(1)
    assert any(x['dst']=='Galaxy' and x['policy']=='keep' for x in persisted['items']) and not persisted['targets']
    page.locator('#tabs [data-page="0"]').click()
    page.locator('#target').fill('Ironclad')
    page.locator('form:has(#target) button.primary').click()
    expect(page.locator('#future42')).to_contain_text('Angebot abwarten')
    page.locator('#future42 button').click()
    expect(page.locator('#mode422')).to_contain_text('Ironclad')
    page.locator('#mode424 summary').click()
    expect(page.locator('#mode424')).to_contain_text('Theoretisch · ungeprüft')
    expect(page.locator('#mode424 a')).to_have_count(0)
   assert not errors,errors
   page.close()
  finally:p.terminate();p.wait()
