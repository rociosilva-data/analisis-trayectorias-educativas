# Análisis de trayectorias educativas
Rocío Silva · Análisis de datos e investigación aplicada

Proyecto de portfolio basado en funciones de mis notebooks de seguimiento de formación docente, adaptadas para trabajar con datos creados artificialmente. Los registros, cohortes, resultados y ejemplos del repositorio son ficticios. Las funciones reutilizadas se organizan en módulos independientes; los notebooks son una selección del proceso original.

## Qué resuelve
- Lectura de planillas con encabezados variables, normalización y conciliación de padrones y calificadores.
- Indicadores de aprobación sobre matrícula y sobre ingresos al aula, con control de discrepancias.
- Reconstrucción cronológica de intentos, límite de intentos, identificación de escalas y primer intento aprobado.
- Clasificación de mensajes según función y codificación de dificultades por actividad, preservando la evidencia textual ficticia.

| Notebook | Producto |
|---|---|
| 01_calificador_y_participantes | Indicadores y control de inconsistencias |
| 02_cuestionarios | Métricas de actividades y distribución de intentos |
| 03_foros | Clasificación y ranking de dificultades |

![Aprobación](visualizaciones/aprobacion.png)
![Intentos](visualizaciones/intentos.png)
![Foros](visualizaciones/foros.png)

## Reproducibilidad
Desde la raíz del proyecto, instalar las dependencias y abrir JupyterLab:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab
```

Ejecutar los tres notebooks. Las planillas sintéticas emulan exportaciones de un campus virtual. Las claves numéricas simuladas y los correos example.invalid son ficticios. No se incluyen los notebooks completos del proyecto interno ni sus salidas. El análisis de foros es exploratorio y requiere validación manual con datos reales. Los indicadores son descriptivos y no permiten establecer causalidad.
