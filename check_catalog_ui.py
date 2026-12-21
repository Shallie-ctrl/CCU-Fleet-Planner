from playwright.sync_api import sync_playwright
import subprocess,sys,tempfile,os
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
   errors=[]
   page.on('pageerror',lambda e: errors.append(str(e)))
   page.set_default_timeout(4000)
   page.add_init_script('window.chrome.webview={addEventListener:(k,fn)=>window.receive=fn}')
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
    assert page.locator('#detail .product').count()==10
    assert page.locator('#detail a').count()==3
    page.get_by_text('☆ Merken').click()
    page.get_by_text('★ Gemerkt',exact=True).wait_for()
    page.screenshot(path=h+'/detail.png')
    if os.getenv('PREVIEW'):
     import shutil
     for name in ['list','detail']:shutil.copy(h+'/'+name+'.png',os.getenv('PREVIEW'))
    page.locator('#detail .product').nth(3).click()
    page.get_by_text('Zu Galaxy',exact=True).click()
    page.get_by_text('← Katalog').click()
    page.locator('#findProduct').fill('')
    page.locator('#groups').get_by_text('Bodenfahrzeuge').click()
    assert 'Ursa Medivac' in page.locator('#productGrid').inner_text()
    for w in [860,1080,1920,3440]:
     page.set_viewport_size(dict(width=w,height=850))
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
    page.evaluate("""receive({data:[{syncId:'1'.repeat(64),src:'',dst:'Galaxy',wb:false,kind:'Hangar',cents:0,insurance:'LTI',lti:true,melt:null,notes:'Test'}]})""")
    page.get_by_text('Auswahl übernehmen').click()
    page.wait_for_function("() => s.items.length===1")
   else:
    page.locator('#groups').get_by_text('Gemerkt').click()
    assert page.locator('#productGrid .product').count()==1
    assert page.evaluate("s.items[0].dst==='Galaxy' && s.items[0].policy==='keep' && !s.targets.length")
   assert not errors,errors
   page.close()
  finally:p.terminate();p.wait()
