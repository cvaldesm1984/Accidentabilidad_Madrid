![Accident Stats Madrid](https://github.com/user-attachments/assets/f8ebb4d1-9aa5-4976-921f-8cebe3338b26)

# Accidentabilidad en Madrid (2019–2024)

**¿A qué horas es más peligroso circular por Madrid y qué cambia cuando hay alcohol de por medio?**

Análisis exploratorio (EDA) de los accidentes de tráfico registrados por la Policía Municipal de Madrid entre 2019 y 2024. Ejercicio académico del Máster en Data Science & Business Analytics (IMF Business School).

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/cvaldesm1984/Accidentabilidad_Madrid/blob/main/EDA_Accidentes_Madrid.ipynb)

## Qué se hace

- Unificación de los seis ficheros anuales en un único conjunto de datos y limpieza: valores nulos, columnas sin uso y agrupación de categorías (tipo de vehículo, tipo de accidente).
- Positivos en alcohol y drogas: accidentes con implicados positivos en ambas pruebas y tipo de accidente más frecuente con y sin alcohol.
- Accidentes por tipo de vehículo y estado meteorológico.
- Accidentes múltiples: implicados y vehículos por número de expediente.
- Franjas horarias más peligrosas, en días laborables y en fin de semana.
- Evolución anual, fallecidos (causas, horas y tipo de vehículo) y accidentes por distrito.

## Algunos resultados

- **115.632 accidentes distintos** (números de expediente) en el periodo.
- Hay un pico **a las 9 de la mañana** y una franja alta **entre las 14 y las 20 horas**, con el máximo entre las 18 y las 19, coincidiendo con los desplazamientos al trabajo y al colegio y la vuelta a casa. Los fines de semana la distribución es más uniforme.
- **2019 es el año con más accidentes** (21.934). En 2020 bajan a 14.171, coincidiendo con la pandemia, y en 2024 ya son 20.696.
- Hubo **173 fallecidos** en las primeras 24 horas. El tipo de accidente con más víctimas mortales es el **atropello a persona** (74).

## Cómo se cuenta

El fichero original tiene una fila por persona implicada. Los accidentes por hora, año y distrito se cuentan por número de expediente único. Los apartados de tipo de vehículo, tipo de accidente y estado meteorológico cuentan personas implicadas.

## Datos

Los datos no se incluyen en el repositorio. Son datos abiertos del Ayuntamiento de Madrid: [Accidentes de tráfico de la ciudad de Madrid](https://datos.gob.es/es/catalogo/l01280796-accidentes-de-trafico-de-la-ciudad-de-madrid), registrados por la Policía Municipal.

Para ejecutar el notebook, descarga los ficheros CSV de 2019 a 2024, guárdalos con el nombre `AAAA_Accidentalidad.csv` (por ejemplo, `2019_Accidentalidad.csv`) y pon en la variable `ruta` de la primera celda la carpeta donde están. En Google Colab, el notebook los busca en `/content/sample_data`.

## Skill para agentes de IA

La carpeta [`accidentes-trafico-madrid`](accidentes-trafico-madrid) convierte este análisis en una *skill*: unas instrucciones (`SKILL.md`) y un script de Python que un agente de IA, como Claude Code, puede usar para responder preguntas sobre los accidentes de Madrid. Descarga los datos oficiales, los limpia y genera un resumen, tablas en CSV y gráficos. Sirve para cualquier año desde 2019 y puede limitarse a un distrito.

**Con un agente.** Copia la carpeta en la de skills de tu agente (en Claude Code, `~/.claude/skills/`) y pídele, por ejemplo: «¿A qué horas hubo más accidentes en Chamberí en 2024?».

**Sin agente.** El script también funciona solo, con Python 3.10 o posterior:

```bash
pip install pandas matplotlib
python accidentes-trafico-madrid/scripts/analizar_accidentes.py --descargar --anios 2019-2024
python accidentes-trafico-madrid/scripts/analizar_accidentes.py --descargar --anios 2024 --distrito chamberi
```

Los resultados se guardan en la carpeta `resultados`; con `--salida` se elige otra.

Para 2019–2024 la skill cuenta 115.640 accidentes y el notebook 115.632. La diferencia se debe a que el notebook elimina 20 filas con datos vacíos y la skill las conserva.

## Archivos

| Archivo | Contenido |
|---|---|
| `EDA_Accidentes_Madrid.ipynb` | Notebook con el análisis completo |
| `accidentes-trafico-madrid/` | Skill para agentes de IA: instrucciones y script |
| `Accident Stats Madrid.jpg` | Imagen de portada |

**Herramientas:** Python, pandas, NumPy, Matplotlib y Seaborn.
