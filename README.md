**V5 deployment and vision guidance:** See [CV-README.md](CV-README.md) first.

# Bharat Railways — Railway Data & Inspection Portal (v5) OpenCV Visual Inspection Edition

An independent, government-service-inspired multi-page information portal and engineering ITMS prototype. Bharat Railways is not an Indian Railways or government website and uses no official government emblem or branding.

## Website inventory

The static build generates **200 separate HTML webpages** with individual URLs, titles, navigation, breadcrumbs, content and a complete sitemap.

| Page group | Count |
| --- | ---: |
| Dedicated train profiles | 69 |
| Dedicated station profiles | 32 |
| Zone classification profiles | 18 |
| Regional profiles (source labels, including unspecified) | 29 |
| Train category profiles | 16 |
| Inspection subsystem information pages | 6 |
| Core service, resource, lookup and operations pages | 20 |
| Command centre and eight advanced workspaces | 9 |
| Visual inspection lab | 1 |
| **Total** | **200** |

The generated website also contains parameterized train and station profile lookup pages, so the entire dataset of **5,208 trains, 8,990 stations and 416,637 ordered route entries** is accessible beyond the dedicated static profiles. Operational views within the inspection console are additional client-side workspaces, not counted as separate generated HTML pages.

## Open the website and deploy

### Already built website archive

Extract the website ZIP and serve it using a local HTTP server, e.g. `python -m http.server 3000`, then open http://localhost:3000. The OpenCV Web Worker does not support direct file:// opening. Keep the nested page directories and `assets/` folder intact. All page links are relative and the database and vision runtime are bundled; no API key or external network connection is needed after download. Local storage behavior for file URLs can depend on the browser; the web-served version provides shared origin storage.

### Deployable source archive

1. Extract the source ZIP, and upload the contents of the project folder to a GitHub repository.
2. Import the repository into Vercel.
3. Use framework preset **Other**, build command **npm run build**, and output folder **dist**. The supplied `vercel.json` configures those settings.
4. No API keys, environment variables, remote processing server or Python installation are required for the website. Vercel installs the pinned OpenCV.js npm dependency before building.
5. Deploy. Vercel serves the built pages.

Local development: `npm ci`; then run `npm run dev` (requires Python 3 only for the static local development server). `npm test` runs the build, page/link validation and inspection engine tests.

## Advanced command edition
The homepage is the OpenCV visual inspection lab. The engineering command centre is at /command/dashboard/ and the original information portal remains at /portal/.

- Network intelligence: pan and zoom the station-coordinate map, filter by zone, switch layers, select any train and view its ordered route sequence.
- Inspection mission planning: enter a route range, planned date, speed and requested spacing; track local mission state.
- Telemetry studio: synthetic baseline or excursion scenario, distance-indexed replay, playback and scrub controls, six selectable measurement fields, JSON export.
- Defect intelligence: group illustrative threshold excursions by contiguous sample, inspect start/end distances and peak values, save review status and notes.
- Maintenance planning: create linked or manual training work orders, update workflow state, export local records.
- Analytics: gauge/axle measurement charts, mean, min, max and population standard deviation.
- Data integrity: coverage, coordinate gaps and endpoint mismatches, searchable missing-coordinate records and JSON audit export.
- Sensor integration: validate local JSON files with a known train number and 2–10,000 samples, required finite metrics and strictly increasing distance. Store the validated session locally and replay it. Imported values remain unverified.
- The original six-subsystem simulation, report export and WebSocket gateway client are preserved.

All mission, review, order and imported-session records are stored in browser-local storage, not a shared database. Synthetic candidate generation uses illustrative screening rules, not approved safety thresholds. Synthetic event occurrences are not real defects on the named railway services. The command edition uses 160 synthetic points for illustrative replay, not validated 25 cm sampling.

## User experience

- Original light public-service interface with navy navigation, saffron accent, realistic railway photograph, responsive grouped navigation, breadcrumbs and clear data disclaimers.
- Text-size adjustment, high-contrast preference, skip-to-content, keyboard-operable form controls, responsive tables and descriptive labels.
- Full train/station search, origin/destination/via filters, route finder, compare two train services, national coordinate atlas, station drilldown, route profile pages and downloadable CSV records.
- Source-specific zone, region and category pages, accessible site-wide search and filterable sitemap.
- Separate technical operations console: all six existing ITMS subsystem views, train-specific synthetic capture, JSON replay, external WebSocket client, local defect reviews and maintenance work orders, telemetry exports.
- Station inspection deep links from train schedules start on the selected estimated route point with capture paused for review.
- Prototype feedback is a browser-local notes form, not a government grievance channel.

## Data source and engineering limits

Source: https://github.com/prasenjit-27/Indian-Railway-Data (MIT), imported 19 December 2026 IST. The bundled dataset is unofficial and not a live train-running or official booking service. It cannot establish exhaustive current Indian Railways coverage.

- The dataset has 17 named railway zone codes and an **Unspecified** group. The 18 zone pages include that unknown group. Region pages reflect source labels, not the official administrative list; Orissa and Odisha are combined.
- All 416,637 original station cumulative-distance fields were zero. Approximate route relative progress uses geodesic coordinate separation and the listed train-level distance when available. The public maps connect station coordinates; they are not surveyed track geometry.
- 293 station coordinates were unavailable or outside the accepted regional bounding box; 692 master endpoint pairs differ from ordered route endpoints. These conditions are disclosed on source and route pages.
- Source schedules are not live delays, ETAs, cancellations or ticket availability. Route entries include passing points.
- Actual sensor integration, trained ML models, secure backend authentication/persistence, approved thresholds, operational approval and RDSO/EN field validation are not implemented or certified. An external telemetry gateway must be separately supplied. The system must not be relied on for railway safety decisions.

## Assets and licensing

The bundled train/station dataset is MIT licensed; see `data/LICENSE.txt`.

The home photograph is **Howrah bound Amaravati Express with a WAP7 loco at Duvvada.jpg**, by Adityamadhav83, Wikimedia Commons, CC BY-SA 4.0. Source: https://commons.wikimedia.org/wiki/File:Howrah_bound_Amaravati_Express_with_a_WAP7_loco_at_Duvvada.jpg . License: https://creativecommons.org/licenses/by-sa/4.0/ . The original image is bundled and may be displayed with CSS cropping; attribution is shown on the About page. No official government seal or affiliation is claimed.

## Project organization

- `src/command.html`, `src/command.css`, `src/command.js`: advanced command interface and workflow logic.
- `src/portal.css`: responsive public UI and accessibility styling.
- `src/portal.js`: interactive filtering, route lookup, map plotting, search, comparisons, downloads and browser-local controls.
- `src/operations.html`: preserved integrated ITMS console source, deep-link integration added at build time.
- `data/national.json`: embedded compact railway database.
- `scripts/build.mjs`: static page generation and database integration.
- `scripts/normalize.py`: reproducible source snapshot normalization (expects the original compatible schema).
- `tests/`: page/link and operations logic validation.
- `dist/sitemap.json`: generated full page inventory.
