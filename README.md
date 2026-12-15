# Photo Frame

A Raspberry Pi with a Waveshare 7.5" V2 e-paper screen. The Pi runs its own
Wi-Fi hotspot; join it on a phone, pick or add a photo, and the frame shows it.

## Set up the Pi

Needs Raspberry Pi OS Bookworm or newer, and internet for the install step.

1. From this folder on your computer, copy the project over:

       rsync -av --exclude e-Paper --exclude prepare --exclude current.txt --exclude preview.png ./ pi@<pi-address>:photo-frame/

2. On the Pi, install it. You'll be asked to choose the Wi-Fi password:

       cd ~/photo-frame
       sudo ./pi.sh install

3. Check the screen works:

       python3 display.py photos/kiss.bmp

4. Start the hotspot:

       sudo ./pi.sh on

   **This takes the Pi off your home Wi-Fi, so an SSH session over Wi-Fi will
   drop.** The hotspot also starts at every boot from now on.

## Use it

1. Join the **Photo Frame** Wi-Fi network on a phone.
2. The photo page should pop up. If it doesn't, open <http://frame.lan>
   or <http://10.42.0.1>. Type the `http://`.
3. Tap a photo to show it, or tap **Add a photo** to send one from the phone.
   The pop-up page on some phones can't choose files. If so, open the address
   above in Safari or Chrome.
4. If the phone warns that there is no internet, choose to stay connected.

## Get back into the Pi

Join the hotspot from a computer, then:

    ssh pi@10.42.0.1
    cd ~/photo-frame
    sudo ./pi.sh off      # back to home Wi-Fi

`sudo ./pi.sh status` shows the state of the hotspot and web server.
Server logs: `journalctl -u photo-frame`.

## Change things

- **Photos:** the page lists every `.bmp` in `photos/` (480x800). Photos added
  from a phone are saved there as `upload-1.bmp`, `upload-2.bmp` and so on. To
  remove one, delete its file.
- **Many photos at once:** on a computer, put them in `prepare/originals/`, run
  `python3 prepare_photos.py`, and copy the results you want from
  `prepare/processed/` to `photos/`. Text for these comes from
  `prepare/captions.json`: the footer goes on every photo, captions go by
  filename, and both are optional.
- **Network name or password:** rerun the install with internet, for example
  `sudo HOTSPOT_SSID="New name" ./pi.sh install`, then `sudo ./pi.sh on`.
- **Picture is upside down:** set `UPSIDE_DOWN = True` in `display.py`.

## Try it without a Pi

    pip install -r requirements.txt
    EPAPER_PREVIEW=1 python3 app.py

Open <http://localhost:5000>. Chosen photos are written to `preview.png`.
If port 5000 is taken, add `PORT=5079` (or any free port) before `python3`.

`waveshare_epd/` is the screen driver, copied unchanged from
<https://github.com/waveshare/e-Paper>.
