"""Standalone panorama application and command-line script."""
import argparse
import json
from pathlib import Path
import cv2
from stitching import stitch_files, save_image
from evaluate import ROOT

GALLERY = ROOT / 'results' / 'gallery'

def save_result(image, metrics, source, filename):
    if source not in ('dataset','uploaded'):
        raise ValueError('Invalid image source.')
    filename = filename.strip()
    if not filename or Path(filename).name != filename or filename in ('.','..') or any(c in filename for c in '/\\:*?"<>|'):
        raise ValueError('Enter a simple filename without a directory.')
    if Path(filename).suffix.lower() != '.png':
        filename += '.png'
    dest = GALLERY/source/filename
    if dest.exists():
        raise FileExistsError('Filename already exists. Choose a different name.')
    save_image(dest, image)
    dest.with_suffix('.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    return dest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images',nargs='+',type=Path,help='Ordered input image paths')
    parser.add_argument('--max-side',type=int,choices=[640,1280],default=640)
    parser.add_argument('--output',type=Path,default=ROOT/'results'/'cli'/'panorama.png')
    args=parser.parse_args()
    if not args.images:
        from interface import launch
        launch(); return 0
    try:
        image,metrics=stitch_files(args.images,args.max_side); save_image(args.output,image); args.output.with_suffix('.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8'); print(json.dumps(metrics,indent=2)); return 0
    except (ValueError,OSError,cv2.error) as exc:
        print(f'Stitching stopped: {exc}'); return 1

if __name__=='__main__': raise SystemExit(main())
