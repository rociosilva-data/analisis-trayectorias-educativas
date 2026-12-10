import re
import unicodedata
from datetime import date,datetime
import pandas as pd

REGLAS_CUESTIONARIOS_POR_COHORTE = {}

def normalizar_nombre_columna(nombre):
    texto = unicodedata.normalize("NFD", str(nombre).casefold())
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()

def buscar_columna_cuestionario(df, opciones):
    for opcion in opciones:
        nombre = normalizar_nombre_columna(opcion)
        candidatas = [
            columna for columna in df.columns
            if normalizar_nombre_columna(columna) == nombre
        ]

        if len(candidatas) > 1:
            raise ValueError(f"Encabezado ambiguo en el cuestionario: {opcion}")

        if candidatas:
            return candidatas[0]

    return None

def limpiar_dni(serie):
    texto = (
        serie.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.replace(r"[.\s-]", "", regex=True)
    )
    return texto.where(texto.str.fullmatch(r"[0-9]+", na=False))

def limpiar_mail(serie):
    return serie.astype("string").str.strip().str.lower().replace("", pd.NA)

def limpiar_nota(serie):
    texto = serie.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")

def detectar_columna_calificacion(df):
    candidatas = [
        columna for columna in df.columns
        if re.fullmatch(
            r"(?:calificacion|nota)(?: \d+(?: \d+)?)?",
            normalizar_nombre_columna(columna),
        )
    ]

    if len(candidatas) > 1:
        raise ValueError(f"Varias columnas de calificación general: {candidatas}")

    return candidatas[0] if candidatas else None

def detectar_columnas_cuestionario(df):
    opciones_por_campo = {
        "dni": ["dni", "numero de dni", "numero de documento", "documento"],
        "mail": ["direccion de correo", "direccion de correo electronico", "email"],
        "estado": ["estado"],
        "comenzado": ["comenzado el", "comenzado", "fecha de inicio"],
        "finalizado": ["finalizado", "finalizado el", "fecha de finalizacion"],
    }

    columnas = {
        campo: buscar_columna_cuestionario(df, opciones)
        for campo, opciones in opciones_por_campo.items()
    }
    columnas["calificacion"] = detectar_columna_calificacion(df)
    return columnas

def clasificar_cuestionario(archivo):
    nombre = normalizar_nombre_columna(archivo.stem)

    if re.search(r"\brecuper(?:atori\w*|amos|acion)\b", nombre):
        tipo = "recuperatorio"
    elif re.search(r"\boptativ[oa]s?\b", nombre):
        tipo = "optativo"
    elif re.search(r"\bobligatori[oa]s?\b", nombre):
        tipo = "obligatorio"
    else:
        tipo = "sin_clasificar"

    encuentro = re.search(
        r"\bsincronic[oa]\s*(?:n\s*)?(\d+)\b",
        nombre,
    )

    return {
        "tipo_actividad": tipo,
        "sincronico": (
            int(encuentro.group(1))
            if tipo == "recuperatorio" and encuentro
            else None
        ),
    }

def reglas_para_archivo_cuestionario(carpeta, archivo):
    reglas = REGLAS_CUESTIONARIOS_POR_COHORTE[carpeta]
    actividad = clasificar_cuestionario(archivo)

    umbral = {
        "obligatorio": reglas["nota_minima_aprobacion"],
        "recuperatorio": reglas["nota_minima_recuperatorio"],
    }.get(actividad["tipo_actividad"])

    return {
        **actividad,
        "max_intentos": reglas["max_intentos"],
        "nota_minima_aprobacion": umbral,
    }

MESES_MOODLE = {
    mes: f"{numero:02d}"
    for numero, mes in enumerate(
        (
            "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre",
            "diciembre",
        ),
        start=1,
    )
}

MESES_MOODLE["setiembre"] = "09"

def parsear_fecha_moodle(serie):
    def convertir(valor):
        if pd.isna(valor):
            return pd.NaT

        if isinstance(valor, (datetime, date, pd.Timestamp)):
            return pd.Timestamp(valor)

        texto = " ".join(str(valor).casefold().split())
        texto = re.sub(
            r"^(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s*",
            "",
            texto,
        )

        fecha_escrita = re.fullmatch(
            r"(\d{1,2})\s+de\s+([a-z]+)\s+de\s+(\d{4})"
            r"\s*,?\s*(?:a las\s+)?(\d{1,2}:\d{2}(?::\d{2})?)",
            texto,
        )
        if fecha_escrita:
            dia, mes, anio, hora = fecha_escrita.groups()
            if mes not in MESES_MOODLE:
                return pd.NaT
            texto = f"{dia}/{MESES_MOODLE[mes]}/{anio} {hora}"

        es_iso = bool(re.match(r"^\d{4}-\d{2}-\d{2}\b", texto))
        return pd.to_datetime(texto, dayfirst=not es_iso, errors="coerce")

    return pd.to_datetime(serie.map(convertir), errors="coerce")

def escala_segun_encabezado(columna):
    coincidencia = re.fullmatch(
        r"(?:calificaci[oó]n|nota)\s*(?:[/:\-]\s*|\s+)"
        r"(\d+(?:[.,]\d+)?)",
        str(columna).strip().lstrip("\ufeff"),
        flags=re.IGNORECASE,
    )
    if coincidencia is None:
        return None
    return float(coincidencia.group(1).replace(",", "."))

def procesar_cuestionario(carpeta, archivo, devolver_intentos=False):
    reglas = reglas_para_archivo_cuestionario(carpeta, archivo)
    max_intentos = reglas["max_intentos"]
    umbral = reglas["nota_minima_aprobacion"]

    base = pd.read_excel(archivo).dropna(how="all").copy()
    columnas = detectar_columnas_cuestionario(base)

    if columnas["dni"] is None and columnas["mail"] is None:
        raise ValueError(f"{archivo.name}: falta una columna de DNI o correo")

    vacia = pd.Series(pd.NA, index=base.index, dtype="string")
    base["DNI_CLAVE"] = (
        limpiar_dni(base[columnas["dni"]])
        if columnas["dni"] is not None else vacia
    )
    base["MAIL_CLAVE"] = (
        limpiar_mail(base[columnas["mail"]])
        if columnas["mail"] is not None else vacia
    )

    # Vincular correos con DNI cuando el mismo archivo muestra una relación única.
    pares = base[["MAIL_CLAVE", "DNI_CLAVE"]].dropna().drop_duplicates()
    pares = pares.loc[~pares["MAIL_CLAVE"].duplicated(keep=False)]
    dni_por_correo = pares.set_index("MAIL_CLAVE")["DNI_CLAVE"]
    dni_vinculado = base["DNI_CLAVE"].combine_first(
        base["MAIL_CLAVE"].map(dni_por_correo).astype("string")
    )
    base["PERSONA_CLAVE"] = ("dni:" + dni_vinculado).combine_first(
        "mail:" + base["MAIL_CLAVE"]
    )

    columna_nota = columnas["calificacion"]
    base["NOTA"] = (
        limpiar_nota(base[columna_nota])
        if columna_nota is not None else pd.NA
    )
    escala = escala_segun_encabezado(columna_nota)
    base["ESCALA_NOTA"] = escala
    base["UMBRAL_APROBACION"] = umbral

    # Los umbrales de la configuración están expresados sobre 10.
    # Con otra escala o sin escala explícita, queda pendiente la aprobación.
    umbral_comparable = umbral is not None and escala == 10

    fechas = pd.Series(pd.NaT, index=base.index, dtype="datetime64[ns]")
    if columnas["comenzado"] is not None:
        fechas = parsear_fecha_moodle(base[columnas["comenzado"]])
    if columnas["finalizado"] is not None:
        fechas = fechas.combine_first(
            parsear_fecha_moodle(base[columnas["finalizado"]])
        )

    base["FECHA_INTENTO"] = fechas
    base["_ORDEN_ORIGINAL"] = range(len(base))
    base = base.sort_values(
        ["PERSONA_CLAVE", "FECHA_INTENTO", "_ORDEN_ORIGINAL"],
        na_position="last",
    )

    # Las filas sin identificación se conservan en el detalle.
    base["INTENTO"] = (
        base.groupby("PERSONA_CLAVE").cumcount().add(1).astype("Int64")
    )
    base["DENTRO_DEL_LIMITE"] = base["INTENTO"].le(max_intentos)
    base["ORDEN_INTENTOS_CON_FECHA"] = (
        base["FECHA_INTENTO"].notna()
        .groupby(base["PERSONA_CLAVE"]).transform("all").astype("boolean")
    )

    base["APROBADO_INTENTO"] = pd.Series(
        pd.NA, index=base.index, dtype="boolean"
    )
    if umbral_comparable:
        tiene_nota = base["NOTA"].notna()
        base.loc[tiene_nota, "APROBADO_INTENTO"] = (
            base.loc[tiene_nota, "NOTA"].ge(umbral)
        )

    base["CUESTIONARIO"] = archivo.stem
    base["TIPO_ACTIVIDAD"] = reglas["tipo_actividad"]
    base["SINCRONICO"] = reglas["sincronico"]

    permitidos = base.loc[base["DENTRO_DEL_LIMITE"].fillna(False)].copy()

    primer_aprobado = (
        permitidos.loc[permitidos["APROBADO_INTENTO"].fillna(False)]
        .groupby("PERSONA_CLAVE")["INTENTO"].min()
    )

    mejor_intento = (
        permitidos.sort_values(
            ["PERSONA_CLAVE", "NOTA", "INTENTO"],
            ascending=[True, False, True],
            na_position="last",
        )
        .drop_duplicates(subset="PERSONA_CLAVE", keep="first")
        .copy()
    )

    mejor_intento["APROBADO_CUESTIONARIO"] = mejor_intento["APROBADO_INTENTO"]
    mejor_intento["PRIMER_INTENTO_APROBADO"] = (
        mejor_intento["PERSONA_CLAVE"].map(primer_aprobado).astype("Int64")
    )

    if devolver_intentos:
        return mejor_intento, base

    return mejor_intento