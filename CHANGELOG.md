# Changelog

The 54 commits below were added by [@madhesh935](https://github.com/madhesh935) from 27 Nov 2026 14:21 to 28 Nov 2026 08:35 (IST). They build on the original AEGIS base project, included in the first commit and built earlier by the original project team (see the credits in the README).

**Summary of the new work:** a clock-drift analyzer, a forensic PDF report generator, a video analysis module (people, items and vehicles turned into a knowledge graph with a timeline and relations), the Video Analysis tab with clock drift, fixes to the maps and styling, a test suite for the event logic, and the README with screenshots.

## New features

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:30 | add the clock-drift analyzer | [`e997a9e`](https://github.com/madhesh935/Avishkaar/commit/e997a9ea2548cc0107b3db4c60d8def8ba266181) |
| 27 Nov 15:34 | add the forensic PDF report generator | [`e3c4947`](https://github.com/madhesh935/Avishkaar/commit/e3c4947b9812b317384857ddd4c111d297af0923) |
| 27 Nov 16:10 | add clock-drift and report endpoints | [`dab374f`](https://github.com/madhesh935/Avishkaar/commit/dab374fe11eaa3c103bd73b001e716cc4c1593e4) |
| 27 Nov 16:48 | add the clock-drift API client | [`4546f0e`](https://github.com/madhesh935/Avishkaar/commit/4546f0e2e8f93850a1483a1ec7e6a278dbf84fb9) |
| 27 Nov 16:58 | add the forensic report API client | [`797bb7f`](https://github.com/madhesh935/Avishkaar/commit/797bb7f61c13a1e27266cce85b23f52e3bab18b6) |
| 27 Nov 17:32 | add the Generate PDF report button | [`a48b880`](https://github.com/madhesh935/Avishkaar/commit/a48b8800be8ef973ad5508274a8618052b8d9f5d) |
| 27 Nov 17:55 | pick a case and generate its PDF report | [`b934194`](https://github.com/madhesh935/Avishkaar/commit/b934194850c53441edcded1a5675a76f6f98abc7) |
| 27 Nov 18:38 | scaffold the video_graph package | [`ff5e7e3`](https://github.com/madhesh935/Avishkaar/commit/ff5e7e32fe2f3ef39222721d7df52f8ed2e62f37) |
| 27 Nov 18:56 | detect and track people, items and vehicles with YOLO | [`210660d`](https://github.com/madhesh935/Avishkaar/commit/210660d681bd2a1731164ede811731b539d5b2f5) |
| 27 Nov 19:06 | clean tracks and re-join fragmented people | [`9965c73`](https://github.com/madhesh935/Avishkaar/commit/9965c73faf528f5eae66f242622dcd5adb28c1b8) |
| 27 Nov 19:54 | derive events and relations from tracks | [`36527c5`](https://github.com/madhesh935/Avishkaar/commit/36527c53c9ac2f92432930f5bb8fb7a0a9cc06f8) |
| 27 Nov 20:00 | assemble the knowledge graph with provenance | [`29f1dca`](https://github.com/madhesh935/Avishkaar/commit/29f1dca461e522a2a6bf74973f4587590bfc3ae6) |
| 27 Nov 20:09 | add the disk-backed job store | [`da1d6ec`](https://github.com/madhesh935/Avishkaar/commit/da1d6ecc919cee0574e1517f209eafcbe3b15e45) |
| 27 Nov 20:15 | add the end-to-end analysis pipeline | [`2ce8f90`](https://github.com/madhesh935/Avishkaar/commit/2ce8f908d9b7b9cceaff7efbe253915fa0c2691d) |
| 27 Nov 20:37 | add the video analysis router | [`8d96733`](https://github.com/madhesh935/Avishkaar/commit/8d96733444b9ac8f052872b2454ab4717f18032a) |
| 27 Nov 21:06 | register the video analysis router | [`fb6eeba`](https://github.com/madhesh935/Avishkaar/commit/fb6eeba9fe5523a31d6a11c952b18ea73163634e) |
| 27 Nov 21:21 | add the video graph API client | [`4756e4a`](https://github.com/madhesh935/Avishkaar/commit/4756e4aea661f575d5550145f7a2e621bb0c7e18) |
| 27 Nov 21:35 | add the evidence-style video graph canvas | [`6569cdd`](https://github.com/madhesh935/Avishkaar/commit/6569cdd874aec455f9bec02f79594d8cb31d46cb) |
| 27 Nov 22:04 | add the Video Analysis panel with clock drift and timeline | [`b52051c`](https://github.com/madhesh935/Avishkaar/commit/b52051c9cb18cd6ddd8ba84b211fa962947c8643) |
| 27 Nov 22:17 | add the Video Analysis tab to the case workspace | [`3c837c7`](https://github.com/madhesh935/Avishkaar/commit/3c837c7f1524403ad56f04db62f487d9c18af693) |

## Fixes

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:21 | load Leaflet in the browser only and label fallback movement points | [`9c3c80f`](https://github.com/madhesh935/Avishkaar/commit/9c3c80f479903ee45213896f2bfd65b90c441aa1) |
| 27 Nov 14:25 | lazy-load Leaflet in the risk heatmap to stop the SSR crash | [`d47b63c`](https://github.com/madhesh935/Avishkaar/commit/d47b63c1fa71f2f15303cfed6510b61195773e75) |
| 27 Nov 14:37 | link the investigation graph through the typed case route | [`51ff45c`](https://github.com/madhesh935/Avishkaar/commit/51ff45c1de5c82230a3913c303a4f985383d6905) |

## Styling

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 14:53 | hide scrollbars across the app | [`92ab379`](https://github.com/madhesh935/Avishkaar/commit/92ab37993d83d4a4c1a193ce98b90a71ec042be9) |
| 27 Nov 15:11 | give native select dropdowns a dark theme | [`c958adf`](https://github.com/madhesh935/Avishkaar/commit/c958adff5105f5fdf8de62438361f603680dba2d) |

## Tests

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 20:22 | add event-logic tests on synthetic scenes | [`d884357`](https://github.com/madhesh935/Avishkaar/commit/d88435765cc478214845f5607674feb74fefed30) |

## Build and dependencies

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 15:19 | add reportlab for PDF generation | [`e1d189d`](https://github.com/madhesh935/Avishkaar/commit/e1d189d15e1b395b486c97e8c09a29c6dd5a5e14) |
| 27 Nov 18:24 | add ultralytics and lap for video tracking | [`9c70245`](https://github.com/madhesh935/Avishkaar/commit/9c702458f1f7fa044b959d2c3af30192db2360a2) |

## Chores

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:25 | git-ignore generated job data and model weights | [`61c33f9`](https://github.com/madhesh935/Avishkaar/commit/61c33f9990deba40ffbcbef63494e98f29bff116) |

## Documentation

| Date (IST) | Change | Commit |
|---|---|---|
| 27 Nov 22:54 | add README title and overview | [`19a5054`](https://github.com/madhesh935/Avishkaar/commit/19a5054af7e80ba2044c0b62142ead6c2963f6ed) |
| 27 Nov 22:58 | describe the features | [`eb41b25`](https://github.com/madhesh935/Avishkaar/commit/eb41b2593c11a387ac13c045b3727b63e149d9eb) |
| 27 Nov 23:10 | add tech stack and architecture diagram | [`7707209`](https://github.com/madhesh935/Avishkaar/commit/7707209b8ccbceee767458abf2dc1e102ef2423e) |
| 27 Nov 23:24 | add getting started and a video analysis walkthrough | [`a1fb532`](https://github.com/madhesh935/Avishkaar/commit/a1fb5329894c59d465705ad18c21effc738bc208) |
| 27 Nov 23:28 | add the API reference | [`6540598`](https://github.com/madhesh935/Avishkaar/commit/65405984c6ee06f31fbeb23de79df240a5395da1) |
| 27 Nov 23:37 | explain how the analysis modules work | [`835e1aa`](https://github.com/madhesh935/Avishkaar/commit/835e1aa1898f78b5a5110698cfb3cd007beb0c77) |
| 27 Nov 23:46 | add testing, accuracy and known limitations | [`f92dc2c`](https://github.com/madhesh935/Avishkaar/commit/f92dc2c4220fa8c449ada8d9c0e17825377481df) |
| 27 Nov 23:52 | add project structure, privacy notes and credits | [`bd82434`](https://github.com/madhesh935/Avishkaar/commit/bd824346a8144c3a1d11164b3514e2ccf0bfc5a3) |
| 28 Nov 00:04 | add screenshot - Command dashboard | [`9bbf945`](https://github.com/madhesh935/Avishkaar/commit/9bbf94517dccb103d6a24c5237ffbf4c943171c9) |
| 28 Nov 00:16 | add screenshot - All cases | [`d3c949f`](https://github.com/madhesh935/Avishkaar/commit/d3c949f6eadb28226218cd030a036b4d580fbebe) |
| 28 Nov 00:26 | add screenshot - Case workspace: Forensic Body | [`e6c0d1d`](https://github.com/madhesh935/Avishkaar/commit/e6c0d1d4c0021d81aa0b7f40e92edcdb69fc1a8e) |
| 28 Nov 00:59 | add screenshot - Case workspace: Timeline Replay | [`b21cab3`](https://github.com/madhesh935/Avishkaar/commit/b21cab34dcc5d7914b706729e4cb800e3619e38d) |
| 28 Nov 01:46 | add screenshot - Case workspace: Movement Map | [`10c85f7`](https://github.com/madhesh935/Avishkaar/commit/10c85f7b26fabb045eccc2b9d585f00653da3a58) |
| 28 Nov 02:15 | add screenshot - Case workspace: Video Analysis | [`b9ed77a`](https://github.com/madhesh935/Avishkaar/commit/b9ed77ab1055dd6dfa7b04674295959bd4e0163b) |
| 28 Nov 02:24 | add screenshot - Case workspace: Living Evidence Canvas | [`6fe6a9f`](https://github.com/madhesh935/Avishkaar/commit/6fe6a9f1c135690fb8295e8e08d3d265637637c2) |
| 28 Nov 02:33 | add screenshot - Risk heatmap | [`2c0bb18`](https://github.com/madhesh935/Avishkaar/commit/2c0bb18076a367e2d40e34823244a3d09f0c8874) |
| 28 Nov 03:03 | add screenshot - Timeline and movement | [`2e9eeb5`](https://github.com/madhesh935/Avishkaar/commit/2e9eeb547cf0398f43f78bec950b66251e881db6) |
| 28 Nov 03:18 | add screenshot - Alerts | [`4de853a`](https://github.com/madhesh935/Avishkaar/commit/4de853a7c0f5af298181dc669385fa07e2c7d0b1) |
| 28 Nov 04:17 | add screenshot - AEGIS copilot | [`3ba5fbe`](https://github.com/madhesh935/Avishkaar/commit/3ba5fbe621fd1537438cbfdec44fc26041a02355) |
| 28 Nov 04:47 | add screenshot - Reports | [`b5bddf9`](https://github.com/madhesh935/Avishkaar/commit/b5bddf9b6d773e7cb387228c3b85b2f200392278) |
| 28 Nov 04:53 | add screenshot - Generated forensic PDF report | [`9f15c85`](https://github.com/madhesh935/Avishkaar/commit/9f15c85133841387b338b9343aab8c4016e872ed) |
| 28 Nov 08:21 | add the deployed demo link | [`f647d7d`](https://github.com/madhesh935/Avishkaar/commit/f647d7df33246f7f5b4e90d686242f8f8e801c7b) |
| 28 Nov 08:23 | add a changelog of the new commits | [`e817141`](https://github.com/madhesh935/Avishkaar/commit/e817141d30db2c2bdfed6e740615b276a45ef885) |
| 28 Nov 08:30 | refresh the changelog and credit the base project | [`36f4660`](https://github.com/madhesh935/Avishkaar/commit/36f46600a110993ac0bd8d95f9d8b373d399b04d) |
| 28 Nov 08:35 | refresh the changelog links | [`68219c0`](https://github.com/madhesh935/Avishkaar/commit/68219c00132da48a78d2011b88522666b2a0f036) |
