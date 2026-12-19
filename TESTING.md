# Verification

- Build: 200 separately generated HTML pages, all with distinct titles and manifest paths.
- Static validation: 47,000 local link and asset references checked; no missing targets.
- Database: 5,208 distinct train records, 8,990 distinct stations and 416,637 ordered route entries; route station references and route geometry models verified.
- Core operations tests: all six subsystems and 15 console views, distance sampling, synthetic fault rules, train-tagged records and local persistence.
- Chromium browser test: desktop 1440×1000 and mobile 390×844, plus direct file-based operation.
- Tested: grouped navigation, train search and station search, exact-code result priority, dedicated and dynamic profiles, station-specific inspection deep link and sampling, route-point finder, train comparisons, zone/region/category pages, atlas, search, 200-page sitemap filtering, CSV downloads, browser-local feedback, contrast/text size controls, responsive navigation and no document horizontal overflow.
- Visual review: homepage, train detail, mobile layout. No uncaught browser JavaScript errors during the test route.
- Not verified: actual Vercel production deployment, official live data, real hardware gateway, railway safety compliance, formal accessibility certification. The data and operations limitations remain documented in README.

## v4 verification
- 200 generated pages, 47,262 checked local asset/link references, and intact dataset.
- Existing simulation unit tests pass after rebranding local storage keys.
- Desktop Chromium browser verification: all nine command pages render; zone and train selection; mission creation and status; replay playback/scrub; candidate review and linked work order; status advancement; sample JSON download and validated import; replay imported data; integrity and analytics rendering; public portal and six-subsystem console.
- Mobile 390 × 844 test: no document overflow; responsive navigation. No browser page errors in this test.
- No live sensor, field, load, security or railway standards certification test was performed.

## V5 OpenCV verification
- 200 static HTML pages, 46,715 local link and asset references; full database retained.
- Browser-only OpenCV.js 4.10.0 WASM successfully initialized from the self-hosted runtime.
- Synthetic bench still: three painted mark candidates returned; two ROIs passed heuristic image quality. This is not field validation.
- JPEG upload and actual photographic input with pointer-drawn ROI produced computed measurements (photograph not suitable for verified defect interpretation).
- Dark flat image: both ROIs rejected by the quality screen, zero candidates.
- WebM video playback and sequential frame analysis populated evidence log.
- Camera capture was exercised with Chromium's fake video device; no physical device or field camera was tested.
- JSON evidence, annotated PNG, CSV log, manual asset label, quality display and responsive mobile tested.
- Python OpenCV 4.10.0.84 batch engine tested on synthetic still and 6 sampled video frames. Browser and Python algorithms differ in contour/component implementation; no equivalence claim.
- No real cracks or operational health labels supplied: no measured precision, recall, false negative rate, calibrated metric gauge, wheel speed or location, or compliance certificate.
