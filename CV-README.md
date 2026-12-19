# Bharat Railways V5 — actual OpenCV visual inspection

## Deploy the entire website on Vercel
1. Extract the **source** ZIP into a GitHub repository (project files at its root).
2. Import the repository into Vercel; Framework Preset: Other.
3. Install command: npm ci; Build command: npm run build; Output directory: dist.
4. Deploy. The supplied vercel.json sets these values. The static site includes the complete 200 HTML pages, railway database and self-hosted OpenCV.js WASM runtime.
5. Open the root URL. Wait for the OpenCV READY indicator. The synthetic test image is processed automatically; then use an uploaded image/video or authorized camera.

The website has no Python requirement or runtime service. OpenCV runs in a Web Worker on the user's device; no frames are uploaded or sent to a server. Use HTTPS (Vercel) or localhost; opening index.html with a file:// URL is not supported for the Web Worker. Browser video codec support varies. Camera access requires permission; use only authorized footage and safe, permitted camera mounting. No official railway account or operational data feed is connected.

## Run locally
Requires Node.js 18+ (prefer current supported LTS) and a recent browser.
```sh
npm ci
npm test
npm run dev
# open http://localhost:3000
```
The optional Python command-line tool is separate from Vercel.

## Real visual screening workflow
- Upload a PNG/JPEG or browser-decodable video. A device camera can be explicitly enabled; pause/stop when finished.
- Choose Input / ROI, draw one to four rectangles on a close-up rail-head surface. Avoid background, fasteners, joints and shadows; fixed ROIs in video require stable camera geometry. Bench layout applies only to the supplied synthetic fixture.
- Use Run OpenCV analysis for a single frame, or start video/camera scan for sampled frames. User can adjust sensitivity; all metrics are recomputed from actual pixels.
- Review amber dark-mark boxes and cyan Hough edges. Verify image quality and visually review candidates. Export the current annotated PNG, evidence JSON (including input RGBA SHA-256, settings, measured features and manual review choices), or CSV session log.
- Optional route/asset and location reference fields are manual metadata, not measured GPS or chainage.
- No candidates from the method does **not** indicate safe track. Low-focus, dark, saturated or low-contrast ROIs can be excluded by heuristic quality checks. This is not calibrated defect inspection. The algorithm can miss real defects and mark artifacts such as shadows, markings or normal surface features.

### Implemented computations
OpenCV.js 4.10.0, running locally in WASM:
1. Grayscale conversion and per-ROI intensity, contrast and Laplacian variance.
2. Gaussian smoothing, Canny edge detection and Hough line-segment extraction.
3. Morphological black-hat response, thresholding and contour geometry.
4. Report elongated dark-mark candidates with bounding boxes, length/width in **analysis pixels**, contour area, response and ROI quality flags.
5. Local evidence log with processed-frame hash, analysis time and explicit source provenance. No invented confidence or safety score, no artificial defect labels, no geolocation inference. Processing caps resolution at 5 MP and 2400 px longest side; resulting dimensions shown explicitly.

### Controlled benchmark
The bundled bench still and video are intentionally synthetic, not photographs of genuine railway defects. Three painted dark lines were placed in the bench still; the browser pipeline detected three candidates in the two correctly placed ROIs during verification. A black test image was rejected by quality checks. This is a functionality test, not a sensitivity/precision measurement or field certification.

## Optional Python OpenCV batch engine
```sh
python -m venv .venv
# activate .venv according to your platform
pip install -r requirements.txt
python -m edge.batch samples/synthetic-bench.jpg --rois '[[0.22,0.10,0.15,0.8],[0.63,0.10,0.15,0.8]]' --out results
python -m edge.batch samples/synthetic-bench.webm --rois '[[0.22,0.10,0.15,0.8],[0.63,0.10,0.15,0.8]]' --every 6 --out video-results
```
Windows PowerShell users may need to escape JSON for their shell. The Python engine produces annotated JPGs, JSON per frame and CSV summary. Its connected-component implementation is similar but not bit-identical to the browser contour implementation. Optional local gateway: `python -m edge.server` (binds to 127.0.0.1 only). The website does not call this gateway; it exists for standalone local experiments. Do not expose the experimental gateway to the public internet.

## Major engineering advancements to make the SIH prototype credible
1. **Calibrated acquisition:** synchronized downward-facing global-shutter/line-scan cameras and strobe lighting; calibrate optics and scale using a physical target; use encoder-triggering rather than software timers.
2. **Validated defect AI:** collect field-permitted labeled rail-head/fastener/sleeper images, under varied weather and lighting. Train segmentation/detection models, use route-separated validation and report precision, recall, missed-defect rates and uncertainty. Add image-level abstention on out-of-distribution data.
3. **Actual geometry and wear:** integrate calibrated laser-triangulation profiles with IMU, GNSS/encoder and profile templates. Do not infer millimeter geometry from a monocular uncalibrated image.
4. **Sensor fusion:** acquire axle-box/floor acceleration and LiDAR clearance; align all signals using synchronized time and surveyed chainage. Separate camera observations from independently calibrated measurements.
5. **Edge acquisition and storage:** high-frame-rate hardware processing, alert queues and store-and-forward offline; upload evidence/metadata with authenticated services to a spatial and time-series database.
6. **Historical inspection:** revisit the same surveyed segments; compare changes with uncertainty and human review, rather than fabricate a predictive score.
7. **Traceability and approvals:** version-controlled calibration, device/model version, raw evidence, reviewer decisions and approved procedures. Evaluate under RDSO requirements with qualified railway engineers before any operational safety use.
8. **Industrial security:** identity, role access, signed reports, audit trails, encrypted transport, access controls, deployment monitoring and independent safety review.

RDSO/IRICEN background: https://www.iricen.gov.in/iricen/ipwe_seminar/2017/Nov%202023%20Vol-1/Introduction%20of%20Modern%20Track%20Inspection%20Technology.pdf
OpenCV npm package: https://github.com/TechStark/opencv-js (Apache-2.0; bundled license in assets).
Vercel build documentation: https://vercel.com/docs/builds/configure-a-build

This is an independent SIH-inspired educational prototype; not an official Indian Railways website or approved inspection system.
