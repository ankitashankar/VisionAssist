# VisionAssist Frontend

Accessible React + TypeScript + Vite frontend for the VisionAssist Python computer-vision project.

## Run locally

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally http://localhost:5173).

## Current status

- Responsive React interface with warm terracotta/cream styling inspired by the supplied reference.
- Keyboard skip link, visible focus styles, large controls, semantic navigation, live announcement region, large-text/high-contrast/reduced-motion settings.
- Browser camera preview.
- Browser speech synthesis for the interface's spoken feedback.
- Demo Mode uses clearly labeled sample detections.
- Live YOLO detections are **not connected yet**. Turning Demo Mode off intentionally shows a backend-not-connected state rather than inventing results.

## Backend integration

Set `VITE_API_BASE_URL` to the FastAPI backend URL. The Python app currently exposes a local webcam loop rather than a browser API. A FastAPI/WebSocket bridge still needs to be added to stream browser camera frames or server-side camera detections to this UI.

Windows SAPI voice runs on the Python host; browser speech synthesis in this frontend is a separate browser-side voice fallback. This UI does not claim to control Windows SAPI.
