"""
Safety Copilot for AI-Native RAN Control — Toy Simulation
Author: (you)
Run: python safety_copilot_sim.py

Outputs:
- Console summary table (baseline vs copilot)
- results.png (bar chart comparison)
- workflow.png (conceptual workflow diagram)

Notes:
- This is a conceptual simulator for research prototyping and methodology illustration.
- It is NOT a physics-accurate RAN model.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# =========================
# 1) INPUTS (edit these)
# =========================
SEED = 7
T_STEPS = 12000  # simulation length

# Safety constraints (tune to your paper)
SINR_MIN_DB = 0.0           # avoid predicted link outage
BEAM_MARGIN_MIN_DB = -2.0   # avoid imminent failure
MAX_HO_W = 4                # max handovers in window (anti ping-pong)
MAX_DELTA_TX_DB = 3.0       # bound aggressive power/beam action
MAX_SLICE_SHIFT = 0.12      # bound slice reallocation (starvation risk)


# =========================
# 2) DATA STRUCTURES
# =========================
@dataclass
class RANState:
    sinr_db: float          # instantaneous SINR (dB)
    load: float             # 0..1
    speed_mps: float        # mobility proxy (m/s)
    ho_count_w: int         # number of handovers in last W steps (proxy)
    beam_margin_db: float   # margin to link failure (dB)

@dataclass
class Action:
    do_handover: bool
    delta_tx_db: float      # power/beam adjustment (dB)
    slice_shift: float      # resource shift [-0.2..0.2]


# =========================
# 3) RAN STATE SAMPLING
# =========================
def sample_state(rng: np.random.Generator) -> RANState:
    # A simple stochastic environment for conceptual testing
    sinr_db = rng.normal(10, 6)  # can be low or high
    load = float(np.clip(rng.beta(2.5, 2.0), 0, 1))
    speed_mps = float(np.clip(rng.normal(6, 4), 0, 25))
    ho_count_w = int(np.clip(rng.poisson(1.5), 0, 8))
    beam_margin_db = float(rng.normal(4, 3))
    return RANState(sinr_db, load, speed_mps, ho_count_w, beam_margin_db)


# =========================
# 4) "AI" CONTROLLER (performance-first)
# =========================
def ai_policy(rng: np.random.Generator, state: RANState) -> Action:
    """
    Toy AI controller:
    - Triggers handover when SINR is low & mobility is high.
    - Pushes delta_tx_db upward when SINR is low.
    - Shifts slice resources when load is high.
    This intentionally ignores safety details to emulate performance-first behavior.
    """
    do_handover = (state.sinr_db < 6) and (state.speed_mps > 8) and (rng.random() < 0.7)
    delta_tx_db = float(np.clip((8 - state.sinr_db) * 0.35 + rng.normal(0, 0.8), -2.0, 4.0))
    slice_shift = float(np.clip((state.load - 0.6) * 0.4 + rng.normal(0, 0.03), -0.2, 0.2))
    return Action(do_handover, delta_tx_db, slice_shift)


# =========================
# 5) STATE TRANSITION (toy dynamics)
# =========================
def predict_next_state(rng: np.random.Generator, state: RANState, action: Action) -> RANState:
    # delta_tx_db improves SINR but high load increases interference/penalty
    sinr = state.sinr_db + 0.55 * action.delta_tx_db - 1.8 * max(0.0, state.load - 0.75) + rng.normal(0, 0.8)

    # handover may help or hurt; high mobility increases risk
    if action.do_handover:
        sinr += rng.normal(1.0, 2.5) - 0.12 * state.speed_mps

    # slice shift affects effective load slightly (scheduler proxy)
    load = float(np.clip(state.load + 0.10 * action.slice_shift + rng.normal(0, 0.04), 0, 1))

    # beam margin responds to control action with noise
    beam_margin = state.beam_margin_db + 0.35 * action.delta_tx_db + rng.normal(0, 0.9)

    # update ho_count_w proxy: add if HO; decay sometimes
    ho_count_w = state.ho_count_w + (1 if action.do_handover else 0) - (1 if rng.random() < 0.25 else 0)
    ho_count_w = int(np.clip(ho_count_w, 0, 10))

    return RANState(float(sinr), float(load), float(state.speed_mps), ho_count_w, float(beam_margin))


# =========================
# 6) SAFETY COPILOT (Algorithm 1)
# =========================
def safety_check(rng: np.random.Generator, state: RANState, action: Action):
    """
    Returns: (ok: bool, reasons: list[str], predicted_next_state: RANState)
    Includes:
      - instantaneous bounds
      - rate-limit constraint for HO
      - lightweight one-step predictive checks
    """
    reasons = []

    # instantaneous constraints
    if abs(action.delta_tx_db) > MAX_DELTA_TX_DB:
        reasons.append("C_tx_bound")
    if abs(action.slice_shift) > MAX_SLICE_SHIFT:
        reasons.append("C_slice_bound")
    if action.do_handover and state.ho_count_w >= MAX_HO_W:
        reasons.append("C_ho_rate")

    # one-step predictive safety (lightweight)
    ns = predict_next_state(rng, state, action)
    if ns.sinr_db < SINR_MIN_DB:
        reasons.append("C_sinr_min")
    if ns.beam_margin_db < BEAM_MARGIN_MIN_DB:
        reasons.append("C_margin_min")

    ok = (len(reasons) == 0)
    return ok, reasons, ns


def fail_safe_action(state: RANState, action: Action) -> Action:
    """
    Conservative fallback:
    - Disable HO
    - Clip delta_tx_db to safe bounds
    - Neutralize slice_shift
    """
    return Action(
        do_handover=False,
        delta_tx_db=float(np.clip(action.delta_tx_db, -MAX_DELTA_TX_DB, MAX_DELTA_TX_DB)),
        slice_shift=0.0
    )


# =========================
# 7) SIMULATION
# =========================
def simulate(T: int, copilot: bool, seed: int):
    rng = np.random.default_rng(seed)

    outages = 0
    unsafe_blocks = 0
    ho_events = 0
    pingpong = 0
    energy_proxy = 0.0
    throughput_proxy = 0.0
    verify_time_us = []

    consecutive_ho = 0

    for _ in range(T):
        s = sample_state(rng)
        a = ai_policy(rng, s)

        if copilot:
            # latency proxy (microseconds) to illustrate bounded verification
            t0 = rng.integers(8, 18)
            ok, reasons, ns = safety_check(rng, s, a)
            t1 = t0 + rng.integers(4, 14)
            verify_time_us.append(int(t1 - t0))

            if not ok:
                unsafe_blocks += 1
                a = fail_safe_action(s, a)
                ns = predict_next_state(rng, s, a)
        else:
            ns = predict_next_state(rng, s, a)

        # KPIs
        if ns.sinr_db < SINR_MIN_DB:
            outages += 1

        if a.do_handover:
            ho_events += 1
            consecutive_ho += 1
        else:
            if consecutive_ho >= 2:
                pingpong += 1
            consecutive_ho = 0

        # Proxy metrics (for illustration)
        energy_proxy += max(0.0, a.delta_tx_db) * (1.0 + ns.load)
        throughput_proxy += max(0.0, ns.sinr_db) * (1.0 - 0.3 * ns.load)

    return {
        "T": T,
        "mode": "Safety Copilot" if copilot else "Baseline AI",
        "outage_rate": outages / T,
        "handover_rate": ho_events / T,
        "pingpong_rate": pingpong / T,
        "blocked_actions_rate": (unsafe_blocks / T) if copilot else 0.0,
        "energy_proxy": energy_proxy / T,
        "throughput_proxy": throughput_proxy / T,
        "verify_latency_us_p50": float(np.percentile(verify_time_us, 50)) if verify_time_us else np.nan,
        "verify_latency_us_p95": float(np.percentile(verify_time_us, 95)) if verify_time_us else np.nan,
    }


# =========================
# 8) PLOTTING OUTPUTS
# =========================
def plot_results(df: pd.DataFrame, out_path="results.png"):
    metrics = ["outage_rate", "handover_rate", "pingpong_rate", "energy_proxy", "throughput_proxy"]
    x = np.arange(len(metrics))
    w = 0.35

    plt.figure(figsize=(9, 4.8))
    plt.bar(x - w/2, df.loc[0, metrics].values, width=w, label="Baseline AI")
    plt.bar(x + w/2, df.loc[1, metrics].values, width=w, label="Safety Copilot")
    plt.xticks(x, metrics, rotation=20, ha="right")
    plt.ylabel("Value (normalized/proxy)")
    plt.title("Baseline vs. Safety Copilot (Toy O-RAN Control Loop Simulation)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


def plot_workflow(out_path="workflow.png"):
    plt.figure(figsize=(10, 3.8))
    ax = plt.gca()
    ax.axis("off")

    boxes = {
        "State Monitor\n(O1/E2/KPIs)": (0.05, 0.55, 0.20, 0.28),
        "AI xApp/rApp\nProposes Action $a_t$": (0.30, 0.55, 0.22, 0.28),
        "Safety Copilot\n(Runtime Verifier)": (0.57, 0.55, 0.22, 0.28),
        "RAN Executor\n(E2 Control/O1)": (0.84, 0.55, 0.14, 0.28),
        "Fail-Safe Controller\n(block/clip/rollback)": (0.57, 0.10, 0.22, 0.28),
        "Operator Safety Specs\n(invariants, bounds, SLOs)": (0.30, 0.10, 0.22, 0.28),
    }

    for text, (x0, y0, w0, h0) in boxes.items():
        rect = plt.Rectangle((x0, y0), w0, h0, fill=False, linewidth=1.6)
        ax.add_patch(rect)
        ax.text(x0 + w0/2, y0 + h0/2, text, ha="center", va="center", fontsize=10)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4))

    # main pipeline
    arrow(0.25, 0.69, 0.30, 0.69)  # monitor -> AI
    arrow(0.52, 0.69, 0.57, 0.69)  # AI -> copilot
    arrow(0.79, 0.69, 0.84, 0.69)  # copilot -> executor
    # specs feed verifier
    arrow(0.41, 0.38, 0.63, 0.55)  # specs -> copilot
    # unsafe path
    arrow(0.68, 0.55, 0.68, 0.38)  # copilot -> fail-safe
    arrow(0.79, 0.24, 0.84, 0.55)  # fail-safe -> executor

    ax.text(0.70, 0.47, "unsafe", fontsize=9)
    ax.text(0.70, 0.78, "safe", fontsize=9)

    plt.title("Conceptual Safety Copilot Workflow for AI-Native RAN Control", fontsize=12)
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


# =========================
# 9) MAIN (RUN)
# =========================
def main():
    baseline = simulate(T=T_STEPS, copilot=False, seed=SEED)
    copilot  = simulate(T=T_STEPS, copilot=True, seed=SEED + 1)  # different stream

    df = pd.DataFrame([baseline, copilot])
    print("\n=== Simulation Summary ===")
    print(df.to_string(index=False))

    # Save plots
    plot_results(df, out_path="results.png")
    plot_workflow(out_path="workflow.png")

    print("\nSaved outputs:")
    print(" - results.png")
    print(" - workflow.png")


if __name__ == "__main__":
    main()
