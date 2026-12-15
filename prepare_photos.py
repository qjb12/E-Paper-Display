"""Turn photos into 480x800 1-bit images for the e-paper screen.

The web app uses prepare_upload() for photos sent from a phone. Run directly, this
converts everything in prepare/originals/, with text from prepare/captions.json:
an optional footer for every photo, and optional captions by filename.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

BASE_DIR = Path(__file__).resolve().parent / "prepare"
INPUT_DIR = BASE_DIR / "originals"
OUTPUT_DIR = BASE_DIR / "processed"
TEXT_FILE = BASE_DIR / "captions.json"
EXTENSIONS = {".png", ".jpg", ".jpeg"}
UPLOAD_FORMATS = ("JPEG", "PNG", "WEBP")
UPLOAD_FONT = "DejaVuSans.ttf"  # from the fonts-dejavu-core package

WIDTH, HEIGHT = 480, 800
BORDER = 20  # white space kept around the photo
FADE_ROWS = 25  # rows at the top and bottom that blend into a blur
BLUR_RADIUS = 3
CONTRAST = 2.0

TEXT_Y = 749
LOW_TEXT_Y = 769  # used when the photo reaches down close to the text
TEXT_CLEARANCE = 30
CAPTION_GAP = 15


def fit_photo(photo):
    """Make a photo high-contrast grayscale, shrunk to fit inside the border."""
    photo = ImageOps.exif_transpose(photo).convert("L")
    photo = ImageEnhance.Contrast(photo).enhance(CONTRAST)
    scale = min((WIDTH - 2 * BORDER) / photo.width, (HEIGHT - 2 * BORDER) / photo.height, 1)
    return photo.resize((int(photo.width * scale), int(photo.height * scale)), Image.LANCZOS)


def fade_edges(photo):
    """Blend the top and bottom rows into a blurred copy of the photo."""
    sharp = np.array(photo, dtype=float)
    blurred = np.array(photo.filter(ImageFilter.GaussianBlur(BLUR_RADIUS)), dtype=float)
    opacity = np.ones((photo.height, 1))
    ramp = np.floor(np.arange(FADE_ROWS) / FADE_ROWS * 255) / 255
    opacity[:FADE_ROWS, 0] = ramp
    opacity[-FADE_ROWS:, 0] = ramp[::-1]
    return Image.fromarray((opacity * sharp + (1 - opacity) * blurred).astype(np.uint8))


def draw_centered(draw, text, y, font):
    """Draw letter-spaced text centered at y."""
    spaced = "  ".join(text)
    left, _, right, _ = draw.textbbox((0, 0), spaced, font=font)
    draw.text(((WIDTH - (right - left)) // 2, y), spaced, fill=0, font=font)


def text_height(draw, text, font):
    _, top, _, bottom = draw.textbbox((0, 0), "  ".join(text), font=font)
    return bottom - top


def lay_out(photo):
    """Center a photo on a white page. Returns the page and where its text goes."""
    photo = fade_edges(fit_photo(photo))
    page = Image.new("L", (WIDTH, HEIGHT), 255)
    top = (HEIGHT - photo.height) // 2
    page.paste(photo, ((WIDTH - photo.width) // 2, top))
    reaches_text = top + photo.height > TEXT_Y - TEXT_CLEARANCE
    return page, LOW_TEXT_Y if reaches_text else TEXT_Y


def prepare(photo, footer="", caption=""):
    page, y = lay_out(photo)
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default()
    if footer:
        draw_centered(draw, footer, y, font)
        if caption:
            y -= text_height(draw, caption, font) + CAPTION_GAP
    if caption:
        draw_centered(draw, caption, y, font)
    return page.convert("1")  # dithered to black and white


def prepare_upload(file, caption=""):
    """Prepare a photo from a phone, with a larger caption that shrinks to fit."""
    photo = Image.open(file, formats=UPLOAD_FORMATS)
    photo.draft("RGB", (2 * WIDTH, 2 * HEIGHT))  # decode big JPEGs small, to save memory
    page, y = lay_out(photo)
    if caption:
        draw = ImageDraw.Draw(page)
        for size in range(20, 9, -1):
            font = ImageFont.truetype(UPLOAD_FONT, size)
            if draw.textlength(caption, font=font) <= WIDTH - 2 * BORDER:
                break
        draw.text((WIDTH // 2, y), caption, fill=0, font=font, anchor="ma")
    return page.convert("1")


def main():
    text = json.loads(TEXT_FILE.read_text(encoding="utf-8")) if TEXT_FILE.exists() else {}
    footer = text.get("footer", "")
    captions = text.get("captions", {})

    OUTPUT_DIR.mkdir(exist_ok=True)
    for path in sorted(INPUT_DIR.iterdir()):
        if path.suffix.lower() in EXTENSIONS:
            output = OUTPUT_DIR / f"{path.stem}.bmp"
            with Image.open(path) as photo:
                prepare(photo, footer, captions.get(path.name, "")).save(output)
            print(f"{path.name} -> {output.name}")


if __name__ == "__main__":
    main()
