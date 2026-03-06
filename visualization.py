import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def plot_interactive_line(df, x_col, y_cols, title="Grafico Principal"):
    if not y_cols:
        st.warning("Selecciona al menos una variable para el eje Y.")
        return
        
    fig = px.line(df, x=x_col, y=y_cols, title=title)
    fig.update_layout(
        xaxis_title=x_col,
        yaxis_title="Amplitud",
        legend_title="Senales",
        hovermode="x unified",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

def plot_signal_and_noise(df, time_col, original_col, smoothed_col, noise_col):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.1, 
                        subplot_titles=("Comparacion de Senales", "Ruido Removido (Residuo)"))

    fig.add_trace(go.Scatter(x=df[time_col], y=df[original_col], name="Original", opacity=0.5), row=1, col=1)
    fig.add_trace(go.Scatter(x=df[time_col], y=df[smoothed_col], name="Suavizada", line=dict(width=2)), row=1, col=1)

    fig.add_trace(go.Scatter(x=df[time_col], y=df[noise_col], name="Ruido", line=dict(color='red', width=1)), row=2, col=1)

    fig.update_layout(height=600, template="plotly_white", hovermode="x unified")
    fig.update_yaxes(title_text="Amplitud", row=1, col=1)
    fig.update_yaxes(title_text="Amplitud (Ruido)", row=2, col=1)
    fig.update_xaxes(title_text=time_col, row=2, col=1)
    
    st.plotly_chart(fig, use_container_width=True)

def plot_frequency_spectrum(df_fft):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_fft['Frecuencia (Hz)'], y=df_fft['Magnitud'], mode='lines'))
    
    fig.update_layout(
        title="Espectro de Frecuencia (FFT)",
        xaxis_title="Frecuencia (Hz)",
        yaxis_title="Magnitud",
        xaxis_type="log",
        yaxis_type="log",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

def plot_histogram(df, column, title="Distribucion de Datos"):
    fig = px.histogram(df, x=column, title=title, marginal="box")
    fig.update_layout(
        xaxis_title=column,
        yaxis_title="Frecuencia",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)