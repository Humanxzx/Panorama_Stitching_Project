"""Reproduce the controlled-resolution dataset evaluation and failure tests."""
import argparse
import csv
import json
from pathlib import Path
import cv2
import numpy as np
from stitching import stitch_files, stitch_multiple_images_improved, prepare_images, save_image, SUPPORTED_EXTENSIONS
ROOT = Path(__file__).resolve().parent
DATASET = ROOT / 'dataset' / 'dataset'

def dataset_paths(folder):
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS)

def evaluate_sets(out, max_side=640, only=None):
    out.mkdir(parents=True, exist_ok=True)
    records = []
    folders = sorted(p for p in DATASET.iterdir() if p.is_dir() and (only is None or p.name == only))
    if not folders:
        raise ValueError('No matching dataset folders found.')
    for folder in folders:
        print(f'\nEvaluating {folder.name} at {max_side} px')
        paths = dataset_paths(folder)
        record = dict(dataset=folder.name, input_images=len(paths), filenames=[p.name for p in paths], max_processing_side=max_side)
        try:
            panorama, metrics = stitch_files(paths, max_side)
            record.update(metrics)
            dest = out / f'{folder.name}_improved.png'
            save_image(dest, panorama)
            record['output_file'] = str(dest.relative_to(ROOT)) if dest.is_relative_to(ROOT) else str(dest)
        except (ValueError, OSError, cv2.error) as exc:
            record.update(status='Failure', error=str(exc))
        records.append(record)
        (out / 'evaluation_results.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    fields = ['dataset','input_images','max_processing_side','total_keypoints','total_good_matches','total_inliers','total_outliers','combined_inlier_ratio','output_width','output_height','content_retention','runtime_seconds','status','error']
    with (out / 'evaluation_summary.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(records)
    print(f"Completed: {sum(r['status']=='Success' for r in records)}/{len(records)}")
    return records

def evaluate_failures(out):
    out.mkdir(parents=True, exist_ok=True)
    a = prepare_images(dataset_paths(DATASET/'set1')[:1])[0][0]
    b = prepare_images(dataset_paths(DATASET/'set2')[:1])[0][0]
    tests = {'Single input image':[a], 'Featureless image':[a,np.zeros_like(a)], 'Unrelated scenes':[a,b]}
    records = []
    for name, images in tests.items():
        try:
            p, m = stitch_multiple_images_improved(images)
            records.append(dict(test_case=name,status='Unexpected acceptance',metrics=m))
        except (ValueError,cv2.error) as e:
            records.append(dict(test_case=name,status='Rejected',reason=str(e)))
    (out/'failure_results.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    return records

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-side',type=int,choices=[640,1280],default=640)
    parser.add_argument('--set',choices=['set1','set2','set3','set4','set5'])
    parser.add_argument('--failures',action='store_true')
    args = parser.parse_args()
    out = ROOT/'results'/'reruns'/f'{args.max_side}px'
    records = evaluate_sets(out if args.set is None else out/args.set, args.max_side,args.set)
    if args.failures:
        print(evaluate_failures(ROOT/'results'/'reruns'/'failure_cases'))
    return 0 if all(r['status']=='Success' for r in records) else 1

if __name__ == '__main__':
    raise SystemExit(main())
