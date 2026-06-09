"""
🛠️ DEFECT REPAIR & MAINTENANCE DOMAIN CONTEXT:
=============================================
Business Role: Door Service, Repair, and Maintenance Tracking.

Logic:
1. ORDERS -> The Service/Maintenance Order vessel.
2. ORDERCALCULATIONS -> The financial and technical planning for the repair.
3. MATERIALUSEDITEMS -> Materials as a Solution: The parts consumed to resolve the door issue.
4. MATVARIANT -> Technical Article details for the consumed parts.

Workflow: 
Service Order ➔ Planning ➔ Material Consumption (The Solution)
"""

import streamlit as st
import pandas as pd
import json
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
import os
import threading
import _thread

# --- Routine to easily terminate execution ---
@st.cache_resource
def start_terminal_listener():
    def listen():
        import msvcrt 
        print("\n>>> Defect Repair Explorer Active: Press 'q' in this terminal to stop.")
        while True:
            if msvcrt.kbhit():
                try:
                    char = msvcrt.getch().decode().lower()
                    if char == 'q':
                        print("\n[Shutdown Signal Received] Terminating...")
                        _thread.interrupt_main()
                except Exception:
                    pass
    threading.Thread(target=listen, daemon=True).start()

# --- High-accuracy attribute descriptions for Service context ---
COLUMN_DESCRIPTIONS = {
    # firebird.ORDERS (Service Orders)
    "ORD_ID": "Primärschlüssel: Eindeutige interne Kennung für den Serviceauftrag.",
    "ORD_NR": "Auftragsnummer: Offizielle Referenz für die Terminplanung und Disposition.",
    "ORD_NAME": "Auftragsthema: Kurzbeschreibung der erforderlichen Wartung oder Reparatur.",
    "ORD_CREATIONDATE": "Initialisierung: Wann die Serviceanfrage im System erfasst wurde.",
    "ORD_INVOICEDVALUE": "Auftragswert: Das gesamte finanzielle Volumen dieser Problemlösung.",
    "ORD_ORS_ID": "Status-Link: Verweist auf die aktuelle Phase im Service-Workflow.",
    # firebird.ORDERCALCULATIONS (Cost Planning)
    "ORC_ID": "Primärschlüssel: Kennung für eine spezifische Kalkulations-/Kostenversion.",
    "ORC_ORD_ID": "Auftrags-Link: Verknüpft diesen technischen/finanziellen Plan mit dem Serviceauftrag.",
    "ORC_POST_MATERIALCOSTS": "Lösungswert: Tatsächliche Gesamtkosten der für die Reparatur verwendeten Materialien.",
    "ORC_POST_TIMETOTAL": "Arbeitsaufwand: Gesamte Technikerstunden, die für die Reparatur benötigt wurden.",
    # firebird.MATERIALUSEDITEMS (Consumption / Solution)
    "MUI_ID": "Primärschlüssel: Datensatz eines im Wartungsereignis verbrauchten Teils.",
    "MUI_ORC_ID": "Plan-Link: Verknüpft den Materialverbrauch mit der Auftragskalkulation.",
    "MUI_MVA_ID": "Teile-Link: Verbindet den Verbrauch mit einem spezifischen Artikel im Materialkatalog.",
    "MUI_QUANTITY": "Verbrauch: Anzahl der Einheiten, die als 'Materiallösung' verwendet wurden.",
    "MUI_PRICEPERUNIT": "Transaktionspreis: Kosten pro Einheit zum Zeitpunkt der Reparatur.",
    # firebird.MATVARIANT (Parts)
    "MVA_ITEMNR": "Artikelnummer: Die technische ID der als Lösung bereitgestellten Komponente.",
    "MVA_NAME": "Teilename: Beschreibung der verwendeten Hardware oder des Verbrauchsmaterials."
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTRO_PATH = os.path.join(BASE_DIR, 'json', 'introspect.json')

st.set_page_config(page_title="Defect Repair Explorer", layout="wide")

@st.cache_data
def load_repair_context():
    with open(INTRO_PATH, 'r') as f:
        introspect = json.load(f)
    
    # Core "Repair" anchors based on the Service lifecycle
    anchors = [
        "firebird.ORDERS", 
        "firebird.ORDERCALCULATIONS", 
        "firebird.MATERIALUSEDITEMS"
    ]
    return introspect, anchors

@st.cache_resource
def build_repair_graph(introspect, anchors):
    G = nx.DiGraph()
    for table_meta in introspect:
        full_name = f"{table_meta['schema']}.{table_meta['table']}"
        is_anchor = full_name in anchors

        # Vorbereitung des Tooltips
        meaningful_attributes = []
        exclude_patterns = ["CREATED", "MODIFIED", "XSTATUS"]
        exclude_suffix = "_ID"

        for col_meta in table_meta.get('columns_meta', []):
            col_name = col_meta['name']
            is_excluded = False
            if any(pattern in col_name.upper() for pattern in exclude_patterns):
                is_excluded = True
            if col_name.upper().endswith(exclude_suffix):
                is_excluded = True
            
            if not is_excluded:
                meaningful_attributes.append(col_name)
            
            if len(meaningful_attributes) >= 15:
                break

        tooltip_content = f"Tabelle: {table_meta['table']}"
        if meaningful_attributes:
            tooltip_content += "\n\nAttribute:\n" + "\n".join([f"- {attr}" for attr in meaningful_attributes])
        else:
            tooltip_content += "\n\n(Keine aussagekräftigen Attribute gefunden)"

        G.add_node(full_name, label=table_meta['table'], 
                   color="#27ae60" if is_anchor else "#95a5a6", 
                   size=25 if is_anchor else 15,
                   title=tooltip_content)

    for table_meta in introspect:
        source = f"{table_meta['schema']}.{table_meta['table']}"
        for fk in table_meta.get('foreign_keys', []):
            target = f"{fk['ref_schema']}.{fk['ref_table']}"
            if G.has_node(source) and G.has_node(target):
                G.add_edge(source, target, label="FK")
    return G

try:
    start_terminal_listener()
    introspect, anchors = load_repair_context()
    G = build_repair_graph(introspect, anchors)

    st.title("🛠️ Tür-Service & Reparatur: Material als Lösung")
    st.subheader("Prozess: Vom gemeldeten Defekt zum physischen Teileaustausch")

    with st.expander("📊 Überblick über die Geschäftslogik"):
        st.markdown("""
            Diese Ansicht verfolgt den Lebenszyklus eines **Reparaturereignisses**.
            1.  **ORDERS (Blau)**: Der Behälter für das Kundenproblem (Serviceauftrag).
            2.  **ORDERCALCULATIONS**: Die technische und finanzielle Planung der Reparatur.
            3.  **USEDITEMS (Grün)**: Die tatsächliche 'Lösung'—die Materialien, die verbaut wurden.
            
            **Farbkodierung:**
            *   🔵 **Blaue Knoten**: Auftragsverwaltung (Vorgang).
            *   🟢 **Grüne Knoten**: Die physische Lösung (Materialien).
            *   🟠 **Oranger Knoten**: Ihr aktuell ausgewähltes Element.
        """)

    # --- Layout ---
    selected_anchor = st.selectbox(
        "Prozessschritt als Anker wählen", 
        options=anchors,
        help="Zentriert den Graphen auf einen bestimmten Teil des Reparatur-Lebenszyklus.")
    
    # Build neighborhood view
    nodes = list(G.neighbors(selected_anchor)) + list(G.predecessors(selected_anchor)) + [selected_anchor]
    # Extend to second degree to ensure "Order -> Calculation -> Items" chain is visible
    second_degree = []
    for n in nodes:
        second_degree.extend(list(G.neighbors(n)))
    subG = G.subgraph(list(set(nodes + second_degree)))

    main_col, side_col = st.columns([3, 1])

    with main_col:
        pv_net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="black", directed=True)
        pv_net.from_nx(subG)
        
        for node in pv_net.nodes:
            if node['id'] == selected_anchor:
                node['color'] = "#f39c12" # Focus
                node['size'] = 35
            elif "ORDERS" in node['id']:
                node['color'] = "#2980b9" # Blue for Order vessel
            elif "USEDITEMS" in node['id']:
                node['color'] = "#27ae60" # Green for the Solution (Material)

        path = os.path.join(BASE_DIR, f"tmp_repair_{os.getpid()}.html")
        pv_net.save_graph(path)
        st.iframe(src=os.path.basename(path), height=650)

    # --- Sidebar Attribute Inspector ---
    with st.sidebar:
        st.header("🔍 Service-Daten-Inspektor")
        current_node = st.selectbox("Tabelle inspizieren:", options=sorted(list(subG.nodes())))
        
        meta = next((t for t in introspect if f"{t['schema']}.{t['table']}" == current_node), None)
        if meta:
            st.subheader(f"Tabelle: {meta['table']}")
            
            st.markdown("### 📋 Attribute & Rollen")
            cols_df = pd.DataFrame(meta['columns_meta'])
            cols_df['Description'] = cols_df['name'].map(COLUMN_DESCRIPTIONS).fillna("System-Metadaten.")
            
            # Display attributes in a dataframe for better overview
            df_german_cols = cols_df[['name', 'data_type', 'nullable', 'Description']].rename(columns={
                "name": "Name",
                "data_type": "Datentyp",
                "nullable": "Nullwert erlaubt",
                "Description": "Beschreibung"
            })
            st.dataframe(df_german_cols, width="stretch")

            # Original loop for detailed view (can be kept or removed based on preference)
            st.markdown("---")
            st.markdown("### Detaillierte Attributbeschreibungen:")
            for _, row in cols_df.iterrows(): # Keep this for detailed view if needed
                st.markdown(f"**{row['name']}**")
                st.write(row['Description'])
                with st.expander("Technische Details"):
                    st.caption(f"Typ: {row['data_type']} | Nullwert erlaubt: {row['nullable']}")
            
            st.divider()
            st.markdown("### 🔗 Konnektivität")
            in_edges = G.in_edges(current_node)
            for u, v in in_edges:
                st.caption(f"📥 Erbt Logik von: **{u}**")
            
            out_edges = G.out_edges(current_node)
            for u, v in out_edges:
                st.caption(f"📤 Trägt Logik bei zu: **{v}**")

except Exception as e:
    st.error(f"Initialisierungsfehler: {e}")