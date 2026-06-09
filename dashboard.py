import streamlit as st
import pandas as pd
import plotly.express as px
import json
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
RECIPES_PATH = os.path.join(BASE_DIR, 'json', 'recipes.json')
PERSPECTIVES_PATH = os.path.join(BASE_DIR, 'json', 'perspectives.json')
INTROSPECT_PATH = os.path.join(BASE_DIR, 'json', 'introspect.json')

st.set_page_config(page_title="DB Discovery Heatmap", layout="wide")

start_terminal_listener()

st.title("📊 Datenbank-Entdeckungs-Heatmap")
st.markdown("""
    Diese Heatmap visualisiert die **technische Komplexität** und die **Konfidenz der Entdeckung** Ihrer Datenbank.
""")

with st.expander("📖 Leitfaden: Wie man diese Heatmap liest"):
    st.write("""
        ### 🧩 Visuelle Nomenklatur
        *   **Größe des Rechtecks**: Repräsentiert die **Technische Komplexität**. Je größer die Box, desto mehr Spalten (Attribute) hat die Tabelle.
        *   **Farbe (Rot bis Grün)**: Repräsentiert die **Entdeckungs-Konfidenz**. 
            *   🟢 **Grün**: Das System ist sich sehr sicher, wie diese Tabelle im Geschäftsprozess funktioniert.
            *   🟡 **Gelb**: Basisverbindungen gefunden, benötigt aber manuelle Validierung.
            *   🔴 **Rot**: Hohe Unsicherheit; dies sind oft rein systeminterne Tabellen oder verwaiste Daten.
        
        ### 🛠 Interaktion
        *   **Klicken** Sie auf eine Perspektive (z.B. 'Wartung'), um in deren Tabellen hineinzuzoomen.
        *   **Hover** (Maus darüberhalten): Zeigt die vorgeschlagene **Fall-ID** und **Zeitstempel** an.
    """)

@st.cache_data
def load_data():
    with open(RECIPES_PATH, 'r') as f:
        recipes = json.load(f)
    with open(PERSPECTIVES_PATH, 'r') as f:
        perspectives = json.load(f)
    with open(INTROSPECT_PATH, 'r') as f:
        introspect = json.load(f)
        
    # 1. Map Table -> Column Count (Size)
    col_counts = {f"{item['schema']}.{item['table']}": len(item['columns']) for item in introspect}

    # 1b. Map Table -> Aussagekräftige Attribute für den Treemap-Tooltip
    table_attributes = {}
    exclude_patterns = ["CREATED", "MODIFIED", "XSTATUS"]
    exclude_suffix = "_ID"

    for item in introspect:
        full_name = f"{item['schema']}.{item['table']}"
        meaningful = []
        for col in item.get('columns', []):
            if not any(p in col.upper() for p in exclude_patterns) and not col.upper().endswith(exclude_suffix):
                meaningful.append(col)
            if len(meaningful) >= 8: # Weniger Attribute für die Treemap-Ansicht
                break
        table_attributes[full_name] = ", ".join(meaningful) if meaningful else "N/A"

    # 2. Map Table -> Perspective (Grouping)
    table_to_perspective = {}
    for p in perspectives:
        for at in p['activity_tables']:
            table_to_perspective[at['table']] = p['label']
            
    # 3. Build Dataframe from Recipes
    data = []
    for r in recipes:
        table_name = r['table']
        data.append({
            "Table": table_name,
            "Perspective": table_to_perspective.get(table_name, "Unassigned / Internal"),
            "Confidence": r['confidence'],
            "Columns": col_counts.get(table_name, 1),
            "Case ID": r['case_id_column'],
            "Timestamp": r['timestamp_column'] or "N/A",
            "Attributes": table_attributes.get(table_name, "N/A")
        })
    
    return pd.DataFrame(data)

try:
    df = load_data()

    # Interactive Filters
    selected_perspective = st.sidebar.multiselect(
        "Nach Perspektive filtern", 
        options=df["Perspective"].unique(),
        default=df["Perspective"].unique()[:3] # Default to first few for speed
    )
    
    filtered_df = df[df["Perspective"].isin(selected_perspective)]

    # Create the Treemap
    fig = px.treemap(
        filtered_df,
        path=['Perspective', 'Table'],
        values='Columns',
        color='Confidence',
        color_continuous_scale='RdYlGn', # Red to Green
        hover_data=['Case ID', 'Timestamp', 'Attributes'],
        height=700
    )

    fig.update_layout(margin=dict(t=30, l=10, r=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

    # Detailed Table View
    st.subheader("📋 Details der Entdeckung")
    df_german = filtered_df.rename(columns={
        "Table": "Tabelle",
        "Perspective": "Perspektive",
        "Confidence": "Konfidenz",
        "Columns": "Spalten",
        "Case ID": "Fall-ID",
        "Timestamp": "Zeitstempel"
    })
    st.dataframe(df_german.sort_values(by="Konfidenz"), width="stretch") # Bereits korrigiert

except Exception as e:
    st.error(f"Fehler beim Laden der Dateien: {e}")