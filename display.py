"""Draw a photo on the Waveshare 7.5" V2 e-paper screen.

Run directly to test the screen:  python3 display.py photos/kiss.bmp

Set EPAPER_PREVIEW=1 to write preview.png instead, for machines with no screen.
"""
import os
import sys
from pathlib import Path

from PIL import Image

PREVIEW = os.environ.get("EPAPER_PREVIEW") == "1"
PREVIEW_PATH = Path(__file__).resolve().parent / "preview.png"

SIZE = (480, 800)  # portrait; the driver rotates it to the panel's 800x480
UPSIDE_DOWN = False  # set to True if the frame is mounted the other way up


def show(path):
    with Image.open(path) as source:
        image = source.convert("1")
    if image.size != SIZE:
        raise ValueError(f"{path} is {image.size}, expected {SIZE}")
    if UPSIDE_DOWN:
        image = image.rotate(180)

    if PREVIEW:
        image.save(PREVIEW_PATH)
        return

    # Imported here because the driver claims the GPIO pins as soon as it loads.
    from waveshare_epd import epd7in5_V2

    epd = epd7in5_V2.EPD()
    epd.init()
    epd.Clear()
    epd.display(epd.getbuffer(image))
    epd.sleep()  # leaving the panel powered can damage it; the picture stays


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 display.py PHOTO")
    show(sys.argv[1])
