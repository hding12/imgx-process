"""imgx-process CLI — image structure processing."""

import argparse
import json
import sys


def make_parser():
    parser = argparse.ArgumentParser(
        description="imgx-process — image structure processing CLI"
    )
    sub = parser.add_subparsers(dest="ability", required=True)

    # --- find-regions ---
    fr = sub.add_parser("find-regions", help="Find connected content regions in an image")
    fr.add_argument("input", help="Input image path")
    fr.add_argument("--threshold", type=int, default=240, help="Background brightness threshold (0-255)")
    fr.add_argument("--min-area", type=int, default=5000, help="Minimum region area in pixels")
    fr.add_argument("--stride", type=int, default=5, help="Scan sampling stride")
    fr.add_argument("--json", action="store_true", help="JSON output")

    # --- fill-regions ---
    fl = sub.add_parser("fill-regions", help="Fill specified regions with surrounding color")
    fl.add_argument("input", help="Input image path")
    fl.add_argument("-r", "--regions", required=True, help="Regions JSON file path")
    fl.add_argument("-o", "--output", required=True, help="Output image path")
    fl.add_argument("--pad", type=int, default=3, help="Extra padding around region")
    fl.add_argument("--method", choices=["sample", "white"], default="sample",
                    help="Fill method: sample (surrounding color) or white")

    # --- split ---
    sp = sub.add_parser("split", help="Detect regions and split into individual images")
    sp.add_argument("input", help="Input image path")
    sp.add_argument("-o", "--output-dir", default="./output", help="Output directory")
    sp.add_argument("--threshold", type=int, default=240, help="Background threshold")
    sp.add_argument("--min-area", type=int, default=5000, help="Minimum region area")
    sp.add_argument("--imgx-path", default="imgx", help="imgx CLI path")
    sp.add_argument("--format", choices=["png", "jpg"], default="png", help="Output format")
    sp.add_argument("--dry-run", action="store_true", help="Preview regions without cropping")
    sp.add_argument("--json", action="store_true", help="JSON output")

    return parser


def main():
    parser = make_parser()
    args = parser.parse_args()

    if args.ability == "find-regions":
        from .core import find_regions
        regions = find_regions(args.input, threshold=args.threshold,
                                min_area=args.min_area, stride=args.stride)
        if args.json:
            print(json.dumps(regions))
        else:
            print(f"{len(regions)} region(s):")
            for i, r in enumerate(regions):
                print(f"  R{i+1}: ({r['x']},{r['y']}) {r['width']}x{r['height']}")

    elif args.ability == "fill-regions":
        from .core import fill_regions
        with open(args.regions) as f:
            regions = json.load(f)
        fill_regions(args.input, regions, args.output,
                      pad=args.pad, method=args.method)
        print(f"Filled {len(regions)} region(s) -> {args.output}")

    elif args.ability == "split":
        from .core import split_image
        result = split_image(
            args.input, args.output_dir,
            threshold=args.threshold, min_area=args.min_area,
            imgx_path=args.imgx_path, output_format=args.format,
            dry_run=args.dry_run
        )
        if args.json:
            print(json.dumps(result))
        else:
            print(f"{len(result['regions'])} region(s) -> {result['output_dir']}/")
            for r in result['regions']:
                print(f"  {r['file']}  ({r['x']},{r['y']}) {r['width']}x{r['height']}")
                if r.get('error'):
                    print(f"    ERROR: {r['error']}")


if __name__ == "__main__":
    main()
