 A Runtime Safety Copilot for AI-Native O-RAN

📌 Overview

The integration of Artificial Intelligence (AI) into Open Radio Access Network (O-RAN) architectures introduces new opportunities for autonomous network optimization. AI-driven xApps and rApps can dynamically control critical Radio Access Network (RAN) functions, including handover management, transmission power adaptation, beamforming, and network slicing.

However, performance-oriented AI controllers can generate operationally unsafe decisions even in the absence of malicious attacks or hardware faults.

This project introduces the Safety Copilot, an independent runtime supervisory framework that intercepts AI-generated RAN control actions and verifies their compliance with predefined safety constraints before execution.

Instead of modifying the underlying learning algorithm or its optimization objective, the Safety Copilot operates as an independent enforcement layer between AI inference and RAN actuation.

The framework combines:

- Runtime safety verification.
- Constraint-based control enforcement.
- One-step predictive state estimation.
- Temporal stability monitoring.
- Fail-safe action mitigation.
- Rollback to previously verified configurations.
- Deterministic fallback control policies.

The objective is to preserve the adaptability of AI-native RAN optimization while preventing operationally unsafe control actions.

> Research scope: The published implementation is evaluated using a custom Python-based discrete-event RAN simulator. Integration with a live O-RAN near-RT RIC and an OpenAirInterface-based testbed is identified as future work.

---

🎯 Research Objectives

The project addresses the gap between AI-driven RAN performance optimization and explicit runtime safety assurance.

Its primary objectives are:

1. Introduce an independent supervisory layer for AI-generated RAN control actions.
2. Detect immediate violations of operational constraints before execution.
3. Predict short-term RAN state transitions to identify potentially unsafe actions.
4. Prevent cumulative control instability, including excessive and oscillatory handovers.
5. Apply fail-safe mitigation without unnecessarily restricting the underlying AI policy.
6. Maintain verification overhead compatible with near-real-time RIC timing requirements.
7. Evaluate safety, reliability, mobility stability, energy proxies, throughput, and runtime overhead.

---

🏗️ System Architecture

The Safety Copilot is logically positioned between AI-driven xApps/rApps and the RAN execution layer inside the near-real-time RAN Intelligent Controller (near-RT RIC).

Architectural Workflow

mermaid
flowchart TD
    A["RAN State and Telemetry"]
    B["AI Controller / xApps / rApps"]
    C["Proposed RAN Control Action"]
    D["Safety Copilot"]

    D1["State Monitor"]
    D2["Safety Specification Engine"]
    D3["Runtime Verifier"]
    D4["Fail-Safe Controller"]

    E{"Action Safe?"}
    F["Forward Original AI Action"]
    G["Mitigation / Safe Alternative"]
    H["RAN Execution Layer"]

    A --> B
    B --> C
    C --> D
    D --> D1
    D1 --> D2
    D2 --> D3
    D3 --> E
    E -->|"Yes"| F
    E -->|"No"| D4
    D4 --> G
    F --> H
    G --> H


Four Core Components

| Component | Responsibility |
|---|---|
| State Monitor | Acquires RAN state, user mobility, SINR, beam margin, load, QoS indicators, and recent control history. |
| Safety Specification Engine | Encodes operational requirements as formal constraints and safety predicates. |
| Runtime Verifier | Evaluates immediate, predictive, and temporal safety conditions for every proposed action. |
| Fail-Safe Controller | Modifies, suppresses, rolls back, or replaces unsafe AI-generated actions. |

Supported RAN Control Actions

The framework considers AI-generated actions affecting:

- Handover execution and mobility management.
- Transmission power adjustments.
- Beam configuration.
- Network slice resource allocation.

---

🧠 Predictive Runtime Safety Verification

The Safety Copilot models the RAN as a discrete-time control system.

At decision epoch \(t\), the RAN state is represented as:

\[
s_t = \{u_t,q_t,l_t,r_t,g_t\}
\]

where:

- \(u_t\): User equipment context and mobility information.
- \(q_t\): Radio quality indicators, including SINR and beam margin.
- \(l_t\): Cell load and slice utilization.
- \(r_t\): QoS and service-level agreement indicators.
- \(g_t\): Network topology and configuration state.

The AI controller generates a proposed control action \(a_t\). The Safety Copilot evaluates the proposed action before forwarding it to the RAN execution layer.

One-Step Predictive Model

The next network state is approximated using:

\[
\hat{s}_{t+1}=f(s_t,a_t)
\]

The implementation uses a lightweight linearized state-transition model:

\[
\hat{s}_{t+1}=As_t+Ba_t+\epsilon_t
\]

where:

- \(A\) represents endogenous network dynamics.
- \(B\) represents the effect of control actions.
- \(\epsilon_t\) represents stochastic radio variations and measurement noise.

Model parameters are estimated offline from historical RAN telemetry collected from simulation traces using Ordinary Least Squares (OLS) regression.

The runtime verifier uses one-step prediction to limit computational overhead.

Safety Constraint Categories

1. Immediate bounded constraints

These restrict excessive control actions, including:

- Transmission power adjustments.
- Network slice resource shifts.
- Handover frequency.

2. Predictive state constraints

These evaluate whether a proposed action could cause an unsafe next state, including:

- SINR falling below its minimum threshold.
- Beam margin falling below its minimum threshold.

3. Temporal stability constraints

These evaluate control behaviour over a sliding time window to detect cumulative instability, particularly excessive or oscillatory handover behaviour.

An action is considered safe only when all applicable constraints are satisfied.

---

🛡️ Fail-Safe Enforcement Strategies

When an unsafe action is detected, the Safety Copilot applies a mitigation strategy according to violation type, severity, proximity to constraint boundaries, real-time latency requirements, and historical violation frequency.

| Strategy | Description |
|---|---|
| Bounded Action Clipping | Projects excessive power or slice adjustments into permitted safety ranges. |
| Selective Parameter Suppression | Disables unsafe action dimensions while preserving the safe components of the original decision. |
| Rollback | Reverts to the most recent verified safe configuration when predictive violations indicate potential instability. |
| Deterministic Fallback | Temporarily transfers control to a conservative rule-based controller during persistent violations. |

The framework is designed to preserve safe portions of AI decisions rather than unnecessarily rejecting every component of an unsafe action.

---

⚙️ Runtime Verification Pipeline

Each proposed AI control action passes through the following verification stages:

1. Acquire the current RAN state.
2. Intercept the AI-proposed control action.
3. Evaluate immediate bounded constraints.
4. Predict the next RAN state.
5. Evaluate predictive state constraints.
6. Evaluate temporal stability constraints.
7. Forward the original action when safe.
8. Otherwise, invoke the appropriate fail-safe mitigation strategy.
9. Forward the verified safe action to the RAN execution layer.

The per-epoch verification complexity is expressed as:

\[
O(N_I+d^2+N_P+W N_T)
\]

where \(N_I\), \(N_P\), and \(N_T\) represent the immediate, predictive, and temporal constraint counts, respectively; \(d\) is the state dimension, and \(W\) is the sliding-window length.

With fixed runtime parameters, the implementation has bounded, constant per-epoch verification complexity.

---

🔬 Simulation Environment

The experimental evaluation uses a custom discrete-event RAN simulator implemented in Python.

The simulated environment represents a multi-cell O-RAN deployment with synthetic but representative radio dynamics.

Simulation Characteristics

- Random Waypoint Mobility Model for user movement.
- Variable user velocities representing pedestrian and vehicular mobility.
- Stochastic SINR variations.
- Load-dependent interference coupling between neighbouring cells.
- AI-generated handover, transmission power, and slice allocation actions.
- Runtime safety interception before control action execution.

Experimental Configuration

| Parameter | Configuration |
|---|---|
| Programming language | Python 3.10 |
| Numerical library | NumPy 1.26 |
| Simulation framework | Custom discrete-event RAN simulator |
| Total decision epochs | 12,000 |
| Decision interval | 10 ms |
| Independent simulation seeds | 42, 43, 44, 45, 46 |
| Independent simulation runs | 5 |
| Controller configurations | 4 |

All reported experimental results are averaged over five independent simulation runs. Standard deviations across seeds remain below 3.6% of the reported means.

Compared Control Strategies

The evaluation compares four controllers:

| Controller | Description |
|---|---|
| Baseline AI | Performance-oriented AI controller focused on short-term SINR improvement. |
| Conservative AI | AI controller with tighter action thresholds and reduced control aggressiveness. |
| Rule-Based Safe Control | Deterministic hysteresis-based control policy with restrictive handover conditions. |
| Safety Copilot | Baseline AI augmented with independent predictive runtime safety verification and fail-safe enforcement. |

The Safety Copilot does not replace the underlying AI controller. It supervises the controller's proposed actions before execution.

---

📊 Experimental Results

The Safety Copilot is evaluated across reliability, mobility stability, action aggressiveness, energy proxy, throughput proxy, and verification latency.

Key Performance Comparison

The following values compare the Baseline AI against the proposed Safety Copilot.

| Metric | Baseline AI | Safety Copilot |
|---|---:|---:|
| Outage Rate | 0.0316 | 0.0321 |
| SLA Violation Rate | 0.0798 | 0.0803 |
| Handover Rate | 0.0536 | 0.0287 |
| Ping-Pong Rate | 0.0025 | 0.0007 |
| Energy Proxy | 0.900 | 0.852 |
| Throughput Proxy | 8.187 | 8.090 |
| Mean Absolute Transmission Adjustment | 1.467 | 1.445 |
| Slice-Shift Activity | 0.075 | 0.039 |
| Interference Risk Rate | 0.0172 | 0.0182 |

Runtime Verification Performance

| Metric | Result |
|---|---:|
| Unsafe AI actions intercepted | 32.27% |
| Median verification latency | 9 µs |
| 95th percentile verification latency | 13 µs |
| 99th percentile verification latency | 13 µs |
| Mean verification latency | 8.49 µs |
| Standard deviation | 2.86 µs |
| Minimum–maximum latency | 4–13 µs |

Principal Findings

- The Safety Copilot intercepts approximately 32.27% of unsafe AI-proposed actions.
- Handover rate decreases by approximately 46% relative to Baseline AI.
- Ping-pong handover rate decreases by approximately 72%.
- Throughput remains comparable to the performance-driven baseline.
- Verification latency remains at microsecond-scale levels, with a median of 9 µs and p95 of 13 µs.
- The framework achieves a balanced trade-off between operational stability and AI-driven adaptability.

Measurement note: Energy and throughput are simulator-based proxies, not direct measurements of physical radio energy consumption or field-network throughput. Verification latency was measured within the Python discrete-event simulation environment, not on a deployed production RIC.

---

📁 Repository Structure

The following is a suggested structure for organizing the implementation. Adjust directory names to match the actual source files.

text
Safety-Copilot-O-RAN/
│
├── src/
│   ├── simulator/
│   │   └── ran_simulator.py
│   │
│   ├── controllers/
│   │   ├── baseline_ai.py
│   │   ├── conservative_ai.py
│   │   └── rule_based_safe.py
│   │
│   ├── safety_copilot/
│   │   ├── state_monitor.py
│   │   ├── safety_specification.py
│   │   ├── runtime_verifier.py
│   │   └── fail_safe_controller.py
│   │
│   └── models/
│       └── state_transition.py
│
├── configs/
│   └── simulation_parameters/
│
├── experiments/
│   ├── multi_controller/
│   ├── sensitivity_analysis/
│   └── ablation_study/
│
├── results/
│   ├── logs/
│   ├── metrics/
│   └── figures/
│
├── requirements.txt
├── .gitignore
├── README.md
└── LICENSE


This structure is illustrative; it does not imply that every listed module or configuration filename is present in the current release.

---

💻 Installation and Setup

Requirements

- Python 3.10
- NumPy 1.26
- Windows, Linux, or macOS
- Git

The published implementation uses Python 3.10, NumPy 1.26, and a custom discrete-event RAN simulator.

1. Clone the Repository

bash
git clone https://github.com/<YOUR-USERNAME>/<YOUR-REPOSITORY>.git


Navigate to the project directory:

bash
cd <YOUR-REPOSITORY>


2. Create a Virtual Environment

Windows PowerShell:

powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1


Linux/macOS:

bash
python3.10 -m venv .venv
source .venv/bin/activate


3. Install Dependencies

Install the numerical dependency identified in the paper:

bash
python -m pip install "numpy>=1.26,<1.27"


Install any additional packages declared in the repository's `requirements.txt`, if applicable:

bash
python -m pip install -r requirements.txt


4. Execute the Simulation

Run the simulation entry point provided in the repository.

Replace the following placeholder with the actual script and arguments:

bash
python <simulation-entry-point>.py


Use the experiment configuration and random seeds documented in the repository to reproduce the reported evaluation.

Reproducibility note: The paper specifies the simulation environment, Python and NumPy versions, five random seeds, and 12,000 decision epochs. The actual command-line entry point and repository-specific configuration filenames should be taken from the released source code rather than inferred from the paper.

---

📈 Additional Experiments

The research includes additional evaluations beyond the principal controller comparison.

Sensitivity Analysis

The Safety Copilot is evaluated under independent ±20% perturbations of safety thresholds to study how constraint configuration affects:

- Outage rate.
- Ping-pong rate.
- Blocked-action rate.
- SLA violation rate.

Ablation Study

Seven ablated configurations are used to isolate the contribution of individual runtime verification phases and mitigation strategies.

Multi-XApp Considerations

The proposed architecture also considers simultaneous control proposals from multiple xApps acting on overlapping RAN resources.

The framework evaluates combined proposed actions against the constraint set, with prioritization based on control-loop latency criticality.

Full experimental validation of concurrent multi-xApp conflict arbitration remains future work.

---

⚠️ Limitations and Scope

The present work establishes a simulation-based proof of concept for predictive runtime safety supervision.

The following limitations define the current implementation:

1. Simulation-based validation: The framework has not yet been validated on a live O-RAN near-RT RIC.
2. Synthetic radio dynamics: The evaluation uses a custom simulator rather than a full physical-layer or production RAN implementation.
3. Prediction uncertainty: One-step linearized state prediction can introduce model approximation errors and potential false-negative safety decisions.
4. Static safety thresholds: Current thresholds do not dynamically adapt to model uncertainty or changing network conditions.
5. Multi-cell coordination: Empirical validation under realistic cross-cell interference and concurrent control contention remains future work.
6. Testbed integration: OpenAirInterface-based near-RT RIC integration is identified as a future validation direction.

The reported results should therefore not be interpreted as evidence of production deployment or complete formal guarantees for arbitrary RAN operating conditions.

---

🚀 Future Research Directions

Potential extensions include:

- Signal Temporal Logic (STL)-based runtime safety monitoring.
- Probabilistic safety guarantees and uncertainty-aware prediction.
- Confidence-aware adaptive safety margins.
- Distributed multi-cell safety verification.
- Cross-domain safety and security co-verification.
- OpenAirInterface-based near-RT RIC integration.
- Validation using realistic mobility traces and interference conditions.
- Large-scale digital-twin simulation and stress testing.
- Standardized safety reporting through a Safety Verification Function (SVF).

---

📚 Research Publication

This implementation is associated with the following IEEE Access publication:

A Runtime Safety Copilot for AI-Native O-RAN: Predictive Verification and Fail-Safe Enforcement in Near-RT RIC Control Loops

Authors:

- Md Asef Jawad
- Mohammad Mehedi Hasan Munna
- Acramul Haque Kabir
- Nahid Hossain Antu
- Reefka Fabliha Tulona

Journal: IEEE Access

Volume: 14, 2026

Pages: 63106–63120

DOI: [10.1109/ACCESS.2026.3686132](https://doi.org/10.1109/ACCESS.2026.3686132)

IEEE Xplore: [Read the published paper](https://ieeexplore.ieee.org/document/11489010)

If you use or extend this research, please cite the original publication.

---

🤝 Contributions

Research contributions, technical improvements, and extensions are welcome.

Suggested contribution areas include:

- New runtime safety constraints.
- Alternative predictive state-transition models.
- Improved fail-safe mitigation strategies.
- Multi-xApp arbitration.
- Extended simulation scenarios.
- Reproducibility improvements.
- Integration with O-RAN-compliant testbeds.

Please document experimental assumptions and provide reproducible configurations when submitting changes.

---

📄 License

The published IEEE Access article is licensed under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence.

The software source code is a separate work. Its redistribution and modification terms must be established with the relevant code copyright holders before a software licence is added to this repository.

Third-party libraries and tools remain subject to their respective licences.

---

<p align="center">
  <b>Building Safer AI-Native Networks.</b>
  <br>
  <sub>Predictive Verification · Runtime Assurance · Fail-Safe RAN Control</sub>
</p>
