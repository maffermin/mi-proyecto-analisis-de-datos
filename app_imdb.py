import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from fechas import (convertir_fechas_ymd, formatear_numero)


from generic_etl import (
    leer_csv,
    validar_columnas,
    eliminar_columnas_vacias,
    eliminar_filas_vacias, 
    limpiar_espacios_texto,
    estandarizar_nulos,
    limpiar_nombres_columnas,
    convertir_numericos
  
    
)

st.set_page_config(
    page_title= "Análisis IMDB",
    page_icon= "🎦",
    layout="wide")

RUTA_DATASET = "messy_IMDB_dataset.csv"

COLUMNAS_ESPERADAS = [
    "IMBD_title_ID",
    "Original_titli_1_2",
    "Release_year",
    "Genri_1_2",
    "Duration",
    "Country",
    "Content_Rating",
    "Director",
    "Income",
    "Votes",
    "Score"

]


COLUMNAS_TEXTO = [
    "IMBD_title_ID",
    "Original_titli_1_2",
    "Genri_1_2",
    "Country",
    "Content_Rating",
    "Director"
]


COLUMNAS_NUMERICAS = [
    "Duration",
    "Income",
    "Votes"
]

COLUMNA_PUNTUACION = ["Score"]

COLUMNAS_FECHA = [ "Release_year"]

ETIQUETAS ={
    "IMBD_title_ID" : "ID_en_IMDB",
    "Original_titli_1_2": "Titulo_Original",
    "Release_year" : "Fecha_estreno",
    "Genri_1_2" : "Genero",
    "Duration" : "Duracion",
    "Country": "Pais",
    "Content Rating" : "Clasificación de contenido",
    "Director" : "Director",
    "Income" : "Recaudacion",
    "Votes" : "Votos",
    "Score" : "Calificacion"
    }



@st.cache_data
def cargar_archivo_csv(ruta:str) -> pd.DataFrame:
    df = leer_csv(ruta, sep = ";", encoding="cp1252", dtype=str)
    df = limpiar_nombres_columnas(df, minusculas= False, reemplazo= "_")
    #st.write("Columnas detectadas:", df.columns.tolist())
    #st.write("Columnas esperadas:", list(COLUMNAS_ESPERADAS))

    
    columnas_faltantes = validar_columnas(df, COLUMNAS_ESPERADAS)
    if columnas_faltantes:
        st.error(f"Faltan estas columnas en el archivo CSV: {', '.join(columnas_faltantes)}")
        st.stop()

    df = eliminar_columnas_vacias(df)
    df = eliminar_filas_vacias(df)
    df = limpiar_espacios_texto(df)
    
    df = estandarizar_nulos(df,["Not Rated", "Unrated", "Approved", "Not Applicable", "-",""], columnas= ["Content_Rating","Duration"] )
    
  
    
    if "Release_year" in df.columns:
        df["Release_year"] = convertir_fechas_ymd(df["Release_year"])

    df = convertir_numericos(df, COLUMNAS_NUMERICAS)
 
    for col in COLUMNA_PUNTUACION:
        df[col] = pd.to_numeric(df[col], errors = "coerce")


    df = df.rename(columns=ETIQUETAS)
    return df

    
data = cargar_archivo_csv(RUTA_DATASET)



st.title("🎬Análisis Integral de la Industria Cinematográfica con Datos de :orange[IMDB]",
text_alignment="center")



#-----------------------------------------
#Barra lateral
st.sidebar.header("🔎Filtros")

generos =list(data["Genero"].unique())
genero_seleccionado = st.sidebar.multiselect("Selecciona uno o más géneros de peliculas: ", generos,
    default=generos)

if genero_seleccionado:
    df_filtrado =data[data["Genero"].isin(genero_seleccionado)]
else:
    df_filtrado = data.copy()

#-------------------------------------
# Métricas Generales
st.header(":orange[Métricas Clave]", text_alignment="center")

col1, col2, col3= st.columns(3)

with col1:
    st.metric("Total de películas regisradas en :orange[IMDB]", len(df_filtrado))

with col2:
    maximo_ingreso = df_filtrado.loc[df_filtrado["Recaudacion"].idxmax()]

    st.metric(
        "💲Película más taquillera",
        value=f"${maximo_ingreso['Recaudacion'] / 1e6:.1f}M",
        delta=maximo_ingreso["Titulo_Original"],
        delta_color="blue")

with col3:
    df_validos = df_filtrado[df_filtrado["Votos"] >= 10000] if (df_filtrado["Votos"] >= 10000).any() else df_filtrado
    maxima_puntuacion = df_validos.loc[df_validos["Calificacion"].idxmax()]       
    st.metric(
    "⭐Película Mejor Calificada",
    value=f"{maxima_puntuacion['Calificacion']:.1f}",
    delta=maxima_puntuacion["Titulo_Original"],
    delta_color="yellow")


st.divider()

st.subheader("🗂️:yellow[Catálogo de Películas]",
text_alignment="center")
st.dataframe(df_filtrado, 
use_container_width=True,
hide_index=True)


st.divider()

st.subheader("💰:orange[Recaudación total y promedio por género]",
text_alignment="center")

df_genero_inversion = (df_filtrado.groupby("Genero")
.agg(ingreso_total =("Recaudacion", "sum"),
    ingreso_promedio=("Recaudacion","mean"),
    cantidad_peliculas=("Recaudacion","count"))
.reset_index()
.sort_values(by="ingreso_promedio", ascending= False)
)
df_genero_inversion["ingreso_promedio"] = df_genero_inversion["ingreso_promedio"].round(2)

st.dataframe(df_genero_inversion,use_container_width=True,
hide_index=True)

fig_ganancian_genero = px.bar(
    df_genero_inversion,
    x= "ingreso_promedio",
    y= "Genero",
    title= "Recaudación total por género",
    labels={"ingreso_promedio":"Recaudación ($)", "Genero":"Género de Película"},
    color ="Genero"
)

st.plotly_chart(fig_ganancian_genero,use_container_width=True)

st.divider()

st.header(":orange[Concentración de ingresos por título (dependencia de blockbusters)]", text_alignment= "center")
st.write("En el siguiente gráfico, se observa cuánto dependen la recaudación de cada género de un número reducido de títulos o peliculas más taquilleras.")

#Diagrama de Pareto


suma_promedios = df_genero_inversion["ingreso_promedio"].sum()

df_genero_inversion["pct_acumulado"] = (df_genero_inversion["ingreso_promedio"].cumsum() / suma_promedios
) * 100


fig = make_subplots(specs=[[{"secondary_y": True}]])

# Barras: ingreso promedio por género
fig.add_trace(
    go.Bar(
        x=df_genero_inversion["Genero"],
        y=df_genero_inversion["ingreso_promedio"],
        name="Ingreso promedio",
        customdata=df_genero_inversion["cantidad_peliculas"],
        hovertemplate="<b>%{x}</b><br>Promedio: %{y:,.2f}<br>Títulos: %{customdata}<extra></extra>",
    ),
    secondary_y=False,
)

# Línea: % acumulado sobre la suma de promedios
fig.add_trace(
    go.Scatter(
        x=df_genero_inversion["Genero"],
        y=df_genero_inversion["pct_acumulado"],
        name="% Acumulado",
        mode="lines+markers",
        hovertemplate="<b>%{x}</b><br>% Acumulado: %{y:.2f}%<extra></extra>",
    ),
    secondary_y=True,
)

fig.add_hline(
    y=80,
    line_dash="dash",
    secondary_y=True,
    annotation_text="80%",
)

fig.update_layout(
    title="Concentración de ingreso promedio por género",
    xaxis_title="Género",
    hovermode="x unified",
)
fig.update_yaxes(title_text="Ingreso promedio", secondary_y=False)
fig.update_yaxes(title_text="% Acumulado", range=[0, 105], secondary_y=True)

st.plotly_chart(fig, use_container_width=True)

st.divider()

st.header("📈:orange[Tendencia histórica de estrenos y recaudación anual]", text_alignment="center")
st.write("En el siguiente gráfico, se observa si la recaudación total o promedio por película sube o baja de un año a otro.")


df_filtrado["anio"] = pd.to_datetime(df_filtrado["Fecha_estreno"], errors="coerce").dt.year


df_ingreso_anual = (df_filtrado[df_filtrado["anio"]<= 2026]
.groupby("anio") 
.agg(ingreso_total_anual=("Recaudacion", "sum"),
promedio_recaudacion_anual=("Recaudacion","mean")
)
.reset_index()
.sort_values(by="anio", ascending=True)
)


df_ingreso_anual["variacion_interanual"]= (df_ingreso_anual["ingreso_total_anual"].pct_change() * 100).round(2)
df_ingreso_anual["promedio_recaudacion_anual"] = df_ingreso_anual["promedio_recaudacion_anual"].round(2)

fig_variacion_anual = px.line(df_ingreso_anual,
    x="anio",
    y=["ingreso_total_anual", "promedio_recaudacion_anual"],
    markers=True,
    labels={"anio": "Año", "value": "Recaudación ($)"},
    title="Recaudación anual (total y promedio)",
)
st.plotly_chart(fig_variacion_anual, use_container_width=True)


st.divider()

st.header("📈:orange[Recepción de audiencia y demanda]", text_alignment= "center")

corr_score = df_filtrado["Calificacion"].corr(df_filtrado["Recaudacion"])
corr_votes = df_filtrado["Votos"].corr(df_filtrado["Recaudacion"])

if corr_score < 0.3:
    cs = "Correlación débil"
elif corr_score >= 0.3 and corr_score <= 0.7:
    cs = "Correlación moderada"
else:
    cs = "Correlación fuerte"


if corr_votes < 0.3:
    cv= "Correlación débil"
elif corr_votes >= 0.3 and corr_votes <= 0.7:
    cv = "Correlación moderada"
else:
    cv = "Correlación fuerte"
st.write("En el siguiente análisis se evalúa si una mejor calificación o mayor popularidad (votos) se traduce en mayor recaudación en taquilla por género.")

col1, col2 = st.columns(2)
col1.metric("Calificación vs. Recaudación", f"{corr_score:.2f}", delta= cs, delta_color= "off")
col2.metric("Cantidad de votos vs. Recaudación", f"{corr_votes:.2f}", delta= cv, delta_color= "off")

# 2. Gráfico de dispersión sencillo
fig_scatter = px.scatter(
    df_filtrado,
    x="Calificacion",
    y="Recaudacion",
    size="Votos",
    color="Genero",
    hover_name="Titulo_Original",
    labels={
        "Calificacion": "Calificación",
        "Recaudacion": "Recaudación",
        "Votos": "Votos",
        "Titulo_Original": "Película",
    },
    title="Calificación vs. Recaudación ($)",
)
st.plotly_chart(fig_scatter, use_container_width=True)

st.divider()
st.header("🌏:orange[Ranking de países con mayor producción cinematográfica]",text_alignment="center")

df_paises_filtrado=(data.groupby("Pais")
.agg(cantidad_peliculas_pais=("Recaudacion","count"))
.reset_index()
.sort_values(by="cantidad_peliculas_pais", ascending= False)
)

fig_paises = px.bar(
    df_paises_filtrado,
    x= "cantidad_peliculas_pais",
    y= "Pais",
    title= "Top países productores por volumen de estrenos",
    labels={"cantidad_peliculas_pais":"Cantidad de películas", "Pais":"País"},
    color ="Pais"
)
st.plotly_chart(fig_paises, use_container_width=True)

st.divider()
st.header("🌏:orange[Especialización y rendimiento comercial por país y género]",text_alignment="center")

# 1. Selector de métrica para explorar distintos ángulos
metrica_opcion = st.selectbox(
    "Selecciona la métrica a visualizar:",
    ["Recaudación promedio", "Recaudación total", "Cantidad de películas", "Puntuación promedio"],
)

mapa_metricas = {
    "Recaudación promedio": ("Recaudacion", "mean", "$,.0f"),
    "Recaudación total": ("Recaudacion", "sum", "$,.0f"),
    "Cantidad de películas": ("ID_en_IMDB", "count", ",.0f"),
    "Puntuación promedio": ("Calificacion", "mean", ".1f"),
}
col_val, func_agg, formato_num = mapa_metricas[metrica_opcion]

# 2. Filtrar Top 10 países y Top 8 géneros con más títulos para evitar saturación
top_paises = df_filtrado["Pais"].value_counts().head(10).index
top_generos = df_filtrado["Genero"].value_counts().head(8).index

df_top = df_filtrado[
    df_filtrado["Pais"].isin(top_paises) & df_filtrado["Genero"].isin(top_generos)
]

# 3. Crear matriz cruzada (País en filas × Género en columnas)
matriz_pais_genero = pd.pivot_table(
    df_top,
    values=col_val,
    index="Pais",
    columns="Genero",
    aggfunc=func_agg,
    fill_value=0,
)

# 4. Mapa de calor
fig_heatmap = px.imshow(
    matriz_pais_genero,
    text_auto=formato_num,
    aspect="auto",
    color_continuous_scale="Blues",
    labels={
        "x": "Género",
        "y": "País de origen",
        "color": metrica_opcion,
    },
    title=f"{metrica_opcion} por país productor y género",
)
st.plotly_chart(fig_heatmap, use_container_width=True)