# Panoramic Image Stitcher

Computer Vision final project. Classical feature-based stitching using Python and OpenCV. The Panorama Studio desktop application uses the same consolidated engine as the command-line and evaluation scripts. The organized notebook reproduces key experiments; original files remain local backups.

## Setup (Windows)

Clone the repository or extract the project ZIP once. Open the project root in VS Code, then open a Command Prompt terminal. Python 3.13 or 3.14 with Tkinter is recommended. Create a local virtual environment; do not copy a virtual environment between computers:

```bat
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

If Python 3.13 is installed instead, use `py -3.13`. Run `python -m tkinter` to check the optional desktop GUI support. On Linux, install Tkinter via the operating system if missing. No activation or admin permissions are required on Windows. The desktop interface does not require Jupyter. The same requirements file supports the analysis notebook.

## Use the application

1. Choose `dataset` or `uploaded`. For the dataset, choose a set; for uploaded photos, click Choose photos.
2. Use 2–5 overlapping images in capture order. Adjust the displayed order using Up/Down if required. The program does not automatically determine ordering.
3. Choose maximum side 640 px (default) or 1280 px. Smaller images are not enlarged. Large or unstable canvases are rejected, even at the higher setting.
4. Generate panorama. Inspect the output and metrics; execution success is not a visual-quality guarantee.
5. Save a PNG and JSON metrics. Results are stored in `results/gallery/dataset` or `results/gallery/uploaded`. The Saved gallery tab separates these sources. The dataset gallery is prepopulated with the five reproduced controlled-resolution results.

## Reproduce results without the desktop interface

From the project root:

```bat
.venv\Scripts\python.exe app.py --images dataset/dataset/set1/a.jpg dataset/dataset/set1/b.jpg dataset/dataset/set1/c.jpg --output results/cli/set1.png
.venv\Scripts\python.exe evaluate.py --failures
.venv\Scripts\python.exe evaluate.py --set set3 --max-side 1280
```

The first command produces a panorama and JSON metrics; the next commands produce CSV/JSON evaluation tables and PNGs under `results/reruns`. Runtime measures stitching, not loading, resizing or saving. The evaluation may overwrite its own previous reproduced outputs. Keep the notebook evidence separate.

## Method

SIFT keypoints and descriptors → BFMatcher L2 k-NN (k=2) → Lowe ratio test (0.75) → RANSAC homography (5-pixel reprojection threshold) → compose pairwise homographies into the middle image coordinate system → shared canvas with memory and projective checks → warp original images and validity masks → graph-cut seam optimization → three-band multi-band blending → largest fully valid rectangular crop → panorama and diagnostics.

OpenCV supplies the individual computer vision operations including its detailed stitching seam finder and blender. No black-box Stitcher call is used. Graph-cut reduces overlapping ghosting but cannot remove all moving subjects. Cropping may sacrifice content. Perspective distortion can occur, especially with translation and different depths. Inlier ratios measure agreement with a fitted model, not panorama accuracy. High resolution increases runtime, especially graph-cut; full-resolution stitching is not claimed.

## Files

- `stitching.py`: consolidated computer vision engine and image I/O.
- `app.py`: entry point, command-line mode and result saving.
- `interface.py`: lightweight Tkinter desktop interface, preserving the original interface workflow without needing Jupyter.
- `evaluate.py`: reproducible dataset and invalid-input tests.
- `Panorama_Improved.ipynb`: clean method and experiment notebook; original baseline isolated, no old interface. Run from project root.
- `results/gallery/`: five reference panoramas and saved user results.
- `results/experiments/`: original laptop plots and logs.
- `results/evaluation/`: independent verification metrics and higher-resolution output; standard panoramas are in the gallery.
- `results/reruns/`, `results/notebook_runs/`: created by new runs, preserving reference evidence.
- `CONTRIBUTIONS.md`: development changes and attribution to verify before submission.

## Dataset / academic integrity

The five-set archive was supplied by the teammate and is described as SVA. Likely academic source: W. Y. Lin, S. Liu, Y. Matsushita, T.-T. Ng and L.-F. Cheong, “Smoothly Varying Affine Stitching,” IEEE CVPR 2011, pp. 345–352, DOI: 10.1109/CVPR.2011.5995314. Collection/index: https://github.com/visionxiang/Image-Stitching-Dataset . Original archive identity and redistribution permission are not independently verified in this package. This image-inclusive package contains the supplied dataset and image outputs for convenient course evaluation. Before publishing it publicly, confirm redistribution rights for the third-party images and their derivatives. See `dataset/README.md`.

Method references: D. G. Lowe, “Distinctive Image Features from Scale-Invariant Keypoints,” IJCV 60, 2004, 91–110; M. A. Fischler and R. C. Bolles, “Random Sample Consensus,” CACM 24(6), 1981, 381–395; P. J. Burt and E. H. Adelson, “A Multiresolution Spline with Application to Image Mosaics,” ACM TOG 2(4), 1983, 217–236. OpenCV documentation: https://docs.opencv.org/ . Team members should review, understand, and accurately document their own contributions and any assistance according to course policy.

## Verification status

The consolidated engine was independently run on all five sets at the 640-pixel cap, Set 3 at 1280 pixels, and three invalid-input tests. Desktop callbacks were tested for generation, saving, and separate gallery entries using a Linux virtual display. The uploaded-file workflow was tested using local image paths supplied to the callback, not a manual Windows file chooser. The redesigned Panorama Studio interface was subsequently verified on Windows using Set 1 and an uploaded pair from Set 3 at 1280 px, including both save and gallery workflows. See `VERIFICATION.md`.

## Supplementary experiments (final submission)

From the project root, run:

```bat
.venv\Scripts\python.exe supplementary.py scale
.venv\Scripts\python.exe supplementary.py lake
```

The second command requires the three original JPEGs at the paths in `dataset/README.md`. This package includes received WebP copies and compatible PNG conversions instead; for a visual reproduction with those copies, use:

```bat
.venv\Scripts\python.exe supplementary.py lake --images dataset/additional_examples/lake_ritsa/lake_01_received.png dataset/additional_examples/lake_ritsa/lake_02_received.png dataset/additional_examples/lake_ritsa/lake_03_received.png
```

Use original JPEGs to reproduce the recorded Lake Ritsa metrics. `--max-side 1280` is optional and may stop at the safety check. The scale and outdoor reruns go to `results/reruns/supplementary/`, not the original evidence. For all method figures, open the notebook using the installed environment and run cells in order from the project root. Set `RUN_HIGHER_RESOLUTION=True` only for the optional slower test. The supplementary scale cell uses the same engine. The original Windows experiments and independent verification runs are stored separately.

Final recorded Windows results: all five supplied sets produced panoramas; relative-scale test succeeded (80/86 inliers at 75%); Lake Ritsa three-image test succeeded at 640 px (1565 × 479; 338/377 inliers). Full-resolution processing is not claimed.
