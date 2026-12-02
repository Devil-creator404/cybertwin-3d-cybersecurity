# CyberTwin-3D Research Papers and Concept Mapping

## Important clarification

CyberTwin-3D is an independently implemented educational prototype. Its
architecture synthesizes ideas reported across the papers below; it is not a
copy of any single paper, dataset, model, or source-code repository. The
browser model is trained on the project's own deterministic synthetic feature
generator.

Publisher PDFs have not been copied into this package. Official article,
DOI, and legally available open-PDF links are provided instead.

## Closest papers

| Research source | What the paper contributes | Where the idea appears in CyberTwin-3D | Access |
| --- | --- | --- | --- |
| Oladimeji et al., **CANGuard: An Enhanced Approach to the Detection of Anomalies in CAN-Enabled Vehicles**, 2025 | Simulated multi-node CAN system, ML attack detection, and originating-node identification | CAN attack classes, tree-based known-attack classifier, compromised-channel identification | [Article](https://www.mdpi.com/1424-8220/25/1/278) · [Open PDF](https://www.mdpi.com/1424-8220/25/1/278/pdf) · DOI: `10.3390/s25010278` |
| Kirubhagaran et al., **Real-Time Intrusion Detection System for Automotive CAN Bus Using Machine Learning and Virtual Simulation**, 2025 | Isolation Forest, virtual CAN simulation, live attack injection, and dashboard-based monitoring | Isolation-Forest novelty score, virtual attack injector, live telemetry display | [IEEE record](https://ieeexplore.ieee.org/document/11135991/) · DOI: `10.1109/SENNET64220.2025.11135991` |
| Sakhai et al., **Cyberattack Resilience of Autonomous Vehicle Sensor Systems: Evaluating RGB vs. Dynamic Vision Sensors in CARLA**, 2025 | Camera, LiDAR, GPS, DoS, steering-bias attacks, anomaly detection, and graceful degradation in a driving simulator | 3D sensor field, GPS/LiDAR/steering attacks, threat visualization, degraded operation | [Article](https://www.mdpi.com/2076-3417/15/13/7493) · [Open PDF](https://www.mdpi.com/2076-3417/15/13/7493/pdf) · DOI: `10.3390/app15137493` |
| Dang et al., **SDN-Based False Data Detection With Its Mitigation and Machine Learning Robustness for In-Vehicle Networks**, 2025 | False-data injection against brake ECUs, LSTM detection, adversarial testing, and mitigation by redirecting malicious traffic | Brake-DoS scenario, malicious-channel isolation, detection-to-mitigation workflow | [arXiv](https://arxiv.org/abs/2506.06556) · [Open PDF](https://arxiv.org/pdf/2506.06556) |
| Huisman et al., **Hybrid Control as a Proxy for Detection and Mitigation of Sensor Attacks in Cooperative Driving**, 2025 | Redundant sensor/controller realizations, majority voting, compromised-sensor identification, and switching to a healthy controller | Cross-sensor residuals, trusted fallback selection, degraded mode, safe-stop state changes | [arXiv](https://arxiv.org/abs/2504.05958) · [Open PDF](https://arxiv.org/pdf/2504.05958) |
| Ghosh and Roy, **Secure Estimation of Battery Voltage Under Sensor Attacks: A Self-Learning Koopman Approach**, 2025 | Secure reconstruction of attacked EV battery voltage measurements | BMS false-data scenario, estimated SoC/voltage fallback, traction-power limiting | [arXiv](https://arxiv.org/abs/2504.10639) · [Open PDF](https://arxiv.org/pdf/2504.10639) · related DOI: `10.1109/CCTA53793.2025.11151527` |
| Ghosh and Roy, **Transfer Learning Assisted XGBoost for Adaptable Cyberattack Detection in Battery Packs**, 2025 | Voltage prediction and residual-based detection of sensor-swapping and replay attacks in battery packs | Battery residual feature and BMS false-data detection concept | [arXiv](https://arxiv.org/abs/2504.10658) · [Open PDF](https://arxiv.org/pdf/2504.10658) · related DOI: `10.1016/j.ifacol.2025.12.356` |
| Brodo, Scalora, and Henkler, **Towards a Digital Twin Framework for Secure and Efficient Cyber-Physical Transportation Systems**, 2025 | Digital-twin feedback, behavioural profiling, anomaly detection, and feedback-driven mitigation | Overall digital-twin security loop joining cyber monitoring to physical vehicle behaviour | [ACM record](https://dl.acm.org/doi/10.1145/3735948.3736156) · DOI: `10.1145/3735948.3736156` |
| Zhang et al., **A Vehicle-in-the-Loop Simulator with AI-Powered Digital Twins for Testing Automated Driving Controllers**, 2025 | Scaled vehicles, AI-powered digital twins, controller testing, and formal safety benchmarks | 3D vehicle testbed and closed-loop visual validation concept | [arXiv](https://arxiv.org/abs/2507.02313) · [Open PDF](https://arxiv.org/pdf/2507.02313) |
| Le et al., **Lightweight CNN-Based Intrusion Detection for CAN Bus Networks**, 2026 | Tiny 13K-parameter CNN and evaluation on multiple recent CAN datasets | Design requirement that detection remain lightweight enough for constrained hardware | [IEEE open PDF](https://ieeexplore.ieee.org/iel8/6287639/11323511/11355494.pdf) · DOI: `10.1109/ACCESS.2026.3654521` |
| Tan et al., **Safety of Linear Systems under Severe Sensor Attacks**, 2024 | Set-valued state estimation and a quadratic-program control-barrier safety filter | Lane/obstacle safety margin and control-barrier-inspired shield | [arXiv](https://arxiv.org/abs/2409.08413) · [Open PDF](https://arxiv.org/pdf/2409.08413) |
| Ahmad et al., **Secure Control of Connected and Automated Vehicles Using Trust-Aware Robust Event-Triggered Control Barrier Functions**, 2024 | Behaviour-based trust metrics and robust CBF control under V2X attacks | Adaptive trust concept and safety constraints that remain separate from attack classification | [Paper](https://arxiv.org/abs/2401.02306) · DOI: `10.14722/vehiclesec.2024.23037` |
| Yagiz et al., **Transforming In-Vehicle Network Intrusion Detection: VAE-based Knowledge Distillation Meets Explainable AI**, 2024 | Lightweight anomaly detection and feature-level explanations | Requirement for a resource-efficient detector with human-readable evidence | [ACM record](https://dl.acm.org/doi/10.1145/3690134.3694819) · DOI: `10.1145/3690134.3694819` |

## Closely related validation papers

| Research source | Relevance | Access |
| --- | --- | --- |
| Lyons, Boldrer, and Ferranti, **Distributed Attack-Resilient Platooning Against False Data Injection**; original 2024 preprint, substantially revised in 2025 | Kalman observer, switching from CACC to safe ACC, isolating a compromised vehicle, and experiments on scaled car-like robots | [arXiv](https://arxiv.org/abs/2411.04789) · [Open PDF](https://arxiv.org/pdf/2411.04789) |
| Wang et al., **Detection and Isolation of Sensor Attacks for Autonomous Vehicles: Framework, Algorithms, and Validation**, 2022 | EKF residuals, CUSUM detection, sensor redundancy, and source isolation on real vehicle data | [IEEE record](https://ieeexplore.ieee.org/document/9430762/) · DOI: `10.1109/TITS.2021.3077015` |
| Kang and Shen, **Detection and Mitigation of Sensor and CAN Bus Attacks in Vehicle Anti-Lock Braking Systems**, 2022 | State-space prediction, sensor/CAN attack detection, and reconstruction of correct ABS states | [ACM record](https://dl.acm.org/doi/10.1145/3495534) · DOI: `10.1145/3495534` |
| Kirdi et al., **CARACAS: Vehicular Architecture for Detailed CAN Attacks Simulation**, 2024 | Battery-electric vehicle model, CAN attack injection, torque-control scenarios, and synthetic dataset generation | [arXiv](https://arxiv.org/abs/2406.07125) · [Open PDF](https://arxiv.org/pdf/2406.07125) |

## Recommended reading order

1. Read **CANGuard** for the CAN/ML problem definition.
2. Read the **real-time virtual CAN IDS** paper for the Isolation Forest and
   dashboard workflow.
3. Read the **CARLA sensor resilience** paper for 3D attacks and graceful
   degradation.
4. Read **FDDMS** and **Hybrid Control** for mitigation and safe response.
5. Read the two **battery-security** papers for the electrical/EV part.
6. Read the **digital-twin** and **vehicle-in-the-loop** papers for the 3D
   testbed justification.
7. Read **Safety under Severe Sensor Attacks** and the **trust-aware CBF** paper
   for the safety-shield and sensor-trust layer.
8. Read **KD-XVAE** for efficient explainable intrusion detection.
9. Use **TinyCNNCANNet** when discussing lightweight embedded deployment.

## Citation files

- `references/paper_sources.bib` is ready for BibTeX/LaTeX.
- `references/paper_citation_example.tex` shows how to cite the papers.
