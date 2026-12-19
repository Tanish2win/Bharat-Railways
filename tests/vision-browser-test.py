import os, pathlib, json, time
from playwright.sync_api import sync_playwright, expect
base=os.environ.get("BHARAT_BASE_URL","http://127.0.0.1:8766/")
root=pathlib.Path(__file__).resolve().parents[1]
out=pathlib.Path(os.getenv("BROWSER_TEST_OUTPUT",str(root/"preview-tests")));out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE","/usr/bin/chromium"),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
 page=browser.new_page(permissions=['camera'],viewport={'width':1600,'height':1250},accept_downloads=True)
 errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
 page.on("console",lambda m: print("CONSOLE",m.type,m.text,flush=True) if m.type=="error" else None)
 page.goto(base,wait_until="load")
 expect(page.locator("#engineStatus")).to_contain_text("READY",timeout=30000)
 expect(page.locator("#candidateCount")).not_to_have_text("—",timeout=30000)
 print("SAMPLE",page.locator("#feedback").inner_text(), "CANDIDATES",page.locator("#candidateCount").inner_text(),flush=True)
 assert int(page.locator("#candidateCount").inner_text())>=2
 assert page.locator("#qualityCount").inner_text()=="2/2"
 page.screenshot(path=str(out/"Bharat-Railways-OpenCV-Lab.png"),animations="disabled")
 with page.expect_download() as dl:page.locator("#exportJson").click()
 evidence=json.loads(dl.value.path().read_text());assert len(evidence["candidates"])>=2 and len(evidence["frame_sha256_rgba"])==64 and evidence["synthetic"]
 print("JSON",evidence["engine"],evidence["processing_ms"],len(evidence["candidates"]),flush=True)
 (out/"Bench-Evidence.json").write_text(json.dumps(evidence,indent=2))
 with page.expect_download() as dl:page.locator("#saveFrame").click()
 dl.value.save_as(out/"Bench-Annotated.png")
 # Real image upload path; bench fixture is test data, uploaded as a file.
 page.locator("#mediaFile").set_input_files(root/"samples/synthetic-bench.jpg")
 expect(page.locator("#sourceLabel")).to_have_text("synthetic-bench.jpg")
 expect(page.locator("#roiCount")).to_have_text("0 ROIs")
 page.locator("#defaultRois").click();page.locator("#analyze").click()
 expect(page.locator("#candidateCount")).not_to_have_text("—")
 assert int(page.locator("#candidateCount").inner_text())>=2
 # Actual photographic input (not suitable for verified rail-head defect interpretation).
 page.locator("#mediaFile").set_input_files(root/"assets/railway.jpg")
 expect(page.locator("#sourceLabel")).to_have_text("railway.jpg")
 expect(page.locator("#roiCount")).to_have_text("0 ROIs")
 canvas=page.locator("#display");canvas.scroll_into_view_if_needed();box=canvas.bounding_box()
 page.mouse.move(box["x"]+box["width"]*.73,box["y"]+box["height"]*.74)
 page.mouse.down();page.mouse.move(box["x"]+box["width"]*.96,box["y"]+box["height"]*.96,steps=12);page.mouse.up()
 expect(page.locator("#roiCount")).to_have_text("1 ROI")
 page.locator("#assetRef").fill("PHOTO-PIPELINE-TEST")
 page.locator("#analyze").click()
 expect(page.locator("#candidateCount")).not_to_have_text("—",timeout=20000)
 with page.expect_download() as dl: page.locator("#exportJson").click()
 photo=json.loads(dl.value.path().read_text());assert not photo["synthetic"] and photo["operator_context"]["asset_ref"]=="PHOTO-PIPELINE-TEST"
 print("PHOTO processed; not validated field defect",photo["processing_ms"],flush=True)
 page.locator("#assetRef").fill("")
 # Poor exposure test
 from PIL import Image
 black=out/"dark-test.png";Image.new("RGB",(400,400)).save(black)
 page.locator("#mediaFile").set_input_files(black)
 expect(page.locator("#sourceLabel")).to_have_text("dark-test.png")
 page.locator("#defaultRois").click();page.locator("#analyze").click()
 expect(page.locator("#qualityCount")).to_have_text("0/2",timeout=15000)
 expect(page.locator("#resultStatus")).to_contain_text("QUALITY REVIEW")
 assert page.locator("#candidateCount").inner_text()=="0"
 # Video decoding and analysis, sampled scan.
 page.locator("#sampleVideo").click()
 expect(page.locator("#sourceLabel")).to_have_text("Synthetic bench video")
 expect(page.locator("#candidateCount")).not_to_have_text("—",timeout=15000)
 page.locator("#scan").click()
 page.wait_for_timeout(2400)
 if page.locator("#scan").inner_text()=="Stop scan":page.locator("#scan").click()
 print("VIDEO LOG",page.locator("#history tr").count(),flush=True)
 assert page.locator("#history tr").count()>=4
 with page.expect_download() as dl:page.locator("#historyCsv").click()
 assert "frame_sha256_rgba" in dl.value.path().read_text()
 # Test permission/capture path with browser-provided fake video device, not a physical camera.
 page.locator("#camera").click()
 expect(page.locator("#stopCamera")).to_be_visible(timeout=15000)
 page.locator("#defaultRois").click()
 page.locator("#analyze").click()
 expect(page.locator("#candidateCount")).not_to_have_text("—",timeout=15000)
 page.locator("#stopCamera").click()
 print("CAMERA simulated device capture passed",flush=True)
 page.locator("#sampleImage").click();expect(page.locator("#candidateCount")).not_to_have_text("—")
 page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/"Bharat-Railways-OpenCV-Mobile.png"))
 assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
 page.locator("#menu").click();expect(page.locator("#sidebar")).to_have_class("sidebar open")
 assert not errors,errors
 print("PASS: WASM, image, download, quality rejection, video sampling, log export, responsive mobile",flush=True)
 browser.close()
