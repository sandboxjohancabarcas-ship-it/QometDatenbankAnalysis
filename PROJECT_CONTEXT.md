# Project Context: DB_Analyzis

## 1. Project Objective
The primary goal is the **reverse engineering of an undocumented Firebird database**. The project aims to map tables, attributes, keys, and relationships to understand the data model and business logic, specifically focusing on the manufacturing, maintenance, and sales domains.

## 2. High-Priority Use Case: Template Management
A critical focus is tracking the data flow for:
*   **Template ("Schablonen") Creation**: Defining repair packages for door defects (**Mängelbeiseitigung**).
*   **Service Offer Assignment**: How these templates are assigned to customer-facing offers, including materials used and hourly labor rates.

### Identified Logical Flow (The "Schablonen" Chain):
1.  **Defect Detection**: Starting from a Defect Code or description.
2.  **TEMPLATES (TPL)**: The high-level repair package (e.g., "Hinge Replacement").
3.  **MULTIGROUPVALUES (MGV)**: The bridge/multiplier connecting templates to logic.
4.  **OOCALCMODEL (OCM)**: The formula engine for rounding time and defining costing.
5.  **ITEMCALCULATIONWAGES/MAT**: The generated line items that appear on the final Service Offer.

## 3. Application Architecture
The project is a suite of **Streamlit** applications designed for individual users to run locally.

### Components:
*   **`dashboard.py`**: Visualizes technical complexity vs. discovery confidence using a Plotly Treemap based on heuristic outputs.
*   **`explorer.py`**: A technical relationship graph using NetworkX and Pyvis to navigate Foreign Key (FK) connections.
*   **`template_reparation.py`**: Specialized explorer for the Template/Offer logic flow.
*   **`defect_repair.py`**: Maps the lifecycle from `ORDERS` to `MATERIALUSEDITEMS`.
*   **`materials.py`**: Focuses on `MATROOT` and `MATVARIANT` master data and pricing.

## 4. Data Model Strategy
### Metadata Sources (JSON):
*   **`introspect.json`**: The technical source of truth (Schemas, Tables, Columns, FKs).
*   **`recipes.json`**: Heuristic discovery output (External Tool) providing process mining candidates (Case IDs, Timestamps) and confidence scores.
*   **`perspectives.json`**: Business-level grouping of tables.
*   **`bi_metadata.json`**: Mapping of technical columns to user-friendly labels.

### Discovery Techniques:
*   **Schema Analysis**: Visualizing explicit FKs.
*   **Heuristic Mapping**: Identifying potential process flows.
*   **Trace Analysis (Planned)**: Utilizing Firebird trace tools to monitor real-time DB activity during specific user operations to identify "hidden" relationships.
*   **Data Regression**: Planned implementation to refine the model based on actual data values.

## 5. UI/UX Principles
*   **Graph-Centric**: Interactive NetworkX/Pyvis graphs to show connectivity.
*   **Contextual Sidebars**: Dynamic inspectors providing business descriptions for technical attributes.
*   **Domain Anchors**: Ability to center visualizations around key tables (e.g., `ORDERS` or `TEMPLATES`).

## 6. Technical Background
*   **DB Engine**: Firebird.
*   **Frontend**: Streamlit.
*   **Logic**: Python (Pandas, NetworkX).
*   **Visualization**: Pyvis (JS-based network), Plotly.
*   **Platform**: Windows-optimized (uses `msvcrt` for server control).