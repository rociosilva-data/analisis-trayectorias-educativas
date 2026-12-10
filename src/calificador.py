import re
import unicodedata
import pandas as pd

def normalizar_encabezado(valor):
    texto = " ".join(str(valor).split()).casefold()
    return "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto)
        if not unicodedata.combining(letra)
    )

def normalizar_dni(valor):
    if pd.isna(valor):
        return None

    texto = re.sub(r"\.0$", "", str(valor).strip())
    texto = re.sub(r"[.\s-]", "", texto)
    return texto if re.fullmatch(r"[0-9]+", texto) else None

def buscar_columna(tabla, opciones):
    candidatas = [
        columna for columna in tabla.columns
        if normalizar_encabezado(columna) in opciones
    ]
    if len(candidatas) != 1:
        raise ValueError(
            f"Se esperaba una columna entre {sorted(opciones)}. "
            f"Se encontraron {len(candidatas)}."
        )
    return candidatas[0]

def elegir_calificador(carpeta):
    archivos = sorted(
        archivo for archivo in carpeta.glob("*.xlsx")
        if archivo.is_file() and not archivo.name.startswith("~$")
    )
    fuentes = [
        archivo for archivo in archivos
        if archivo.stem.casefold().endswith("_fuente")
    ]

    if len(fuentes) == 1:
        return fuentes[0]
    if len(archivos) == 1:
        return archivos[0]
    if not archivos:
        raise FileNotFoundError(f"No hay Excel en {carpeta}")

    nombres = ", ".join(archivo.name for archivo in archivos)
    raise ValueError(f"No se puede identificar un único calificador: {nombres}")

def preparar_participantes(tabla):
    candidatas = [
        columna for columna in tabla.columns
        if normalizar_encabezado(columna) in {"dni", "numero de dni"}
    ]
    if not candidatas:
        raise ValueError("No se encontró una columna de DNI en Participantes")

    dni = tabla[candidatas[0]].map(normalizar_dni).astype("string")

    for columna in candidatas[1:]:
        otro_dni = tabla[columna].map(normalizar_dni).astype("string")
        conflictos = (
            dni.notna() & otro_dni.notna() & dni.ne(otro_dni).fillna(False)
        )
        if conflictos.any():
            raise ValueError(
                f"Las columnas de DNI difieren en {int(conflictos.sum())} filas"
            )
        dni = dni.combine_first(otro_dni)

    control = tabla.copy()
    if "DNI" not in control.columns:
        control["DNI"] = dni
    control["DNI_NORMALIZADO"] = dni
    return control

def leer_hoja_calificador(excel, hoja):
    vista = excel.parse(sheet_name=hoja, header=None)
    fila_encabezado = None

    for posicion, fila in enumerate(vista.itertuples(index=False, name=None)):
        encabezados = {normalizar_encabezado(valor) for valor in fila}
        if encabezados & {"dni", "numero de dni"} and "calificacion final" in encabezados:
            fila_encabezado = posicion
            break

    if fila_encabezado is None:
        raise ValueError("No se encontró una fila con DNI y Calificación final")

    tabla = excel.parse(sheet_name=hoja, header=fila_encabezado)
    tabla.columns = [" ".join(str(columna).split()) for columna in tabla.columns]

    columna_dni = buscar_columna(tabla, {"dni", "numero de dni"})
    columna_estado = buscar_columna(tabla, {"calificacion final"})
    columna_ingreso = buscar_columna(
        tabla,
        {"ingreso al campus", "ingreso al aula", "ultimo ingreso al campus"},
    )

    tabla = tabla.rename(columns={
        columna_dni: "DNI",
        columna_estado: "CALIFICACIÓN FINAL",
        columna_ingreso: "Ingreso al campus",
    })

    # Quitar filas vacías de la plantilla antes de calcular los totales.
    campos_registro = {
        "dni", "nombre", "apellido", "apellido(s)", "apellidos",
        "calificacion final", "ingreso al campus",
    }
    columnas_datos = [
        columna for columna in tabla.columns
        if normalizar_encabezado(columna) in campos_registro
    ]
    tiene_datos = tabla[columnas_datos].apply(
        lambda serie: serie.astype("string").fillna("").str.strip().ne("")
    ).any(axis=1)
    tabla = tabla.loc[tiene_datos].copy()

    tabla["DNI_NORMALIZADO"] = tabla["DNI"].map(normalizar_dni)
    tabla["ESTADO_FINAL"] = (
        tabla["CALIFICACIÓN FINAL"].astype("string").str.strip().str.upper()
    )
    tabla["INGRESO_CAMPUS"] = (
        tabla["Ingreso al campus"].astype("string").str.strip().str.upper()
    )

    return tabla, fila_encabezado + 1