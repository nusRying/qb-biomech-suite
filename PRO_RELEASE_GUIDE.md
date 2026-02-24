# ThrowSense Elite v14.0 — Developer Integration Guide 🏆🚀

## 🌟 Overview

This guide outlines the professional deployment and inter-platform synergy between the **Elite Sideline (Mobile)** and **Ecosystem Dashboard (Cloud)**.

---

## 🏗️ Backend Setup (Cloud)

Ensure the FastAPI service is running with the new sync endpoints.

```bash
# Start the engine
uvicorn main:app --host 0.0.0.0 --port 8000
```

- **Sync Entry**: `POST /sync`
- **Session Feed**: `GET /sessions`

---

## 📱 Mobile Activation (Elite Sideline)

1. **API Linkage**: Update `API_BASE_URL` in `utils/syncEngine.ts` with your server IP if not using the emulator.
2. **Auto-Pilot Mode**: Enable the **AUTO** toggle in the recording screen.
3. **Drill Curriculum**: Ensure the `constants/drills.ts` is populated with your team's custom media assets.

---

## ⚛️ Dashboard Management

1. **Heatmap Mode**: Use the **Anatomy/Torque** toggle to diagnostic peak joint stress.
2. **Unified Feed**: The history sidebar automatically polls for new field sessions every 5 seconds.
3. **Playback Ops**: Use spacebar (simulated) or UI controls to scrub through 3D motion frames.

---

## 🛠️ Maintenance & Scaling

- **Torque Calibration**: Intensity thresholds for the 3D heatmap can be tuned in `SkeletalViewer.js`.
- **Sync Retries**: The `SyncEngine` uses a non-blocking background strategy. Failed bridges will be retried on the next session capture.

🏆 **Release Version: 14.0.0-PRO**
✨ **Status: FIELD READY**
