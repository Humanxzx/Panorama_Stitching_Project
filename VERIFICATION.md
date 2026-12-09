# Consolidation verification

Independent test environment: Python 3.13, OpenCV 4.13.0, NumPy 2.3.5, Pillow 12.3.0. The student notebook was executed in a different Windows environment (reported Python 3.14.7 and OpenCV 5.1.0). The consolidated engine preserves its settings; compatibility changes handle the GraphCutSeamFinder mask return convention, add the existing canvas safety limits to the actual allocation calculation, and validate uint8 color inputs. The application limits input to 2–5 images and two processing sizes, uses separate folders for gallery sources, and does not overwrite existing GUI-saved filenames.

Tests passed in the independent environment:
- All five controlled-resolution sets produced panoramas; matched the laptop's good-match and inlier counts, output dimensions and reported content retention.
- Set 3 at 1280-pixel cap: generated 1242 × 1053 panorama.
- Single photograph, featureless image and unrelated scenes were rejected.
- Desktop GUI callbacks: dataset generation, saving PNG and JSON, gallery preview, uploaded-source generation using selected local paths, separate uploaded gallery.
- Python syntax compilation.

The original remaining Windows checks were completed in the subsequent final verification below. Dataset redistribution rights remain unverified. The supplied improved ZIP contained only the notebook, so raw local experiment files could not be copied; the actual notebook figures and console output were extracted and the five-set evaluation regenerated instead. No files on the student's computer were modified or removed.

Clean package excludes obsolete notebooks, print_final and duplicate CLI/gallery outputs. Original laptop evidence is in results/experiments; independent reference metrics in results/evaluation. No original files deleted.

Clean notebook (20 cells, 10 code cells) executed in one fresh Python process using Matplotlib Agg, with optional 1280 rerun off. All default cells executed successfully, including the five-set evaluation and three rejected inputs. The original baseline rerun was 672 × 235 vs laptop 684 × 236; cause not isolated. The prior independent 1280 test is retained; Windows application launch and manual chooser were subsequently verified (see final verification below).

Organized notebook revision: 50 cells; method stages and baseline functions separated, two-image and explicit canvas safety tests restored. All default cells executed successfully in a fresh Jupyter kernel with saved outputs; optional 1280 rerun disabled. The production engine was unchanged; the interface was subsequently polished without changing the engine.

## Final Windows verification (9 December 2026)
Panorama Studio, using the existing Windows project environment: screenshots supplied by the student confirm the following.

- Set 1, 640 px cap: 2,582 keypoints, 366 good matches, 324 inliers, 88.52% inlier ratio, 610 × 240 output, 90.94% retention, 1.48 s. Saved as set1_test.png and reopened in the dataset gallery.
- Uploaded Set 3 pair (P1010378.JPG, P1010379.JPG), 1280 px cap: 977 keypoints, 178 good matches, 97 inliers, 54.49% inlier ratio, 1242 × 1053 output, 90.75% retention, 41.82 s. The screenshot shows successful saving as uploaded_high_resolution_test.png and preview in the separate uploaded gallery.
- These were known dataset photos selected manually through the uploaded-file workflow, not an independent unseen-scene test. The original Windows notebook timing results remain separate.
- Windows screenshots are retained in the complete course submission ZIP; they are omitted from this package to avoid exposing local file paths. The local PNG/JSON files from the two GUI smoke tests were not uploaded; the final package retains the reference gallery and higher-resolution evaluation instead.
- This archive contains the organized 50-cell notebook and the exact replacement interface used for the Windows checks; the stitching engine is unchanged. The archive itself is a private handoff candidate; verify setup on the teammate's computer. Public dataset and derived-image redistribution rights remain unconfirmed.

## Supplementary Windows tests

- Relative-scale control: 115/135 inliers (85.19%), 475 × 236, 94.01% retention, 1.1160 s. Second image resized from 320 × 240 to 240 × 180: 80/86 inliers (93.02%), 359 × 176, 91.79% retention, 0.2382 s. Both succeeded. Original PNG and JSON records preserved.
- Lake Ritsa uploaded three-image sequence, 640 px: 4256 keypoints, 377 good matches, 338 inliers (89.66%), 1565 × 479, 86.13% retention, 13.2147 s. Original JSON retained. Received WebP output converted to PNG; original input JPEGs are not present in this copy. Download them for exact-input reproduction.
- Three-image 1280 canvas request (3279 × 1346) rejected by configured safety guard. Two-image 1280 also reported unsuccessful; exact error not supplied.
- New supplementary script and notebook cell reproduce the test design without changing the production engine. See `results/supplementary/README.md`.

## Final packaging checks
- Python source files compiled successfully. The new supplementary scale runner reproduced 115/135 and 80/86 inliers in the independent Python 3.13 / OpenCV 4.13 environment.
- A separate smoke test using the received Lake Ritsa image copies (not the original JPEGs) succeeded; output 1508 × 479, 373/391 inliers. These are not the recorded Windows results in the report/presentation. The original JSON remains authoritative.
- The public notebook was tested with the supplied dataset restored. Default cells through the new scale test passed; the five-set evaluation began and Sets 1–3 completed, but the session execution limit interrupted the full rerun. The earlier complete five-set and Windows checks are documented above. The new packaging does not alter the production engine or GUI.
