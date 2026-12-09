# Development and contribution summary

## Original teammate foundation
Image loading, SIFT, BF k-NN/Lowe filtering, RANSAC, sequential warping, equal-weight blending, rectangle cropping, dataset selection, uploads, saving and gallery. The original experiments also investigated multi-band blending. The original pairwise code remains in the analysis notebook only.

## Second development phase
- Descriptor and geometry checks, RANSAC diagnostics and canvas safety.
- Middle-image reference, one warp per original image, geometric validity masks.
- Integrated multi-band blending, extended borders, graph-cut seams.
- Largest valid rectangle using masks rather than brightness.
- Feature and inlier/outlier visualizations, structured metrics, stage timing, five-set evaluation, resolution and failure tests.

## Consolidation
One shared Python engine, standalone Tkinter application, evaluation script and clean analysis notebook. ChatGPT assisted development and consolidation; review, understand and disclose assistance according to course policy. Both students must verify their actual contribution statements before submission.

## Limitations
Ordered inputs, 640/1280 processing caps, graph-cut runtime, parallax, moving subjects, perspective distortion and cropping losses. No ORB or deep learning.
