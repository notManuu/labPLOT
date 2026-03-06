import streamlit as st
import data_loader as dl
import analysis as an
import visualization as vis

st.set_page_config(page_title="Plataforma de Analisis DSP", layout="wide", initial_sidebar_state="expanded")

if 'df' not in st.session_state:
    st.session_state.df = None
if 'archivo_actual' not in st.session_state:
    st.session_state.archivo_actual = None

st.sidebar.title("Navegacion del Proyecto")
menu = st.sidebar.radio(
    "Selecciona una fase de analisis:",
    ("1. Gestor de Datos", "2. Acondicionamiento de Senal", "3. Analisis en Frecuencia y Picos", "4. Reporte y Exportacion")
)
st.sidebar.divider()
st.sidebar.info("Plataforma de procesamiento digital orientada al analisis de transitorios y metodos numericos.")

if menu == "1. Gestor de Datos":
    st.title("Gestor de Datos e Importacion")
    st.write("Sube los registros capturados por el osciloscopio. El sistema omitira los metadatos iniciales del equipo Tektronix de forma automatica.")
    
    archivo_subido = st.file_uploader("Selecciona tu archivo de datos (.csv, .xlsx)", type=["csv", "xlsx", "xls"])
    
    if archivo_subido is not None:
        if st.session_state.archivo_actual != archivo_subido.name:
            df_cargado = dl.load_file(archivo_subido)
            if df_cargado is not None:
                st.session_state.df = df_cargado
                st.session_state.archivo_actual = archivo_subido.name
                st.success(f"Archivo '{archivo_subido.name}' cargado en memoria exitosamente.")
                
    if st.session_state.df is not None:
        st.subheader("Inspeccion del conjunto de datos")
        st.write("Verifica que las columnas 'TIME' y 'CH1' (u otros canales) se hayan cargado correctamente con valores numericos.")
        col1, col2 = st.columns([2, 1])
        with col1:
            st.dataframe(st.session_state.df, height=300)
        with col2:
            st.write("Resumen de Variables")
            st.dataframe(st.session_state.df.dtypes.rename("Tipo"), use_container_width=True)

elif menu == "2. Acondicionamiento de Senal":
    st.title("Acondicionamiento y Filtrado")
    if st.session_state.df is None:
        st.warning("Por favor, carga un archivo en el Gestor de Datos primero.")
    else:
        df = st.session_state.df
        columnas = df.columns.tolist()
        
        with st.expander("Transformador de Corriente (TC) Magnelab", expanded=True):
            st.write("Aplica la constante de transferencia del sensor para convertir la tension a corriente real.")
            
            modelos_tc = {
                "CT-E5.0": 5.0, "CT-E2.5": 2.5, "CT-E1.0": 1.0, 
                "CT-E0.5": 0.5, "CT-E0.25": 0.25, "CT-E0.1": 0.1, 
                "CT-E0.05": 0.05, "Personalizado...": None
            }
            
            col_tc1, col_tc2 = st.columns(2)
            with col_tc1:
                col_tension = st.selectbox(
                    "Canal de medicion (Ej. CH1)", 
                    ["Seleccionar..."] + columnas, 
                    help="Selecciona la columna del osciloscopio que contiene la tension medida por el TC. Generalmente es 'CH1'."
                )
            with col_tc2:
                modelo_seleccionado = st.selectbox(
                    "Modelo del TC", 
                    list(modelos_tc.keys()),
                    help="Selecciona el modelo exacto del transformador utilizado en la practica."
                )
            
            if modelo_seleccionado == "Personalizado...":
                sensibilidad = st.number_input("Sensibilidad (V/A)", min_value=0.001, max_value=10.0, value=0.100, format="%.3f")
            else:
                sensibilidad = modelos_tc[modelo_seleccionado]
                st.info(f"Sensibilidad teorica a aplicar: {sensibilidad} V/A")
                
            if col_tension != "Seleccionar..." and st.button("Calcular Corriente Absoluta"):
                st.session_state.df["Corriente (A)"] = df[col_tension] / sensibilidad
                st.success("Conversion exitosa. Se ha generado la variable 'Corriente (A)'.")
                st.rerun()

        with st.expander("Filtro Digital Savitzky-Golay", expanded=True):
            st.markdown("Ajusta un polinomio de orden bajo a subconjuntos de datos adyacentes utilizando el metodo de minimos cuadrados. Ideal para preservar picos transitorios.")
            st.latex(r"y_j = \sum_{i=-\frac{m-1}{2}}^{\frac{m-1}{2}} C_i x_{j+i}")
            
            col_s1, col_s2, col_s3 = st.columns(3)
            with col_s1:
                col_suavizar = st.selectbox(
                    "Senal de entrada a suavizar", 
                    ["Seleccionar..."] + df.columns.tolist(),
                    help="Selecciona la senal con ruido. Puedes elegir la tension original ('CH1') o la 'Corriente (A)' recien calculada."
                )
            with col_s2:
                ventana = st.number_input("Longitud de ventana (N)", min_value=3, value=21, step=2, help="Cantidad de puntos a evaluar. Debe ser impar. Para transitorios se recomiendan valores entre 11 y 31.")
            with col_s3:
                orden = st.number_input("Orden polinomial (M)", min_value=1, value=3, step=1, help="Grado del polinomio. Valores de 3 o 4 preservan mejor la altura de los picos. Debe ser menor a la ventana.")
                
            if col_suavizar != "Seleccionar..." and st.button("Ejecutar Filtro"):
                nombre_suavizada = f"{col_suavizar}_SG"
                st.session_state.df[nombre_suavizada] = an.apply_savgol_filter(df[col_suavizar], window_length=ventana, polyorder=orden)
                st.session_state.df[f"Ruido_{col_suavizar}"] = st.session_state.df[col_suavizar] - st.session_state.df[nombre_suavizada]
                st.success("Filtrado completado. Se generaron las variables de senal suavizada y ruido residual.")
                st.rerun()

elif menu == "3. Analisis en Frecuencia y Picos":
    st.title("Extraccion de Caracteristicas y Energia")
    if st.session_state.df is None:
        st.warning("Por favor, carga un archivo en el Gestor de Datos primero.")
    else:
        df = st.session_state.df
        columnas = df.columns.tolist()
        
        st.subheader("Calculo de Potencia y Energia")
        st.write("Calcula la potencia instantanea en Watts y la energia total disipada en Joules mediante integracion numerica (Regla del Trapecio).")
        
        col_p1, col_p2, col_p3 = st.columns(3)
        with col_p1:
            col_t_energia = st.selectbox("Eje Temporal (Ej. TIME)", columnas, key="t_energia", help="Selecciona la base de tiempo del osciloscopio, tipicamente 'TIME'.")
        with col_p2:
            col_tension_energia = st.selectbox("Tension (Ej. CH1)", ["Seleccionar..."] + columnas, key="v_energia", help="Columna de tension. Selecciona preferentemente una senal filtrada si hay mucho ruido.")
        with col_p3:
            col_corriente_energia = st.selectbox("Corriente (A)", ["Seleccionar..."] + columnas, key="i_energia", help="Columna de corriente generada en el paso anterior.")
            
        if col_tension_energia != "Seleccionar..." and col_corriente_energia != "Seleccionar...":
            if st.button("Calcular Potencia y Energia"):
                st.session_state.df["Potencia (Watts)"] = an.calculate_power(df[col_tension_energia], df[col_corriente_energia])
                energia_series, energia_total = an.calculate_energy(df[col_t_energia], st.session_state.df["Potencia (Watts)"])
                
                if energia_series is not None:
                    st.session_state.df["Energia Acumulada (Joules)"] = energia_series
                    st.success(f"Calculos completados. Energia total disipada: {energia_total:.6f} Joules.")
                st.rerun()

        st.divider()
        
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Espectro de Frecuencia (FFT)")
            st.write("Identifica los componentes armonicos principales del transitorio.")
            col_tiempo = st.selectbox("Eje Temporal (Ej. TIME)", columnas, index=0 if "TIME" in columnas else 0, key="fft_t")
            col_amplitud = st.selectbox("Senal a transformar (Ej. CH1)", columnas, key="fft_a")
            
            if st.button("Calcular Transformada"):
                df_fft = an.compute_fft(df[col_tiempo], df[col_amplitud])
                if df_fft is not None:
                    vis.plot_frequency_spectrum(df_fft)
                else:
                    st.error("Error al calcular la FFT. Verifica que el eje temporal sea uniforme.")

        with col2:
            st.subheader("Deteccion de Picos Maximos")
            st.write("Encuentra los valores criticos de tension o corriente en la descarga.")
            col_picos = st.selectbox("Seleccionar senal", columnas, key="picos")
            
            if st.button("Identificar Transitorios"):
                indices = an.find_signal_peaks(df[col_picos])
                if len(indices) > 0:
                    val_max = df[col_picos].iloc[indices].abs().max()
                    st.metric(label="Magnitud Maxima Detectada", value=f"{val_max:.4f}")
                    st.write(f"Se encontraron {len(indices)} alteraciones significativas en la senal.")
                else:
                    st.info("No se detectaron picos con los parametros actuales.")

elif menu == "4. Reporte y Exportacion":
    st.title("Visualizacion Definitiva y Resultados")
    if st.session_state.df is None:
        st.warning("Por favor, carga un archivo en el Gestor de Datos primero.")
    else:
        df = st.session_state.df
        columnas = df.columns.tolist()
        
        tab1, tab2, tab3 = st.tabs(["Grafico General", "Inspeccion de Ruido", "Distribucion"])
        
        with tab1:
            st.write("Crea graficos superpuestos para el documento final.")
            eje_x = st.selectbox("Eje X (Ej. TIME)", columnas, key="gx")
            ejes_y = st.multiselect("Eje Y (Ej. CH1, Corriente (A))", columnas, key="gy")
            if ejes_y:
                vis.plot_interactive_line(df, eje_x, ejes_y)

        with tab2:
            st.write("Evalua la eficacia del filtrado comparando la senal original contra la resultante y analizando el residuo extraido.")
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                t_col = st.selectbox("Tiempo (Ej. TIME)", columnas, key="t_ruido")
            with c2:
                o_col = st.selectbox("Original (Ej. CH1)", columnas, key="o_ruido")
            with c3:
                s_col = st.selectbox("Suavizada (Ej. CH1_SG)", columnas, key="s_ruido")
            with c4:
                n_col = st.selectbox("Residuo (Ej. Ruido_CH1)", columnas, key="n_ruido")
                
            if st.button("Generar Panel de Inspeccion"):
                vis.plot_signal_and_noise(df, t_col, o_col, s_col, n_col)
                
        with tab3:
            col_hist = st.selectbox("Selecciona una variable para ver su distribucion", columnas)
            if st.button("Generar Histograma"):
                vis.plot_histogram(df, col_hist)
                
        st.divider()
        st.subheader("Exportar Conjunto de Datos Procesado")
        st.write("Descarga la matriz de datos con todas las variables calculadas (Corriente, Potencia, Energia, Senales suavizadas, Ruido).")
        csv_data = dl.convert_df_to_csv(df)
        st.download_button(
            label="Descargar Resultados (CSV)",
            data=csv_data,
            file_name="Datos_Procesados_Laboratorio.csv",
            mime="text/csv"
        )