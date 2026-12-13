import pandas as pd
import re

#Convierte cada formtato de mes posible en el dataset a un número especifico
MESES_DICCIONARIO = {
    "jan": 1, "janu": 1, "january": 1, "ene": 1, "enero": 1,
    "feb": 2, "febre": 2, "february": 2, "febrero": 2,
    "mar": 3, "march": 3, "marzo": 3,
    "apr": 4, "april": 4, "abr": 4, "abril": 4,
    "may": 5, "mayo": 5,
    "jun": 6, "june": 6, "junio": 6,
    "jul": 7, "july": 7, "julio": 7,
    "aug": 8, "august": 8, "ago": 8, "agosto": 8,
    "sep": 9, "sept": 9, "september": 9, "set": 9, "setiembre": 9,
    "oct": 10, "october": 10, "octubre": 10,
    "nov": 11, "november": 11, "noviembre": 11,
    "dec": 12, "december": 12, "dic": 12, "diciembre": 12,
}


def _parsear_fecha_mixta(valor):
  # Si la casilla está vacía o no tiene nada escrito, decimos "aquí no hay fecha" (NaT)
  if pd.isna(valor):
    return pd.NaT
  texto = str(valor).strip().lower()
  if not texto:
    return pd.NaT
  
  patron_barra = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", texto)
  if patron_barra:
    # Separamos esos tres números en cajitas: día, mes y año
    dia_txt, mes_txt, anio_txt = patron_barra.groups()
    anio = int(anio_txt)  # Convertimos el año de texto a número

    # Si el año solo tiene 2 números (como "04"), adivinamos si es de 2000 o de 1900
    if len(anio_txt) == 2:
      anio += 2000 if anio <= 68 else 1900

    # Armamos la fecha segura con día/mes/año y la convertimos a fecha real
    return pd.to_datetime(
        f"{int(dia_txt):02d}/{int(mes_txt):02d}/{anio}",
        format="%d/%m/%Y",
        errors="coerce",
    )
  patron_largo = re.search(
      r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-zñáéíóú]+)[,\s]+(?:year\s+)?(\d{4})\b",
      texto,
  )
  if patron_largo:
    # Sacamos día, palabra del mes y año
    dia, mes_txt, anio = patron_largo.groups()
    # Buscamos el número del mes en nuestro diccionario secreto
    mes = MESES_DICCIONARIO.get(mes_txt)
    if mes:
      # Creamos la fecha exacta usando año, mes y día
      return pd.Timestamp(year=int(anio), month=mes, day=int(dia))

  # --- PISTA 3: Fechas cortas como "22 Febre 04" ---
  # Cambiamos comas o muchos espacios por un solo espacio y partimos en pedacitos
  partes = re.sub(r"[,\s]+", " ", texto).split()
  if len(partes) == 3:
    # Tomamos los 3 pedacitos: día, mes y año
    dia_txt, mes_txt, anio_txt = partes
    # Si el día trae "th", "st", "nd" o "rd" al final, se lo quitamos
    dia_limpio = re.sub(r"(st|nd|rd|th)$", "", dia_txt)
    # Buscamos el mes en el diccionario; si no sale exacto, probamos con las 3 primeras letras
    mes = MESES_DICCIONARIO.get(mes_txt, MESES_DICCIONARIO.get(mes_txt[:3]))

    # Revisamos que el día y el año sean números y que hayamos encontrado el mes
    if dia_limpio.isdigit() and anio_txt.isdigit() and mes:
      anio = int(anio_txt)
      # Si el año tiene 2 cifras, completamos con 2000 o 1900
      if len(anio_txt) == 2:
        anio += 2000 if anio <= 68 else 1900
      # Devolvemos la fecha lista
      return pd.Timestamp(year=anio, month=mes, day=int(dia_limpio))

  # --- PISTA 4: Plan de emergencia ---
  # Si la fecha vino de otra forma distinta a las anteriores, dejamos que pandas intente leerla
  # diciéndole que normalmente el día va primero (dayfirst=True)
  return pd.to_datetime(texto, dayfirst=True, errors="coerce")


def convertir_fechas_ymd(serie: pd.Series) -> pd.Series:
  # Pasamos cada fecha de la columna por nuestro traductor de arriba
  fechas_dt = serie.apply(_parsear_fecha_mixta)
  # Finalmente las vestimos todas iguales: AÑO-MES-DÍA (por ejemplo: 1951-03-06)
  return fechas_dt.dt.strftime("%Y-%m-%d")



def formatear_numero(valor, decimales: int = 0) -> str:
  """Formatea un número con '.' para miles y ',' para decimales."""
  if pd.isna(valor):
    return ""
  num = float(valor)
  formato = f"{num:,.{decimales}f}"
  return formato.replace(",", "X").replace(".", ",").replace("X", ".")


