# Changelog

The 52 commits below were added by [@madhesh935](https://github.com/madhesh935) from 27 Nov 2026 14:21 to 28 Nov 2026 08:23 (IST). They build on the original AEGIS base project, imported in the first commit and built earlier by MuthuTej, Lokith and PrrajanSaravanan; its full history is at https://github.com/MuthuTej/aegis-command.

**Summary of the new work:** a clock-drift analyzer, a forensic PDF report generator, a video analysis module (people, items and vehicles turned into a knowledge graph with a timeline and relations), the Video Analysis tab with clock drift, fixes to the maps and styling, a test suite for the event logic, and the README with screenshots.

## New features

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:30 | add the clock-drift analyzer | [`e4e3264`](https://github.com/madhesh935/Avishkaar/commit/e4e3264042b6811c083f54b7d2bc2a1a0a5a75f1) |
| 27 Nov 15:34 | add the forensic PDF report generator | [`01bde43`](https://github.com/madhesh935/Avishkaar/commit/01bde430cbd727cad90fdf08bd1ea8e587092831) |
| 27 Nov 16:10 | add clock-drift and report endpoints | [`85e57fa`](https://github.com/madhesh935/Avishkaar/commit/85e57faa1fde60e87b5ab0703ddf75d6832cd4cc) |
| 27 Nov 16:48 | add the clock-drift API client | [`d67137c`](https://github.com/madhesh935/Avishkaar/commit/d67137cc570fd81c0390897125a18bc0ec68486c) |
| 27 Nov 16:58 | add the forensic report API client | [`c5872de`](https://github.com/madhesh935/Avishkaar/commit/c5872de88db9eed3a6d3691731d89e8f077114d6) |
| 27 Nov 17:32 | add the Generate PDF report button | [`d808668`](https://github.com/madhesh935/Avishkaar/commit/d808668b9d930f18ca8508e8fe4c386896528799) |
| 27 Nov 17:55 | pick a case and generate its PDF report | [`763b868`](https://github.com/madhesh935/Avishkaar/commit/763b86834a45412fe3a096f22d3a8c614ccee134) |
| 27 Nov 18:38 | scaffold the video_graph package | [`32ac168`](https://github.com/madhesh935/Avishkaar/commit/32ac1686808db4bf6c2f4e7555cb2d43473f889b) |
| 27 Nov 18:56 | detect and track people, items and vehicles with YOLO | [`953e540`](https://github.com/madhesh935/Avishkaar/commit/953e54002d9dcc6e68bae5e75df76ce4f177dba4) |
| 27 Nov 19:06 | clean tracks and re-join fragmented people | [`28be7f3`](https://github.com/madhesh935/Avishkaar/commit/28be7f329eec1568fba074a5e93d5fe7ea992726) |
| 27 Nov 19:54 | derive events and relations from tracks | [`7a6c60c`](https://github.com/madhesh935/Avishkaar/commit/7a6c60c2c26663b37d86f2920a88fa77ee2efeed) |
| 27 Nov 20:00 | assemble the knowledge graph with provenance | [`de26ee6`](https://github.com/madhesh935/Avishkaar/commit/de26ee68a51b8184de87d2fc88bc41bc7a4ec56f) |
| 27 Nov 20:09 | add the disk-backed job store | [`f2bad5f`](https://github.com/madhesh935/Avishkaar/commit/f2bad5fd81261b389f4387ed928206ed0e1183e7) |
| 27 Nov 20:15 | add the end-to-end analysis pipeline | [`3dc5d39`](https://github.com/madhesh935/Avishkaar/commit/3dc5d39934eeeb0f85e8c42c4fab6f701f24a802) |
| 27 Nov 20:37 | add the video analysis router | [`b40ac1f`](https://github.com/madhesh935/Avishkaar/commit/b40ac1fb315798fa439e56f265cb473adf6670f6) |
| 27 Nov 21:06 | register the video analysis router | [`4ddd022`](https://github.com/madhesh935/Avishkaar/commit/4ddd0224e70ab51d88d7a14f88a86cd8a8e8dbfa) |
| 27 Nov 21:21 | add the video graph API client | [`9037092`](https://github.com/madhesh935/Avishkaar/commit/90370925a0a4ffbe97c42f8789453c992b4469fe) |
| 27 Nov 21:35 | add the evidence-style video graph canvas | [`12fe721`](https://github.com/madhesh935/Avishkaar/commit/12fe721ad57ba240249012d47e518f12e0607a90) |
| 27 Nov 22:04 | add the Video Analysis panel with clock drift and timeline | [`814ccb8`](https://github.com/madhesh935/Avishkaar/commit/814ccb88eac778219d9df607341ebc8c5b17d3aa) |
| 27 Nov 22:17 | add the Video Analysis tab to the case workspace | [`f691034`](https://github.com/madhesh935/Avishkaar/commit/f69103434c03b8526a8f94f5ee68001e25c20731) |

## Fixes

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:21 | load Leaflet in the browser only and label fallback movement points | [`215dae2`](https://github.com/madhesh935/Avishkaar/commit/215dae26f8c3250a9eae3033e6648d2e0ab0b95c) |
| 27 Nov 14:25 | lazy-load Leaflet in the risk heatmap to stop the SSR crash | [`0c11a16`](https://github.com/madhesh935/Avishkaar/commit/0c11a168fa19576785955100f1f5f0d391c645f2) |
| 27 Nov 14:37 | link the investigation graph through the typed case route | [`088e157`](https://github.com/madhesh935/Avishkaar/commit/088e1576665575dee9549f96947e4fc8a97a2da7) |

## Styling

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:53 | hide scrollbars across the app | [`869b46f`](https://github.com/madhesh935/Avishkaar/commit/869b46f856bb42bd8f5de2b2fa4fde298329635c) |
| 27 Nov 15:11 | give native select dropdowns a dark theme | [`1ab1ba2`](https://github.com/madhesh935/Avishkaar/commit/1ab1ba22a0169c34a8e6426822d566ec9c84ff93) |

## Tests

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 20:22 | add event-logic tests on synthetic scenes | [`4369535`](https://github.com/madhesh935/Avishkaar/commit/4369535306d30beab0bcbacfe641df2e72146c15) |

## Build and dependencies

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:19 | add reportlab for PDF generation | [`4ac53ef`](https://github.com/madhesh935/Avishkaar/commit/4ac53efc6eaa6fcba615e79f6ce27121c6318bbd) |
| 27 Nov 18:24 | add ultralytics and lap for video tracking | [`ef31c48`](https://github.com/madhesh935/Avishkaar/commit/ef31c48f0ae9173e2f66d4593fee713ec3ace905) |

## Chores

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:25 | git-ignore generated job data and model weights | [`189db6c`](https://github.com/madhesh935/Avishkaar/commit/189db6c25a9a0cbbd62b904a160b799fd4ce1fc1) |

## Documentation

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:54 | add README title and overview | [`8f15914`](https://github.com/madhesh935/Avishkaar/commit/8f159141cc26ca3bff0310fff936b6af6a679e6e) |
| 27 Nov 22:58 | describe the features | [`6aec494`](https://github.com/madhesh935/Avishkaar/commit/6aec4941dcbe684383a0c97bd153038b8a78f288) |
| 27 Nov 23:10 | add tech stack and architecture diagram | [`80108fc`](https://github.com/madhesh935/Avishkaar/commit/80108fcb0a3d94431024a484195691fdba291487) |
| 27 Nov 23:24 | add getting started and a video analysis walkthrough | [`8d2900a`](https://github.com/madhesh935/Avishkaar/commit/8d2900acd8803ba279bef33cc40298ec3a3b9c38) |
| 27 Nov 23:28 | add the API reference | [`920de28`](https://github.com/madhesh935/Avishkaar/commit/920de28fa4b9b1fe79ddc9c6e56d648801b12445) |
| 27 Nov 23:37 | explain how the analysis modules work | [`0d05cfe`](https://github.com/madhesh935/Avishkaar/commit/0d05cfee6adbad48b043dbc97db3c70205e517fa) |
| 27 Nov 23:46 | add testing, accuracy and known limitations | [`62188d0`](https://github.com/madhesh935/Avishkaar/commit/62188d02c8315d60fb17c8599fcfc41a2676fc4f) |
| 27 Nov 23:52 | add project structure, privacy notes and credits | [`62c28d0`](https://github.com/madhesh935/Avishkaar/commit/62c28d0f36bd45c0f483d01136fb702432ce46b5) |
| 28 Nov 00:04 | add screenshot - Command dashboard | [`4a730ed`](https://github.com/madhesh935/Avishkaar/commit/4a730ed3cfd38a3610841817b3295c4b7dfd7385) |
| 28 Nov 00:16 | add screenshot - All cases | [`bcd0500`](https://github.com/madhesh935/Avishkaar/commit/bcd0500782242ce191d6ab159dc421598c8bbb20) |
| 28 Nov 00:26 | add screenshot - Case workspace: Forensic Body | [`13739ca`](https://github.com/madhesh935/Avishkaar/commit/13739ca84c5f6c732cb472ca0d6db11e757153e3) |
| 28 Nov 00:59 | add screenshot - Case workspace: Timeline Replay | [`64adb32`](https://github.com/madhesh935/Avishkaar/commit/64adb32b68d64e0b9c69db6507b406921e9e1583) |
| 28 Nov 01:46 | add screenshot - Case workspace: Movement Map | [`55e40fb`](https://github.com/madhesh935/Avishkaar/commit/55e40fb63f470272981a5e826569f0dfef2158a7) |
| 28 Nov 02:15 | add screenshot - Case workspace: Video Analysis | [`2451266`](https://github.com/madhesh935/Avishkaar/commit/2451266fa747efeda608e7cc6f93b5097be16a87) |
| 28 Nov 02:24 | add screenshot - Case workspace: Living Evidence Canvas | [`0a2ccb5`](https://github.com/madhesh935/Avishkaar/commit/0a2ccb55b04af0830153b3c6a5fa3f56bf5793e2) |
| 28 Nov 02:33 | add screenshot - Risk heatmap | [`01b287e`](https://github.com/madhesh935/Avishkaar/commit/01b287eede98efc4b326b2366e6e607ed4c755e3) |
| 28 Nov 03:03 | add screenshot - Timeline and movement | [`dbe3c3a`](https://github.com/madhesh935/Avishkaar/commit/dbe3c3a9f6befe79b6eb7f54d018f00f5da6406f) |
| 28 Nov 03:18 | add screenshot - Alerts | [`c60c2f5`](https://github.com/madhesh935/Avishkaar/commit/c60c2f5a414be743620355419fad6112d7e75d60) |
| 28 Nov 04:17 | add screenshot - AEGIS copilot | [`93bb8c8`](https://github.com/madhesh935/Avishkaar/commit/93bb8c8b4ec9e9fc458bbcadbec78f44afa79365) |
| 28 Nov 04:47 | add screenshot - Reports | [`8bc0c3b`](https://github.com/madhesh935/Avishkaar/commit/8bc0c3b1730c943d17abcf77b6ade3ecf3b57a95) |
| 28 Nov 04:53 | add screenshot - Generated forensic PDF report | [`e54ef68`](https://github.com/madhesh935/Avishkaar/commit/e54ef685d577e03195366cc6987772d65060da6e) |
| 28 Nov 08:21 | add the deployed demo link | [`29b6753`](https://github.com/madhesh935/Avishkaar/commit/29b67535e38c242b1b055119e10973157f0996df) |
| 28 Nov 08:23 | add a changelog of the new commits | [`b91b970`](https://github.com/madhesh935/Avishkaar/commit/b91b9700ec0b9c171ef3da409ed9e73121f0a38e) |
