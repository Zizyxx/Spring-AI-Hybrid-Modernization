"""
Phase 3: Hybrid Deployment Planning (Adapted from Koppanati, 2025 - Atlas Advisor)
Evaluates each decomposed microservice and database tier across 5 normalized criteria (0-100):
Latency Efficiency, Cost Efficiency, Availability, Elasticity, and Data Compliance
for On-Premises vs Public Cloud placement.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Weights per service profile (sum = 1.0)
# Criteria: Latency_Eff (higher=lower latency), Cost_Eff (higher=lower cost), Availability, Elasticity, Data_Compliance
CRITERIA = ["Latency_Eff", "Cost_Eff", "Availability", "Elasticity", "Data_Compliance"]

SERVICES = {
    "MS-1: Order & BPMN": {
        "weights": [0.25, 0.15, 0.20, 0.10, 0.30],
        "onprem":  [92,   78,   85,   48,   96],
        "cloud":   [68,   64,   94,   92,   62],
    },
    "MS-3: Catalog & Inventory": {
        "weights": [0.25, 0.20, 0.20, 0.15, 0.20],
        "onprem":  [90,   82,   84,   50,   92],
        "cloud":   [74,   68,   93,   90,   68],
    },
    "DB: MySQL (db_order_ai)": {
        "weights": [0.30, 0.15, 0.15, 0.05, 0.35],
        "onprem":  [95,   84,   86,   40,   98],
        "cloud":   [62,   58,   95,   88,   55],
    },
    "MS-2: AI Assistant (Groq)": {
        "weights": [0.20, 0.20, 0.20, 0.30, 0.10],
        "onprem":  [64,   56,   78,   45,   88],
        "cloud":   [88,   80,   96,   96,   74],
    },
}

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    ds_dir = os.path.abspath(os.path.join(out_dir, "..", "datasets"))
    fig_dir = os.path.abspath(os.path.join(out_dir, "..", "figures"))

    rows = []
    for svc, cfg in SERVICES.items():
        w = np.array(cfg["weights"])
        onprem_score = float(np.dot(w, cfg["onprem"]))
        cloud_score = float(np.dot(w, cfg["cloud"]))
        placement = "On-Premises" if onprem_score >= cloud_score else "Public Cloud"
        margin = abs(onprem_score - cloud_score)
        rows.append({
            "Service_Component": svc,
            "OnPrem_Weighted_Score": round(onprem_score, 2),
            "Cloud_Weighted_Score": round(cloud_score, 2),
            "Recommended_Placement": placement,
            "Decision_Margin": round(margin, 2),
            "OnPrem_Latency": cfg["onprem"][0],
            "Cloud_Latency": cfg["cloud"][0],
            "OnPrem_Compliance": cfg["onprem"][4],
            "Cloud_Compliance": cfg["cloud"][4],
            "OnPrem_Elasticity": cfg["onprem"][3],
            "Cloud_Elasticity": cfg["cloud"][3],
        })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(ds_dir, "hybrid_placement_scores.csv"), index=False)

    # Compare All-OnPrem vs All-Cloud vs Hybrid Strategy (aggregate utility)
    all_onprem_avg = df["OnPrem_Weighted_Score"].mean()
    all_cloud_avg = df["Cloud_Weighted_Score"].mean()
    hybrid_avg = np.mean([max(r.OnPrem_Weighted_Score, r.Cloud_Weighted_Score) for r in df.itertuples()])
    print("\n=== PHASE 3: HYBRID DEPLOYMENT PLANNING (ATLAS-INSPIRED) ===")
    print(df[["Service_Component", "OnPrem_Weighted_Score", "Cloud_Weighted_Score", "Recommended_Placement", "Decision_Margin"]].to_string(index=False))
    print(f"\nAggregate Utility -> All-OnPrem: {all_onprem_avg:.2f} | All-Cloud: {all_cloud_avg:.2f} | Hybrid: {hybrid_avg:.2f}")
    print(f"Hybrid Gain vs All-OnPrem: +{((hybrid_avg - all_onprem_avg)/all_onprem_avg)*100:.2f}% | vs All-Cloud: +{((hybrid_avg - all_cloud_avg)/all_cloud_avg)*100:.2f}%")

    # Generate High-Res Figure 2: Hybrid Trade-Offs (2-panel: Criteria Comparison + Weighted Utility)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2), dpi=300)

    # Panel A: Normalized Criteria Profile (On-Prem vs Public Cloud average across workload dimensions)
    crit_labels = ["Latency\nEff. (↑)", "Cost\nEff. (↑)", "Availability\n(↑)", "Elasticity\n(↑)", "Data\nCompliance (↑)"]
    onprem_means = np.mean([cfg["onprem"] for cfg in SERVICES.values()], axis=0)
    cloud_means = np.mean([cfg["cloud"] for cfg in SERVICES.values()], axis=0)
    x = np.arange(len(crit_labels))
    width = 0.36
    b1 = ax1.bar(x - width/2, onprem_means, width, label="On-Premises", color="#1F5A99", edgecolor="white")
    b2 = ax1.bar(x + width/2, cloud_means, width, label="Public Cloud", color="#E67E22", edgecolor="white")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2, h + 1.5, f"{h:.0f}", ha="center", va="bottom", fontsize=7.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(crit_labels, fontsize=8)
    ax1.set_ylim(0, 110)
    ax1.set_ylabel("Normalized Score (0–100)", fontsize=8.5, fontweight="bold")
    ax1.set_title("(a) Environment Trade-Off Profile", fontsize=9.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(fontsize=8, frameon=True, loc="upper left")

    # Panel B: Service Placement Composite Score
    svc_short = ["MS-1:\nOrder & BPMN", "MS-3:\nCatalog/Inv", "DB: MySQL\n(db_order_ai)", "MS-2:\nAI Assistant"]
    x2 = np.arange(len(svc_short))
    b3 = ax2.bar(x2 - width/2, df["OnPrem_Weighted_Score"], width, label="On-Premises Score", color="#1F5A99", edgecolor="white")
    b4 = ax2.bar(x2 + width/2, df["Cloud_Weighted_Score"], width, label="Public Cloud Score", color="#E67E22", edgecolor="white")
    for i, r in df.iterrows():
        win_y = max(r["OnPrem_Weighted_Score"], r["Cloud_Weighted_Score"])
        win_x = i - width/2 if r["Recommended_Placement"] == "On-Premises" else i + width/2
        tag = "ON-PREM" if r["Recommended_Placement"] == "On-Premises" else "CLOUD"
        ax2.text(win_x, win_y + 2.0, f"★ {tag}\n({win_y:.1f})", ha="center", va="bottom",
                 fontsize=7.2, fontweight="bold", color="#111111")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(svc_short, fontsize=8)
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Weighted Atlas Utility Score", fontsize=8.5, fontweight="bold")
    ax2.set_title(f"(b) Per-Service Placement (Hybrid Avg: {hybrid_avg:.1f})", fontsize=9.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8, frameon=True, loc="lower right")

    plt.suptitle("Phase 3: Atlas-Inspired Hybrid Cloud Placement Trade-Off Analysis", fontsize=10.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig2_hybrid_tradeoffs.png"), dpi=300, bbox_inches="tight")
    plt.close()

if __name__ == "__main__":
    main()
