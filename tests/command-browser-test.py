from playwright.sync_api import sync_playwright
from pathlib import Path
import json,time,os
root=Path(os.getenv('BROWSER_TEST_OUTPUT','preview-tests')); root.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE') or None,headless=True,args=['--no-sandbox','--disable-gpu','--single-process','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1,accept_downloads=True)
 errors=[]
 page.on('pageerror',lambda error:errors.append(str(error)))
 base=os.getenv('BHARAT_BASE_URL','http://127.0.0.1:3000/')
 def go(path):
  page.goto(base+path,wait_until='load');page.wait_for_timeout(150);assert page.locator('h1').count()>0,path
 def shot(path,name):
  go(path);page.screenshot(path=str(root/name),animations='disabled'); print(name, page.title(), flush=True)
 shot('index.html','Bharat-Railways-Command.png')
 shot('command/network/index.html','Bharat-Railways-Network.png')
 page.locator('#zoneFilter').select_option('ER');page.locator('#mapPlus').click();page.locator('#trainSearch').fill('12951');page.locator('#applyTrain').click();assert '12951' in page.locator('h2').all_text_contents()[1] or '12951' in page.locator('#content').inner_text()
 go('command/missions/index.html');page.locator('input[name=name]').fill('Prototype verification mission');page.locator('input[name=date]').fill('2026-12-20');page.locator('#missionForm button[type=submit]').click();assert 'Prototype verification mission' in page.locator('#content').inner_text();page.locator('[data-mission]').first.click();assert 'In review' in page.locator('#content').inner_text()
 shot('command/missions/index.html','Bharat-Railways-Missions.png')
 go('command/telemetry/index.html');page.locator('#play').click();page.wait_for_timeout(550);page.locator('#play').click();assert int(page.locator('#position').input_value())>0;page.locator('#metricSelect').select_option('axleG');page.locator('#position').fill('65')
 page.screenshot(path=str(root/'Bharat-Railways-Telemetry.png'),animations='disabled')
 go('command/defects/index.html');assert page.locator('[data-review]').count()>0;page.locator('[data-review]').first.click();page.locator('#reviewForm select').select_option('Reviewed');page.locator('#reviewForm input').fill('Synthetic example reviewed');page.locator('#reviewForm button').first.click();assert 'Reviewed' in page.locator('#defectTable').inner_text()
 page.locator('[data-review]').first.click();page.locator('#newOrder').click();page.wait_for_url('**/maintenance/index.html');assert 'Review Gauge deviation' in page.locator('#content').inner_text();page.locator('[data-order]').first.click();assert 'In progress' in page.locator('#content').inner_text()
 shot('command/defects/index.html','Bharat-Railways-Defects.png')
 shot('command/maintenance/index.html','Bharat-Railways-Maintenance.png')
 shot('command/analytics/index.html','Bharat-Railways-Analytics.png')
 shot('command/integrity/index.html','Bharat-Railways-Integrity.png')
 go('command/integration/index.html')
 with page.expect_download() as dl:page.locator('#example').click()
 file=dl.value.path()
 page.locator('#importFile').set_input_files(file);page.locator('#importSession').click();page.wait_for_timeout(300);assert 'Validated' in page.locator('#validation').inner_text()
 go('command/telemetry/index.html');assert 'IMPORTED' in page.locator('#content').inner_text()
 go('command/integration/index.html');page.locator('#clearSession').click()
 shot('command/integration/index.html','Bharat-Railways-Integration.png')
 go('portal/index.html');assert 'Bharat Railways' in page.title()
 go('operations/index.html?train=12301&page=overview');assert page.locator('#page').inner_text()
 page.set_viewport_size({'width':390,'height':844});shot('index.html','Bharat-Railways-Mobile.png');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
 page.locator('#menu').click();assert 'open' in page.locator('#sidebar').get_attribute('class')
 assert not errors,errors
 print('PASS Browser: 9 command pages, route filters, mission workflow, replay, review, work order, import and mobile; zero page errors',flush=True)
 b.close()
