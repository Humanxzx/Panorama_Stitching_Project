# Dataset setup and credits

## Main evaluation: five supplied SVA sets

Dataset index: https://github.com/visionxiang/Image-Stitching-Dataset#sva-dataset-2011

Associated paper: W. Y. Lin et al., *Smoothly Varying Affine Stitching*, CVPR 2011, https://doi.org/10.1109/CVPR.2011.5995314. We use the photographs, not that paper's affine stitching method.

Open the index, locate **SVA Dataset (2011)** and follow its Google Drive download link. Extract the archive and arrange the thirteen photographs exactly as follows (preserve filename case):

```
dataset/dataset/
  set1/a.jpg, b.jpg, c.jpg
  set2/P1010371.JPG, P1010372.JPG, P1010373.JPG
  set3/P1010378.JPG, P1010379.JPG
  set4/P1011069.JPG, P1011070.JPG, P1011071.JPG
  set5/P1011370.JPG, P1011371.JPG
```

Set 1 is 320 × 240; Set 2 is 640 × 480; Sets 3–5 are 3648 × 2736. This image-inclusive package already contains the thirteen supplied photographs and saved results; downloading the five sets again is not required for local execution. The download listing was checked, but the upstream archive was not downloaded or compared byte-for-byte. No redistribution license is asserted for those photographs. Use authorized copies and do not publish these assets without permission.

## Supplementary outdoor sequence: Lake Ritsa

Photographs by Artem Topchiy (Art-top), 20 September 2005. Wikimedia Commons. Source pages:
- https://commons.wikimedia.org/wiki/File:Lake_Ritsa_panorama_(part_1).jpg
- https://commons.wikimedia.org/wiki/File:Lake_Ritsa_panorama_(part_2).jpg
- https://commons.wikimedia.org/wiki/File:Lake_Ritsa_panorama_(part_3).jpg

CC BY-SA 3.0: https://creativecommons.org/licenses/by-sa/3.0/ . Credit the photographer and source, indicate modifications and apply the same or compatible license to redistributed adaptations. For the experiment, the photographs were downscaled, projectively warped, stitched, blended and cropped. The part 1 license was directly rechecked; the other two pages could not be reopened in this session. Check each source page before redistributing.

For exact-input reproduction, download each **Original file** (2048 × 1536 JPEG), rename as `lake_01.jpg`, `lake_02.jpg`, `lake_03.jpg` and place them in `dataset/additional_examples/lake_ritsa/`. The received WebP copies and their converted PNGs in this package are visually equivalent source illustrations but not byte-identical original JPEGs; reruns using them may differ. The recorded Windows metrics refer to the original JPEGs. No synthetic or regenerated run is substituted for the recorded results.
