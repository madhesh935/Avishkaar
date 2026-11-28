# Changelog

The 51 commits below were added by [@madhesh935](https://github.com/madhesh935) from 27 Nov 2026 14:21 to 28 Nov 2026 08:21 (IST). They build on the original AEGIS base project, whose earlier history is kept in this repository.

**Summary of the new work:** a clock-drift analyzer, a forensic PDF report generator, a video analysis module (people, items and vehicles turned into a knowledge graph with a timeline and relations), the Video Analysis tab with clock drift, fixes to the maps and styling, a test suite for the event logic, and the README with screenshots.

## New features

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:30 | add the clock-drift analyzer | [`d87e265`](https://github.com/madhesh935/Avishkaar/commit/d87e265ea04f1a1828db0bfb085c880187e648b3) |
| 27 Nov 15:34 | add the forensic PDF report generator | [`011a385`](https://github.com/madhesh935/Avishkaar/commit/011a385e11f4f575b53474d238dd31edc5ff9551) |
| 27 Nov 16:10 | add clock-drift and report endpoints | [`99c296b`](https://github.com/madhesh935/Avishkaar/commit/99c296b732aadf36a28df3449db5cd77ddc57b97) |
| 27 Nov 16:48 | add the clock-drift API client | [`b60ba32`](https://github.com/madhesh935/Avishkaar/commit/b60ba322d0b51604897786c15c0ea5f387abc672) |
| 27 Nov 16:58 | add the forensic report API client | [`d6dc967`](https://github.com/madhesh935/Avishkaar/commit/d6dc96718ad5a9261dc7316fe63b9745d7554f4a) |
| 27 Nov 17:32 | add the Generate PDF report button | [`bb9b1a8`](https://github.com/madhesh935/Avishkaar/commit/bb9b1a843048552d2959327e3c11eddc5aad2e6c) |
| 27 Nov 17:55 | pick a case and generate its PDF report | [`aa82ea1`](https://github.com/madhesh935/Avishkaar/commit/aa82ea1965d49ad05a6d640c67d88b628c7087ca) |
| 27 Nov 18:38 | scaffold the video_graph package | [`cf9afc6`](https://github.com/madhesh935/Avishkaar/commit/cf9afc65611d6e96db9ce0fe8fe9ffa5abcaed93) |
| 27 Nov 18:56 | detect and track people, items and vehicles with YOLO | [`77bbfe7`](https://github.com/madhesh935/Avishkaar/commit/77bbfe7606ea14ff8cb1299e5ef9df6d7bade917) |
| 27 Nov 19:06 | clean tracks and re-join fragmented people | [`25baa21`](https://github.com/madhesh935/Avishkaar/commit/25baa216ca455e696f6fdd242302e0a68198d7a7) |
| 27 Nov 19:54 | derive events and relations from tracks | [`528c098`](https://github.com/madhesh935/Avishkaar/commit/528c09882887b225ab2cb41a6aed9a20e6c79e35) |
| 27 Nov 20:00 | assemble the knowledge graph with provenance | [`0cee40f`](https://github.com/madhesh935/Avishkaar/commit/0cee40f458b126d105b3731f02ebad8e32bdc490) |
| 27 Nov 20:09 | add the disk-backed job store | [`a3ab0bf`](https://github.com/madhesh935/Avishkaar/commit/a3ab0bfcba86bf04dfd8395e816ae2a0c950c4d0) |
| 27 Nov 20:15 | add the end-to-end analysis pipeline | [`dcc366e`](https://github.com/madhesh935/Avishkaar/commit/dcc366e0dedcf705f33de713d9b42b73b6ac1240) |
| 27 Nov 20:37 | add the video analysis router | [`64b4b13`](https://github.com/madhesh935/Avishkaar/commit/64b4b135d24f305186c6567eab84b3f4d2ef3b3e) |
| 27 Nov 21:06 | register the video analysis router | [`6ddf9a8`](https://github.com/madhesh935/Avishkaar/commit/6ddf9a8dc6c3786d587ce30de575a225ee8cde67) |
| 27 Nov 21:21 | add the video graph API client | [`6d2d655`](https://github.com/madhesh935/Avishkaar/commit/6d2d655c60da199a911b1e2cbbf72440a1599ffd) |
| 27 Nov 21:35 | add the evidence-style video graph canvas | [`b7ac5f5`](https://github.com/madhesh935/Avishkaar/commit/b7ac5f54b47acd530f6954d938059db3110a8362) |
| 27 Nov 22:04 | add the Video Analysis panel with clock drift and timeline | [`9003350`](https://github.com/madhesh935/Avishkaar/commit/9003350601317baa835d2c28f3c0205a8781e8ad) |
| 27 Nov 22:17 | add the Video Analysis tab to the case workspace | [`9bbfdd3`](https://github.com/madhesh935/Avishkaar/commit/9bbfdd3c7daf8608b9adebbaba3aad311cd7ee0a) |

## Fixes

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:21 | load Leaflet in the browser only and label fallback movement points | [`50c59b5`](https://github.com/madhesh935/Avishkaar/commit/50c59b5e76413db5f8c12bb267533f7e0431b55b) |
| 27 Nov 14:25 | lazy-load Leaflet in the risk heatmap to stop the SSR crash | [`d0ac05c`](https://github.com/madhesh935/Avishkaar/commit/d0ac05c0d18c67191cbb2564cc84182c1252dcb8) |
| 27 Nov 14:37 | link the investigation graph through the typed case route | [`a23a8bb`](https://github.com/madhesh935/Avishkaar/commit/a23a8bb9879ba3297d4780cd399959e22a85f134) |

## Styling

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:53 | hide scrollbars across the app | [`233e14c`](https://github.com/madhesh935/Avishkaar/commit/233e14c0020e2348ef5881c373e2f2c6077d1dfc) |
| 27 Nov 15:11 | give native select dropdowns a dark theme | [`4f58c8b`](https://github.com/madhesh935/Avishkaar/commit/4f58c8bf034e720e0fb62a7152152d73be674add) |

## Tests

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 20:22 | add event-logic tests on synthetic scenes | [`d433a24`](https://github.com/madhesh935/Avishkaar/commit/d433a244110aa56b5f8892f488bc16a907921818) |

## Build and dependencies

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:19 | add reportlab for PDF generation | [`0c7b7d7`](https://github.com/madhesh935/Avishkaar/commit/0c7b7d7e80bd6633fa47190ebf849387721c2e48) |
| 27 Nov 18:24 | add ultralytics and lap for video tracking | [`1123d5d`](https://github.com/madhesh935/Avishkaar/commit/1123d5d4e8524cb54a006bbeacabddcf126a44b3) |

## Chores

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:25 | git-ignore generated job data and model weights | [`61547ff`](https://github.com/madhesh935/Avishkaar/commit/61547ff95947a73e5cdaf11b173878dee65b1d3f) |

## Documentation

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:54 | add README title and overview | [`d905d85`](https://github.com/madhesh935/Avishkaar/commit/d905d85df98c0b7a2ef50eb25674f609d00cce44) |
| 27 Nov 22:58 | describe the features | [`6f72740`](https://github.com/madhesh935/Avishkaar/commit/6f72740aab2bab871f7545edd5e472b524c23abc) |
| 27 Nov 23:10 | add tech stack and architecture diagram | [`c3622d1`](https://github.com/madhesh935/Avishkaar/commit/c3622d192dee122da86951627a79aab45a59d058) |
| 27 Nov 23:24 | add getting started and a video analysis walkthrough | [`1f7173b`](https://github.com/madhesh935/Avishkaar/commit/1f7173bcc004eb0424a32ece026169353c50c74b) |
| 27 Nov 23:28 | add the API reference | [`fd20866`](https://github.com/madhesh935/Avishkaar/commit/fd20866dcc4a6cb613a15371c82759d12daa4bc6) |
| 27 Nov 23:37 | explain how the analysis modules work | [`f58b186`](https://github.com/madhesh935/Avishkaar/commit/f58b186791dee92350dc51c5d8696733f1132824) |
| 27 Nov 23:46 | add testing, accuracy and known limitations | [`c6b6bb5`](https://github.com/madhesh935/Avishkaar/commit/c6b6bb5510dcd40b73100d0e30f1119d660c3cd7) |
| 27 Nov 23:52 | add project structure, privacy notes and credits | [`05dd956`](https://github.com/madhesh935/Avishkaar/commit/05dd956f0fec11846bf789866af83cf14dc45281) |
| 28 Nov 00:04 | add screenshot - Command dashboard | [`60afb51`](https://github.com/madhesh935/Avishkaar/commit/60afb51021553ab8a6eba42cab4a4c16445e2922) |
| 28 Nov 00:16 | add screenshot - All cases | [`1b3f44d`](https://github.com/madhesh935/Avishkaar/commit/1b3f44dceaaf5af42e40a81280d0588642f656c7) |
| 28 Nov 00:26 | add screenshot - Case workspace: Forensic Body | [`b53eca6`](https://github.com/madhesh935/Avishkaar/commit/b53eca611317e177e63d2ce79969646fa5a817cd) |
| 28 Nov 00:59 | add screenshot - Case workspace: Timeline Replay | [`4234aba`](https://github.com/madhesh935/Avishkaar/commit/4234aba145d7ca7decc9e2b5ce3de916e382df23) |
| 28 Nov 01:46 | add screenshot - Case workspace: Movement Map | [`6a98118`](https://github.com/madhesh935/Avishkaar/commit/6a98118c307f7142014b82d4aa616d1977b46d21) |
| 28 Nov 02:15 | add screenshot - Case workspace: Video Analysis | [`379d23e`](https://github.com/madhesh935/Avishkaar/commit/379d23e65f5ae17f4e37c96fa23ce2c936de02e3) |
| 28 Nov 02:24 | add screenshot - Case workspace: Living Evidence Canvas | [`6193671`](https://github.com/madhesh935/Avishkaar/commit/61936714e62a58eaa42ce2a72a54edb46420dfa0) |
| 28 Nov 02:33 | add screenshot - Risk heatmap | [`c9378e2`](https://github.com/madhesh935/Avishkaar/commit/c9378e2eabee43ebc58075e3f1344e0e5e000302) |
| 28 Nov 03:03 | add screenshot - Timeline and movement | [`976414f`](https://github.com/madhesh935/Avishkaar/commit/976414f55b0f697ac2512f9a209ea368cbb5525f) |
| 28 Nov 03:18 | add screenshot - Alerts | [`b902bf5`](https://github.com/madhesh935/Avishkaar/commit/b902bf5aa427907cff021c3a50d09016ccd5a9ad) |
| 28 Nov 04:17 | add screenshot - AEGIS copilot | [`0dc2b18`](https://github.com/madhesh935/Avishkaar/commit/0dc2b18414ec0f73f6007522f28010612ae1d53e) |
| 28 Nov 04:47 | add screenshot - Reports | [`5bf82bc`](https://github.com/madhesh935/Avishkaar/commit/5bf82bcc980a96c66128e0ad433684ae145ed873) |
| 28 Nov 04:53 | add screenshot - Generated forensic PDF report | [`c4547a5`](https://github.com/madhesh935/Avishkaar/commit/c4547a50a65cd54c513f48b9fb23ec2ec72ee105) |
| 28 Nov 08:21 | add the deployed demo link | [`79a1761`](https://github.com/madhesh935/Avishkaar/commit/79a176161a408aa7d4a8d7e8d030518f3366c366) |
