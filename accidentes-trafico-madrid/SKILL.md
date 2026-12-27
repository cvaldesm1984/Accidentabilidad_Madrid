---
name: accidentes-trafico-madrid
description: Analiza los accidentes de tráfico de la ciudad de Madrid desde 2019 con los datos abiertos del Ayuntamiento. Úsala cuando pidan accidentes en Madrid por año, hora, distrito, tipo de vehículo, alcohol o fallecidos, o un informe o gráficos con esos datos.
---

# Accidentes de tráfico en Madrid

Descarga los CSV oficiales de datos.madrid.es, los limpia y genera tablas, gráficos y un resumen.

## Pasos

1. Decide los años y, si lo piden, el distrito. Si no los indican, usa 2019-2024 y dilo.
2. Comprueba que están instalados Python 3.10 o posterior, `pandas` y `matplotlib`. Si faltan las librerías: `pip install pandas matplotlib`.
3. Ejecuta el script desde la carpeta de trabajo del usuario, con la ruta de esta skill:

   ```bash
   python <ruta-de-la-skill>/scripts/analizar_accidentes.py --descargar --anios 2019-2024 --salida resultados
   ```

4. Lee `resultados/resumen.md` y responde con esas cifras. Enseña solo los gráficos que ayuden a la pregunta.

## Opciones

| Opción | Uso |
|---|---|
| `--anios` | `2024`, `2022,2024` o `2019-2024`. No admite años anteriores a 2019 porque el fichero cambia |
| `--distrito` | Un distrito, con o sin tildes: `--distrito chamberi`. Vale parte del nombre (`"san blas"`) si solo encaja con uno |
| `--descargar` | Baja los CSV del portal. Sin ella, usa los que ya estén en `--datos` |
| `--datos` | Carpeta de los CSV, con nombre `AAAA_Accidentalidad.csv` (por defecto `datos`) |
| `--salida` | Carpeta de resultados (por defecto `resultados`) |

Si no hay conexión con datos.madrid.es, pide al usuario que descargue los CSV a mano y ejecuta sin `--descargar`.

## Resultados

- `resumen.md` y `resumen.json`: cifras principales.
- `tabla_*.csv`: por año, hora, día de la semana, distrito, tipo de accidente y vehículo.
- `*.png`: accidentes por año, hora y distrito, laborables frente a fin de semana, y alcohol por hora.

## Cómo interpretar las cifras

- El fichero original tiene una fila por persona. Un accidente es un `num_expediente` único: no llames accidentes a las personas.
- Son recuentos, no riesgo. Que haya más accidentes a las 18:00 no demuestra que sea la hora más peligrosa, porque también circulan más vehículos.
- "Con alcohol" significa que alguna persona implicada dio positivo, no que el alcohol causara el accidente.
- Los fallecidos son los de las primeras 24 horas.
- En la tabla de vehículos, los peatones figuran con el vehículo implicado en su atropello. No digas que viajaban en él: da por separado ocupantes y peatones.
- No compares el total de un año incompleto (marcado con `*`) con el de los demás.
- Cita la fuente: Ayuntamiento de Madrid, Policía Municipal, datos.madrid.es.
