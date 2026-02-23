# QB Biomechanics Suite — User Guide 🏈🚀

Welcome to the Elite Biomechanics Suite. You have four main ways to interact with the system right now.

## 1. Quick Logic Verification (The "Engine Proof")

Run this to see the restored 3D engine, kinetic analysis, and automated coaching grades in action using synthetic high-fidelity data.

```bash
python demo_elite_logic.py
```

**Output**: A detailed terminal report showing Analysis Grade (A-F), 3D Angular Velocities, and Coaching Insights.

---

## 2. Production Pipeline (Real Video Processing)

Use this to process real human footage. Note: For optimal results, use side-view videos of real athletes (not stick figures).

```bash
python run_pipeline.py
```

**Inputs**: Edit the path in `run_pipeline.py` to point to any real `.mp4` video.
**Outputs**: Detailed logs showing MediaPipe extraction -> 3D Lifting -> Biometric Scoring.

---

## 3. Full Professional Stack (Web Dashboard)

Start the entire ecosystem (API, Redis, Database, Web Dashboard) using Docker.

```bash
docker-compose up --build
```

- **Web Dashboard**: [http://localhost:3000](http://localhost:3000)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 4. Native Android App (Elite Sideline)

Start the mobile development server to view the 'Elite Sideline' recording and analysis UI.

```bash
cd mobile
npm install
npm run start
```

**Note**: You can use the "Expo Go" app on your Android phone to scan the QR code and see the live app on your device.

---

## 🛠️ Calibration Tip

When recording real footage for Phase 8 3D Lifting:

- **Angle**: Direct side-view (perpendicular to the throw) is best.
- **Lighting**: Bright, high-contrast clothing improves keypoint accuracy.
- **Stance**: Ensure the full body (head to toe) is visible for accurate 3D normalization.

**Happy Coaching!** 🏈✨
