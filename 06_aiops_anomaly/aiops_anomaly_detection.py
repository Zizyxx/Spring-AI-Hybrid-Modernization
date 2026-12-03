"""
Phase 6: AIOps Monitoring & Anomaly Detection (Adapted from Koppanati, 2025 Sec 4.6)
Generates realistic telemetry logs for 1,000 requests across hybrid endpoints:
  - /api/orders (On-Premises CRUD)
  - /api/orders/{id}/validasi (On-Premises Camunda BPMN + MySQL)
  - /api/ai/chat (Public Cloud Spring AI -> Groq LLM openai/gpt-oss-20b)
Detects latency & error anomalies using IsolationForest (scikit-learn, with exact
Liu et al. 2008 Isolation Forest fallback if scikit-learn is unavailable).
"""
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

class PureIsolationTree:
    def __init__(self, max_depth):
        self.max_depth = max_depth
        self.split_attr = None
        self.split_val = None
        self.left = None
        self.right = None
        self.size = 0

    def fit(self, X, depth, rng):
        self.size = len(X)
        if depth >= self.max_depth or self.size <= 1:
            return self
        attrs = np.arange(X.shape[1])
        rng.shuffle(attrs)
        for attr in attrs:
            col = X[:, attr]
            mn, mx = col.min(), col.max()
            if mx > mn:
                self.split_attr = int(attr)
                self.split_val = float(rng.uniform(mn, mx))
                mask = col < self.split_val
                self.left = PureIsolationTree(self.max_depth).fit(X[mask], depth + 1, rng)
                self.right = PureIsolationTree(self.max_depth).fit(X[~mask], depth + 1, rng)
                return self
        return self

    def path_length(self, x, depth=0):
        if self.split_attr is None:
            return depth + _c_factor(self.size)
        if x[self.split_attr] < self.split_val:
            return self.left.path_length(x, depth + 1)
        return self.right.path_length(x, depth + 1)

def _c_factor(n):
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (np.log(n - 1.0) + 0.5772156649) - 2.0 * (n - 1.0) / n

class PureIsolationForest:
    def __init__(self, n_estimators=100, contamination=0.08, max_samples=256, random_state=42):
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.max_samples = max_samples
        self.random_state = random_state

    def fit_predict_scores(self, X):
        rng = np.random.default_rng(self.random_state)
        n = len(X)
        sub_n = min(self.max_samples, n)
        max_depth = int(np.ceil(np.log2(sub_n)))
        self.trees = []
        for _ in range(self.n_estimators):
            idx = rng.choice(n, size=sub_n, replace=False)
            tree = PureIsolationTree(max_depth).fit(X[idx], 0, rng)
            self.trees.append(tree)
        c_n = _c_factor(sub_n)
        avg_h = np.array([np.mean([t.path_length(x) for t in self.trees]) for x in X])
        anomaly_scores = 2.0 ** (-avg_h / c_n)
        thresh = np.quantile(anomaly_scores, 1.0 - self.contamination)
        preds = np.where(anomaly_scores >= thresh, -1, 1)
        return preds, anomaly_scores

def compute_binary_metrics(y_true, y_pred, scores):
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    # ROC-AUC via rank statistic (Mann-Whitney U)
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    pos = (y_true == 1)
    n_pos = int(np.sum(pos))
    n_neg = len(y_true) - n_pos
    auc = (ranks[pos].sum() - n_pos * (n_pos + 1) / 2.0) / max(n_pos * n_neg, 1)
    return tp, fp, fn, tn, prec, rec, f1, float(auc)

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    ds_dir = os.path.abspath(os.path.join(out_dir, "..", "datasets"))
    fig_dir = os.path.abspath(os.path.join(out_dir, "..", "figures"))

    rng = np.random.default_rng(42)
    n_total = 1000
    endpoints = rng.choice(
        ["/api/orders", "/api/orders/{id}/validasi", "/api/ai/chat"],
        size=n_total,
        p=[0.40, 0.30, 0.30]
    )

    latencies = np.zeros(n_total)
    cpu_vals = np.zeros(n_total)
    db_ms = np.zeros(n_total)
    is_anomaly = np.zeros(n_total, dtype=int)

    # Normal traffic distributions per endpoint
    for i, ep in enumerate(endpoints):
        if ep == "/api/orders":
            latencies[i] = rng.normal(78, 14)
            db_ms[i] = rng.normal(24, 5)
            cpu_vals[i] = rng.normal(38, 7)
        elif ep == "/api/orders/{id}/validasi":
            latencies[i] = rng.normal(132, 20)
            db_ms[i] = rng.normal(48, 9)
            cpu_vals[i] = rng.normal(52, 8)
        else:  # /api/ai/chat -> Groq LLM API (Public Cloud)
            latencies[i] = rng.normal(310, 42)
            db_ms[i] = rng.normal(18, 4)
            cpu_vals[i] = rng.normal(44, 8)

    # Inject 75 realistic anomalies (7.5%): Groq rate-limit spikes, MySQL deadlocks, Camunda thread starvation
    anom_indices = rng.choice(n_total, size=75, replace=False)
    for idx in anom_indices:
        is_anomaly[idx] = 1
        ep = endpoints[idx]
        if ep == "/api/ai/chat":
            # Groq LLM rate-limit / cold-start spike
            latencies[idx] = rng.uniform(1150, 2400)
            cpu_vals[idx] = rng.uniform(65, 88)
        elif ep == "/api/orders/{id}/validasi":
            # MySQL lock contention + Camunda job retry
            latencies[idx] = rng.uniform(620, 1280)
            db_ms[idx] = rng.uniform(350, 820)
            cpu_vals[idx] = rng.uniform(78, 96)
        else:
            # Connection pool exhaustion
            latencies[idx] = rng.uniform(480, 950)
            db_ms[idx] = rng.uniform(220, 560)
            cpu_vals[idx] = rng.uniform(75, 95)

    latencies = np.clip(latencies, 25, 2500)
    db_ms = np.clip(db_ms, 5, 900)
    cpu_vals = np.clip(cpu_vals, 10, 99)

    df = pd.DataFrame({
        "Request_ID": np.arange(1, n_total + 1),
        "Timestamp_Sec": np.arange(n_total) * 3.6,
        "Endpoint": endpoints,
        "Placement": np.where(endpoints == "/api/ai/chat", "Public Cloud", "On-Premises"),
        "Latency_ms": np.round(latencies, 2),
        "DB_Query_ms": np.round(db_ms, 2),
        "CPU_Pct": np.round(cpu_vals, 2),
        "Ground_Truth_Anomaly": is_anomaly,
    })

    # Per-endpoint standardized features (so normal Groq 310ms isn't confused with MySQL 80ms)
    X_feat = np.zeros((n_total, 3))
    for ep in df["Endpoint"].unique():
        mask = (df["Endpoint"] == ep).values
        for j, col in enumerate(["Latency_ms", "DB_Query_ms", "CPU_Pct"]):
            vals = df.loc[mask, col].values
            med = np.median(vals)
            mad = np.median(np.abs(vals - med)) + 1e-6
            X_feat[mask, j] = (vals - med) / (1.4826 * mad)

    if HAS_SKLEARN:
        iso = IsolationForest(n_estimators=100, contamination=0.08, random_state=42)
        raw_preds = iso.fit_predict(X_feat)
        scores = -iso.decision_function(X_feat)
    else:
        iso = PureIsolationForest(n_estimators=100, contamination=0.08, random_state=42)
        raw_preds, scores = iso.fit_predict_scores(X_feat)

    y_pred = np.where(raw_preds == -1, 1, 0)
    df["Predicted_Anomaly"] = y_pred
    df["Anomaly_Score"] = np.round(scores, 4)
    df.to_csv(os.path.join(ds_dir, "endpoint_latency_logs.csv"), index=False)

    tp, fp, fn, tn, prec, rec, f1, auc = compute_binary_metrics(is_anomaly, y_pred, scores)
    metrics = {
        "total_requests": n_total,
        "true_anomalies": int(is_anomaly.sum()),
        "detected_anomalies": int(y_pred.sum()),
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(auc, 4),
        "by_endpoint_anomalies_detected": df[df["Predicted_Anomaly"] == 1]["Endpoint"].value_counts().to_dict()
    }
    with open(os.path.join(ds_dir, "aiops_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print("\n=== PHASE 6: AIOPS ANOMALY DETECTION (ISOLATION FOREST) ===")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    # Generate High-Res Figure 4: Endpoint Latency Time-Series + Detected Anomalies & Confusion Summary
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2), dpi=300,
                                   gridspec_kw={"width_ratios": [2.2, 1.0]})

    normal = df[df["Predicted_Anomaly"] == 0]
    anom = df[df["Predicted_Anomaly"] == 1]

    ep_colors = {
        "/api/orders": "#237A4B",
        "/api/orders/{id}/validasi": "#1F5A99",
        "/api/ai/chat": "#E67E22",
    }
    for ep, col in ep_colors.items():
        sub = normal[normal["Endpoint"] == ep]
        ax1.scatter(sub["Request_ID"], sub["Latency_ms"], s=10, alpha=0.55, color=col, label=f"Normal: {ep}")

    ax1.scatter(anom["Request_ID"], anom["Latency_ms"], s=32, color="#D62728", marker="x", lw=1.4,
                label=f"Detected Anomaly (n={len(anom)})", zorder=5)
    ax1.set_xlabel("Request Sequence Index (1–1,000)", fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Endpoint Latency (ms)", fontsize=8.8, fontweight="bold")
    ax1.set_title("(a) Real-Time Endpoint Telemetry & Detected Anomalies", fontsize=9.5, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", fontsize=7.5, frameon=True, ncol=2)

    # Panel B: Detection Performance Bar Chart
    m_names = ["Precision", "Recall", "F1-Score", "ROC-AUC"]
    m_vals = [prec * 100, rec * 100, f1 * 100, auc * 100]
    bars = ax2.bar(m_names, m_vals, color=["#1F5A99", "#237A4B", "#8E44AD", "#E67E22"], width=0.55, edgecolor="white")
    for bar, val in zip(bars, m_vals):
        ax2.text(bar.get_x() + bar.get_width()/2, val + 1.5, f"{val:.1f}%", ha="center", va="bottom",
                 fontsize=8.2, fontweight="bold")
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Score (%)", fontsize=8.8, fontweight="bold")
    ax2.set_title(f"(b) Detection Metrics (TP={tp}, FP={fp}, FN={fn})", fontsize=9.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.tick_params(axis="x", labelsize=8)

    plt.suptitle("Phase 6: AIOps Isolation Forest Anomaly Detection on Hybrid Spring Boot + Groq Telemetry",
                 fontsize=10.2, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig4_aiops_anomaly_detection.png"), dpi=300, bbox_inches="tight")
    plt.close()

if __name__ == "__main__":
    main()
