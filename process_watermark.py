#!/usr/bin/env python3
"""Downscale images to half resolution (or max 1000px on longer side) and add watermark."""

import argparse
import os
import sys
from PIL import Image, ImageDraw, ImageFont


def parse_args():
    parser = argparse.ArgumentParser(description="Downscale images and add a watermark text.")
    parser.add_argument("directory", help="Directory containing images to process")
    parser.add_argument("watermark", help="Watermark text to burn onto each image")
    return parser.parse_args()


def main():
    args = parse_args()
    # argparse exits (code 2, usage + reason) if either is missing
    if not os.path.isdir(args.directory):
        sys.exit(f"Error: '{args.directory}' is not a directory")
    if not args.watermark.strip():
        sys.exit("Error: watermark text cannot be empty")

    SRC_DIR = args.directory
    WATERMARK_TEXT = args.watermark
    # Output saved next to the source so the results are findable
    OUT_DIR = os.path.join(SRC_DIR, "watermarked")
    FONT_SIZE = 16

    process_images(SRC_DIR, OUT_DIR, WATERMARK_TEXT, FONT_SIZE)


def get_output_size(img):
    """Return dimensions for half-resolution or max 1000px on longer side."""
    w, h = img.size
    # Half resolution
    half_w, half_h = w // 2, h // 2

    # If the longer side of half-res exceeds 1000px, scale down proportionally
    long_side_half = max(half_w, half_h)
    if long_side_half > 1000:
        orig_long_side = max(w, h)
        scale_factor = 1000 / orig_long_side
        new_w = int(round(w * scale_factor))
        new_h = int(round(h * scale_factor))
        return (new_w, new_h)

    return (half_w, half_h)


def add_watermark(img, text, font_size):
    """Add watermark text to bottom-right corner with white fill and black outline."""
    # Create a transparent overlay for the watermark
    overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)

    # Get font — try common fonts
    font_path = None
    for candidate in [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ]:
        if os.path.exists(candidate):
            font_path = candidate
            break

    try:
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except (IOError, OSError):
        # Fallback to default font
        font = ImageFont.load_default()

    # Measure text size
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    # Position: bottom-right with small margin
    margin = 5
    x = img.width - int(text_w) - margin
    y = img.height - int(text_h) - margin

    # Draw black outline (stroke effect by rendering text at offset positions)
    for dx, dy in [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]:
        draw.text((x + dx, y + dy), text, fill=(0, 0, 0, 255), font=font)

    # Draw white text on top
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)

    # Composite watermark onto original image
    result = Image.alpha_composite(img.convert('RGBA'), overlay)
    return result


def process_images(src_dir, out_dir, watermark_text, font_size):
    """Process all images in the source directory."""
    os.makedirs(out_dir, exist_ok=True)

    extensions = ('.jpg', '.jpeg', '.png')
    files = [f for f in os.listdir(src_dir) if f.lower().endswith(extensions)]
    print(f"Found {len(files)} image(s)")

    processed = 0
    for filename in sorted(files):
        src_path = os.path.join(src_dir, filename)
        out_name = f"watermarked_{filename}"
        dst_path = os.path.join(out_dir, out_name)

        try:
            img = Image.open(src_path)
            print(f"Processing {filename} ({img.size})")

            # Convert to RGBA for watermark support
            if img.mode != 'RGBA':
                img = img.convert('RGBA')

            # Downscale
            new_size = get_output_size(img)
            img = img.resize(new_size, Image.LANCZOS)

            # Add watermark
            img = add_watermark(img, watermark_text, font_size)

            # Convert back to RGB for JPEG saving (RGBA has no JPEG support)
            img = img.convert('RGB')

            # Save as JPEG (highest quality)
            img.save(dst_path, "JPEG", quality=95)
            processed += 1
            print(f"Saved: {out_name}")

        except Exception as e:
            print(f"Error processing {filename}: {e}")

    print(f"\nDone! Processed {processed} image(s). Output saved to: {out_dir}")


if __name__ == "__main__":
    main()
