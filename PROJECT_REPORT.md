# CAN-Guard Advanced: Hybrid and Explainable CAN-Bus Intrusion Detection with Simulated Safety Response

## Abstract

Modern autonomous and electric vehicles depend on the Controller Area Network
(CAN) for communication among electronic control units. CAN was designed for
reliability and timing, not sender authentication, so injected, replayed,
spoofed or high-rate frames can affect safety-related behavior. This project
implements a lightweight cyber-physical security testbed that classifies known
attacks with a Random Forest, detects novel behavior with an Isolation Forest,
explains alerts using deviations from a learned normal baseline, and maps the
result to a simulated safety-response policy. It is intentionally sized for an
Intel i3 laptop with 8 GB RAM and requires no vehicle or CAN hardware.

## Problem statement

Many student CAN-IDS projects stop after displaying a high classification
accuracy. They do not answer three important questions:

1. What happens when an attack was not present in supervised training?
2. Why was a frame or window declared suspicious?
3. What safe, proportionate action should follow an alert?

CAN-Guard addresses all three questions while preserving a strict boundary:
responses are recommendations in a simulator, not commands to a real vehicle.

## Objectives

1. Detect DoS, fuzzy, spoofing, replay and timing attacks in CAN traffic.
2. Flag out-of-distribution behavior that is not confidently recognized.
3. Keep inference practical on a low-specification laptop.
4. Produce human-readable reason codes and measurable latency.
5. Demonstrate a stateful response from monitoring to caution, degraded mode
   and a controlled safe-stop request.
6. Preserve alerts in a tamper-evident audit chain.

## System architecture

```mermaid
flowchart TD
    A["CAN stream or CSV"] --> B["23 temporal and payload features"]
    B --> C["Random Forest: known attacks"]
    B --> D["Isolation Forest: unknown behavior"]
    C --> E["Confidence and anomaly fusion"]
    D --> E
    E --> F["Explanation and severity"]
    F --> G["Simulated safety-response policy"]
    G --> H["Dashboard and hash-chained audit"]
```

## Research basis (2025–July 2026)

| Evidence | Reported contribution | Design decision in this project |
|---|---|---|
| [TinyCNNCANNet, IEEE Access (2026)](https://doi.org/10.1109/ACCESS.2026.3654521) | 13K-parameter CAN CNN; paper reports 0.04 MB size and 0.16–0.51 ms inference across four datasets. | Prioritize compact inference and report model size/latency. Do not claim on-vehicle validation. |
| [CANET-33K (2025)](https://doi.org/10.1109/ISC266238.2025.11293305) | Encodes 16-frame temporal/ID/DLC information; paper reports 99.73% accuracy after pruning and INT8 quantization. | Use short streaming history and temporal/identifier features without requiring a GPU CNN. |
| [Real-time Isolation Forest CAN IDS (2025)](https://doi.org/10.1109/SENNET64220.2025.11135991) | Unsupervised Isolation Forest, virtual `vcan0` attack injection and a live dashboard. | Add an unsupervised normality model and live simulation for adaptive/unknown behavior. |
| [Autoencoder CAN anomaly detection (2025)](https://doi.org/10.1109/EECSI67060.2025.11290550) | Statistical timing, payload entropy and frequency features; paper reports 99.67% detection and 0.27% false positives. | Include timing distribution, entropy, payload-change and frequency features. |
| [Hybrid SVM/LSTM anomaly detection (2025)](https://doi.org/10.1109/AICCSA66935.2025.11315364) | Combines temporal representation and conventional classification. | Fuse complementary known-attack and anomaly decisions, but choose lighter algorithms for this laptop. |
| [NAVDEF (2025)](https://doi.org/10.1109/SSITCON66133.2025.11342225) | Detection and mitigation framework using LSTM and sensor fusion on Car-Hacking data. | Treat detection as input to a separate safety-response policy and recommend redundant sensor checks. |

The cited performance figures are the papers' reported results, not results
independently reproduced by this project.

## Methodology

### 1. Data

The bundled generator creates independent sessions with normal frames and five
known attacks. Training and testing use different random seeds; the unknown
slow-drift scenario occurs only in the test stream. This prevents exact frames
from being shared across the split.

For final academic evaluation, replace or supplement the generator with a real
dataset such as Car-Hacking, CICIoV 2024, SynCAN 2025 or Multi-Fuzzer-CAN 2025.
Use capture/vehicle identity as the split group whenever metadata allows it.

### 2. Features

The detector uses 23 lightweight streaming features:

- global and per-ID inter-arrival time;
- global and per-ID message rate;
- recent CAN-ID share;
- payload mean, standard deviation, range and normalized entropy;
- per-ID payload delta and changed-byte count;
- recent payload repetition ratio;
- normalized CAN ID, DLC and eight data bytes.

State is reset between capture sessions to prevent temporal leakage.

### 3. Hybrid detection

The supervised Random Forest predicts known classes and a probability-like
confidence. The Isolation Forest is fitted only to normal training samples.
Compact per-CAN-ID normal profiles catch a value that may be plausible elsewhere
on the bus but abnormal for that identifier. Class-conditional profiles also
reject samples that sit far outside the predicted known-attack cluster. These
signals are fused to produce the Unknown label.

### 4. Explainability

For an alert, each feature is standardized against the normal-training mean and
standard deviation. The three largest deviations above 2.5 standard deviations
become reason codes. This is local and inexpensive, but it is not a causal
explanation.

### 5. Safety-response simulation

| Detection | Simulated action |
|---|---|
| DoS | Rate-limit and isolate the dominant CAN ID |
| Fuzzy | Filter invalid/rare frames and quarantine the source |
| Spoofing | Ignore the suspect frame and cross-check a redundant sensor |
| Replay | Reject stale sequence and request a fresh authenticated signal |
| Timing | Use conservative fallback control and degraded mode |
| Unknown | Quarantine, safe mode and human/operator review |

Hysteresis avoids immediate recovery after an alert. Four consecutive critical
alerts create a `SAFE_STOP_REQUESTED` state. A real implementation would require
an independently validated safety controller; the software does not actuate a
vehicle.

## Evaluation metrics

- Accuracy (reported but not used alone)
- Macro and per-class F1
- Per-class precision and recall
- False-positive rate on Normal traffic
- Unknown-attack recall
- Confusion matrix
- Mean batch inference latency per message
- Approximate serialized model size

## Claimed contribution

The contribution is an engineering synthesis suitable for a student project:
a lightweight closed loop from CAN traffic to hybrid detection, explanation,
risk-aware simulated response and verifiable logging. It is not a new
state-of-the-art neural architecture.

## Limitations

1. Synthetic traffic is simpler than an actual vehicle network, so its accuracy
   can be optimistic.
2. The label mapping in a third-party CSV may require manual correction.
3. Isolation Forest does not guarantee detection of every novel attack.
4. Feature-deviation explanations show correlation, not causality.
5. No real-time deadline, ECU memory limit or vehicle safety case is certified.
6. No message authentication is implemented; IDS is a compensating control,
   not a replacement for secure in-vehicle architecture.

## Suggested final-year demonstration

1. Run the GUI and show each known attack plus the unseen slow-drift attack.
2. Open the Evaluation tab and explain why macro F1 and false positives matter.
3. Show a spoofing alert and the redundant-sensor cross-check response.
4. Generate repeated DoS alerts and show `SAFE_STOP_REQUESTED`.
5. Verify the audit log from the CLI.
6. Repeat on a real public dataset and compare the result with the synthetic
   baseline.

## Viva questions to prepare

- Why is a random train/test split risky for sequential CAN traffic?
- Why combine supervised and one-class models?
- What is the difference between detection and mitigation?
- Why can 99% accuracy still be unsafe?
- What causes concept drift when the same IDS is moved to another vehicle?
- Why must a safe-stop action be validated outside the IDS?
