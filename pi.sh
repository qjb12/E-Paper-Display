#!/usr/bin/env bash
# Set up and control the photo frame on the Raspberry Pi.
set -euo pipefail

SSID="${HOTSPOT_SSID:-Photo Frame}"
HOST="frame.lan"
ADDRESS="10.42.0.1"
INTERFACE="wlan0"
CONNECTION="photo-frame-hotspot"
SERVICE="photo-frame"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  cat <<TEXT
usage: sudo ./pi.sh COMMAND
  install   install everything (needs internet); does not start the hotspot
  on        start the hotspot, now and at every boot (leaves the current Wi-Fi)
  off       stop the hotspot and go back to normal Wi-Fi
  status    show the hotspot and web server state
TEXT
}

fail() { echo "error: $*" >&2; exit 1; }

install_all() {
  local user="${SUDO_USER:-}" password="${HOTSPOT_PASSWORD:-}"
  [[ -n "$user" && "$user" != root ]] || fail "run this with sudo from your normal account"
  systemctl is-active --quiet NetworkManager ||
    fail "NetworkManager is not running. Use Raspberry Pi OS Bookworm or newer."

  if [[ -z "$password" ]]; then
    read -rp "Password for the '$SSID' Wi-Fi network (8-63 characters): " password
  fi
  (( ${#password} >= 8 && ${#password} <= 63 )) || fail "the password must be 8-63 characters"

  apt-get update
  apt-get install -y python3-flask python3-pil python3-numpy fonts-dejavu-core python3-gpiozero python3-lgpio \
    python3-spidev dnsmasq-base nftables
  raspi-config nonint do_spi 0  # 0 means enable

  # Answer every DNS lookup from a connected phone with this Pi's address.
  mkdir -p /etc/NetworkManager/dnsmasq-shared.d
  echo "address=/#/$ADDRESS" > /etc/NetworkManager/dnsmasq-shared.d/photo-frame.conf

  if nmcli -g NAME connection show | grep -Fxq "$CONNECTION"; then
    nmcli connection delete "$CONNECTION"
  fi
  nmcli connection add type wifi ifname "$INTERFACE" con-name "$CONNECTION" autoconnect no ssid "$SSID" \
    connection.autoconnect-priority 100 \
    802-11-wireless.mode ap 802-11-wireless.band bg 802-11-wireless.channel 6 \
    wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp \
    wifi-sec.group ccmp wifi-sec.pmf disable wifi-sec.psk "$password" \
    ipv4.method shared ipv4.addresses "$ADDRESS/24" ipv6.method disabled

  cat > "/etc/systemd/system/$SERVICE.service" <<UNIT
[Unit]
Description=E-paper photo frame

[Service]
User=$user
SupplementaryGroups=gpio spi
WorkingDirectory=$APP_DIR
Environment=PORT=80 SITE_URL=http://$HOST/
ExecStart=/usr/bin/python3 app.py
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload
  systemctl enable "$SERVICE"
  systemctl restart "$SERVICE"

  echo
  echo "Installed. Start the hotspot with: sudo ./pi.sh on"
}

hotspot_on() {
  # Saved first: starting the hotspot cuts off an SSH session over Wi-Fi.
  nmcli connection modify "$CONNECTION" connection.autoconnect yes
  echo "Starting '$SSID'. Join it and open http://$HOST or http://$ADDRESS"
  nmcli connection up "$CONNECTION"
}

hotspot_off() {
  nmcli connection modify "$CONNECTION" connection.autoconnect no
  nmcli connection down "$CONNECTION"
}

command="${1:-}"
case "$command" in
  install|on|off|status) ;;
  *) usage; exit 1 ;;
esac
(( EUID == 0 )) || fail "run this with sudo"

case "$command" in
  install) install_all ;;
  on) hotspot_on ;;
  off) hotspot_off ;;
  status)
    nmcli device status
    systemctl status "$SERVICE" --no-pager || true
    ;;
esac
