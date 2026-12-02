# CyberTwin-Shield X Technical Report

## Purpose

CyberTwin-Shield X is a safe laboratory demonstrator for studying how manipulated
in-vehicle messages can change the behaviour of an autonomous electric
vehicle. It combines a moving 3D digital twin, synthetic sensor and CAN
telemetry, attack injection, hybrid detection, sensor isolation, and a
closed-loop safety response. Its advanced layer adds a counterfactual trusted
twin, adaptive per-sensor trust, fault-versus-attack diagnosis, explainable
evidence ranking, and a control-barrier-inspired safety shield.

No code in the simulator connects to a real vehicle or transmits real CAN
commands.

## System pipeline

1. The digital twin generates true vehicle state: speed, lateral position,
   yaw, obstacle distance, and battery state of charge.
2. The virtual CAN layer publishes noisy sensor values.
3. An attack scenario changes one or more transmitted values.
4. Ten streaming residual features are calculated.
5. A 36-tree Random Forest classifies known attacks.
6. A 28-tree Isolation Forest checks whether the feature vector differs from
   normal behaviour.
7. The response state machine selects normal, degraded, limp, isolation, or
   safe-stop behaviour.
8. Adaptive trust identifies the least reliable sensor and distinguishes a
   single physical fault from network-correlated cyber evidence.
9. A trusted counterfactual twin predicts attack-free motion.
10. The safety shield bounds the speed and lane command.
11. The 3D vehicle responds to the resulting closed-loop control commands.

## Counterfactual digital twin

The trusted twin evolves under the selected profile and uncompromised model
estimates. The displayed divergence is:

\[
D_k=
\sqrt{(y_k-y_k^\star)^2+
\left[0.18(v_k-v_k^\star)\right]^2}.
\]

The wireframe vehicle is the trusted counterfactual state; separation from the
solid vehicle visualizes the physical consequence of a disturbance or safety
intervention.

## Adaptive sensor trust and diagnosis

For sensor \(i\):

\[
\widetilde T_{i,k}
=
\exp\left(
-\frac{\max(0,r_{i,k}-b_i)}{\sigma_i}
\right),
\]

\[
T_{i,k+1}
=
T_{i,k}+
\left(1-e^{-\kappa_i\Delta t}\right)
\left(\widetilde T_{i,k}-T_{i,k}\right).
\]

Trust falls with \(\kappa_i=4.2\) and recovers with \(\kappa_i=0.7\).
A detected disturbance is diagnosed as a physical fault when network timing
remains normal and no more than one sensor has trust below \(0.48\).
Otherwise it is diagnosed as a cyberattack.

## Safety-barrier shield

\[
h_{\mathrm{lane}}=2.7-|y|,
\qquad
h_{\mathrm{obs}}=
d-\left(3+\frac{v^2}{2(5.8)}\right).
\]

\[
v_{\mathrm{barrier}}
=
\sqrt{2(5.8)\max(0,d-3)}.
\]

The controller limits the target speed using \(v_{\mathrm{barrier}}\) and adds
a bounded corrective steering command when the predicted lateral position
approaches the lane boundary. This is a lightweight demonstration, not a
formal vehicle safety certification.

## Features

For measured signal \(z_k\), predicted value \(\hat z_k\), and residual
\(r_k\):

\[
r_k = |z_k-\hat z_k|.
\]

The browser detector uses:

\[
\mathbf{x}_k =
\begin{bmatrix}
r_v &
r_\delta &
r_b &
r_{\mathrm{GPS}} &
r_{\mathrm{LiDAR}} &
r_{\mathrm{SoC}} &
z_{\mathrm{rate}} &
\rho_{\mathrm{repeat}} &
L_{\mathrm{bus}} &
s_{\mathrm{cross}}
\end{bmatrix}^{T}.
\]

Here \(r_v\) is the speed disagreement, \(r_\delta\) is the steering
disagreement, \(r_b\) is brake-message loss, and
\(s_{\mathrm{cross}}\) aggregates cross-sensor disagreement.

## Random Forest

Each decision tree returns a class probability vector \(p_t(c|\mathbf{x})\).
The ensemble probability is:

\[
\hat p(c|\mathbf{x}) =
\frac{1}{T}\sum_{t=1}^{T}p_t(c|\mathbf{x}),
\qquad
\hat c = \arg\max_c \hat p(c|\mathbf{x}),
\]

with \(T=36\).

## Isolation Forest

The anomaly score is calculated from the mean path length:

\[
s(\mathbf{x},n)=2^{-\frac{E[h(\mathbf{x})]}{c(n)}},
\]

where:

\[
c(n)=2H(n-1)-\frac{2(n-1)}{n}.
\]

The embedded model uses 28 isolation trees trained only on normal synthetic
digital-twin features.

## Vehicle dynamics

The longitudinal model is intentionally lightweight:

\[
\dot v =
a_{\max}u_{\mathrm{throttle}}
-b_{\max}u_{\mathrm{brake}}\eta_b
-k_d v,
\]

where \(\eta_b\) becomes very small during a simulated brake denial-of-service
attack until the redundant braking response is selected.

The lateral demonstration uses:

\[
\dot\psi = \delta(k_0+k_vv),
\qquad
\dot y = v\sin(\psi),
\]

where injected steering or spoofed GPS data can increase lane deviation.

## State machine

The interface separates the driver-selected operating profile from the
automatically resolved cyber-safety state.

### Driving profiles

- `AUTONOMOUS`: 48 km/h target with full lane-centering assistance.
- `ECO`: 35 km/h target with gentler throttle and steering response.
- `SPORT`: 65 km/h target with faster throttle and steering response.
- `MANUAL_ASSIST`: 42 km/h target with reduced lane-centering assistance.
- `PARK`: zero traction request with a simulated brake hold.

The profile target \(v_p\) is bounded by the active safety limit:

\[
v_{\mathrm{cmd}} =
\begin{cases}
0, & q=\mathrm{SAFE\_STOP},\\
\min(v_p,25), & q=\mathrm{DEGRADED},\\
\min(v_p,18), & q=\mathrm{LIMP\_MODE},\\
v_p, & \text{otherwise}.
\end{cases}
\]

Thus, a cyber-safety response always has priority over Eco, Sport, Manual
Assist, or Autonomous operation.

### Cyber-safety states

- `NORMAL`: all channels are trusted.
- `COMPROMISED`: attack is active but temporal evidence is incomplete.
- `ALERT_ONLY`: attack is detected while automatic mitigation is disabled.
- `ISOLATING`: the system is selecting a trusted fallback.
- `DEGRADED`: affected sensor is isolated and speed is limited.
- `LIMP_MODE`: battery data is rejected and traction power is limited.
- `SAFE_STOP`: critical steering, braking, coordinated, or unknown attack.
- `RECOVERY`: sensor channels are revalidated after attack removal.

## Included attack scenarios

- Speed spoofing
- Steering command injection
- Brake ECU denial of service
- GPS spoofing
- LiDAR phantom obstacle
- Battery-management false-data injection
- Coordinated multi-sensor attack
- Wheel-speed physical sensor fault
- LiDAR degradation physical fault

## Evaluation boundary

The bundled classifier was evaluated on a separately held-out synthetic feature
set. The included metrics demonstrate software consistency, not safety on a
real vehicle. A thesis evaluation should additionally use a public CAN dataset
and, if available, a hardware-in-the-loop or vehicle-in-the-loop testbed.
