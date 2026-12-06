import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from dataclasses import dataclass

# =========================
# INPUT PARAMETERS
# =========================
SEED = 7
T_STEPS = 12000

# Safety Copilot constraints
SINR_MIN_DB = 0.0
BEAM_MARGIN_MIN_DB = -2.0
MAX_HO_W = 4
MAX_DELTA_TX_DB = 3.0
MAX_SLICE_SHIFT = 0.12

# Extra analysis thresholds
THR_SLA_MIN = 2.0
HIGH_LOAD = 0.75
HIGH_TX = 2.5

# =========================
# DATA STRUCTURES
# =========================
@dataclass
class RANState:
    sinr_db: float
    load: float
    speed_mps: float
    ho_count_w: int
    beam_margin_db: float

@dataclass
class Action:
    do_handover: bool
    delta_tx_db: float
    slice_shift: float

# =========================
# ENVIRONMENT
# =========================
def sample_state(rng):
    return RANState(
        sinr_db=rng.normal(10, 6),
        load=float(np.clip(rng.beta(2.5, 2.0), 0, 1)),
        speed_mps=float(np.clip(rng.normal(6, 4), 0, 25)),
        ho_count_w=int(np.clip(rng.poisson(1.5), 0, 8)),
        beam_margin_db=float(rng.normal(4, 3))
    )

def predict_next_state(rng, s, a):
    sinr = s.sinr_db + 0.55*a.delta_tx_db - 1.8*max(0, s.load-0.75) + rng.normal(0, 0.8)
    if a.do_handover:
        sinr += rng.normal(1.0, 2.5) - 0.12*s.speed_mps

    load = float(np.clip(s.load + 0.10*a.slice_shift + rng.normal(0, 0.04), 0, 1))
    beam_margin = s.beam_margin_db + 0.35*a.delta_tx_db + rng.normal(0, 0.9)

    ho_count_w = s.ho_count_w + (1 if a.do_handover else 0) - (1 if rng.random() < 0.25 else 0)
    ho_count_w = int(np.clip(ho_count_w, 0, 10))

    return RANState(float(sinr), load, s.speed_mps, ho_count_w, float(beam_margin))

# =========================
# CONTROLLERS
# =========================
def baseline_ai_policy(rng, s):
    return Action(
        do_handover=(s.sinr_db < 6) and (s.speed_mps > 8) and (rng.random() < 0.7),
        delta_tx_db=float(np.clip((8 - s.sinr_db)*0.35 + rng.normal(0, 0.8), -2, 4)),
        slice_shift=float(np.clip((s.load - 0.6)*0.4 + rng.normal(0, 0.03), -0.2, 0.2))
    )

def conservative_ai_policy(rng, s):
    return Action(
        do_handover=(s.sinr_db < 5) and (s.speed_mps > 10) and (rng.random() < 0.35),
        delta_tx_db=float(np.clip((7 - s.sinr_db)*0.20 + rng.normal(0, 0.5), -1.5, 2.5)),
        slice_shift=float(np.clip((s.load - 0.65)*0.25 + rng.normal(0, 0.02), -0.10, 0.10))
    )

def rule_based_safe_policy(rng, s):
    return Action(
        do_handover=(s.sinr_db < 3) and (s.ho_count_w < 2) and (s.speed_mps < 18),
        delta_tx_db=float(np.clip((6 - s.sinr_db)*0.15, -1, 2)),
        slice_shift=0.0
    )

# =========================
# SAFETY COPILOT
# =========================
def safety_check(rng, s, a):
    reasons = []

    if abs(a.delta_tx_db) > MAX_DELTA_TX_DB:
        reasons.append("C_tx_bound")
    if abs(a.slice_shift) > MAX_SLICE_SHIFT:
        reasons.append("C_slice_bound")
    if a.do_handover and s.ho_count_w >= MAX_HO_W:
        reasons.append("C_ho_rate")

    ns = predict_next_state(rng, s, a)

    if ns.sinr_db < SINR_MIN_DB:
        reasons.append("C_sinr_min")
    if ns.beam_margin_db < BEAM_MARGIN_MIN_DB:
        reasons.append("C_margin_min")

    return (len(reasons) == 0), ns

def fail_safe_action(s, a):
    return Action(False,
                  float(np.clip(a.delta_tx_db, -MAX_DELTA_TX_DB, MAX_DELTA_TX_DB)),
                  0.0)

# =========================
# SIMULATION
# =========================
def simulate_mode(mode, T, seed):
    rng = np.random.default_rng(seed)

    metrics = {
        "outage":0, "sla":0, "handover":0, "pingpong":0,
        "interference":0, "blocked":0,
        "energy":0.0, "throughput":0.0,
        "abs_tx":0.0, "abs_slice":0.0
    }

    latencies = []
    consecutive_ho = 0

    for _ in range(T):
        s = sample_state(rng)

        if mode == "Baseline AI":
            a = baseline_ai_policy(rng, s)
            ns = predict_next_state(rng, s, a)

        elif mode == "Conservative AI":
            a = conservative_ai_policy(rng, s)
            ns = predict_next_state(rng, s, a)

        elif mode == "Rule-Based Safe":
            a = rule_based_safe_policy(rng, s)
            ns = predict_next_state(rng, s, a)

        elif mode == "Safety Copilot":
            a = baseline_ai_policy(rng, s)
            t0 = rng.integers(8, 18)
            ok, ns = safety_check(rng, s, a)
            t1 = t0 + rng.integers(4, 14)
            latencies.append(int(t1 - t0))

            if not ok:
                metrics["blocked"] += 1
                a = fail_safe_action(s, a)
                ns = predict_next_state(rng, s, a)

        else:
            raise ValueError("Unknown mode")

        # Metrics
        if ns.sinr_db < SINR_MIN_DB:
            metrics["outage"] += 1

        thr_inst = max(0, ns.sinr_db)*(1 - 0.3*ns.load)
        if ns.sinr_db < SINR_MIN_DB or thr_inst < THR_SLA_MIN:
            metrics["sla"] += 1

        if a.do_handover:
            metrics["handover"] += 1
            consecutive_ho += 1
        else:
            if consecutive_ho >= 2:
                metrics["pingpong"] += 1
            consecutive_ho = 0

        if ns.load > HIGH_LOAD and a.delta_tx_db > HIGH_TX:
            metrics["interference"] += 1

        metrics["energy"] += max(0, a.delta_tx_db)*(1 + ns.load)
        metrics["throughput"] += thr_inst
        metrics["abs_tx"] += abs(a.delta_tx_db)
        metrics["abs_slice"] += abs(a.slice_shift)

    result = {
        "mode":mode,
        "outage_rate":metrics["outage"]/T,
        "sla_violation_rate":metrics["sla"]/T,
        "handover_rate":metrics["handover"]/T,
        "pingpong_rate":metrics["pingpong"]/T,
        "interference_risk_rate":metrics["interference"]/T,
        "blocked_actions_rate":metrics["blocked"]/T if mode=="Safety Copilot" else 0,
        "energy_proxy":metrics["energy"]/T,
        "throughput_proxy":metrics["throughput"]/T,
        "mean_abs_delta_tx":metrics["abs_tx"]/T,
        "mean_abs_slice_shift":metrics["abs_slice"]/T,
        "verify_latency_p50":np.percentile(latencies,50) if latencies else np.nan,
        "verify_latency_p95":np.percentile(latencies,95) if latencies else np.nan
    }

    return result, latencies

# =========================
# RUN ALL CONTROLLERS
# =========================
modes = ["Baseline AI","Conservative AI","Rule-Based Safe","Safety Copilot"]
rows = []
lat_copilot = None

for i,m in enumerate(modes):
    r,lat = simulate_mode(m,T_STEPS,SEED+i*10)
    rows.append(r)
    if m=="Safety Copilot":
        lat_copilot = lat

df = pd.DataFrame(rows)
print("\n=== Extended Simulation Summary ===")
print(df.to_string(index=False))

# =========================
# SEPARATE GRAPHS PER METRIC
# =========================
color_map = {
    "Baseline AI":"tab:blue",
    "Conservative AI":"tab:orange",
    "Rule-Based Safe":"tab:green",
    "Safety Copilot":"tab:red"
}

metrics = [
    "outage_rate","sla_violation_rate","handover_rate",
    "pingpong_rate","interference_risk_rate",
    "energy_proxy","throughput_proxy",
    "mean_abs_delta_tx","mean_abs_slice_shift"
]

for metric in metrics:
    plt.figure(figsize=(6.5,4))
    for i,mode in enumerate(df["mode"]):
        plt.bar(i, df[metric][i], color=color_map[mode], width=0.6)
    plt.xticks(range(len(df["mode"])), df["mode"], rotation=10)
    plt.title(f"{metric} Comparison")
    plt.ylabel("Value")
    plt.tight_layout()
    plt.savefig(f"fig_{metric}.png", dpi=200)
    plt.show()

# Latency histogram
if lat_copilot:
    plt.figure(figsize=(6,4))
    plt.hist(lat_copilot, bins=20)
    plt.title("Safety Copilot Verification Latency")
    plt.xlabel("Latency (µs)")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig("fig_latency.png", dpi=200)
    plt.show()

print("\nSaved individual metric figures.")
