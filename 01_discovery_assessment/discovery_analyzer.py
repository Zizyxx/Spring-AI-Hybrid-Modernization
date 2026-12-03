"""
Phase 1: Discovery & Assessment (Adapted from Koppanati, 2025 - IBM Transformation Advisor)
Static readiness, coupling, and containerization risk evaluation for the monolithic
Spring Boot + Camunda 7 + Hibernate/MySQL + Spring AI application (camunda-spring-boot-demo).
"""
import json
import os
import pandas as pd

COMPONENTS = [
    # (component, layer, stateful, external_dep, coupling_in, coupling_out, non_portable_flags, loc_est)
    ("CamundaDemoApplication", "Bootstrap", False, "Spring Boot", 0, 1, 0, 22),
    ("OrderController", "Controller", False, "HTTP REST", 0, 3, 0, 68),
    ("AiController", "Controller", False, "HTTP REST", 0, 2, 0, 46),
    ("OrderService", "Service", True, "Camunda 7 + MySQL + AI", 2, 7, 2, 165),
    ("OrderAiService", "Service", False, "Groq LLM API (HTTPS)", 2, 4, 1, 118),
    ("Customer", "Entity", True, "MySQL (customers)", 2, 0, 0, 42),
    ("CustomerOrder", "Entity", True, "MySQL (customer_order)", 3, 1, 0, 64),
    ("Produk", "Entity", True, "MySQL (produk)", 3, 0, 0, 52),
    ("RiwayatChat", "Entity", True, "MySQL (riwayat_chat)", 2, 0, 0, 45),
    ("CustomerRepository", "Repository", True, "Hibernate JPA", 1, 1, 0, 14),
    ("CustomerOrderRepository", "Repository", True, "Hibernate JPA", 1, 1, 0, 18),
    ("ProdukRepository", "Repository", True, "Hibernate JPA", 2, 1, 0, 16),
    ("ChatHistoryRepository", "Repository", True, "Hibernate JPA", 1, 1, 0, 15),
    ("OrderRequest", "DTO", False, "None", 2, 0, 0, 24),
    ("OrderResponse", "DTO", False, "None", 2, 0, 0, 32),
    ("ProdukRequest", "DTO", False, "None", 1, 0, 0, 22),
    ("ProdukResponse", "DTO", False, "None", 2, 0, 0, 28),
    ("ChatRequest", "DTO", False, "None", 1, 0, 0, 18),
    ("ChatResponse", "DTO", False, "None", 2, 0, 0, 24),
    ("order-process.bpmn", "BPMN Workflow", True, "Camunda 7.20.0", 1, 1, 1, 85),
    ("pom.xml (H2 Legacy)", "Build Config", False, "H2 + MySQL + Camunda", 0, 6, 2, 95),
]

def evaluate_components():
    rows = []
    for name, layer, stateful, ext_dep, c_in, c_out, np_flags, loc in COMPONENTS:
        # Containerization readiness score (0-100): penalize statefulness, high fan-out, non-portable flags
        readiness = 100.0
        if stateful:
            readiness -= 12.0
        readiness -= min(25.0, (c_in + c_out) * 2.5)
        readiness -= np_flags * 10.0
        readiness = max(35.0, round(readiness, 1))

        # Complexity / Risk Tier
        if readiness >= 80:
            risk = "Low"
            action = "Containerize As-Is"
        elif readiness >= 65:
            risk = "Moderate"
            action = "Externalize Config & Decouple"
        else:
            risk = "High"
            action = "Refactor & Decompose Service"

        rows.append({
            "Component": name,
            "Layer": layer,
            "Stateful": stateful,
            "External_Dependency": ext_dep,
            "Fan_In": c_in,
            "Fan_Out": c_out,
            "Non_Portable_Issues": np_flags,
            "Est_LOC": loc,
            "Readiness_Score": readiness,
            "Risk_Level": risk,
            "Recommended_Action": action,
        })
    return pd.DataFrame(rows)

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    ds_dir = os.path.abspath(os.path.join(out_dir, "..", "datasets"))
    df = evaluate_components()
    df.to_csv(os.path.join(ds_dir, "discovery_assessment.csv"), index=False)

    summary = {
        "total_components_analyzed": int(len(df)),
        "total_estimated_loc": int(df["Est_LOC"].sum()),
        "mean_readiness_score": round(float(df["Readiness_Score"].mean()), 2),
        "high_risk_components": df[df["Risk_Level"] == "High"]["Component"].tolist(),
        "moderate_risk_components": df[df["Risk_Level"] == "Moderate"]["Component"].tolist(),
        "low_risk_count": int((df["Risk_Level"] == "Low").sum()),
        "key_findings": [
            "OrderService has highest fan-out (7) coupling Camunda 7 BPMN, Hibernate/MySQL, ProdukRepository, and OrderAiService synchronously.",
            "OrderAiService directly reads ProdukRepository (shared-DB anti-pattern) while calling external Groq LLM API (openai/gpt-oss-20b).",
            "Legacy H2 runtime dependency remains in pom.xml alongside MySQL connector, increasing image footprint and config drift.",
            "Embedded Camunda 7.20.0 engine shares transactional DB (db_order_ai) with domain entities, anchoring Order+BPMN on-premises."
        ]
    }
    with open(os.path.join(ds_dir, "discovery_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print("=== PHASE 1: DISCOVERY & ASSESSMENT SUMMARY ===")
    print(f"Total Components: {summary['total_components_analyzed']} | Total Est. LOC: {summary['total_estimated_loc']}")
    print(f"Mean Containerization Readiness Score: {summary['mean_readiness_score']}/100")
    print(f"High Risk: {summary['high_risk_components']}")
    print(f"Moderate Risk: {summary['moderate_risk_components']}")
    print(df[["Component", "Layer", "Fan_In", "Fan_Out", "Readiness_Score", "Risk_Level", "Recommended_Action"]].to_string(index=False))

if __name__ == "__main__":
    main()
