"""
📋 TEMPLATE REPARATION & QUICK OFFER DOMAIN CONTEXT:
==================================================
Business Role: Rapid cost estimation for door repairs based on pre-defined "Schablonen".

Logic:
1. TEMPLATES (TPL) -> The high-level repair "package" (e.g., "Hinge Replacement").
2. MULTIGROUPVALUES (MGV) -> The bridge connecting templates to specific calculation logic.
3. OOCALCMODEL (OCM) -> The formula engine that rounds time and defines costing behavior.
4. ITEMCALCULATIONWAGES/MAT -> The resulting line items for the offer.

Workflow: 
Defect Code ➔ Find Template (TPL) ➔ Model (OCM) ➔ Extract Materials & Wages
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
        print("\n>>> Template Explorer Active: Press 'q' in this terminal to stop.")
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

# --- Template-Specific Attribute Descriptions ---
COLUMN_DESCRIPTIONS = {
    # firebird.TEMPLATES (TPL)
    "TPL_ID": "Primärschlüssel: Eindeutige Kennung für die Reparaturvorlage.",
    "TPL_NAME": "Vorlagenname: Die Bezeichnung, mit der ein Verkäufer die Reparaturart findet.",
    "TPL_ISFORSPEEDCALC": "Schnellangebots-Flag: 1 = Optimiert für schnelle Preiskalkulation.",
    "TPL_TYPE": "Vorlagenkategorie: Kategorisiert die Vorlage nach Türtyp oder Service-Level.",
    "TPL_TPL_ID": "Elternvorlage: Verweist auf eine übergeordnete Vorlage für 'Pakete'.",
    # firebird.OOCALCMODEL (OCM)
    "OCM_ID": "Primärschlüssel: Kennung für die der Vorlage zugewiesenen Kalkulationslogik.",
    "OCM_KEYWORDS": "Suchbegriffe: Tags, um Vorlagen mit Defektbeschreibungen abzugleichen.",
    "OCM_ROUND_TIME": "Rundungsregel: Definiert, wie die Arbeitszeit für das Angebot gerundet wird.",
    "OCM_NAME": "Logikname: Interner Name der Preisgestaltungsstrategie.",
    # firebird.MULTIGROUPVALUES (MGV)
    "MGV_TPL_ID": "Vorlagen-Link: Verweis auf die Tabelle TEMPLATES.",
    "MGV_OCM_ID": "Modell-Link: Verweis auf die Kalkulationslogik (OOCALCMODEL).",
    "MGV_VALUE": "Multiplikator: Voreingestellter Faktor für Material- oder Arbeitsmengen.",
    # Global Suffixes
    "ID": "Primärschlüssel: Die eindeutige interne Kennung.",
    "NAME": "Bezeichnung: Beschreibender Name des Eintrags.",
    "CREATED": "Audit: Zeitstempel der Erstellung.",
    "MODIFIED": "Audit: Zeitstempel der letzten Änderung."
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTRO_PATH = os.path.join(BASE_DIR, 'json', 'introspect.json')

st.set_page_config(page_title="Template Reparation Explorer", layout="wide")

@st.cache_data
def load_template_context():
    with open(INTRO_PATH, 'r') as f:
        introspect = json.load(f)
    
    # Core "Template" anchors
    anchors = [
        "firebird.TEMPLATES", 
        "firebird.MULTIGROUPVALUES",
        "firebird.OOCALCMODEL", 
        "firebird.TEMPLATEGROUPS",
        "firebird.ITEMCALCULATIONWAGES", # Added for the "Angebot" part
        "firebird.ITEMCALCULATIONMAT"    # Added for the "Angebot" part
    ]
    return introspect, anchors

@st.cache_resource
def build_template_graph(introspect, anchors):
    G = nx.DiGraph()
    for table_meta in introspect:
        full_name = f"{table_meta['schema']}.{table_meta['table']}"
        is_anchor = full_name in anchors # Check if it's one of the explicitly defined anchors

        # Build a rich tooltip for each node
        tooltip_content = f"**Tabelle:** {table_meta['table']}\n"
        tooltip_content += f"**Schema:** {table_meta['schema']}\n\n"
        tooltip_content += "**Attribute:**\n"
        for col_meta in table_meta.get('columns_meta', []):
            col_name = col_meta['name']
            description = COLUMN_DESCRIPTIONS.get(col_name, COLUMN_DESCRIPTIONS.get(col_name.split('_', 1)[-1], "Funktionales Logik-Element."))
            tooltip_content += f"- **{col_name}**: {description} (Typ: {col_meta['data_type']})\n"

        G.add_node(full_name, label=table_meta['table'], 
                   color="#9b59b6" if is_anchor else "#95a5a6", # Default anchor color
                   size=25 if is_anchor else 15,
                   title=tooltip_content) # Add the rich tooltip here

    for table_meta in introspect:
        source = f"{table_meta['schema']}.{table_meta['table']}"
        for fk in table_meta.get('foreign_keys', []):
            target = f"{fk['ref_schema']}.{fk['ref_table']}"
            if G.has_node(source) and G.has_node(target):
                G.add_edge(source, target, label="FK")
    return G

try:
    start_terminal_listener()
    introspect, anchors = load_template_context()
    G = build_template_graph(introspect, anchors)

    st.title("📋 Vorlagen- & Schnellangebots-Explorer")
    
    with st.expander("🎯 Ziel der Ansicht: Die 'Schablonen'-Kette"):
        st.markdown("""
            **Ziel:** Verstehen, wie das System Reparaturangebote automatisiert erstellt.
            
            **Der Logikfluss:**
            *   **TEMPLATES (Lila)**: Vordefinierte Standard-Reparaturen (z.B. 'Scharnier-Wechsel').
            *   **MULTIGROUPVALUES**: Die Brücke, die Vorlagen mit Berechnungsregeln verbindet.
            *   **OOCALCMODEL (Orange)**: Das 'Rechenzentrum'—hier werden Zeiten gerundet und Preise berechnet.
            *   **ITEMCALCULATION**: Das Ergebnis—die Zeilen, die der Kunde auf dem Angebot sieht.
        """)

    # --- Layout ---
    # Set default anchor to TEMPLATES for the specific use case
    selected_anchor = st.selectbox(
        "Vorlagen-Anker wählen", 
        options=anchors, 
        index=anchors.index("firebird.TEMPLATES"), # Default to TEMPLATES
        help="Wählen Sie eine Tabelle aus, um deren logische Nachbarn zu sehen.")
    
    st.info("""
        **Um diese Ansicht als statische HTML-Datei zu speichern:**
        1.  Klicken Sie mit der rechten Maustaste auf den generierten Graphen (innerhalb des weißen Bereichs).
        2.  Wählen Sie "Speichern unter..." oder "Seite speichern unter..." in Ihrem Browser.
        3.  Wählen Sie einen Speicherort und speichern Sie die Datei als HTML. Diese Datei kann dann geteilt werden.
    """)
    
    nodes = list(G.neighbors(selected_anchor)) + list(G.predecessors(selected_anchor)) + [selected_anchor]
    # Show second degree to see the jump from TPL -> MGV -> OCM
    second_degree = []
    for n in nodes:
        second_degree.extend(list(G.neighbors(n)))
    subG = G.subgraph(list(set(nodes + second_degree)))

    main_col, side_col = st.columns([3, 1])

    with main_col:
        # Use notebook=True to embed all JS/CSS for a truly static, portable HTML file
        pv_net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="black", directed=True, notebook=True)
        
        # Configure hierarchical layout for better visualization of logical flow
        # This will arrange nodes in layers, which is ideal for the "Schablonen" chain
        pv_net.set_options("""
        var options = {
            "layout": {
                "hierarchical": {
                    "enabled": true,
                    "direction": "LR", // Left-to-Right flow for logical progression
                    "sortMethod": "directed", // Sort nodes based on edge direction
                    "levelSeparation": 150, // Increase spacing between levels for clarity
                    "nodeSpacing": 100, // Increase spacing between nodes within a level
                    "treeSpacing": 200 // Spacing between independent trees (if any)
                }
            }
        }
        """)
        pv_net.from_nx(subG)
        
        for node in pv_net.nodes:
            if node['id'] == selected_anchor:
                node['color'] = "#f1c40f" # Yellow for focus
                node['size'] = 35 # Make selected node larger
            elif "TEMPLATES" in node['id']:
                node['color'] = "#9b59b6" # Purple for Template Root
            elif "MULTIGROUPVALUES" in node['id']:
                node['color'] = "#3498db" # Blue for MultiGroupValues
            elif "OOCALCMODEL" in node['id']: # Corrected typo from OCALCMODEL
                node['color'] = "#e67e22" # Orange for Calculation Logic
            elif "ITEMCALCULATIONWAGES" in node['id'] or "ITEMCALCULATIONMAT" in node['id']:
                node['color'] = "#27ae60" # Green for final items

        path = os.path.join(BASE_DIR, f"tmp_tpl_{os.getpid()}.html")
        pv_net.save_graph(path)
        st.iframe(src=os.path.basename(path), height=650)

    # --- Sidebar Attribute Inspector ---
    with st.sidebar:
        st.header("🔍 Vorlagen-Daten-Inspektor")
        current_node = st.selectbox("Tabelle inspizieren:", options=sorted(list(subG.nodes())))
        
        meta = next((t for t in introspect if f"{t['schema']}.{t['table']}" == current_node), None)
        if meta:
            st.subheader(f"Tabelle: {meta['table']}")
            
            st.markdown("### 📋 Attribute")
            cols_df = pd.DataFrame(meta['columns_meta'])
            
            def get_description(col_name):
                if col_name in COLUMN_DESCRIPTIONS: return COLUMN_DESCRIPTIONS[col_name]
                suffix = col_name.split('_', 1)[-1] if '_' in col_name else col_name
                return COLUMN_DESCRIPTIONS.get(suffix, "Funktionales Logik-Element.")

            cols_df['Description'] = cols_df['name'].apply(get_description)
            
            for _, row in cols_df.iterrows():
                st.markdown(f"**{row['name']}**")
                st.write(row['Description'])
                with st.expander("Technische Details"):
                    st.caption(f"Typ: {row['data_type']} | Nullwert erlaubt: {row['nullable']}")
            
            st.divider()
            st.markdown("### 🔗 Konnektivität")
            in_edges = G.in_edges(current_node)
            for u, v in in_edges:
                st.caption(f"📥 Eingaben für diese Tabelle: **{u}**")
            
            out_edges = G.out_edges(current_node)
            for u, v in out_edges:
                st.caption(f"📤 Ausgaben dieser Tabelle: **{v}**")

except Exception as e:
    st.error(f"Initialization Error: {e}")