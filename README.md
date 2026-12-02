# CyberTwin-Shield X

Trust-aware counterfactual 3D digital twin and cyber-resilient safety
laboratory for autonomous electric vehicles.

## 3D version start karna

Windows par:

1. `run_3d_windows.bat` double-click karein.
2. Browser automatically open hoga.
3. **Driving profile** se Autonomous, Eco, Sport, Manual Assist, ya Park
   select karein.
4. Disturbance scenario select karke **Start scenario** press karein.
5. **Self-healing response** aur **Safety-barrier shield** on/off karke unsafe
   behaviour, fault diagnosis, aur safety response compare karein.

Python command:

```bat
python serve_3d.py
```

Program browser mein `http://127.0.0.1:8765/` par open hota hai. Internet,
GPU, CARLA, game engine, ya CAN hardware required nahi; Three.js engine project
ke andar included hai.

### 3D simulator mein kya included hai?

- Moving low-poly autonomous EV, road, lane markers, buildings, wheels, camera
  field and LiDAR scan.
- Five selectable driving profiles: Autonomous, Eco, Sport, Manual Assist, and
  Park. Cyber-safety state in profiles se separate display hoti hai.
- Attack-free counterfactual twin disturbed vehicle ke expected safe behaviour
  ko parallel simulate karta hai.
- Speed, steering, brake, GPS, LiDAR, aur BMS ke adaptive trust scores.
- Cyberattack aur physical sensor fault ke darmiyan network-aware diagnosis.
- Control-barrier-inspired lane aur obstacle safety shield.
- Explainable top-evidence ranking aur self-healing channel quarantine.
- Speed spoofing, steering injection, brake DoS, GPS spoofing, LiDAR phantom,
  BMS false-data injection, coordinated attacks, wheel-speed fault, aur LiDAR
  degradation.
- Browser mein embedded 36-tree Random Forest and 28-tree Isolation Forest.
- Live actual-versus-CAN speed, lane error, reported SoC, bus load, RF
  confidence, anomaly score, and threat score.
- Sensor isolation, wheel/IMU fallback, degraded mode, limp mode, and controlled
  safe-stop state machine.
- Self-healing response ya safety shield off karke unsafe physical effect aur
  protection contribution compare ki ja sakti hai.

Detailed equations aur architecture
[`CYBERTWIN_3D_REPORT.md`](CYBERTWIN_3D_REPORT.md) mein hain.

Research gap, defensible novelty, hypotheses, aur evaluation matrix
[`NOVELTY_AND_RESEARCH_GAP.md`](NOVELTY_AND_RESEARCH_GAP.md) mein hain.

Research papers, official/open-PDF links, aur har paper se liye gaye concept
ki exact mapping [`PAPER_REFERENCES.md`](PAPER_REFERENCES.md) mein hai.
LaTeX ke liye ready BibTeX database
[`references/paper_sources.bib`](references/paper_sources.bib) bhi included hai.

## Original CAN-Guard desktop laboratory

Research-oriented CAN-bus cyberattack detection and simulated safety response
for autonomous/electric vehicles.

## Seedha jawab: kya laptop par chalega?

Haan. Yeh version aap ke Intel i3-6100U, 8 GB RAM aur Intel HD 520 laptop ko
madde nazar rakh kar banaya gaya hai.

- GPU, CARLA, real car, Arduino, Raspberry Pi ya CAN hardware **required nahi**.
- Python, scikit-learn aur Tkinter use hotay hain.
- Synthetic testbed lightweight hai; real CSV bhi load ki ja sakti hai.
- SSD par project/virtual environment rakhna behtar hai, lekin HDD bhi chalega.

## Is version mein kya advanced hai?

- Six known classes: Normal, DoS, Fuzzy, Spoofing, Replay, Timing.
- Unknown/novel behavior detection using an Isolation Forest trained only on
  normal traffic plus compact per-ID and per-class novelty profiles.
- 23 streaming features covering message timing, CAN-ID frequency, payload
  entropy, change rate and repetition.
- Explainable alerts: har alert ke saath top abnormal features.
- Safety-response state machine: monitor, caution, degraded mode and simulated
  controlled safe-stop request.
- Tamper-evident SHA-256 hash-chained audit log.
- Honest evaluation on a separately generated stream with a different seed.
- Real-dataset CSV adapter.
- GUI dashboard, CLI, saved model, confusion matrix and feature-importance plot.

> Safety boundary: response actions are simulations. Code kisi real vehicle ko
> brake, steering ya CAN commands nahi bhejta.

## Windows setup

Sab se asaan tareeqa:

1. Python 3.10 ya 3.11 install karein. Installation ke waqt **Add Python to
   PATH** select karein.
2. `setup_windows.bat` double-click karein.
3. Setup ke baad `run_windows.bat` double-click karein.

Manual commands:

```bat
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

GUI pehli dafa background mein model train karegi. “Model ready” ke baad
simulation start karein.

## Command-line demo

```bat
python run_cli.py demo --messages 500 --delay 0.02
```

Sirf train/evaluate:

```bat
python run_cli.py evaluate
```

Hash-chained audit verify karein:

```bat
python run_cli.py verify-audit --file artifacts\audit_log.jsonl
```

## Real CAN CSV use karna

Supported input:

- CAN ID: `can_id`, `id`, `arbitration_id` or `identifier`
- Time: `timestamp` or `time` (optional)
- Payload: `d0`…`d7`, or one `data`/`payload` hex column
- Label: `label`, `attack`, `class` or `category`
- DLC: `dlc` or `length` (optional)
- Session/capture ID is optional; without it, contiguous chunks are used.

Run:

```bat
python run_cli.py --output artifacts_real real-csv --csv path\to\dataset.csv
```

The adapter maps common labels to Normal, DoS, Fuzzy, Spoofing, Replay, Timing
and Unknown. Always inspect this mapping before reporting academic results.

## Outputs

The `artifacts` directory is created at runtime:

- `evaluation.json`
- `confusion_matrix.png`
- `feature_importance.png`
- `hybrid_can_detector.joblib`
- `audit_log.jsonl` or `live_audit.jsonl`

Only load the `.joblib` model you created yourself; pickle/joblib files from
untrusted sources can execute code when loaded.

## Tests

```bat
python -m unittest discover -s tests -v
```

## Academic honesty

The bundled data is intentionally synthetic so the full project runs without
downloads. Its results demonstrate the pipeline, not real-vehicle safety.
For a final thesis/project claim, repeat the evaluation on at least one public
real dataset and keep vehicle/capture sessions separated between training and
testing. See [PROJECT_REPORT.md](PROJECT_REPORT.md) for methodology, research
alignment and limitations.
