import re
import unicodedata

def normalizar_texto(texto):
    texto = unicodedata.normalize("NFD", str(texto).casefold())
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))
    return re.sub(r"\s+", " ", texto).strip()

FOROS_DE_CONSULTA = ("consultas", "sincronico")

PATRON_APERTURA = re.compile(
    r"\b(?:este espacio (?:esta|estara) disponible|"
    r"habilitamos este espacio|en este foro (?:podran|les proponemos)|"
    r"les damos la bienvenida)\b"
)

PATRON_FIRMA_TUTORIA = re.compile(
    r"\b(?:equipo de tutoria|equipo tutorial|equipo de tutoras)\b"
    r"[\s.!¡,]*$"
)

PATRON_SEGUIMIENTO = re.compile(
    r"\b(?:me pasa lo mismo|me sucede lo mismo|"
    r"tengo la misma duda|tengo el mismo problema|"
    r"ya pude|ya lo resolvi|gracias por (?:la respuesta|la ayuda|la aclaracion))\b"
)

PATRON_CONSULTA = re.compile(
    r"\b(?:consulto|queria consultar|quisiera consultar|tengo una duda|"
    r"no encuentro|no pude|no puedo|no me (?:deja|permite|aparece)|"
    r"podrian (?:ayudarme|habilitar|indicar)|"
    r"queria saber|quisiera saber|tengo un inconveniente|me figura pendiente|mi consulta es|"
    r"no (?:figura|carga|funciona|se registra|abre)|donde (?:subo|entrego|descargo|encuentro)|"
    r"como (?:hago|recupero|entrego|subo|accedo)|hasta cuando)\b"
)

def funcion_del_mensaje(fila):
    texto = normalizar_texto(fila.mensaje)

    if fila.posicion_hilo == "Inicio de hilo" and PATRON_APERTURA.search(texto):
        return "Apertura"

    if PATRON_FIRMA_TUTORIA.search(texto) or re.search(
        r"^(?:hola[^.!]{0,50}[.!,: ]+)?(?:gracias por (?:tu|su) consulta|revisamos (?:tu|su) perfil|te pedimos que|les recordamos que|les informamos que)", texto
    ):
        return "Tutoría identificada por firma"

    if fila.tipo_foro in FOROS_DE_CONSULTA:
        if re.search(r"\b(?:me pasa lo mismo|me sucede lo mismo|misma situacion|misma solicitud|misma duda|mismo problema)\b", texto) and not PATRON_CONSULTA.search(texto):
            return "Adhesión"
        if PATRON_SEGUIMIENTO.search(texto) and not PATRON_CONSULTA.search(texto):
            return "Seguimiento"
        if PATRON_CONSULTA.search(texto) or "?" in texto:
            return "Consulta candidata"
        return "Revisar función"

    if fila.tipo_foro == "sin_clasificar":
        return "Revisar función"

    return "Intervención en actividad"

ACTIVIDADES = {
    "Cuestionario o evaluación": r"cuestionarios?|evaluaci[oó]n(?: final)?|autoevaluaci[oó]n|examen",
    "Foro o Padlet": r"foros?|padlet|laboratorio de prompts",
    "Encuentro sincrónico": r"(?:encuentro |clase )?sincr[oó]nicos?|asistencia|grabaci[oó]n",
    "Trabajo o entrega": r"trabajos?(?: finales?)?|entregas?|dec[aá]logo|tareas?",
    "Material o consigna": r"material(?:es)?|consignas?|videos?|hoja de ruta|cronograma",
    "Archivos adjuntos": r"adjunt[oa]s?|archivos?|imagenes|imagen|pdf|capturas?",
    "Conectividad": r"internet|conectividad|sin senal|mala conexion",
    "Encuesta": r"encuestas?|formularios? de (?:inicio|cierre)",
    "Certificación": r"certificad[oa]s?|certificaci[oó]n|constancia",
    "Progreso en el campus": r"avance|progreso|porcentaje|finalizaci[oó]n",
    "Campus o enlace": r"campus|plataforma|enlace|conexi[oó]n|link",
}

REGLAS = [
    ("Reapertura o prórroga", "Obtener más tiempo o recuperar el acceso",
     r"prorroga|extender|ampliar el (?:tiempo|plazo)|volver a abrir|reabr\w+|habilitar nuevamente"),
    ("Discrepancia de fechas", "Aclarar qué fecha corresponde",
     r"cerro (?:antes|dos dias antes)|fechas? (?:distintas?|diferentes?)|(?:cierra|cerro|hasta).{0,65}pero.{0,55}(?:cronograma|hoja de ruta|fecha|hasta)|(?:cronograma|hoja de ruta).{0,65}pero.{0,55}(?:cierra|cerro|hasta)"),
    ("Plazo poco claro o vencido", "Confirmar hasta cuándo se puede completar",
     r"hasta cuando|fecha (?:limite|final|de cierre)|(?:ya |se )?cerro|esta cerrad[oa]|plazo vencido"),
    ("Dificultad para ubicar la actividad", "Encontrar dónde ingresar",
     r"no (?:lo |la )?(?:encuentro|localizo|veo|visualizo)|no (?:me )?aparece|donde (?:esta|ingreso|encuentro|se encuentra)|donde (?:puedo|hay que) (?:entrar|ingresar)|no se donde"),
    ("Problema para completar la actividad", "Poder ingresar o completar el paso",
     r"no (?:me )?(?:deja|permite)|no (?:puedo|pude) (?:acceder|ingresar|entrar|hacer|realizar|rendir|completar|publicar|participar|abrir)|error al|no (?:carga|funciona)"),
    ("Resultado o registro incierto", "Confirmar que se guardó o acreditó",
     r"0\s*%|revision no permitida|(?:no|sin) (?:se registra|figura|aparece|calificacion|nota)|(?:figura|marca|aparece).{0,25}(?:pendiente|incomplet[oa])|(?:fue|quedo|se) (?:recibid[oa]|registrad[oa]|guardo)|donde (?:veo|consulto) (?:mi |la )?(?:nota|calificacion)"),
    ("Asistencia o recuperación", "Saber cómo recuperar o acreditar el encuentro",
     r"no (?:pude|puedo) (?:asistir|conectarme)|recuperar|(?:registrar|acreditar) (?:la |mi )?asistencia|ver(?:lo)? (?:despues|en diferido)|presentar certificado"),
    ("Entrega o publicación", "Saber dónde o cómo entregar o publicar",
     r"(?:como|donde) (?:hago para )?(?:subo|subir|entrego|entregar|publico|publicar|participar|intervenir|adjunto|adjuntar)|no (?:puedo|pude) (?:subir|entregar|adjuntar)"),
    ("Requisitos o pasos a seguir", "Entender qué falta o qué es obligatorio",
     r"(?:es|era) obligator\w+|tengo que (?:hacer|completar|participar)|puedo (?:avanzar|seguir)|me (?:falta|estara faltando)|que (?:tengo|hay) que hacer|no (?:entiendo|entendi) (?:la consigna|como)|da por finalizada"),
    ("Acceso al certificado", "Saber cuándo o cómo obtener la constancia",
     r"(?:cuando|como|donde) (?:puedo |se puede )?(?:descargar|obtener|retirar)|no (?:puedo|pude) descargar"),
    ("Conectividad", "Resolver un problema de conexión",
     r"sin internet|se corto internet|mala conexion|problemas? de (?:conexion|conectividad)|sin senal"),
    ("Falta un archivo o material", "Obtener el recurso necesario",
     r"no (?:esta|veo) adjunt[oa]|(?:archivo|imagen) (?:faltante|no adjunt[oa])|falta (?:el archivo|la imagen|el material)"),
]

def patron_entero(expresion):
    return re.compile(r"\b(?:" + normalizar_texto(expresion) + r")\b")

objetos = {nombre: patron_entero(patron) for nombre, patron in ACTIVIDADES.items()}

reglas = [(nombre, necesidad, patron_entero(patron)) for nombre, necesidad, patron in REGLAS]

def frases_originales(mensaje):
    # Conserva ortografía y puntuación de la exportación limpia.
    return [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", mensaje) if x.strip()]

def codificar_mensaje(mensaje):
    resultados = []
    anterior = ""
    for frase in frases_originales(mensaje):
        texto = normalizar_texto(frase)
        for dificultad, necesidad, regla in reglas:
            for señal in regla.finditer(texto):
                candidatos = []
                for actividad, patron in objetos.items():
                    for objeto in patron.finditer(texto):
                        distancia = max(objeto.start() - señal.end(), señal.start() - objeto.end(), 0)
                        if distancia <= 75:
                            candidatos.append((distancia, actividad))

                # Solo reutiliza la frase anterior si hay un referente explícito.
                evidencia = frase
                if not candidatos and re.search(r"\b(?:eso|esa actividad|ese encuentro|ese archivo|ese enlace)\b|^\s*(?:no |y )?(?:lo|la) (?:puedo|encuentro|veo|permite)", texto):
                    referencias = [nombre for nombre, patron in objetos.items() if patron.search(anterior)]
                    if len(referencias) == 1:
                        candidatos = [(0, referencias[0])]
                        evidencia = frase_previa + " " + frase
                cercanas = {nombre for distancia, nombre in candidatos
                            if distancia == min(d for d, _ in candidatos)}
                actividad = next(iter(cercanas)) if len(cercanas) == 1 else "Sin actividad inequívoca"
                if dificultad == "Acceso al certificado" and actividad != "Certificación":
                    continue
                resultados.append((actividad, dificultad, necesidad, evidencia, señal.group()))
        anterior = texto
        frase_previa = frase

    # Una discrepancia explícita explica mejor ese evento que el mero cierre.
    discrepancias = {(a, f) for a, d, _, f, _ in resultados if d == "Discrepancia de fechas"}
    return [r for r in resultados if r[1] != "Plazo poco claro o vencido" or (r[0], r[3]) not in discrepancias]

def categoria_consulta(actividad, dificultad, evidencia):
    texto = normalizar_texto(evidencia)
    if dificultad in {"Reapertura o prórroga", "Discrepancia de fechas", "Plazo poco claro o vencido"}:
        return "Plazos y prórrogas"
    if actividad == "Conectividad" or dificultad == "Conectividad":
        return "Conectividad"
    if actividad == "Certificación" or dificultad == "Acceso al certificado":
        return "Certificación"
    if actividad == "Encuentro sincrónico" or dificultad == "Asistencia o recuperación":
        return "Asistencia a sincrónicos"
    if actividad == "Archivos adjuntos" or re.search(r"\b(?:adjuntar|adjunto|archivo)\b", texto) and dificultad == "Entrega o publicación":
        return "Archivos adjuntos"
    if dificultad == "Requisitos o pasos a seguir" or re.search(r"\bconsignas?\b", texto) and "entiend" in texto:
        return "Consignas"
    if actividad == "Cuestionario o evaluación" or re.search(r"\b(?:nota|calificacion)\b", texto):
        return "Cuestionarios y calificaciones"
    if dificultad == "Resultado o registro incierto" or actividad == "Progreso en el campus":
        return "Registro de avance"
    if actividad == "Foro o Padlet":
        return "Acceso a foros"
    if actividad in {"Campus o enlace", "Material o consigna"} or dificultad == "Falta un archivo o material":
        return "Acceso y formatos"
    return "Otros o sin evidencia suficiente"