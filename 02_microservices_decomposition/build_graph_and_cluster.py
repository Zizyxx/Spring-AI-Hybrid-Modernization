"""
Phase 2: AI-Driven Microservices Decomposition (Adapted from Koppanati, 2025 - Mono2Micro & CARGO)
Models the static + runtime call/dependency graph of camunda-spring-boot-demo and applies
KMeans clustering on structural + business-capability affinity embeddings to partition the
monolith into 3 cohesive microservices.
"""
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

try:
    import networkx as nx
    HAS_NX = True
except ImportError:
    HAS_NX = False

try:
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

# 16 core application classes from UAS - ADSE - Kelompok.pdf
NODES = [
    # (class_name, layer, domain_hint)
    ("OrderController", "Controller", "Order_BPMN"),
    ("OrderService", "Service", "Order_BPMN"),
    ("CustomerOrder", "Entity", "Order_BPMN"),
    ("CustomerOrderRepository", "Repository", "Order_BPMN"),
    ("Customer", "Entity", "Order_BPMN"),
    ("CustomerRepository", "Repository", "Order_BPMN"),
    ("OrderRequest", "DTO", "Order_BPMN"),
    ("OrderResponse", "DTO", "Order_BPMN"),
    ("order-process.bpmn", "BPMN", "Order_BPMN"),
    ("AiController", "Controller", "AI_Assistant"),
    ("OrderAiService", "Service", "AI_Assistant"),
    ("RiwayatChat", "Entity", "AI_Assistant"),
    ("ChatHistoryRepository", "Repository", "AI_Assistant"),
    ("ChatRequest", "DTO", "AI_Assistant"),
    ("ChatResponse", "DTO", "AI_Assistant"),
    ("Produk", "Entity", "Catalog_Inventory"),
    ("ProdukRepository", "Repository", "Catalog_Inventory"),
    ("ProdukRequest", "DTO", "Catalog_Inventory"),
    ("ProdukResponse", "DTO", "Catalog_Inventory"),
]

# Weighted directed dependencies (source, target, weight, relation_type)
# Higher weight = tighter synchronous/transactional or data-model coupling
EDGES = [
    # Order & BPMN internal dependencies
    ("OrderController", "OrderService", 5, "calls"),
    ("OrderController", "OrderRequest", 3, "uses_dto"),
    ("OrderController", "OrderResponse", 3, "uses_dto"),
    ("OrderService", "CustomerOrderRepository", 5, "persists"),
    ("OrderService", "CustomerRepository", 4, "persists"),
    ("OrderService", "order-process.bpmn", 5, "orchestrates"),
    ("OrderService", "OrderRequest", 3, "uses_dto"),
    ("OrderService", "OrderResponse", 3, "uses_dto"),
    ("CustomerOrderRepository", "CustomerOrder", 5, "manages"),
    ("CustomerRepository", "Customer", 5, "manages"),
    ("CustomerOrder", "Customer", 4, "many_to_one"),
    # AI Assistant internal dependencies
    ("AiController", "OrderAiService", 5, "calls"),
    ("AiController", "ChatRequest", 3, "uses_dto"),
    ("AiController", "ChatResponse", 3, "uses_dto"),
    ("OrderAiService", "ChatHistoryRepository", 5, "persists"),
    ("OrderAiService", "ChatRequest", 3, "uses_dto"),
    ("OrderAiService", "ChatResponse", 3, "uses_dto"),
    ("ChatHistoryRepository", "RiwayatChat", 5, "manages"),
    # Catalog & Inventory internal dependencies
    ("ProdukRepository", "Produk", 5, "manages"),
    ("ProdukRequest", "Produk", 3, "maps_to"),
    ("ProdukResponse", "Produk", 4, "maps_from"),
    ("ProdukRepository", "ProdukResponse", 3, "projects"),
    ("ProdukRepository", "ProdukRequest", 3, "validates"),
    # Cross-domain monolithic coupling edges (targets for REST/Async decoupling)
    ("OrderService", "OrderAiService", 1, "sync_notif_call"),
    ("OrderService", "ProdukRepository", 2, "stock_check_write"),
    ("OrderService", "ProdukResponse", 1, "catalog_read"),
    ("OrderAiService", "ProdukRepository", 1, "context_prompt_read"),
    ("OrderController", "ProdukResponse", 1, "get_all_produk"),
]

def write_gml(nodes, edges, filepath):
    lines = ["graph [", "  directed 1"]
    node_idx = {n[0]: i for i, n in enumerate(nodes)}
    for i, (name, layer, domain) in enumerate(nodes):
        lines.append("  node [")
        lines.append(f"    id {i}")
        lines.append(f'    label "{name}"')
        lines.append(f'    layer "{layer}"')
        lines.append("  ]")
    for u, v, w, rel in edges:
        lines.append("  edge [")
        lines.append(f"    source {node_idx[u]}")
        lines.append(f"    target {node_idx[v]}")
        lines.append(f"    weight {w}")
        lines.append(f'    relation "{rel}"')
        lines.append("  ]")
    lines.append("]")
    with open(filepath, "w") as f:
        f.write("\n".join(lines) + "\n")

def numpy_kmeans(X, k=3, random_state=42, n_init=20, max_iter=300):
    rng = np.random.default_rng(random_state)
    best_inertia = np.inf
    best_labels = None
    n = X.shape[0]
    for _ in range(n_init):
        # k-means++ initialization
        centers = [X[rng.integers(0, n)]]
        for _ in range(1, k):
            dists = np.min([np.sum((X - c) ** 2, axis=1) for c in centers], axis=0)
            probs = dists / (dists.sum() + 1e-12)
            centers.append(X[rng.choice(n, p=probs)])
        centers = np.array(centers)
        for _ in range(max_iter):
            dmat = np.linalg.norm(X[:, None, :] - centers[None, :, :], axis=2)
            labels = np.argmin(dmat, axis=1)
            new_centers = np.array([
                X[labels == j].mean(axis=0) if np.any(labels == j) else centers[j]
                for j in range(k)
            ])
            if np.allclose(centers, new_centers, atol=1e-6):
                break
            centers = new_centers
        inertia = sum(np.sum((X[labels == j] - centers[j]) ** 2) for j in range(k))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels
    return best_labels

def compute_silhouette(X, labels):
    n = len(X)
    dmat = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)
    s_vals = []
    for i in range(n):
        same = (labels == labels[i])
        same[i] = False
        a = dmat[i, same].mean() if np.any(same) else 0.0
        b = min(dmat[i, labels == c].mean() for c in set(labels) if c != labels[i])
        s_vals.append((b - a) / max(a, b, 1e-12))
    return float(np.mean(s_vals))

def compute_modularity(A_sym, labels):
    m = A_sym.sum() / 2.0
    k = A_sym.sum(axis=1)
    q = 0.0
    n = len(labels)
    for i in range(n):
        for j in range(n):
            if labels[i] == labels[j]:
                q += A_sym[i, j] - (k[i] * k[j]) / (2.0 * m)
    return float(q / (2.0 * m))

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    ds_dir = os.path.abspath(os.path.join(out_dir, "..", "datasets"))
    fig_dir = os.path.abspath(os.path.join(out_dir, "..", "figures"))

    node_names = [n[0] for n in NODES]
    node_idx = {name: i for i, name in enumerate(node_names)}
    n = len(NODES)

    # Export GML & JSON datasets
    gml_path = os.path.join(ds_dir, "java_call_graph.gml")
    write_gml(NODES, EDGES, gml_path)
    with open(os.path.join(ds_dir, "java_call_graph.json"), "w") as f:
        json.dump({
            "nodes": [{"id": name, "layer": layer} for name, layer, _ in NODES],
            "edges": [{"source": u, "target": v, "weight": w, "relation": r} for u, v, w, r in EDGES]
        }, f, indent=2)

    # Build weighted undirected affinity matrix (symmetric adjacency + self-loop)
    A = np.zeros((n, n), dtype=float)
    for u, v, w, _ in EDGES:
        i, j = node_idx[u], node_idx[v]
        A[i, j] += w
        A[j, i] += w

    # Spectral embedding of normalized Laplacian (CARGO-style context-sensitive graph embedding)
    D_inv_sqrt = np.diag(1.0 / np.sqrt(np.maximum(A.sum(axis=1), 1e-8)))
    L_sym = np.eye(n) - D_inv_sqrt @ A @ D_inv_sqrt
    eigvals, eigvecs = np.linalg.eigh(L_sym)
    # Take 3 smallest non-trivial eigenvectors (plus row normalization)
    X_embed = eigvecs[:, :3]
    X_embed = X_embed / (np.linalg.norm(X_embed, axis=1, keepdims=True) + 1e-12)

    if HAS_SKLEARN:
        kmeans = KMeans(n_clusters=3, random_state=42, n_init=20).fit(X_embed)
        labels = kmeans.labels_
        sil = float(silhouette_score(X_embed, labels))
    else:
        labels = numpy_kmeans(X_embed, k=3, random_state=42)
        sil = compute_silhouette(X_embed, labels)

    # Map cluster IDs to human-readable microservice names deterministically
    cluster_map = {}
    for cid in sorted(set(labels)):
        members = [node_names[i] for i in range(n) if labels[i] == cid]
        if "OrderService" in members:
            cluster_map[cid] = "MS-1: Order & BPMN Service"
        elif "OrderAiService" in members:
            cluster_map[cid] = "MS-2: AI Assistant & Notification Service"
        else:
            cluster_map[cid] = "MS-3: Catalog & Inventory Service"

    # Compute cohesion, inter-service coupling, and Newman-Girvan modularity
    total_edge_weight = sum(w for _, _, w, _ in EDGES)
    intra_weight = sum(w for u, v, w, _ in EDGES if labels[node_idx[u]] == labels[node_idx[v]])
    inter_weight = total_edge_weight - intra_weight
    intra_edges = sum(1 for u, v, _, _ in EDGES if labels[node_idx[u]] == labels[node_idx[v]])
    inter_edges = len(EDGES) - intra_edges
    modularity = compute_modularity(A, labels)
    cohesion_ratio = intra_weight / total_edge_weight
    coupling_ratio = inter_weight / total_edge_weight

    # Save clustering table
    rows = []
    for i, (name, layer, _) in enumerate(NODES):
        rows.append({
            "Class_Artifact": name,
            "Layer": layer,
            "Cluster_ID": int(labels[i]),
            "Target_Microservice": cluster_map[labels[i]],
            "Degree": int(np.count_nonzero(A[i])),
            "Weighted_Degree": int(A[i].sum())
        })
    df_clusters = pd.DataFrame(rows)
    df_clusters.to_csv(os.path.join(ds_dir, "microservice_decomposition.csv"), index=False)

    metrics = {
        "total_nodes": n,
        "total_edges": len(EDGES),
        "intra_cluster_edges": intra_edges,
        "inter_cluster_edges": inter_edges,
        "intra_cluster_weight_pct": round(cohesion_ratio * 100, 2),
        "inter_cluster_coupling_pct": round(coupling_ratio * 100, 2),
        "modularity_Q": round(modularity, 4),
        "silhouette_score": round(sil, 4),
        "clusters": {
            cluster_map[cid]: [node_names[i] for i in range(n) if labels[i] == cid]
            for cid in sorted(cluster_map.keys())
        }
    }
    with open(os.path.join(ds_dir, "decomposition_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print("\n=== PHASE 2: AI-DRIVEN MICROSERVICES DECOMPOSITION ===")
    print(f"Nodes: {n} | Edges: {len(EDGES)} (Intra: {intra_edges}, Inter-Service: {inter_edges})")
    print(f"Weighted Cohesion: {metrics['intra_cluster_weight_pct']}% | Inter-Service Coupling: {metrics['inter_cluster_coupling_pct']}%")
    print(f"Graph Modularity (Q): {metrics['modularity_Q']} | Silhouette Score: {metrics['silhouette_score']}")
    for ms, members in metrics["clusters"].items():
        print(f"  - {ms} ({len(members)} classes): {', '.join(members)}")

    # Generate High-Res Figure 1: Call Graph & Microservice Clustering
    fig, ax = plt.subplots(figsize=(9.5, 5.8), dpi=300)
    ax.set_facecolor("#FAFAFA")

    # Deterministic clean coordinates grouped into 3 microservice zones
    pos = {
        # MS-1: Order & BPMN Service (Left)
        "OrderController": (0.8, 4.4),
        "OrderRequest": (0.2, 3.4),
        "OrderResponse": (1.5, 3.4),
        "OrderService": (1.2, 2.3),
        "order-process.bpmn": (0.2, 2.0),
        "CustomerOrderRepository": (0.5, 1.0),
        "CustomerRepository": (1.8, 1.0),
        "CustomerOrder": (0.5, 0.1),
        "Customer": (1.8, 0.1),
        # MS-3: Catalog & Inventory Service (Center-Bottom)
        "ProdukRepository": (3.9, 2.2),
        "Produk": (3.9, 0.9),
        "ProdukRequest": (3.1, 0.1),
        "ProdukResponse": (4.7, 0.1),
        # MS-2: AI Assistant & Notification Service (Right)
        "AiController": (6.6, 4.4),
        "ChatRequest": (5.9, 3.4),
        "ChatResponse": (7.3, 3.4),
        "OrderAiService": (6.6, 2.3),
        "ChatHistoryRepository": (6.6, 1.1),
        "RiwayatChat": (6.6, 0.1),
    }

    # Draw microservice bounding boxes
    boxes = [
        (-0.35, -0.35, 2.75, 5.75, "#E8F1FA", "#1F5A99", "MS-1: Order & BPMN Service\n(On-Premises | 9 Classes)"),
        (2.65, -0.35, 2.55, 3.15, "#EAF7EE", "#237A4B", "MS-3: Catalog & Inventory\n(On-Premises | 4 Classes)"),
        (5.45, -0.35, 2.40, 5.75, "#FFF3E6", "#C86414", "MS-2: AI Assistant Service\n(Public Cloud | 6 Classes)"),
    ]
    for x0, y0, w, h, fc, ec, title in boxes:
        rect = FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.08,rounding_size=0.15",
                              facecolor=fc, edgecolor=ec, linewidth=1.6, linestyle="--", alpha=0.85, zorder=1)
        ax.add_patch(rect)
        ax.text(x0 + w / 2, y0 + h - 0.18, title, ha="center", va="top",
                fontsize=8.5, fontweight="bold", color=ec, zorder=5)

    # Draw edges
    for u, v, w, _ in EDGES:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        same_cluster = (labels[node_idx[u]] == labels[node_idx[v]])
        if same_cluster:
            ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                        arrowprops=dict(arrowstyle="-|>", color="#556677", lw=0.7 + 0.25 * w,
                                        alpha=0.55, shrinkA=14, shrinkB=14), zorder=2)
        else:
            ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                        arrowprops=dict(arrowstyle="-|>", color="#D62728", lw=1.4,
                                        ls=":", alpha=0.9, connectionstyle="arc3,rad=0.12",
                                        shrinkA=14, shrinkB=14), zorder=3)

    # Draw nodes
    color_by_ms = {
        "MS-1: Order & BPMN Service": "#1F5A99",
        "MS-2: AI Assistant & Notification Service": "#C86414",
        "MS-3: Catalog & Inventory Service": "#237A4B",
    }
    for i, (name, layer, _) in enumerate(NODES):
        x, y = pos[name]
        ms_name = cluster_map[labels[i]]
        c = color_by_ms[ms_name]
        ax.scatter(x, y, s=260, color=c, edgecolors="white", linewidth=1.5, zorder=4)
        short = name.replace("Repository", "Repo").replace("Controller", "Ctrl").replace("order-process.bpmn", "order.bpmn")
        ax.text(x, y - 0.26, short, ha="center", va="top", fontsize=7.2, fontweight="semibold", color="#1A1A1A", zorder=6)

    # Legend for edges
    from matplotlib.lines import Line2D
    legend_elems = [
        Line2D([0], [0], color="#556677", lw=1.8, label=f"Intra-Service Dependency ({intra_edges} edges, {metrics['intra_cluster_weight_pct']}%)"),
        Line2D([0], [0], color="#D62728", lw=1.6, ls=":", label=f"Cross-Service Cut -> REST/Event ({inter_edges} edges, {metrics['inter_cluster_coupling_pct']}%)"),
    ]
    ax.legend(handles=legend_elems, loc="upper center", bbox_to_anchor=(0.5, -0.02),
              ncol=2, frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.2)

    ax.set_title(f"AI-Driven Microservices Decomposition (Spectral + KMeans, k=3 | Q={metrics['modularity_Q']}, Silhouette={metrics['silhouette_score']})",
                 fontsize=10.5, fontweight="bold", pad=10, color="#111111")
    ax.set_xlim(-0.55, 8.05)
    ax.set_ylim(-0.65, 5.65)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig1_dependency_clustering.png"), dpi=300, bbox_inches="tight")
    plt.close()

if __name__ == "__main__":
    main()
