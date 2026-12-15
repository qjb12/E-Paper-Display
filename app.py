"""Web page for choosing and adding photos for the e-paper frame."""
import os
import re
import threading
from pathlib import Path

from flask import Flask, redirect, render_template, request, send_from_directory
from PIL import Image

import display
from prepare_photos import prepare_upload

BASE_DIR = Path(__file__).resolve().parent
PHOTO_DIR = BASE_DIR / "photos"
CURRENT_FILE = BASE_DIR / "current.txt"  # name of the photo on the screen
CAPTION_LENGTH = 60

# On the Pi this is the hotspot address, so any other page a phone asks for
# lands here. That is also what makes phones pop the page up after joining.
SITE_URL = os.environ.get("SITE_URL", "/")
PORT = int(os.environ.get("PORT", "5000"))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024
screen_lock = threading.Lock()
upload_lock = threading.Lock()


def upload_number(name):
    """The number in upload-12.bmp, or 0 for photos that were not uploaded."""
    match = re.fullmatch(r"upload-(\d+)\.bmp", name)
    return int(match[1]) if match else 0


def photo_names():
    """All photos: newest uploads first, then the rest by name."""
    names = [path.name for path in PHOTO_DIR.glob("*.bmp")]
    return sorted(names, key=lambda name: (-upload_number(name), name))


def current_photo():
    name = CURRENT_FILE.read_text().strip() if CURRENT_FILE.exists() else None
    return name if name in photo_names() else None


def page(error=None, status=200):
    return render_template(
        "index.html",
        photos=photo_names(),
        current=current_photo(),
        caption_length=CAPTION_LENGTH,
        site_url=SITE_URL,
        error=error,
    ), status


def put_on_frame(name):
    """Draw a photo, then go back to the page."""
    try:
        with screen_lock:  # the screen can only draw one photo at a time
            display.show(PHOTO_DIR / name)
            CURRENT_FILE.write_text(name)
    except Exception:
        app.logger.exception("Could not draw %s", name)
        return page("The frame couldn't draw that photo. Check the screen, then try again.", 500)
    return redirect("/")


@app.get("/")
def index():
    return page()


@app.get("/photos/<name>")
def photo(name):
    return send_from_directory(PHOTO_DIR, name)


@app.post("/display")
def show_photo():
    name = request.form.get("photo")
    if name not in photo_names():
        return page("That photo is no longer here. Pick another one.", 400)
    return put_on_frame(name)


@app.post("/upload")
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return page("Choose a photo first.", 400)
    caption = " ".join(request.form.get("caption", "").split())[:CAPTION_LENGTH]
    try:
        image = prepare_upload(file.stream, caption)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        app.logger.exception("Could not read an uploaded photo")
        return page("That file couldn't be read. Use a JPEG, PNG or WebP photo.", 400)

    with upload_lock:
        number = max(map(upload_number, photo_names()), default=0) + 1
        name = f"upload-{number}.bmp"
        image.save(PHOTO_DIR / name)
    return put_on_frame(name) if request.form.get("show") else redirect("/")


@app.errorhandler(413)
def too_large(_error):
    return page("That photo is too large. The limit is 40 MB.", 413)


@app.errorhandler(404)
def go_to_site(_error):
    return redirect(SITE_URL)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, threaded=True)
