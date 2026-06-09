"""
📦 MATERIAL DOMAIN CONTEXT:
=========================
Business Role: Door Manufacturing & Building Maintenance.

Logic:
1. MATROOT -> Master Door/Component Type.
2. MATVARIANT -> Specific spare part/version (Locks, Hinges).
3. MATPRICES -> The cost of the component.
4. Mängelbeseitigung (Repair): Triggered by building defects. 
   Materials are fetched via MATERIALUSEDITEMS to fix the doors.
5. Stundenlohn (Wages): Cost per hour of the Door Inspector/Technician.

Hierarchical Position: 
Master Data (MATROOT) ➔ Inventory (MATVARIANT) ➔ Consumption (MATERIALUSEDITEMS)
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
    """Listens for 'q' in the terminal to safely stop the Streamlit server."""
    def listen():
        # msvcrt is Windows-specific. For a more robust cross-platform 
        # solution, a signal handler could be used.
        import msvcrt 
        print("\n>>> Material Explorer Active: Press 'q' in this terminal to stop.")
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

# --- High-accuracy attribute descriptions ---
COLUMN_DESCRIPTIONS = {
    # --- Global Metadata (Common to most tables) ---
    "CREATED": "Audit: Der Zeitstempel, wann dieser Datensatz ursprünglich erstellt wurde.",
    "CREATEDBY": "Audit: Die ID des Benutzers, der diesen Datensatz erstellt hat.",
    "MODIFIED": "Audit: Der Zeitstempel der letzten strukturellen oder datentechnischen Änderung.",
    "MODIFIEDBY": "Audit: Die ID des Benutzers, der die letzte Aktualisierung durchgeführt hat.",
    "XSTATUS": "Lebenszyklus: Aktueller Status (0=Aktiv, 1=Inaktiv/Gelöscht, 2=Intern).",
    "ID": "Primärschlüssel: Die eindeutige interne Kennung für diesen Datensatz.",
    "NAME": "Bezeichnung: Der beschreibende Name oder die Bezeichnung für diesen Eintrag.",
    "REMARK": "Notizen: Interne Kommentare oder zusätzliche Informationen.",
    "DCC_ID": "Dokumentenbehälter: Link zu Handbüchern, technischen Zeichnungen und Zertifikaten.",
    "STOCKITEM": "Lagerflag: Gibt an, ob der Artikel im Lager geführt wird (1=Ja, 0=Nein).",
    "FAC_ID": "Finanzkonto: Ordnet die Entität den Hauptbuchkontonummern zu.",
    "ITEMNR": "Artikelnummer: Die technische ID für Bestellung und Etikettierung.",
    "MQU_ID": "Einheiten-Link: Verweist auf die Maßeinheit (Stück, Meter usw.).",
    
    # firebird.MATROOT (Master Door Category)
    "MAT_ID": "Primärschlüssel: Eindeutige interne Kennung für die Tür-Stammkategorie.",
    "MAT_NAME": "Stammbezeichnung: Handelsname der Tür- oder Komponentenserie.",
    "MAT_TYPE": "Klassifizierung: Unterscheidet zwischen Rohstoffen, Halbfabrikaten und fertigen Türen.",
    "MAT_MGR_ID": "Materialgruppe: Verknüpfung für Finanz- und Reporting-Logik.",
    "MAT_STOCKITEM": "Lagerflag: Gibt an, ob das Stammmaterial als Lagerartikel geführt wird.",
    "MAT_FAST_CONSTRUCTION": "Prozesshinweis: Flag für vereinfachte Fertigungsabläufe.",
    "MAT_FAC_ID": "Finanzkonto: Ordnet die Materialposition dem Hauptbuch zu.",
    "MAT_ROOTMATCHCODE": "Suchschlüssel: Kurzer alphanumerischer Code zur schnellen Identifizierung.",
    "MAT_EFBTYPE": "Kalkulationsstandard: Link zu EFB-Standardkalkulationstypen.",
    "MAT_DCC_ID": "Dokumentenbehälter: Link zu Handbüchern, technischen Zeichnungen und Zertifikaten.",
    "MAT_ORG_ID": "Bestellgruppe: Standard-Logistikregeln für diese Materialkategorie.",

    # firebird.MATVARIANT (Specific Versions/Parts)
    "MVA_ID": "Primärschlüssel: Eindeutige ID für diese spezifische Teilevariation.",
    "MVA_MAT_ID": "Eltern-Link: Fremdschlüssel zurück zur Tür-Stammkategorie (MATROOT).",
    "MVA_ITEMNR": "Artikelnummer: Technische Nummer für Aufträge und Etiketten.",
    "MVA_NORMWEIGHT": "Technische Spezifikation: Standardgewicht für Logistik- und Versandkalkulation.",
    "MVA_TYPE": "Variantentyp: Definiert, ob es sich um eine Standardversion oder ein Spezialteil handelt.",
    "MVA_XSTATUS": "Lebenszyklus: Aktueller Verfügbarkeitsstatus (Aktiv, Veraltet, Intern).",
    "MVA_STOCKITEM": "Lagersteuerung: Flag, ob diese Variante im Inventar geführt wird.",
    "MVA_REORDERPOINT": "Logistik: Mindestlagerbestand, bevor eine Nachbestellung ausgelöst wird.",

    # firebird.MATPRICES (Costing)
    "MPC_ID": "Primärschlüssel: Eindeutige Kennung für diesen Preiseintrag.",
    "MPC_PRICE": "Finanzen: Aktuell gültiger Einkaufs- oder Herstellungspreis.",
    "MPC_PRICEDATE": "Gültigkeit: Der Zeitstempel, ab dem dieser spezifische Preis wirksam wurde.",
    "MPC_MQU_ID": "Einheiten-Link: Verweist auf die Maßeinheit für diesen Preis.",
    "MPC_PE": "Preiseinheit: Die Menge, auf die sich der Preis bezieht (z. B. Preis pro 100 Einheiten).",

    # firebird.MATERIALUSEDITEMS (Repair Consumption)
    "MUI_ID": "Primärschlüssel: Datensatz für einen spezifischen Materialverbrauch.",
    "MUI_QUANTITY": "Verbrauch: Materialmenge, die in einer Reparatur verwendet wurde.",
    "MUI_PRICEPERUNIT": "Transaktionskosten: Preis pro Einheit zum Zeitpunkt des Verbrauchs.",
    "MUI_MVA_ID": "Teile-Link: Verweis auf die spezifische Materialvariante, die verwendet wurde.",

    # firebird.BASIC_MAT (Technical Specifications)
    "BMA_ID": "Primärschlüssel: Eindeutige ID für technische Kerneigenschaften des Materials.",
    "BMA_SPECWEIGHT": "Dichte: Spezifisches Gewicht für Konstruktion und Strukturanalyse.",
    "BMA_DESIGNATION": "Technische Bezeichnung: Ingenieursbezeichnung des Rohstoffs (z.B. Aluminiumlegierung).",
    # --- Wages / Employee Context ---
    "AVW_WAGERATE": "Lohnsatz: Stündliche Kosten des zugewiesenen Türprüfers.",
    "EMV_WAGE_RATE": "Spezialsatz: Spezielle stündliche Kosten für einen Techniker."
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTROSPECT_PATH = os.path.join(BASE_DIR, 'json', 'introspect.json')
BI_METADATA_PATH = os.path.join(BASE_DIR, 'json', 'bi_metadata.json')

st.set_page_config(page_title="Material Domain Explorer", layout="wide")

@st.cache_data
def load_material_context():
    with open(INTROSPECT_PATH, 'r') as f:
        introspect = json.load(f)
    
    bi_map = {}
    if os.path.exists(BI_METADATA_PATH):
        with open(BI_METADATA_PATH, 'r') as f:
            bi_data = json.load(f)
            for item in bi_data.get('measures', []) + bi_data.get('dimensions', []):
                bi_map[f"{item['table']}.{item['column']}"] = item['label']
    
    # Define the core "Material" tables to anchor the view
    anchors = ["firebird.MATROOT", "firebird.MATVARIANT", "firebird.BASIC_MAT", "firebird.MATPRICES"]
    return introspect, bi_map, anchors

@st.cache_resource
def build_material_graph(introspect, anchors):
    G = nx.DiGraph()
    for table_meta in introspect:
        full_name = f"{table_meta['schema']}.{table_meta['table']}"
        color = "#3498db" if full_name in anchors else "#95a5a6"
        size = 25 if full_name in anchors else 15
        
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
        
        G.add_node(full_name, label=table_meta['table'], color=color, size=size, title=tooltip_content)

    for table_meta in introspect:
        source = f"{table_meta['schema']}.{table_meta['table']}"
        for fk in table_meta.get('foreign_keys', []):
            target = f"{fk['ref_schema']}.{fk['ref_table']}"
            if G.has_node(source) and G.has_node(target):
                # Cardinality hint: Usually Many-to-One towards the reference
                G.add_edge(source, target, label="FK", title=f"{fk['column']} -> {fk['ref_column']}")
    return G

@st.cache_data
def get_related_tables_by_topic(introspect, target_topic, topic_keywords):
    related_tables = []
    if target_topic != "None":
        keywords = topic_keywords[target_topic]
        for table_meta in introspect:
            table_str = f"{table_meta['table']} {' '.join(table_meta['columns'])}".upper()
            if any(k in table_str for k in keywords):
                related_tables.append(f"{table_meta['schema']}.{table_meta['table']}")
    return related_tables

try:
    # Initialize the termination routine
    start_terminal_listener()

    introspect, bi_labels, anchors = load_material_context()
    G = build_material_graph(introspect, anchors)

    st.title("📦 Material- & Preisdaten-Explorer")
    
    with st.expander("🏢 Geschäftskontext: Was sind 'Materialien'?"):
        st.markdown("""
            In unserer Datenbank werden Materialien in zwei Rollen kategorisiert:
            *   **Stammdaten**: Permanente Definitionen von Türen und Komponenten (`MATROOT`).
            *   **Inventar/Varianten**: Spezifische Versionen oder Lagerartikel (`MATVARIANT`).
            *   **Kalkulation**: Historische und aktuelle Preise (`MATPRICES`).
            
            Nutzen Sie die **Geschäfts-Querverweise** in der Seitenleiste, um Verbindungen zu **Löhnen** oder **Aufträgen** zu finden.
        """)

    # --- Sidebar: Business Logic Jump ---
    st.sidebar.header("Geschäfts-Querverweise")
    target_topic = st.sidebar.selectbox("Materialbeziehungen finden zu:", 
        ["Keine", "Prüferlöhne (Stundensatz)", "Reparatur-/Serviceaufträge", "Tür-Vorlagen", "Gesamt-Reparaturpreise"],
        help="Findet automatisch den kürzesten Pfad zwischen Materialien und dem gewählten Thema.")

    topic_keywords = {
        "Prüferlöhne (Stundensatz)": ["WAGE", "LOHN", "AVW_WAGERATE", "EMV_WAGE_RATE"],
        "Reparatur-/Serviceaufträge": ["COMPLAINT", "MATERIALUSED", "MUI_QUANTITY", "MUI_TOTALPRICE"],
        "Tür-Vorlagen": ["TEMPLATE", "TPL", "SCHABLONE"],
        "Gesamt-Reparaturpreise": ["PRICE", "COST", "ORC_POST_MATERIALCOSTS", "ORC_POST_LABOURCOSTS"]
    }

    related_tables = get_related_tables_by_topic(introspect, target_topic, topic_keywords)
    if related_tables:
        st.sidebar.info(f"{len(related_tables)} Tabellen zu '{target_topic}' gefunden.")

    # --- Section 1: Hierarchical Graph ---
    selected_anchor = st.selectbox("Ankertabelle auswählen", options=anchors)
    
    # Calculate shortest paths from anchor to related tables to find hierarchical position
    if related_tables:
        interesting_nodes = set(anchors)
        for target in related_tables:
            for anchor in anchors:
                try:
                    # Find connection from core material tables to the target business topic
                    path = nx.shortest_path(G, source=anchor, target=target)
                    interesting_nodes.update(path)
                except (nx.NetworkXNoPath, nx.NodeNotFound): continue
        subG = G.subgraph(interesting_nodes)
    else:
        # Show immediate neighborhood of the selected anchor
        nodes = list(G.neighbors(selected_anchor)) + list(G.predecessors(selected_anchor)) + [selected_anchor]
        subG = G.subgraph(nodes)

    # --- Section 2: Layout Columns ---
    main_col, side_info_col = st.columns([3, 1])

    with main_col:
        pv_net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="black", directed=True)
        pv_net.from_nx(subG)
        
        # Highlight path to anchor
        for node in pv_net.nodes:
            if node['id'] == selected_anchor:
                node['color'] = "#e74c3c" # Red for anchor
                node['size'] = 35

        # Use generate_html to avoid unnecessary disk I/O bottlenecks
        path = os.path.join(BASE_DIR, f"tmp_mat_{os.getpid()}.html")
        pv_net.save_graph(path)
        st.iframe(src=os.path.basename(path), height=650)

    # --- Section 3: The "Side Panel" for Attributes ---
    with st.sidebar:
        st.divider()
        st.header("🔍 Attribut-Inspektor")
        current_node = st.selectbox("Tabelle zur Inspektion wählen", options=sorted(list(subG.nodes())))
        
        meta = next((t for t in introspect if f"{t['schema']}.{t['table']}" == current_node), None)
        if meta:
            st.subheader(f"Tabelle: {meta['table']}")
            st.write(f"**Primärschlüssel:** `{', '.join(meta['primary_key'])}` ")
            
            st.markdown("**Spalten-Schema**")
            cols_df = pd.DataFrame(meta['columns_meta'])
            
            # Enhanced Logic: Try full name match, then try matching the suffix (ignoring prefixes like MAT_ or MVA_)
            def get_description(col_name):
                if col_name in COLUMN_DESCRIPTIONS: 
                    return COLUMN_DESCRIPTIONS[col_name]
                suffix = col_name.split('_', 1)[-1] if '_' in col_name else col_name
                return COLUMN_DESCRIPTIONS.get(suffix, "System metadata or internal functional flag.")

            cols_df['Description'] = cols_df['name'].apply(get_description)
            
            for _, row in cols_df.iterrows():
                st.markdown(f"**{row['name']}**")
                st.write(row['Description'])
                with st.expander("Technische Details"):
                    st.caption(f"Typ: {row['data_type']} | Nullwert erlaubt: {row['nullable']}")
            
            st.divider()
            st.markdown("🔗 **Beziehungen**")
            in_edges = G.in_edges(current_node)
            for u, v in in_edges:
                st.caption(f"📥 Referenziert von: **{u}**")
            
            out_edges = G.out_edges(current_node)
            for u, v in out_edges:
                st.caption(f"📤 Referenziert: **{v}**")

except Exception as e:
    import traceback
    st.code(traceback.format_exc())
