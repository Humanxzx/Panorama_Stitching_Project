"""Reproduce the two supplementary experiments without changing the engine."""
import argparse
import json
from pathlib import Path
import cv2
import stitching as st
from evaluate import ROOT, DATASET

OUT = ROOT / "results" / "reruns" / "supplementary"


def run_scale(out=None):
    """Compare an unchanged pair with only its second image downscaled to 75%."""
    out = Path(out) if out is not None else OUT / "scale_test"
    out.mkdir(parents=True, exist_ok=True)
    images, _, _ = st.prepare_images([DATASET / "set1/a.jpg", DATASET / "set1/b.jpg"])
    a, b = images
    scaled = cv2.resize(b, (round(b.shape[1] * 0.75), round(b.shape[0] * 0.75)), interpolation=cv2.INTER_AREA)
    st.save_image(out / "scaled_input_b.png", scaled)
    records = []
    for name, inputs in [("original_pair", [a, b]), ("relative_scale_075", [a, scaled])]:
        record = {"experiment": name, "input_sizes": [[im.shape[1], im.shape[0]] for im in inputs]}
        try:
            image, metrics = st.stitch_multiple_images_improved(inputs)
            record.update(metrics)
            st.save_image(out / f"{name}.png", image)
        except (ValueError, OSError, cv2.error) as exc:
            record.update(status="Failure", error=str(exc))
        records.append(record)
    (out / "scale_metrics.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    return records


def run_lake(paths, max_side=640):
    """Use original JPEGs for exact-input replication, or explicitly supplied copies."""
    out = OUT / "lake_ritsa"
    out.mkdir(parents=True, exist_ok=True)
    record = {"max_processing_side": max_side, "filenames": [Path(p).name for p in paths]}
    stem = f"lake_{len(paths)}_images_{max_side}"
    try:
        image, metrics = st.stitch_files(paths, max_side)
        record.update(metrics)
        st.save_image(out / f"{stem}.png", image)
    except (ValueError, OSError, cv2.error) as exc:
        record.update(status="Failure", error=str(exc))
    (out / f"{stem}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=["scale", "lake"])
    parser.add_argument("--images", nargs="+", type=Path)
    parser.add_argument("--max-side", choices=[640, 1280], type=int, default=640)
    args = parser.parse_args()
    if args.experiment == "scale":
        records = run_scale()
    else:
        folder = ROOT / "dataset/additional_examples/lake_ritsa"
        paths = args.images or [folder / f"lake_{i:02d}.jpg" for i in range(1, 4)]
        records = [run_lake(paths, args.max_side)]
    print(json.dumps(records, indent=2))
    return 0 if all(r["status"] == "Success" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
