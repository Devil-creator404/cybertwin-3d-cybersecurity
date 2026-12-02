# CyberTwin-Shield X: Novelty and Research Gap

## Proposed research title

**CyberTwin-Shield X: A Trust-Aware Counterfactual Digital Twin with
Explainable Hybrid Intrusion Diagnosis and Safety-Barrier Control for
Autonomous Electric Vehicles**

## Defensible novelty

The individual ingredients in this project are established research ideas.
The defensible contribution is their integration into one lightweight,
closed-loop cyber-physical testbed:

1. a live physical vehicle simulation and an attack-free counterfactual twin;
2. Random-Forest known-attack classification and Isolation-Forest novelty
   detection;
3. adaptive trust for speed, steering, brake, GPS, LiDAR, and BMS channels;
4. cyberattack-versus-physical-fault discrimination using network and physical
   evidence;
5. human-readable evidence ranking;
6. automatic channel quarantine and trust recovery; and
7. a control-barrier-inspired safety shield that constrains speed and lane
   deviation.

This is a stronger thesis claim than saying that a new classifier alone has
been invented. A literature search cannot prove that no similar system exists,
so the project should be described as a **novel integrated architecture and
experimental study**, not as the world's first digital-twin IDS.

## Literature gap

| Existing direction | Representative work | Main strength | Gap addressed here |
| --- | --- | --- | --- |
| Automotive IDS | CANGuard, 2025 | CAN anomaly detection and compromised-node identification | Connect detection to physical motion, trusted fallback, and safety constraints |
| Efficient explainable IDS | KD-XVAE, 2024; DeepSecDrive, 2023 | Lightweight inference and interpretable features | Explain a closed-loop vehicle response rather than only a traffic label |
| Secure digital twin | Brodo et al., 2025 | Feedback-driven digital-twin monitoring and behavioural profiling | Run an attack-free counterfactual vehicle beside the disturbed vehicle |
| Safety under sensor attacks | Tan et al., 2024 | Set-valued estimation and CBF/QP safety filtering | Demonstrate a lightweight lane/obstacle safety envelope in an interactive EV twin |
| Trust-aware secure control | Ahmad et al., 2024 | Trust-aware robust event-triggered CBFs for CAVs | Apply per-sensor trust inside one vehicle and couple it to self-healing isolation |
| Physical-invariant defence | SAVIOR, 2020 | Sensor validation using physical invariants | Combine invariants with supervised and novelty ML evidence |

## Implemented research questions

- **RQ1:** Does counterfactual twin divergence expose attacks earlier or more
  clearly than CAN-message classification alone?
- **RQ2:** Can network-timing evidence separate a single physical sensor fault
  from a cyberattack that creates a similar signal residual?
- **RQ3:** Does trust-weighted channel isolation reduce unsafe lane deviation
  and stopping distance after detection?
- **RQ4:** Does the safety shield maintain a positive safety margin when the
  classifier is delayed, uncertain, or wrong?
- **RQ5:** What detection, diagnosis, and recovery latency can be achieved on a
  low-specification laptop?

## Adaptive sensor trust

For sensor \(i\), residual \(r_{i,k}\), normal tolerance \(b_i\), and
sensitivity \(\sigma_i\), instantaneous evidence trust is:

\[
\widetilde{T}_{i,k}
=
\exp\left(
-\frac{\max(0,r_{i,k}-b_i)}{\sigma_i}
\right).
\]

Trust is updated asymmetrically so that suspicious channels lose trust quickly
and recover slowly:

\[
T_{i,k+1}
=
T_{i,k}
+
\left(1-e^{-\kappa_i\Delta t}\right)
\left(\widetilde{T}_{i,k}-T_{i,k}\right),
\]

where \(\kappa_i=4.2\) while trust is falling and \(\kappa_i=0.7\) during
recovery.

## Attack-versus-fault diagnosis

The network-evidence score is:

\[
N_k
=
\max\left[
\operatorname{clip}\left(\frac{z_{\mathrm{rate}}-0.45}{2.2}\right),
\operatorname{clip}\left(\frac{\rho_{\mathrm{repeat}}-0.08}{0.55}\right),
\operatorname{clip}\left(\frac{L_{\mathrm{bus}}-0.40}{0.50}\right)
\right].
\]

After anomaly detection:

\[
\mathrm{diagnosis}=
\begin{cases}
\mathrm{PHYSICAL\_FAULT},
&N_k<0.28\ \land\
\#\{i:T_{i,k}<0.48\}\leq1,\\
\mathrm{CYBER\_ATTACK},&\text{otherwise}.
\end{cases}
\]

The two supplied fault cases preserve normal message timing, whereas cyber
scenarios alter message rate, repetition, bus load, or several channels.

## Counterfactual twin

The trusted twin follows the selected driving profile using uncompromised
model estimates. A compact trajectory-divergence measure is:

\[
D_k=
\sqrt{
(y_k-y_k^\star)^2+
\left[0.18(v_k-v_k^\star)\right]^2
},
\]

where \((y_k,v_k)\) is the disturbed vehicle state and
\((y_k^\star,v_k^\star)\) is the attack-free twin state. The factor \(0.18\)
converts speed disagreement into a visual longitudinal-equivalent distance.

## Safety-barrier shield

The lateral and obstacle margins are:

\[
h_{\mathrm{lane}}=2.7-|y|,
\qquad
h_{\mathrm{obs}}=
d-\left(3+\frac{v^2}{2a_b}\right),
\qquad a_b=5.8~\mathrm{m/s^2}.
\]

The displayed safety margin is:

\[
h_{\min}=\min(h_{\mathrm{lane}},h_{\mathrm{obs}}).
\]

The obstacle barrier limits the commanded speed:

\[
v_{\mathrm{barrier}}
=
\sqrt{2a_b\max(0,d-3)}.
\]

When predicted lateral motion approaches the lane boundary, the shield adds a
bounded steering correction. This browser implementation is
control-barrier-inspired; a thesis claiming formal guarantees should formulate
and solve the complete quadratic program and prove forward invariance.

## Evaluation plan

Run every scenario with self-healing and the safety shield in all four
on/off combinations. Record:

- detection latency, diagnosis latency, and recovery latency;
- known-attack macro-F1 and unknown-attack AUROC;
- attack-versus-fault precision, recall, and confusion matrix;
- maximum lane deviation;
- minimum obstacle safety margin;
- distance and time required for safe stop;
- false-positive interventions per hour;
- browser frame rate and detector execution time.

Use at least three data sources:

1. the deterministic synthetic digital-twin stream;
2. a public CAN intrusion dataset such as HCRL Car-Hacking or CICIoV2024; and
3. a hardware-in-the-loop or scaled-vehicle stream if laboratory equipment is
   available.

## Current software verification

The deterministic interaction smoke test exercised all seven cyberattacks and
both physical-fault scenarios. Every cyber scenario was diagnosed as
`CYBER_ATTACK`; both fault scenarios were diagnosed as `PHYSICAL_FAULT`; and
each scenario reached its expected degraded, limp, or safe-stop state.

In a 12-second steering-injection comparison with self-healing disabled, the
maximum simulated lane deviation was \(2.27\,\mathrm{m}\) with the safety
shield and \(6.20\,\mathrm{m}\) without it. This verifies the implemented
software behaviour only; it is not a real-vehicle safety result.

## Core sources

- Brodo, Scalora, and Henkler, “Towards a Digital Twin Framework for Secure and
  Efficient Cyber-Physical Transportation Systems,” 2025.
  DOI: `10.1145/3735948.3736156`.
- Tan, Ong, Tabuada, and Ames, “Safety of Linear Systems under Severe Sensor
  Attacks,” 2024. [arXiv](https://arxiv.org/abs/2409.08413).
- Ahmad et al., “Secure Control of Connected and Automated Vehicles Using
  Trust-Aware Robust Event-Triggered Control Barrier Functions,” VehicleSec
  2024. DOI: `10.14722/vehiclesec.2024.23037`.
- Yagiz et al., “Transforming In-Vehicle Network Intrusion Detection:
  VAE-based Knowledge Distillation Meets Explainable AI,” 2024.
  DOI: `10.1145/3690134.3694819`.
- Quinonez et al., “SAVIOR: Securing Autonomous Vehicles with Robust Physical
  Invariants,” USENIX Security 2020.
