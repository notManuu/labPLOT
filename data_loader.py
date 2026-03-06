import pandas as pd
import streamlit as st
import io

def load_file(uploaded_file):
    if uploaded_file is None:
        return None
    try:
        file_extension = uploaded_file.name.split('.')[-1].lower()
        if file_extension == 'csv':
            content = uploaded_file.getvalue().decode("utf-8")
            if "Model,TBS" in content or "TIME,CH1" in content:
                lines = content.splitlines()
                skip_rows = 0
                for i, line in enumerate(lines):
                    if line.startswith("TIME"):
                        skip_rows = i
                        break
                df = pd.read_csv(io.StringIO(content), skiprows=skip_rows)
            else:
                df = pd.read_csv(io.StringIO(content))
        elif file_extension in ['xls', 'xlsx']:
            df = pd.read_excel(uploaded_file)
        else:
            st.error("Formato no soportado. Sube un CSV o Excel.")
            return None
        df = df.dropna(how='all')
        return df
    except Exception as e:
        st.error(f"Error al leer el archivo: {e}")
        return None

def convert_df_to_csv(df):
    return df.to_csv(index=False).encode('utf-8')