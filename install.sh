#!/usr/bin/env bash
# Bird camera installer. Run this ON the Raspberry Pi, as the normal user:
#
#   curl -fsSL https://raw.githubusercontent.com/YOUR-GITHUB-USER/birdcam/main/install.sh | bash
#
# Running it again later updates everything to the newest version and keeps
# your settings and bird photos.
set -euo pipefail

# Everything is inside main() so bash reads the whole script before running any
# of it. That matters when it is piped in with curl | bash.
main() {

REPO_URL="${BIRDCAM_REPO:-https://github.com/YOUR-GITHUB-USER/birdcam.git}"
BRANCH="${BIRDCAM_BRANCH:-main}"
APP_DIR="$HOME/birdcam"
DATA_DIR="$HOME/birdcam-data"
MODEL_DIR="$DATA_DIR/models"
MODEL_BASE="https://raw.githubusercontent.com/google-coral/test_data/master"

say()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33m!!  %s\033[0m\n' "$*"; }
die()  { printf '\n\033[1;31mXX  %s\033[0m\n' "$*"; exit 1; }

[ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not with sudo."
[ "$(uname -m)" = "aarch64" ] || die "This needs the 64-bit version of Raspberry Pi OS. Re-flash the SD card and pick 'Raspberry Pi OS Lite (64-bit)'."

say "Step 1 of 6: Installing system software (this is the slow part, 5 to 15 minutes)"
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  git curl python3-venv python3-picamera2 python3-opencv python3-flask \
  python3-yaml python3-numpy python3-waitress rpicam-apps-lite

say "Step 2 of 6: Downloading the bird camera program"
if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" fetch --depth 1 origin "$BRANCH"
  git -C "$APP_DIR" reset --hard "origin/$BRANCH"
else
  git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$APP_DIR"
fi

say "Step 3 of 6: Installing the AI engine"
python3 -m venv --system-site-packages "$APP_DIR/.venv"
# Keep the system's numpy so the camera library and the AI engine agree.
NUMPY_VER="$(python3 -c 'import numpy; print(numpy.__version__)')"
echo "numpy==$NUMPY_VER" > "$APP_DIR/.venv/constraints.txt"
"$APP_DIR/.venv/bin/pip" install --quiet --upgrade pip
"$APP_DIR/.venv/bin/pip" install --quiet -r "$APP_DIR/requirements.txt" -c "$APP_DIR/.venv/constraints.txt"

say "Step 4 of 6: Downloading the bird models"
mkdir -p "$MODEL_DIR"
while read -r sum file; do
  if ! echo "$sum  $MODEL_DIR/$file" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL -o "$MODEL_DIR/$file" "$MODEL_BASE/$file"
    echo "$sum  $MODEL_DIR/$file" | sha256sum -c --status || die "Download of $file was damaged. Check the internet connection and run the installer again."
  fi
done < "$APP_DIR/models.sha256"

say "Step 5 of 6: Checking the camera"
if rpicam-hello --list-cameras 2>&1 | grep -qi "ov5647\|imx\|available cameras"; then
  rpicam-hello --list-cameras 2>&1 | sed -n '1,4p'
else
  warn "No camera found. Unplug the power, re-seat both ends of the ribbon cable (see the instructions), then run this installer again."
fi

say "Step 6 of 6: Setting up the bird camera to start automatically"
BIRDCAM_DATA="$DATA_DIR" "$APP_DIR/.venv/bin/python" - <<PY
import sys
sys.path.insert(0, "$APP_DIR")
from birdcam import config
cfg = config.ensure_exists()
cfg["general"]["base_url"] = "http://$(hostname).local"
config.save(cfg)
PY
sed -e "s|@USER@|$USER|g" -e "s|@APP@|$APP_DIR|g" -e "s|@DATA@|$DATA_DIR|g" \
  "$APP_DIR/systemd/birdcam.service" | sudo tee /etc/systemd/system/birdcam.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable birdcam >/dev/null 2>&1
sudo systemctl restart birdcam

TOPIC="$(grep -m1 'ntfy_topic:' "$DATA_DIR/config.yaml" | awk '{print $2}')"
sleep 5
if systemctl is-active --quiet birdcam; then
  say "All done!"
  cat <<EOF

  Open this address in Safari on your Mac or iPhone (on your home Wi-Fi):

      http://$(hostname).local

  Your ntfy topic name (subscribe to this in the ntfy app):

      $TOPIC

EOF
else
  warn "The bird camera did not start. These lines from its log may say why:"
  sudo journalctl -u birdcam -n 25 --no-pager
fi
}

main "$@"
