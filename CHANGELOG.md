# Changelog

The 55 commits below were added by [@madhesh935](https://github.com/madhesh935) from 27 Nov 2026 14:21 to 28 Nov 2026 08:38 (IST). They build on the original AEGIS base project, included in the first commit and built earlier by the original project team (see the credits in the README).

**Summary of the new work:** a clock-drift analyzer, a forensic PDF report generator, a video analysis module (people, items and vehicles turned into a knowledge graph with a timeline and relations), the Video Analysis tab with clock drift, fixes to the maps and styling, a test suite for the event logic, and the README with screenshots.

## New features

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:30 | add the clock-drift analyzer | [`6bd751a`](https://github.com/madhesh935/Avishkaar/commit/6bd751af49ea6cdc0fcc230b49ff32b6901ed670) |
| 27 Nov 15:34 | add the forensic PDF report generator | [`f85734d`](https://github.com/madhesh935/Avishkaar/commit/f85734d7f7a27ad242060d688e7691f813c585db) |
| 27 Nov 16:10 | add clock-drift and report endpoints | [`e526332`](https://github.com/madhesh935/Avishkaar/commit/e5263324964d5b97263221bed8b2f4b59529b618) |
| 27 Nov 16:48 | add the clock-drift API client | [`a662e0c`](https://github.com/madhesh935/Avishkaar/commit/a662e0cc23ccaaf155967b16e12425b744386a97) |
| 27 Nov 16:58 | add the forensic report API client | [`f2d5717`](https://github.com/madhesh935/Avishkaar/commit/f2d57178fb658ac3f9b66e291ae3d8fc573fa487) |
| 27 Nov 17:32 | add the Generate PDF report button | [`b6871a7`](https://github.com/madhesh935/Avishkaar/commit/b6871a7fe2556d274ba886835950dbf9ae466de6) |
| 27 Nov 17:55 | pick a case and generate its PDF report | [`dfc1474`](https://github.com/madhesh935/Avishkaar/commit/dfc147490626f93f659a163e880c6ae7b9915481) |
| 27 Nov 18:38 | scaffold the video_graph package | [`0778697`](https://github.com/madhesh935/Avishkaar/commit/0778697e61ca3cd4cf3ced4fc41e6f7d50367722) |
| 27 Nov 18:56 | detect and track people, items and vehicles with YOLO | [`d7eb648`](https://github.com/madhesh935/Avishkaar/commit/d7eb64821ff11cc266488457554b4c0796321f4f) |
| 27 Nov 19:06 | clean tracks and re-join fragmented people | [`0f77d3d`](https://github.com/madhesh935/Avishkaar/commit/0f77d3de9ec98277a1db395ede6f744b366cc2f4) |
| 27 Nov 19:54 | derive events and relations from tracks | [`aff5a60`](https://github.com/madhesh935/Avishkaar/commit/aff5a60aec104a2c199898939c6f792c2c6a3653) |
| 27 Nov 20:00 | assemble the knowledge graph with provenance | [`c8e40a0`](https://github.com/madhesh935/Avishkaar/commit/c8e40a07a7acc6235baed99875f9f1240154e63e) |
| 27 Nov 20:09 | add the disk-backed job store | [`3db4438`](https://github.com/madhesh935/Avishkaar/commit/3db4438571b34c6d63837a48b016426565006800) |
| 27 Nov 20:15 | add the end-to-end analysis pipeline | [`000d3b0`](https://github.com/madhesh935/Avishkaar/commit/000d3b0a2856c470082813d83ae206d9ec40006a) |
| 27 Nov 20:37 | add the video analysis router | [`03cac66`](https://github.com/madhesh935/Avishkaar/commit/03cac66ec5c628f2b2c2c410875d06bb27cc06a5) |
| 27 Nov 21:06 | register the video analysis router | [`cb813ee`](https://github.com/madhesh935/Avishkaar/commit/cb813ee74355dd2bcc453b278c85a1cf3fc45112) |
| 27 Nov 21:21 | add the video graph API client | [`65f3248`](https://github.com/madhesh935/Avishkaar/commit/65f324890e046eaca935e3a11acffd0fe60db3b3) |
| 27 Nov 21:35 | add the evidence-style video graph canvas | [`f693589`](https://github.com/madhesh935/Avishkaar/commit/f693589c27f2599ed5d8269780ed53cf9a9fa6ba) |
| 27 Nov 22:04 | add the Video Analysis panel with clock drift and timeline | [`7c9929d`](https://github.com/madhesh935/Avishkaar/commit/7c9929d6b2357ac21869f0c9f05c2cd540255494) |
| 27 Nov 22:17 | add the Video Analysis tab to the case workspace | [`4955bc5`](https://github.com/madhesh935/Avishkaar/commit/4955bc537e50f08d166940f287afbdbe82d13af3) |

## Fixes

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:21 | load Leaflet in the browser only and label fallback movement points | [`604445d`](https://github.com/madhesh935/Avishkaar/commit/604445d1b89cb973b928f2f336df6b8d228803e6) |
| 27 Nov 14:25 | lazy-load Leaflet in the risk heatmap to stop the SSR crash | [`be51c5d`](https://github.com/madhesh935/Avishkaar/commit/be51c5df0aed459bc599f6efa70fa0c93e1533c9) |
| 27 Nov 14:37 | link the investigation graph through the typed case route | [`838cc38`](https://github.com/madhesh935/Avishkaar/commit/838cc383e7e472670f24b6d5972edc92ff9b8220) |

## Styling

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:53 | hide scrollbars across the app | [`0a96f17`](https://github.com/madhesh935/Avishkaar/commit/0a96f17d09310a1a6916037d8e20f9530a50c887) |
| 27 Nov 15:11 | give native select dropdowns a dark theme | [`0437291`](https://github.com/madhesh935/Avishkaar/commit/0437291dfd852af5f165c00928933c4a317372ea) |

## Tests

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 20:22 | add event-logic tests on synthetic scenes | [`01f341f`](https://github.com/madhesh935/Avishkaar/commit/01f341f1852073cb91d7992f603475a0951f46e0) |

## Build and dependencies

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:19 | add reportlab for PDF generation | [`be14430`](https://github.com/madhesh935/Avishkaar/commit/be14430d12c4b8647e6399697bf9a60553644b15) |
| 27 Nov 18:24 | add ultralytics and lap for video tracking | [`6f9b14c`](https://github.com/madhesh935/Avishkaar/commit/6f9b14c222ad96f01264785b77c6d44eb839624a) |

## Chores

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:25 | git-ignore generated job data and model weights | [`bf3c20f`](https://github.com/madhesh935/Avishkaar/commit/bf3c20f3c037b498eb41c141e5b4f0e7d2dccb03) |

## Documentation

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:54 | add README title and overview | [`253f1be`](https://github.com/madhesh935/Avishkaar/commit/253f1beb1c0846dc8cfba539acc1be68fb528d26) |
| 27 Nov 22:58 | describe the features | [`48a2c1a`](https://github.com/madhesh935/Avishkaar/commit/48a2c1a5741e063ea11da2e36cf8684f24036122) |
| 27 Nov 23:10 | add tech stack and architecture diagram | [`7051122`](https://github.com/madhesh935/Avishkaar/commit/705112245d281a3279999abb93ccb951653aaa97) |
| 27 Nov 23:24 | add getting started and a video analysis walkthrough | [`a06cfd5`](https://github.com/madhesh935/Avishkaar/commit/a06cfd5309b112272f1d36a8ed8fa10475cb58b6) |
| 27 Nov 23:28 | add the API reference | [`3378245`](https://github.com/madhesh935/Avishkaar/commit/337824515773c435f0ca3b1ee12c8f0fe5029ded) |
| 27 Nov 23:37 | explain how the analysis modules work | [`0803621`](https://github.com/madhesh935/Avishkaar/commit/080362126a2e8817597ab612fc2b0a2f5a38529c) |
| 27 Nov 23:46 | add testing, accuracy and known limitations | [`90a2ec5`](https://github.com/madhesh935/Avishkaar/commit/90a2ec527fbb7cc449e11712016c6e40a91bd467) |
| 27 Nov 23:52 | add project structure, privacy notes and credits | [`27311d7`](https://github.com/madhesh935/Avishkaar/commit/27311d7d5a518e49411b59c0195d1e6e997cfc47) |
| 28 Nov 00:04 | add screenshot - Command dashboard | [`483ed92`](https://github.com/madhesh935/Avishkaar/commit/483ed920955856f2f9da64cee610e1ccef18966b) |
| 28 Nov 00:16 | add screenshot - All cases | [`9d0a3d4`](https://github.com/madhesh935/Avishkaar/commit/9d0a3d4047a22a880db03a02de56c0d9977c8b83) |
| 28 Nov 00:26 | add screenshot - Case workspace: Forensic Body | [`0ec0237`](https://github.com/madhesh935/Avishkaar/commit/0ec0237966e8d3ac7c88a11c43592a81c1c0d314) |
| 28 Nov 00:59 | add screenshot - Case workspace: Timeline Replay | [`913ef74`](https://github.com/madhesh935/Avishkaar/commit/913ef74bfce02c6dc050d185f5600dd6aee3ca60) |
| 28 Nov 01:46 | add screenshot - Case workspace: Movement Map | [`8323947`](https://github.com/madhesh935/Avishkaar/commit/8323947958f063b1684201cd92246a0c303e8c43) |
| 28 Nov 02:15 | add screenshot - Case workspace: Video Analysis | [`83b5bfa`](https://github.com/madhesh935/Avishkaar/commit/83b5bfa9927b3c2d6b90de198ea0348174fa7de9) |
| 28 Nov 02:24 | add screenshot - Case workspace: Living Evidence Canvas | [`4a919e2`](https://github.com/madhesh935/Avishkaar/commit/4a919e2a762f5d2c384285445dcec13fc427f6ad) |
| 28 Nov 02:33 | add screenshot - Risk heatmap | [`0ce5891`](https://github.com/madhesh935/Avishkaar/commit/0ce589176464c38a713cd63d8a2ae3f9c98a9451) |
| 28 Nov 03:03 | add screenshot - Timeline and movement | [`a021901`](https://github.com/madhesh935/Avishkaar/commit/a021901a7df178300f310ab438338683f635178a) |
| 28 Nov 03:18 | add screenshot - Alerts | [`330c586`](https://github.com/madhesh935/Avishkaar/commit/330c586015ca39af76fd719f23d10d85096a131e) |
| 28 Nov 04:17 | add screenshot - AEGIS copilot | [`d9e8e3f`](https://github.com/madhesh935/Avishkaar/commit/d9e8e3f257669245111d062322620d05953bcf67) |
| 28 Nov 04:47 | add screenshot - Reports | [`ba4c37b`](https://github.com/madhesh935/Avishkaar/commit/ba4c37b060f359332d04d62f5cd98fae12f9e9ac) |
| 28 Nov 04:53 | add screenshot - Generated forensic PDF report | [`d9e9634`](https://github.com/madhesh935/Avishkaar/commit/d9e963460470e9097ab483d1e16436045179d22a) |
| 28 Nov 08:21 | add the deployed demo link | [`8fb812c`](https://github.com/madhesh935/Avishkaar/commit/8fb812c7536d552a2cfc19d3ef83cfb36b42a842) |
| 28 Nov 08:23 | add a changelog of the new commits | [`100df27`](https://github.com/madhesh935/Avishkaar/commit/100df27d73ad82e7f1b757124ce4abd1509fe0e2) |
| 28 Nov 08:30 | refresh the changelog and credit the base project | [`d102526`](https://github.com/madhesh935/Avishkaar/commit/d1025266a7223e83c0308f8f8275a23e6f5353fa) |
| 28 Nov 08:35 | refresh the changelog links | [`7836b21`](https://github.com/madhesh935/Avishkaar/commit/7836b2112806d2768661da034095cc10192a6a11) |
| 28 Nov 08:38 | credit the original team without naming individuals | [`b611f80`](https://github.com/madhesh935/Avishkaar/commit/b611f8098574cc0c1ad517838db1822b26fb2685) |
