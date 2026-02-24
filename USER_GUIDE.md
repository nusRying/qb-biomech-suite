# ThrowSense Elite — User Guide 🏈🚀

Welcome to the **ThrowSense Elite** biomechanics ecosystem. This guide covers how to interact with the various platforms in the suite to capture, analyze, and track quarterback performance.

---

## 1. The Elite Sideline (Mobile App) 📱

The mobile app is your primary tool for on-field data collection.

### 🎥 Recording a Session

1.  **Manual Mode**: Press the record button to start/stop capture manually.
2.  **Auto-Pilot Mode**: Toggle the **AUTO** switch. The AI will automatically start recording when it detects a "Windup" and stop after the "Follow-through".
3.  **Real-time Alignment**: Use the neon guides to ensure the athlete is properly framed (side-view is recommended).

### 📊 Deep Analysis

- After a session is saved, navigate to the **Deep Analysis** tab.
- View your **Biomechanical Grade** (A-F) and key metrics.
- **Pro Drills**: Tap on any coaching recommendation to see a video tutorial and descriptive drill plan.

---

## 2. The Performance Dashboard (Web) 🖥️

The web dashboard is designed for high-fidelity review and longitudinal tracking.

### 🌐 Launching the Stack

Run the entire ecosystem using Docker:

```bash
docker-compose up --build
```

- **Dashboard URL**: [http://localhost:3000](http://localhost:3000)

### ⚛️ Interaction Guide

1.  **3D Elite Viewer**: Select a session from the history sidebar. Use your mouse to rotate (Orbit), zoom, and pan the 3D skeleton.
2.  **Torque Heatmaps**: Toggle between **Anatomy** and **Torque** modes. Torque mode color-codes limbs from blue (neutral) to red (peak intensity).
3.  **Frame Scrubbing**: Use the timeline slider to analyze the motion frame-by-frame.

---

## 3. The Biomechanics Engine (Python) ⚙️

For developers and data scientists who want to run the engine directly.

### 🧪 Logic Verification

Run the high-fidelity synthetic demo to see the engine's diagnostic capabilities:

```bash
python demo_elite_logic.py
```

### 🎬 Real Pipeline Processing

Process a local video file (edit the path in `run_pipeline.py`):

```bash
python run_pipeline.py
```

---

## 🛠️ Capture & Accuracy Tips

To ensure research-grade results:

- **Perspective**: Position the camera 10-15 feet away, direct side-view.
- **Visibility**: Ensure the full body (head-to-toe) is in the frame.
- **Clothing**: High-contrast athletic wear improves keypoint detection accuracy.

**Happy Coaching!** 🏈✨
