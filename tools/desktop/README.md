# Desktop launcher (macOS)

A one-click Desktop launcher for the Threat-Level-Midnight Range tracker, with a
bright-cyan King chess-piece icon.

## Install

From the repo on your Mac:

```sh
cd ~/Desktop/threat-level-midnight-range
git pull
bash tools/desktop/install-shortcut.sh
```

This builds `Threat-Level-Midnight Range.app` on your Desktop. Double-click it to
open the tracker in your default browser. The app is built locally, so Gatekeeper
does not block it.

## Files

- `icon.svg` / `icon.png` — the King icon (navy app tile, bright-cyan King).
- `install-shortcut.sh` — builds the `.icns` and the `.app` and places it on the Desktop.

Re-run the installer any time to refresh the launcher or its icon.
