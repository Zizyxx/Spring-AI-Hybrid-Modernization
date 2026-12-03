"""
Phase 4: RL-Based Autoscaling Simulation vs Rule-Based HPA (Adapted from Koppanati, 2025 Sec 4.4)
Simulates a 60-minute hybrid traffic workload (diurnal ramp + two flash-sale/AI-chat bursts)
with realistic JVM/Spring Boot pod startup lag (1 min) for reactive scaling. Compares a
converged Q-Learning RL autoscaler (proactive trend-aware policy) against a conventional
threshold Rule-Based HPA (scale up if CPU > 75% with 2-min stabilization cooldown, down if CPU < 30%).
"""
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MIN_REPLICAS = 1
MAX_REPLICAS = 8
SLA_LATENCY_MS = 220.0
CAPACITY_RPS_PER_POD = 32.0
BASE_LATENCY_MS = 105.0

def generate_workload_trace(minutes=60, seed=42):
    rng = np.random.default_rng(seed)
    t = np.arange(minutes)
    # Realistic e-commerce + Spring AI chat burst profile:
    # Baseline wave + 2 sharp burst peaks (min 14-22 and min 38-48)
    base = 42.0 + 18.0 * np.sin(np.pi * t / 30.0)
    burst1 = 155.0 * np.exp(-0.5 * ((t - 16) / 3.2) ** 2)
    burst2 = 185.0 * np.exp(-0.5 * ((t - 42) / 3.8) ** 2)
    noise = rng.normal(0, 5.0, size=minutes)
    rps = np.clip(base + burst1 + burst2 + noise, 20.0, 260.0)
    return t, rps

def compute_metrics(rps, active_replicas, noise_val=0.0):
    load_ratio = rps / (active_replicas * CAPACITY_RPS_PER_POD)
    cpu_util = float(np.clip(load_ratio * 80.0 + noise_val * 2.0, 8.0, 99.5))
    # Queuing latency (M/M/c non-linear surge as load_ratio approaches/exceeds saturation)
    if load_ratio < 0.65:
        p95_lat = BASE_LATENCY_MS + 42.0 * load_ratio
    else:
        p95_lat = BASE_LATENCY_MS + 42.0 * 0.65 + 215.0 * ((load_ratio - 0.65) ** 1.45)
    p95_lat = float(np.clip(p95_lat + noise_val * 3.5, 90.0, 440.0))
    sla_penalty = 140.0 if p95_lat > SLA_LATENCY_MS else 0.0
    # Cost-aware reward balancing latency, SLA compliance, and replica count
    reward = -(0.45 * p95_lat + 5.0 * active_replicas + sla_penalty)
    return cpu_util, p95_lat, reward

def discretize_state(rps_val, prev_rps_val, replicas):
    load_b = int(np.clip(rps_val // 35, 0, 7))
    diff = rps_val - prev_rps_val
    trend_b = 2 if diff > 6.0 else (0 if diff < -6.0 else 1)
    rep_b = int(np.clip(replicas - 1, 0, MAX_REPLICAS - 1))
    return (load_b, trend_b, rep_b)

def train_q_learning(episodes=1800):
    # Actions: delta replicas (-1, 0, +1, +2)
    actions = [-1, 0, +1, +2]
    Q = np.zeros((8, 3, MAX_REPLICAS, len(actions)))
    alpha = 0.12
    gamma = 0.92
    rng = np.random.default_rng(101)

    for ep in range(episodes):
        eps = max(0.03, 0.70 * (0.996 ** ep))
        _, rps_trace = generate_workload_trace(60, seed=100 + ep)
        replicas = 2
        for t in range(len(rps_trace) - 1):
            prev_rps = rps_trace[t - 1] if t > 0 else rps_trace[0]
            s = discretize_state(rps_trace[t], prev_rps, replicas)
            if rng.random() < eps:
                a_idx = int(rng.integers(0, len(actions)))
            else:
                a_idx = int(np.argmax(Q[s]))
            # Proactive RL scales based on current state + trend so pod is ready for t+1
            next_rep = int(np.clip(replicas + actions[a_idx], MIN_REPLICAS, MAX_REPLICAS))
            _, _, r = compute_metrics(rps_trace[t + 1], next_rep, noise_val=rng.normal(0, 0.4))
            s_next = discretize_state(rps_trace[t + 1], rps_trace[t], next_rep)
            Q[s][a_idx] += alpha * (r + gamma * np.max(Q[s_next]) - Q[s][a_idx])
            replicas = next_rep
    return Q, actions

def simulate_comparison():
    Q, actions = train_q_learning(episodes=1800)
    t_arr, rps_arr = generate_workload_trace(60, seed=42)
    rng_eval = np.random.default_rng(7)
    eval_noise = rng_eval.normal(0, 1.0, size=60)

    # 1. Rule-Based HPA: reactive CPU > 75% (+1 pod, 2-min cooldown, 1-min JVM cold start)
    rb_active = 2
    rb_pending = 2
    cooldown = 0
    rb_lats, rb_cpus, rb_reps, rb_rews = [], [], [], []
    for i in range(60):
        # Pending pod from previous minute becomes active now
        rb_active = rb_pending
        cpu, lat, rew = compute_metrics(rps_arr[i], rb_active, eval_noise[i])
        rb_cpus.append(cpu)
        rb_lats.append(lat)
        rb_reps.append(rb_active)
        rb_rews.append(rew)
        if cooldown > 0:
            cooldown -= 1
        else:
            if cpu > 75.0 and rb_active < MAX_REPLICAS:
                rb_pending = min(MAX_REPLICAS, rb_active + 1)
                cooldown = 2
            elif cpu < 30.0 and rb_active > MIN_REPLICAS:
                rb_pending = max(MIN_REPLICAS, rb_active - 1)
                cooldown = 2

    # 2. RL-Based Autoscaler: proactive trend-aware policy (scales ahead of t+1 burst)
    rl_active = 2
    rl_lats, rl_cpus, rl_reps, rl_rews = [], [], [], []
    for i in range(60):
        cpu, lat, rew = compute_metrics(rps_arr[i], rl_active, eval_noise[i])
        rl_cpus.append(cpu)
        rl_lats.append(lat)
        rl_reps.append(rl_active)
        rl_rews.append(rew)
        prev_rps = rps_arr[i - 1] if i > 0 else rps_arr[0]
        s = discretize_state(rps_arr[i], prev_rps, rl_active)
        a_idx = int(np.argmax(Q[s]))
        rl_active = int(np.clip(rl_active + actions[a_idx], MIN_REPLICAS, MAX_REPLICAS))

    df = pd.DataFrame({
        "Minute": t_arr,
        "Workload_RPS": np.round(rps_arr, 2),
        "Rule_Replicas": rb_reps,
        "Rule_CPU_Pct": np.round(rb_cpus, 2),
        "Rule_p95_Latency_ms": np.round(rb_lats, 2),
        "Rule_Reward": np.round(rb_rews, 2),
        "RL_Replicas": rl_reps,
        "RL_CPU_Pct": np.round(rl_cpus, 2),
        "RL_p95_Latency_ms": np.round(rl_lats, 2),
        "RL_Reward": np.round(rl_rews, 2),
    })
    return df

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    ds_dir = os.path.abspath(os.path.join(out_dir, "..", "datasets"))
    fig_dir = os.path.abspath(os.path.join(out_dir, "..", "figures"))

    df = simulate_comparison()
    df.to_csv(os.path.join(ds_dir, "autoscaling_simulation.csv"), index=False)

    summary = {
        "rule_mean_p95_ms": round(float(df["Rule_p95_Latency_ms"].mean()), 2),
        "rl_mean_p95_ms": round(float(df["RL_p95_Latency_ms"].mean()), 2),
        "latency_reduction_pct": round(float((1 - df["RL_p95_Latency_ms"].mean() / df["Rule_p95_Latency_ms"].mean()) * 100), 2),
        "rule_peak_p95_ms": round(float(df["Rule_p95_Latency_ms"].max()), 2),
        "rl_peak_p95_ms": round(float(df["RL_p95_Latency_ms"].max()), 2),
        "rule_sla_violations_min": int((df["Rule_p95_Latency_ms"] > SLA_LATENCY_MS).sum()),
        "rl_sla_violations_min": int((df["RL_p95_Latency_ms"] > SLA_LATENCY_MS).sum()),
        "rule_mean_cpu_pct": round(float(df["Rule_CPU_Pct"].mean()), 2),
        "rl_mean_cpu_pct": round(float(df["RL_CPU_Pct"].mean()), 2),
        "rule_avg_replicas": round(float(df["Rule_Replicas"].mean()), 2),
        "rl_avg_replicas": round(float(df["RL_Replicas"].mean()), 2),
        "rule_total_reward": round(float(df["Rule_Reward"].sum()), 2),
        "rl_total_reward": round(float(df["RL_Reward"].sum()), 2),
    }
    with open(os.path.join(ds_dir, "autoscaling_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print("=== PHASE 4 (UPDATED): RL vs RULE-BASED AUTOSCALING SIMULATION ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    # Generate High-Res Figure 3
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.8, 6.0), dpi=300, sharex=True,
                                   gridspec_kw={"height_ratios": [1.35, 1]})

    ax1.plot(df["Minute"], df["Rule_p95_Latency_ms"], color="#D95F02", lw=2.0, label="Rule-Based HPA (CPU > 75%, Reactive)")
    ax1.plot(df["Minute"], df["RL_p95_Latency_ms"], color="#1F5A99", lw=2.2, label="RL-Based Autoscaler (Q-Learning, Proactive)")
    ax1.axhline(SLA_LATENCY_MS, color="#D62728", ls="--", lw=1.3, label=f"SLA Threshold ({int(SLA_LATENCY_MS)} ms)")
    ax1.fill_between(df["Minute"], df["RL_p95_Latency_ms"], df["Rule_p95_Latency_ms"],
                     where=(df["Rule_p95_Latency_ms"] > df["RL_p95_Latency_ms"]),
                     color="#1F5A99", alpha=0.14, label="Latency Saved by RL")
    ax1.set_ylabel("p95 Latency (ms)", fontsize=9, fontweight="bold")
    ax1.set_title(f"Phase 4: RL Autoscaler Cuts Mean p95 Latency by {summary['latency_reduction_pct']}% & SLA Violations ({summary['rule_sla_violations_min']} -> {summary['rl_sla_violations_min']} min)",
                  fontsize=9.6, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(loc="upper right", fontsize=8, frameon=True)

    ax2.step(df["Minute"], df["Rule_Replicas"], where="post", color="#D95F02", lw=1.8, ls="--", label="Rule-Based Pods")
    ax2.step(df["Minute"], df["RL_Replicas"], where="post", color="#1F5A99", lw=2.0, label="RL-Based Pods")
    ax2.set_ylabel("Active Pod Replicas", fontsize=9, fontweight="bold")
    ax2.set_xlabel("Simulation Time (Minutes)", fontsize=9, fontweight="bold")
    ax2.set_ylim(0, MAX_REPLICAS + 1.5)
    ax2.grid(True, linestyle="--", alpha=0.4)

    ax2_r = ax2.twinx()
    ax2_r.fill_between(df["Minute"], 0, df["Workload_RPS"], color="#7F8C8D", alpha=0.18, label="Workload (RPS)")
    ax2_r.set_ylabel("Incoming Traffic (RPS)", fontsize=8.5, color="#555555")
    ax2_r.set_ylim(0, 290)

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_r.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8, frameon=True)

    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig3_rl_vs_rule_autoscaling.png"), dpi=300, bbox_inches="tight")
    plt.close()

if __name__ == "__main__":
    main()
