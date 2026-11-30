#!/usr/bin/env python3
"""Two-tone dot posterize (halftone) filter for images."""

import argparse
import sys
from PIL import Image

try:
    import numpy as np
except ImportError:
    np = None


def halftone_posterize(
    image: Image.Image,
    dot_size: int = 6,
    fg_color: tuple = (0, 0, 0),
    bg_color: tuple = (255, 255, 255),
) -> Image.Image:
    """Convert an image to a two-tone halftone dot posterize.

    Args:
        image: Source image (any mode).
        dot_size: Diameter of the largest dot in pixels. Controls grid density.
        fg_color: Foreground dot color as RGB tuple.
        bg_color: Background color as RGB tuple.

    Returns:
        New PIL Image with the halftone effect applied.
    """
    # Work in grayscale for brightness calculation
    gray = image.convert("L")
    w, h = gray.size
    r_max = dot_size / 2.0

    # Build halftone directly on numpy array (binary circles, no anti-alias)
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:] = bg_color

    for y in range(0, h, dot_size):
        for x in range(0, w, dot_size):
            cx = min(x + dot_size // 2, w - 1)
            cy = min(y + dot_size // 2, h - 1)
            brightness = gray.getpixel((cx, cy))

            ratio = (255 - brightness) / 255.0
            r = r_max * ratio

            if r > 0:
                # Draw circle within its cell bounding box (fast, local mask)
                y1, x1 = max(y, 0), max(x, 0)
                y2, x2 = min(y + dot_size - 1, h - 1), min(x + dot_size - 1, w - 1)
                rr, cc = np.ogrid[y1:y2+1, x1:x2+1]
                mask = ((rr - (y + r))**2 + (cc - (x + r))**2 <= r**2)
                ys, xs = np.where(mask)
                arr[y1 + ys, x1 + xs] = fg_color

    return Image.fromarray(arr)


def main():
    parser = argparse.ArgumentParser(
        description="Apply a two-tone dot posterize (halftone) filter to an image."
    )
    parser.add_argument("input", help="Path to input image")
    parser.add_argument("-o", "--output", default=None, help="Output path (appends _halftone)")
    parser.add_argument(
        "-c", "--cols", type=int, default=240,
        help="Number of dots across output width (default: 240)",
    )
    parser.add_argument(
        "--fg-color", default="#000000",
        help="Foreground dot color as hex (default: #000000)",
    )
    parser.add_argument(
        "--bg-color", default="#ffffff",
        help="Background color as hex (default: #ffffff)",
    )

    args = parser.parse_args()

    try:
        img = Image.open(args.input)
    except Exception as e:
        print(f"Error opening {args.input}: {e}", file=sys.stderr)
        sys.exit(1)

    w, h = img.size
    dot_size = max(w // args.cols, 1)

    fg_color = tuple(int(args.fg_color[i:i+2], 16) for i in (1, 3, 5))
    bg_color = tuple(int(args.bg_color[i:i+2], 16) for i in (1, 3, 5))

    result = halftone_posterize(img, dot_size=dot_size, fg_color=fg_color, bg_color=bg_color)

    out_path = args.output or f"{args.input.split('.')[0]}_halftone.{args.input.split('.')[-1]}"
    # Save as PNG for lossless two-tone output; detect format from extension
    ext = out_path.rsplit('.', 1)[-1].lower() if '.' in out_path else ''
    save_kw = {}
    if ext == 'png':
        save_kw['optimize'] = True
    elif ext == 'jpg':
        save_kw['quality'] = 100
    result.save(out_path, **save_kw)
    print(f"Saved: {out_path} ({args.cols} cols across {w}px, dot size: {dot_size}px)")


if __name__ == "__main__":
    main()
