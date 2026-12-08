# VisionAssist Desktop (Windows)

Keyboard-first assistive object-recognition prototype using Tkinter, OpenCV, YOLO11n and offline speech.

## Install (Python 3.10–3.12)
Open PowerShell in this folder:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```
First launch downloads `yolo11n.pt`; keep it in this folder for later offline use. CPU inference is selected explicitly.

## Keys
Space pause/resume; R repeat; S summarise; F find (Left/Right, Enter, Esc); M mute; H help; Q quit.

## Included in this first build
Live webcam + YOLO11n, confidence filtering, left/centre/right position, approximate near/far based on box size, cooldown per object-position, person/vehicle priority, threaded replaceable speech queue, high-contrast large-text Tkinter screen and optional directional beeps.

Settings defaults are in config.py and are saved to settings.json when the app closes. Advanced sliders and settings controls are the next UI pass.

## Manual checks
1. Install and launch; verify camera-ready speech.
2. Show a person, bottle, chair and vehicle; verify boxes and spoken positions.
3. Keep an object visible; confirm cooldown prevents rapid repetition.
4. Pause/resume with Space.
5. Test R, S, H, F selection, M and Q.
6. Disconnect/reconnect the webcam.
7. Test in dim lighting for the low-light warning.
8. Enable beeps in settings.json and verify left/centre/right tones.

## Safety
This is an experimental awareness aid, not a mobility aid. It does not measure real distance or guarantee detection and must not replace a white cane, guide dog or mobility training. Near/far is only a rough estimate from apparent bounding-box size.
