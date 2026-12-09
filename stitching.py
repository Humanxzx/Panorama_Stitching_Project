"""Feature-based stitching engine consolidated from Panorama_Improved.ipynb.
SIFT / BF L2 / Lowe ratio / RANSAC / shared canvas / graph-cut / multi-band / valid rectangle.
"""
import cv2
import numpy as np
from time import perf_counter
from pathlib import Path

# Cell 4: SIFT Feature Detection Function

def detect_sift_features(images):

    sift = cv2.SIFT_create()

    keypoints_list = []
    descriptors_list = []

    for i, image in enumerate(images):

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        keypoints, descriptors = sift.detectAndCompute(gray, None)

        keypoints_list.append(keypoints)
        descriptors_list.append(descriptors)

        print(f"Image {i + 1} keypoints:", len(keypoints))

    return keypoints_list, descriptors_list

# Cell 5: Improved Feature Matching Function

def match_features(descriptors_list, ratio_threshold=0.75):

    bf = cv2.BFMatcher(cv2.NORM_L2)

    good_matches_list = []

    for i in range(len(descriptors_list) - 1):

        descriptors_a = descriptors_list[i]
        descriptors_b = descriptors_list[i + 1]

        pair_name = f"Image {i + 1} - Image {i + 2}"

        # Check whether descriptors exist
        if descriptors_a is None or descriptors_b is None:
            raise ValueError(
                f"{pair_name}: No feature descriptors found."
            )

        # Check whether k-NN matching is possible
        if len(descriptors_a) == 0 or len(descriptors_b) < 2:
            raise ValueError(
                f"{pair_name}: Insufficient descriptors."
            )

        # Find the two nearest descriptor matches
        matches = bf.knnMatch(
            descriptors_a,
            descriptors_b,
            k=2
        )

        good_matches = []

        # Apply Lowe's ratio test safely
        for pair in matches:

            if len(pair) < 2:
                continue

            m, n = pair

            if m.distance < ratio_threshold * n.distance:
                good_matches.append(m)

        # Display matching statistics
        print(f"\n{pair_name}")
        print("Raw match candidates:", len(matches))
        print("Good matches:", len(good_matches))

        # Check minimum homography requirement
        if len(good_matches) < 4:
            raise ValueError(
                f"{pair_name}: Insufficient good matches "
                "for homography estimation."
            )

        good_matches_list.append(good_matches)

    return good_matches_list

# Cell 6: Improved Homography Estimation using RANSAC

def estimate_homography(keypoints_a, keypoints_b, good_matches):

    # Check minimum number of correspondences
    if len(good_matches) < 4:
        raise ValueError(
            "At least four good matches are required."
        )

    # Extract matching point coordinates
    src_pts = np.float32([
        keypoints_a[m.queryIdx].pt
        for m in good_matches
    ]).reshape(-1, 1, 2)

    dst_pts = np.float32([
        keypoints_b[m.trainIdx].pt
        for m in good_matches
    ]).reshape(-1, 1, 2)

    # Estimate homography using RANSAC
    H, mask = cv2.findHomography(
        src_pts,
        dst_pts,
        cv2.RANSAC,
        5.0
    )

    # Validate the estimated homography
    if H is None or mask is None:
        raise ValueError("Homography estimation failed.")

    if not np.isfinite(H).all() or np.linalg.matrix_rank(H) < 3:
        raise ValueError("Invalid homography matrix.")

    # Calculate RANSAC statistics
    inlier_mask = mask.ravel().astype(bool)

    inliers = np.count_nonzero(inlier_mask)
    outliers = len(good_matches) - inliers

    inlier_ratio = inliers / len(good_matches) * 100

    print("RANSAC inliers:", inliers)
    print("RANSAC outliers:", outliers)
    print(f"Inlier ratio: {inlier_ratio:.2f}%")

    if inliers < 4:
        raise ValueError("Insufficient RANSAC inliers.")

    return H, mask

# Common Coordinate Transformations with Diagnostics

def estimate_common_transforms(images, diagnostics=None):

    if len(images) < 2:
        raise ValueError("At least two images are required.")

    keypoints, descriptors = detect_sift_features(images)

    good_matches_list = match_features(descriptors)

    pairwise_homographies = []
    pair_metrics = []

    for i, good_matches in enumerate(good_matches_list):

        print(f"\nHomography: Image {i + 1} -> Image {i + 2}")

        H, mask = estimate_homography(
            keypoints[i],
            keypoints[i + 1],
            good_matches
        )

        pairwise_homographies.append(H)

        # Collect RANSAC statistics
        inliers = int(np.count_nonzero(mask))
        outliers = len(good_matches) - inliers

        pair_metrics.append({
            "image_pair": f"{i + 1}-{i + 2}",
            "query_descriptors": len(descriptors[i]),
            "good_matches": len(good_matches),
            "inliers": inliers,
            "outliers": outliers,
            "inlier_ratio_percent": (
                inliers / len(good_matches) * 100
            )
        })

    # Select the middle photograph as reference
    reference_index = len(images) // 2

    transforms = [None] * len(images)

    transforms[reference_index] = np.eye(
        3, dtype=np.float64
    )

    # Transform images before the reference
    for i in range(reference_index - 1, -1, -1):

        transforms[i] = (
            transforms[i + 1]
            @ pairwise_homographies[i]
        )

    # Transform images after the reference
    for i in range(reference_index + 1, len(images)):

        try:
            inverse_H = np.linalg.inv(
                pairwise_homographies[i - 1]
            )
        except np.linalg.LinAlgError:
            raise ValueError(
                f"Image {i + 1}: Non-invertible homography."
            )

        transforms[i] = (
            transforms[i - 1] @ inverse_H
        )

    # Validate the resulting transformations
    for H in transforms:

        if not np.isfinite(H).all():
            raise ValueError("Invalid common transformation.")

    # Store diagnostics if requested
    if diagnostics is not None:

        diagnostics["keypoints_per_image"] = [
            len(kp) for kp in keypoints
        ]

        diagnostics["total_keypoints"] = sum(
            len(kp) for kp in keypoints
        )

        diagnostics["image_pairs"] = pair_metrics

        total_good = sum(
            p["good_matches"] for p in pair_metrics
        )

        total_inliers = sum(
            p["inliers"] for p in pair_metrics
        )

        diagnostics["total_good_matches"] = total_good

        diagnostics["total_inliers"] = total_inliers

        diagnostics["total_outliers"] = (
            total_good - total_inliers
        )

        diagnostics["combined_inlier_ratio"] = (
            total_inliers / total_good * 100
        )

    print("Reference image:", reference_index + 1)
    print("Common coordinate transformations calculated!")

    return transforms, reference_index

# Shared Panorama Canvas Calculation

def calculate_shared_canvas(images, transforms,
                            max_canvas_pixels=20_000_000):

    if len(images) != len(transforms) or len(images) < 2:
        raise ValueError("Invalid images or transformations.")

    all_corners = []

    for i, (image, H) in enumerate(zip(images, transforms)):

        height, width = image.shape[:2]

        # Original image corners
        corners = np.float64([
            [0, 0],
            [width - 1, 0],
            [width - 1, height - 1],
            [0, height - 1]
        ]).reshape(-1, 1, 2)

        # Check for unstable projective transformations
        denominators = (
            corners[:, 0, 0] * H[2, 0]
            + corners[:, 0, 1] * H[2, 1]
            + H[2, 2]
        )

        tolerance = 1e-8 * np.max(np.abs(denominators))

        if (
            np.any(np.abs(denominators) <= tolerance)
            or (
                denominators.min() < 0
                and denominators.max() > 0
            )
        ):
            raise ValueError(
                f"Image {i + 1}: Unstable perspective transformation."
            )

        # Calculate transformed corners
        warped_corners = cv2.perspectiveTransform(corners, H)

        if not np.isfinite(warped_corners).all():
            raise ValueError("Invalid transformed corners.")

        all_corners.append(warped_corners)

    # Combine the corners of all images
    all_corners = np.concatenate(all_corners, axis=0)

    x_min, y_min = np.floor(
        all_corners.min(axis=0).ravel()
    )

    x_max, y_max = np.ceil(
        all_corners.max(axis=0).ravel()
    )

    canvas_width = int(x_max - x_min + 1)
    canvas_height = int(y_max - y_min + 1)

    # Validate canvas dimensions before allocating memory
    if canvas_width <= 0 or canvas_height <= 0:
        raise ValueError("Invalid panorama canvas dimensions.")

    if (canvas_width > 6000 or canvas_height > 6000
            or canvas_width * canvas_height > min(max_canvas_pixels, 2_000_000)
            or canvas_width * canvas_height * len(images) > 6_000_000):
        raise ValueError("Panorama canvas is excessively large.")

    translation = np.array([
        [1, 0, -x_min],
        [0, 1, -y_min],
        [0, 0, 1]
    ], dtype=np.float64)

    print("Canvas width:", canvas_width)
    print("Canvas height:", canvas_height)
    print("Horizontal translation:", -x_min)
    print("Vertical translation:", -y_min)

    return (canvas_width, canvas_height), translation

# Warp Original Images and Geometric Masks

def warp_images_to_canvas(images, transforms,
                          clear_invalid=True):

    canvas_size, translation = calculate_shared_canvas(
        images, transforms
    )

    warped_images = []
    warped_masks = []

    for i, (image, H) in enumerate(zip(images, transforms)):

        # Combine homography and canvas translation
        final_transform = translation @ H

        # Create a fully valid mask for the original image
        mask = np.full(
            image.shape[:2],
            255,
            dtype=np.uint8
        )

        # Warp the original photograph
        warped_image = cv2.warpPerspective(
            image,
            final_transform,
            canvas_size,
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE
        )

        # Warp its validity mask using the same transformation
        warped_mask = cv2.warpPerspective(
            mask,
            final_transform,
            canvas_size,
            flags=cv2.INTER_NEAREST,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0
        )

        # Optionally clear pixels outside the valid region
        if clear_invalid:
            warped_image[warped_mask == 0] = 0

        if not np.any(warped_mask):
            raise ValueError(
                f"Image {i + 1}: Empty warped image region."
            )

        warped_images.append(warped_image)
        warped_masks.append(warped_mask)

        print(f"Image {i + 1} and mask warped successfully!")

    return warped_images, warped_masks

# Multi-Band Blending for Multiple Images

def blend_multiband(warped_images, warped_masks,
                    num_bands=5):

    if len(warped_images) < 2:
        raise ValueError("At least two images are required.")

    if len(warped_images) != len(warped_masks):
        raise ValueError("Images and masks do not match.")

    height, width = warped_images[0].shape[:2]

    # Create the OpenCV multi-band blender
    blender = cv2.detail_MultiBandBlender()

    blender.setNumBands(num_bands)

    # Prepare the shared panorama canvas
    blender.prepare((0, 0, width, height))

    # Supply each warped image and its validity mask
    for i, (image, mask) in enumerate(
        zip(warped_images, warped_masks)
    ):

        blender.feed(
            image.astype(np.int16),
            mask,
            (0, 0)
        )

        print(f"Image {i + 1} added to blender.")

    # Combine all photographs
    result, result_mask = blender.blend(None, None)

    if result is None or result_mask is None:
        raise ValueError("Multi-band blending failed.")

    # Convert back to normal image format
    panorama = np.clip(result, 0, 255).astype(np.uint8)

    # Clear invalid regions
    panorama[result_mask == 0] = 0

    print("Multi-band blending completed!")
    print("Number of bands:", num_bands)

    return panorama, result_mask

# Graph-Cut Seam Optimization

def optimize_seams(warped_images, warped_masks):

    # Convert images to the required floating-point format
    float_images = [
        image.astype(np.float32)
        for image in warped_images
    ]

    # Preserve the original geometric masks
    masks = [
        cv2.UMat(mask.copy())
        for mask in warped_masks
    ]

    # All images already share the same canvas
    corners = [(0, 0)] * len(warped_images)

    # Create the graph-cut seam finder
    seam_finder = cv2.detail_GraphCutSeamFinder(
        "COST_COLOR_GRAD"
    )

    # Calculate optimized seam masks
    seam_masks = seam_finder.find(
        float_images,
        corners,
        masks
    )

    if seam_masks is None:
        seam_masks = masks

    # Convert OpenCV UMat objects to NumPy arrays
    seam_masks = [
        mask.get() if hasattr(mask, "get") else mask
        for mask in seam_masks
    ]

    print("Graph-cut seam optimization completed!")

    return seam_masks

# Largest Valid Rectangle Search

def largest_valid_rectangle(mask):

    if mask.ndim != 2 or not np.any(mask > 0):
        raise ValueError("No valid panorama region.")

    height, width = mask.shape

    heights = np.zeros(width, dtype=np.int32)

    best_area = 0
    best_rect = None

    for y in range(height):

        # Count consecutive valid pixels vertically
        heights = np.where(
            mask[y] > 0,
            heights + 1,
            0
        )

        stack = []

        for x in range(width + 1):

            current_height = (
                int(heights[x]) if x < width else 0
            )

            # Calculate candidate rectangles
            while stack and heights[stack[-1]] > current_height:

                h = int(heights[stack.pop()])

                left = stack[-1] + 1 if stack else 0

                w = x - left

                area = w * h

                if area > best_area:

                    best_area = area

                    best_rect = (
                        left,
                        y - h + 1,
                        w,
                        h
                    )

            if x < width:
                stack.append(x)

    return best_rect

# Automatic Mask-Based Cropping

def crop_valid_panorama(panorama, mask):

    if panorama.shape[:2] != mask.shape:
        raise ValueError("Panorama and mask dimensions differ.")

    x, y, width, height = largest_valid_rectangle(mask)

    cropped_panorama = panorama[
        y:y + height,
        x:x + width
    ].copy()

    cropped_mask = mask[
        y:y + height,
        x:x + width
    ]

    # Verify that no invalid pixels remain
    if not np.all(cropped_mask > 0):
        raise ValueError("Invalid pixels remain after cropping.")

    # Calculate how much valid content was retained
    original_valid_pixels = np.count_nonzero(mask)

    retained_pixels = width * height

    retention = (
        retained_pixels / original_valid_pixels * 100
    )

    print("Cropped width:", width)
    print("Cropped height:", height)
    print(f"Valid content retained: {retention:.2f}%")
    print("Invalid pixels remaining: 0")

    return cropped_panorama, (x, y, width, height)

# Canvas Safety Validation

def validate_canvas_size(images, transforms):

    all_corners = []

    for i, (image, H) in enumerate(
        zip(images, transforms)
    ):

        height, width = image.shape[:2]

        # Original image corners
        corners = np.float32([
            [0, 0],
            [width, 0],
            [width, height],
            [0, height]
        ]).reshape(-1, 1, 2)

        if not np.isfinite(H).all():
            raise ValueError(
                f"Image {i + 1}: Invalid homography."
            )

        # Check the perspective denominator
        points = corners.reshape(-1, 2)

        denominators = (
            H[2, 0] * points[:, 0]
            + H[2, 1] * points[:, 1]
            + H[2, 2]
        )

        scale = np.max(np.abs(denominators))

        if (
            scale == 0
            or np.any(
                np.abs(denominators) <= 1e-6 * scale
            )
            or (
                denominators.min() < 0
                and denominators.max() > 0
            )
        ):
            raise ValueError(
                f"Image {i + 1}: Unstable perspective transformation."
            )

        transformed = cv2.perspectiveTransform(
            corners, H
        )

        if not np.isfinite(transformed).all():
            raise ValueError(
                f"Image {i + 1}: Invalid transformed corners."
            )

        all_corners.append(transformed)

    all_corners = np.concatenate(
        all_corners, axis=0
    ).reshape(-1, 2)

    minimum = np.floor(all_corners.min(axis=0))
    maximum = np.ceil(all_corners.max(axis=0))

    canvas_width = int(maximum[0] - minimum[0])
    canvas_height = int(maximum[1] - minimum[1])

    if canvas_width <= 0 or canvas_height <= 0:
        raise ValueError("Invalid panorama dimensions.")

    canvas_pixels = canvas_width * canvas_height

    # Conservative development limits
    max_dimension = 6000
    max_canvas_pixels = 2_000_000
    max_stacked_pixels = 6_000_000

    if (
        canvas_width > max_dimension
        or canvas_height > max_dimension
        or canvas_pixels > max_canvas_pixels
        or canvas_pixels * len(images) > max_stacked_pixels
    ):
        raise ValueError(
            f"Unsafe panorama canvas: "
            f"{canvas_width} x {canvas_height}. "
            "Check image alignment or reduce input resolution."
        )

    print(
        f"Canvas safety check passed: "
        f"{canvas_width} x {canvas_height}"
    )

    return canvas_width, canvas_height

# Complete Improved Multi-Image Stitching Pipeline

from time import perf_counter

def stitch_multiple_images_improved(images, num_bands=3):

    start = perf_counter()
    stage_times = {}

    # Stage 1: Validate input images
    if len(images) < 2:
        raise ValueError("At least two images are required.")

    for i, image in enumerate(images):

        if image is None or image.size == 0:
            raise ValueError(f"Image {i + 1} is invalid.")

        if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
            raise ValueError(
                f"Image {i + 1} must be an 8-bit color image."
            )

    # Stage 2: Feature matching and geometric alignment
    stage_start = perf_counter()

    diagnostics = {}

    transforms, reference = estimate_common_transforms(
        images,
        diagnostics
    )

    stage_times["geometric_alignment"] = (
        perf_counter() - stage_start
    )

    # Canvas safety validation
    stage_start = perf_counter()

    validate_canvas_size(images, transforms)

    stage_times["canvas_validation"] = (
        perf_counter() - stage_start
    )

    # Stage 3: Warp images into shared canvas
    stage_start = perf_counter()

    warped, masks = warp_images_to_canvas(
        images,
        transforms,
        clear_invalid=False
    )

    stage_times["image_warping"] = (
        perf_counter() - stage_start
    )

    # Stage 4: Graph-cut seam optimization
    stage_start = perf_counter()

    seam_masks = optimize_seams(warped, masks)

    original_coverage = np.any(
        np.stack(masks) > 0,
        axis=0
    )

    seam_coverage = np.any(
        np.stack(seam_masks) > 0,
        axis=0
    )

    if not np.array_equal(
        original_coverage, seam_coverage
    ):
        raise ValueError(
            "Seam optimization changed valid coverage."
        )

    stage_times["seam_optimization"] = (
        perf_counter() - stage_start
    )

    # Stage 5: Multi-band blending
    stage_start = perf_counter()

    blended, blended_mask = blend_multiband(
        warped,
        seam_masks,
        num_bands=num_bands
    )

    if not np.array_equal(
        blended_mask > 0, original_coverage
    ):
        raise ValueError(
            "Blending changed valid coverage."
        )

    stage_times["multiband_blending"] = (
        perf_counter() - stage_start
    )

    # Stage 6: Automatic cropping
    stage_start = perf_counter()

    panorama, rectangle = crop_valid_panorama(
        blended,
        blended_mask
    )

    stage_times["automatic_cropping"] = (
        perf_counter() - stage_start
    )

    # Stage 7: Collect evaluation metrics
    metrics = {
        "input_images": len(images),
        "reference_image": reference + 1,
        "canvas_width": blended.shape[1],
        "canvas_height": blended.shape[0],
        "output_width": panorama.shape[1],
        "output_height": panorama.shape[0],
        "content_retention": (
            panorama.shape[0] * panorama.shape[1]
            / np.count_nonzero(blended_mask) * 100
        ),
        "blending_bands": num_bands,
        "invalid_pixels_remaining": 0,
        "stage_times": stage_times,
        "status": "Success"
    }

    metrics.update(diagnostics)

    metrics["runtime_seconds"] = (
        perf_counter() - start
    )

    return panorama, metrics


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}

def prepare_images(image_paths, max_side=640):
    """Load ordered images, limit their longest side, and record both sizes."""
    if max_side not in (640, 1280):
        raise ValueError("Choose a maximum side of 640 or 1280 pixels.")
    images, original_sizes, processing_sizes = [], [], []
    for path in map(Path, image_paths):
        # imdecode supports non-ASCII Windows file paths.
        image = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Could not load {path.name}")
        h, w = image.shape[:2]
        original_sizes.append([w, h])
        scale = min(1.0, max_side / max(w, h))
        if scale < 1:
            image = cv2.resize(image, (max(1, round(w*scale)), max(1, round(h*scale))), interpolation=cv2.INTER_AREA)
        processing_sizes.append([image.shape[1], image.shape[0]])
        images.append(image)
    return images, original_sizes, processing_sizes

def stitch_files(image_paths, max_side=640):
    paths = list(map(Path, image_paths))
    if not 2 <= len(paths) <= 5:
        raise ValueError("Choose 2 to 5 overlapping images in capture order.")
    images, originals, sizes = prepare_images(paths, max_side)
    panorama, metrics = stitch_multiple_images_improved(images)
    metrics.update(filenames=[p.name for p in paths], original_sizes=originals, processing_sizes=sizes, max_processing_side=max_side)
    return panorama, metrics

def save_image(path, image):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(path.suffix.lower(), image)
    if not ok:
        raise IOError(f"Could not encode {path.name}")
    path.write_bytes(data.tobytes())
