from __future__ import annotations

import argparse
from pathlib import Path

from dotenv import load_dotenv

from blurbg.processor import blur_background, is_jpeg_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Segment the person in an image and blur the background."
    )
    parser.add_argument("input_image", type=Path, help="Path to the source image.")
    parser.add_argument("output_image", type=Path, help="Path for the edited image.")
    parser.add_argument(
        "--blur-radius",
        type=float,
        default=3.0,
        help="Background blur radius. Default: 3.0",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.55,
        help="Segmentation confidence threshold from 0 to 1. Default: 0.55",
    )
    parser.add_argument(
        "--edge-softness",
        type=float,
        default=3.0,
        help="Softening radius for mask edges. Default: 3.0",
    )
    return parser


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()

    if not is_jpeg_path(args.input_image):
        raise SystemExit("Input image must be a JPEG file ending in .jpg or .jpeg.")

    if not is_jpeg_path(args.output_image):
        raise SystemExit("Output image must be a JPEG file ending in .jpg or .jpeg.")

    result = blur_background(
        args.input_image,
        blur_radius=args.blur_radius,
        threshold=args.threshold,
        edge_softness=args.edge_softness,
    )

    args.output_image.parent.mkdir(parents=True, exist_ok=True)
    result.output.convert("RGB").save(args.output_image, format="JPEG", quality=95)


if __name__ == "__main__":
    main()
