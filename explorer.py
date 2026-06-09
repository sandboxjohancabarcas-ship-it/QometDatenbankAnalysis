import streamlit as st
import pandas as pd
import json
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
import os
import threading
import _thread

# Background thread to listen for 'q' in the terminal to stop the server
@st.cache_resource
def start_terminal_listener():
    def listen():
        import msvcrt
        print("\n>>> Terminal Listener Active: Press 'q' in this window to stop the server.")
        while True:
            if msvcrt.kbhit():
                try:
                    char = msvcrt.getch().decode().lower()
                    if char == 'q':
                        print("\n[Shutdown Signal Received] Terminating Streamlit server...")
                        _thread.interrupt_main()
                except Exception:
                    pass
    threading.Thread(target=listen, daemon=True).start()

# Path configuration relative to script location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTROSPECT_PATH = os.path.join(BASE_DIR, 'json', 'introspect.json')
BI_METADATA_PATH = os.path.join(BASE_DIR, 'json', 'bi_metadata.json')

st.set_page_config(page_title="DB Technical Explorer", layout="wide")

start_terminal_listener()

@st.cache_data
def load_introspect_data():
    with open(INTROSPECT_PATH, 'r') as f:
        introspect = json.load(f)
    
    bi_map = {}
    if os.path.exists(BI_METADATA_PATH):
        with open(BI_METADATA_PATH, 'r') as f:
            bi_data = json.load(f)
            # Map technical column names to business labels for searchability
            for item in bi_data.get('measures', []) + bi_data.get('dimensions', []):
                bi_map[f"{item['table']}.{item['column']}"] = item['label']
    return introspect, bi_map

def build_graph(introspect):
    G = nx.MultiDiGraph()
    
    # 1. Add Nodes (Tables)
    for table_meta in introspect:
        full_name = f"{table_meta['schema']}.{table_meta['table']}"

        # Vorbereitung des Tooltips mit aussagekräftigen Attributen
        meaningful_attributes = []
        exclude_patterns = ["CREATED", "MODIFIED", "XSTATUS"]
        exclude_suffix = "_ID"

        for col in table_meta.get('columns', []):
            is_excluded = False
            if any(pattern in col.upper() for pattern in exclude_patterns):
                is_excluded = True
            if col.upper().endswith(exclude_suffix):
                is_excluded = True
            
            if not is_excluded:
                meaningful_attributes.append(col)
            
            if len(meaningful_attributes) >= 15:
                break

        tooltip = f"Tabelle: {full_name}"
        if meaningful_attributes:
            tooltip += "\n\nAttribute:\n" + "\n".join([f"- {attr}" for attr in meaningful_attributes])
        else:
            tooltip += "\n\n(Keine aussagekräftigen Attribute gefunden)"
        
        G.add_node(full_name, label=table_meta['table'], title=tooltip)

    # 2. Add Explicit Edges (Foreign Keys from Introspect)
    for table_meta in introspect:
        source = f"{table_meta['schema']}.{table_meta['table']}"
        for fk in table_meta.get('foreign_keys', []):
            target = f"{fk['ref_schema']}.{fk['ref_table']}"
            G.add_edge(source, target, label="FK", color="#2ecc71", weight=2)
                
    return G

try:
    introspect, bi_labels = load_introspect_data()

    st.title("🔗 Technischer Beziehungs-Explorer")
    
    # Sidebar Controls
    st.sidebar.header("Schema-Suche")
    
    st.sidebar.info("""
        Dieses Tool bildet die physische Struktur der Datenbank ab. Es zeigt, wie Tabellen über Fremdschlüssel (FK) verknüpft sind.
    """)

    with st.sidebar.expander("💡 Bedienungsanleitung"):
        st.write("""
            1. **Suche**: Finden Sie Begriffe wie 'Lohn' oder 'Preis'.
            2. **Auswahl**: Wählen Sie eine Tabelle, um die Ansicht zu zentrieren.
            3. **Navigation**: Ziehen Sie Knoten mit der Maus; nutzen Sie das Mausrad zum Zoomen.
        """)

    with st.sidebar.expander("🎨 Legende & Farben"):
        st.write("""
            *   **Kreise**: Datenbank-Tabellen.
            *   **Grüne Pfeile**: Bestätigte technische Beziehungen (Fremdschlüssel).
            *   **Tooltip**: Maus über Tabelle halten für alle Spalten.
        """)
    
    # New Feature: Attribute Search
    attr_search = st.sidebar.text_input("🔍 Attribute suchen (z.B. Material, Lohn):", placeholder="Material")
    
    # Build Graph
    G = build_graph(introspect)
    
    table_search_results = {}
    if attr_search:
        search_query = attr_search.lower()
        for table_meta in introspect:
            full_name = f"{table_meta['schema']}.{table_meta['table']}"
            matches = []
            for col in table_meta['columns']:
                # Search in column name OR business label if available
                label = bi_labels.get(f"{full_name}.{col}", "").lower()
                if search_query in col.lower() or search_query in label:
                    display_label = bi_labels.get(f"{full_name}.{col}", col)
                    matches.append(f"{col} ({display_label})")
            
            if matches:
                table_search_results[full_name] = matches
        
        if table_search_results:
            st.sidebar.success(f"Treffer in {len(table_search_results)} Tabellen gefunden.")
            # Display exactly which columns matched in the sidebar for clarity
            for t, cols in table_search_results.items():
                with st.sidebar.expander(f"📍 {t.split('.')[-1]}"):
                    for c in cols:
                        st.text(f"• {c}")
        else:
            st.sidebar.warning("Keine Treffer in den Spaltennamen gefunden.")

    # Selection for Detail View
    all_tables = sorted(list(table_search_results.keys())) if table_search_results else sorted(list(G.nodes()))
    selected_table = st.sidebar.selectbox("🔎 Tabelle zur Exploration wählen", options=all_tables)

    # --- Section 1: Interactive Graph ---
    st.subheader(f"Netzwerkansicht um: {selected_table}")
    
    # Subgraph extraction: Show neighbors of selected table
    neighbors = list(G.neighbors(selected_table)) + list(G.predecessors(selected_table)) + [selected_table]
    subG = G.subgraph(neighbors)

    # Render Pyvis
    pv_net = Network(height="500px", width="100%", bgcolor="#ffffff", font_color="black", directed=True, notebook=False)
    # Ensure the graph uses a CDN for JS so the HTML file is portable
    pv_net.set_edge_smooth('dynamic')
    pv_net.from_nx(subG)
    pv_net.toggle_physics(True)
    
    # Path for temporary HTML file (unique per process to avoid collisions)
    path = os.path.join(BASE_DIR, f"tmp_graph_{os.getpid()}.html")
    pv_net.save_graph(path)
    
    # Anzeige via iframe (zukunftssicher laut Log)
    st.iframe(src=os.path.basename(path), height=550)

    # --- Section 2: Technical Metadata Explorer ---
    st.divider()
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📊 Tabellen-Attribute")
        table_meta = next((t for t in introspect if f"{t['schema']}.{t['table']}" == selected_table), None)
        if table_meta:
            df_cols = pd.DataFrame(table_meta['columns_meta'])
            df_german = df_cols[['name', 'data_type', 'nullable', 'char_max_len']].rename(columns={
                "name": "Name",
                "data_type": "Datentyp",
                "nullable": "Nullable",
                "char_max_len": "Max. Länge"
            })
            st.dataframe(df_german, width="stretch")

    with col2:
        st.subheader("🔌 Verbindungen")
        
        # Outbound (What this table depends on)
        outbound = list(G.out_edges(selected_table, data=True))
        if outbound:
            st.write("**Abhängigkeiten (Ausgehend):**")
            for u, v, d in outbound:
                st.info(f"➡️ Verweist auf **{v}** via {d['label']}")
        
        # Inbound (What depends on this table)
        inbound = list(G.in_edges(selected_table, data=True))
        if inbound:
            st.write("**Abhängige (Eingehend):**")
            for u, v, d in inbound:
                st.success(f"⬅️ **{u}** verweist auf diese Tabelle via {d['label']}")

except Exception as e:
    st.error(f"Initialisierungsfehler: {e}")