#!/usr/bin/env python3
"""Análisis de los accidentes de tráfico de Madrid (datos abiertos, desde 2019).

Ejemplos:
  python analizar_accidentes.py --descargar --anios 2019-2024
  python analizar_accidentes.py --datos mis_csv --anios 2023,2024 --distrito Centro

El fichero oficial trae UNA FILA POR PERSONA implicada. Aquí "accidentes" son
expedientes únicos (num_expediente) y "personas" son filas.
"""
import argparse
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

API = ("https://datos.madrid.es/api/3/action/package_show"
       "?id=300228-0-accidentes-trafico-detalle")
PRIMER_ANIO = 2019  # antes de 2019 el fichero tiene otra estructura
NECESARIAS = ["num_expediente", "fecha", "hora", "distrito", "tipo_accidente",
              "tipo_vehiculo", "tipo_persona", "cod_lesividad", "positiva_alcohol", "positiva_droga"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def sin_tildes(texto):
    t = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in t if not unicodedata.combining(c)).strip().lower()


def leer_anios(texto):
    anios = set()
    for parte in texto.split(","):
        m = re.fullmatch(r"\s*(\d{4})(?:\s*-\s*(\d{4}))?\s*", parte)
        if not m:
            sys.exit(f"Años no válidos: '{texto}'. Usa 2024, 2022,2024 o 2019-2024.")
        anios.update(range(int(m[1]), int(m[2] or m[1]) + 1))
    if not anios:
        sys.exit(f"Rango de años vacío: '{texto}'.")
    if min(anios) < PRIMER_ANIO:
        sys.exit(f"Solo se admiten años desde {PRIMER_ANIO}: antes cambia la estructura.")
    return sorted(anios)


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "accidentes-trafico-madrid"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def descargar(anios, carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    enlaces = {}
    for r in json.loads(pedir(API))["result"]["resources"]:
        m = re.fullmatch(r"Accidentes de tráfico (\d{4})", (r.get("description") or "").strip())
        if m and r["format"].upper() == "CSV":
            enlaces[int(m[1])] = r["url"]
    for a in anios:
        if a not in enlaces:
            sys.exit(f"El portal no publica un CSV para {a}. Disponibles desde "
                     f"{PRIMER_ANIO}: {sorted(x for x in enlaces if x >= PRIMER_ANIO)}")
        destino = carpeta / f"{a}_Accidentalidad.csv"
        destino.write_bytes(pedir(enlaces[a]))
        print(f"Descargado {destino}")


def leer_csv(ruta):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            df = pd.read_csv(ruta, sep=";", encoding=enc, dtype=str)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit(f"No se puede leer {ruta}: codificación desconocida.")
    df.columns = [sin_tildes(c).replace(" ", "_") for c in df.columns]
    faltan = [c for c in NECESARIAS if c not in df.columns]
    if faltan:
        sys.exit(f"{ruta} no tiene las columnas {faltan}. ¿Es el fichero oficial desde 2019?")
    return df


def categoria_vehiculo(valor):
    if pd.isna(valor):
        return "Sin especificar"
    t = sin_tildes(valor)
    # El orden importa: "ciclomotor" y "cuadriciclo" contienen "ciclo".
    if t in ("", "null", "sin especificar"):
        return "Sin especificar"
    if any(x in t for x in ("motocicleta", "ciclomotor", "ciclo de motor", "moto de tres")):
        return "Moto o ciclomotor"
    if any(x in t for x in ("vmu", "patinete")):
        return "Patinete o VMU"
    if "cuadriciclo" in t:
        return "Otro vehículo"
    if "bicicleta" in t or t == "ciclo":
        return "Bicicleta"
    if "autobus" in t or "microbus" in t:
        return "Autobús"
    if any(x in t for x in ("camion", "tractocamion", "vehiculo articulado")):
        return "Camión"
    if "furgoneta" in t:
        return "Furgoneta"
    if "todo terreno" in t:
        return "Todoterreno"
    if "turismo" in t:
        return "Turismo"
    return "Otro vehículo"


def preparar(df):
    df = df.copy()
    for c in df.columns:
        df[c] = df[c].str.strip()
    df = df[df["num_expediente"].notna() & (df["num_expediente"] != "")]
    # Las fechas oficiales son dd/mm/aaaa. Formato explícito y sin descartes silenciosos.
    f = pd.to_datetime(df["fecha"].str.slice(0, 10), format="%d/%m/%Y", errors="coerce")
    if f.isna().any():
        ej = df.loc[f.isna(), "fecha"].head(3).tolist()
        sys.exit(f"{int(f.isna().sum())} fechas no tienen formato dd/mm/aaaa (ej.: {ej}). "
                 "Revisa los datos: no se continúa para no perder filas.")
    df["fecha"] = f
    df["anio"] = f.dt.year
    df["dia"] = f.dt.dayofweek
    df["hora_n"] = pd.to_numeric(df["hora"].str.split(":").str[0], errors="coerce")
    df["distrito"] = df["distrito"].replace({"": None, "NULL": None}).fillna("SIN DISTRITO").str.upper()
    df["tipo_accidente"] = df["tipo_accidente"].replace({"": None, "NULL": None}).fillna("Sin especificar")
    df["vehiculo"] = df["tipo_vehiculo"].map(categoria_vehiculo)
    df["peaton"] = df["tipo_persona"].map(sin_tildes).str.startswith("peaton")
    df["alcohol"] = df["positiva_alcohol"].str.upper().eq("S")
    df["droga"] = pd.to_numeric(df["positiva_droga"], errors="coerce").eq(1)
    df["fallecido"] = pd.to_numeric(df["cod_lesividad"], errors="coerce").eq(4)
    return df


def buscar_distrito(texto, distritos):
    """Acepta el nombre completo o parte de él ("san blas"), si solo encaja con un distrito."""
    def palabras(t):
        return re.findall(r"\w+", sin_tildes(t))
    buscado = palabras(texto)
    for d in distritos:
        if palabras(d) == buscado:
            return d
    encajan = sorted(d for d in distritos if d != "SIN DISTRITO" and set(buscado) <= set(palabras(d)))
    if buscado and len(encajan) == 1:
        return encajan[0]
    if buscado and encajan:
        sys.exit(f"Distrito '{texto}' ambiguo. Puede ser: {', '.join(encajan)}")
    sys.exit(f"Distrito '{texto}' no encontrado. Opciones: {', '.join(sorted(distritos))}")


def por_accidente(df):
    return df.groupby("num_expediente").agg(
        fecha=("fecha", "first"), anio=("anio", "first"), dia=("dia", "first"),
        hora=("hora_n", "first"), distrito=("distrito", "first"),
        tipo=("tipo_accidente", "first"), personas=("fecha", "size"),
        alcohol=("alcohol", "any"), droga=("droga", "any"),
        fallecidos=("fallecido", "sum"))


def barras(serie, titulo, eje_y, ruta, horizontal=False):
    fig, ax = plt.subplots(figsize=(10, max(4.5, 0.36 * len(serie)) if horizontal else 5))
    if horizontal:
        s = serie[::-1]
        ax.barh(s.index.astype(str), s.values, color="#2f6690")
        ax.set_xlabel(eje_y)
        ax.grid(axis="x", alpha=.3)
    else:
        ax.bar(serie.index.astype(str), serie.values, color="#2f6690")
        ax.set_ylabel(eje_y)
        ax.grid(axis="y", alpha=.3)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(titulo, loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def num(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def contar(n, singular, plural):
    return f"{num(n)} {singular if n == 1 else plural}"


def tabla_md(df):
    filas = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        filas.append("| " + " | ".join(
            str(v) if isinstance(v, str) else num(v, 1 if isinstance(v, float) else 0) for v in r) + " |")
    return "\n".join(filas)


def analizar(df, salida, filtro, hasta):
    """hasta: última fecha con datos de cada año en toda la ciudad, sin filtrar por distrito."""
    salida.mkdir(parents=True, exist_ok=True)
    acc = por_accidente(df)
    horas = range(24)

    anual = acc.groupby("anio").agg(accidentes=("personas", "size"), personas=("personas", "sum"),
                                    con_alcohol=("alcohol", "sum"), con_drogas=("droga", "sum"),
                                    fallecidos=("fallecidos", "sum"))
    anual["hasta"] = hasta.reindex(anual.index)
    anual["pct_alcohol"] = anual.con_alcohol / anual.accidentes * 100
    parciales = [int(a) for a, h in hasta.items() if (h.month, h.day) != (12, 31)]

    por_hora = acc.hora.value_counts().reindex(horas, fill_value=0)
    lab, fin = acc[acc.dia < 5], acc[acc.dia >= 5]
    # Media por día del calendario, porque hay 5 laborables por cada 2 de fin de semana.
    dias = pd.concat([pd.Series(pd.date_range(f"{a}-01-01", h)) for a, h in hasta.items()])
    n_lab, n_fin = (dias.dt.dayofweek < 5).sum(), (dias.dt.dayofweek >= 5).sum()
    franja = pd.DataFrame({
        "accidentes": por_hora,
        "laborable_por_dia": lab.hora.value_counts().reindex(horas, fill_value=0) / n_lab,
        "finde_por_dia": fin.hora.value_counts().reindex(horas, fill_value=0) / n_fin,
        "con_alcohol": acc[acc.alcohol].hora.value_counts().reindex(horas, fill_value=0)})
    franja["pct_alcohol"] = (franja.con_alcohol / franja.accidentes.where(franja.accidentes > 0) * 100).fillna(0)
    franja.index.name = "hora"

    tipos = pd.DataFrame({
        "accidentes": acc.tipo.value_counts(),
        "pct_sin_alcohol": acc[~acc.alcohol].tipo.value_counts(normalize=True) * 100,
        "pct_con_alcohol": acc[acc.alcohol].tipo.value_counts(normalize=True) * 100,
        "fallecidos": acc.groupby("tipo").fallecidos.sum()}).fillna(0)
    tipos = tipos.sort_values("accidentes", ascending=False).rename_axis("tipo")
    distritos = acc.groupby("distrito").agg(accidentes=("personas", "size"), fallecidos=("fallecidos", "sum"),
                                            pct_alcohol=("alcohol", lambda s: s.mean() * 100))
    distritos = distritos.sort_values("accidentes", ascending=False)
    vehiculos = pd.DataFrame({
        "accidentes": df.groupby("vehiculo").num_expediente.nunique(),
        "ocupantes": (~df.peaton).groupby(df.vehiculo).sum(),
        "peatones": df.peaton.groupby(df.vehiculo).sum(),
        "ocupantes_fallecidos": (df.fallecido & ~df.peaton).groupby(df.vehiculo).sum(),
        "peatones_fallecidos": (df.fallecido & df.peaton).groupby(df.vehiculo).sum()})
    vehiculos = vehiculos.sort_values("accidentes", ascending=False)
    semana = acc.dia.value_counts().reindex(range(7), fill_value=0)
    semana.index = DIAS

    for nombre, t in dict(anual=anual, hora=franja, tipo_accidente=tipos, distrito=distritos,
                          vehiculo=vehiculos, dia_semana=semana.rename("accidentes").rename_axis("dia")).items():
        t.to_csv(salida / f"tabla_{nombre}.csv", encoding="utf-8-sig", float_format="%.3f")

    et = pd.Series(anual.accidentes.values, index=[f"{a}*" if a in parciales else a for a in anual.index])
    barras(et, "Accidentes por año" + (" (* año incompleto)" if parciales else ""), "Accidentes", salida / "accidentes_por_anio.png")
    barras(por_hora, "Accidentes por hora del día", "Accidentes", salida / "accidentes_por_hora.png")
    barras(franja.pct_alcohol, "Accidentes con algún positivo en alcohol, según la hora", "% de los accidentes", salida / "alcohol_por_hora.png")
    ruta_distritos = salida / "accidentes_por_distrito.png"
    if len(distritos) > 1:
        barras(distritos.accidentes, "Accidentes por distrito", "Accidentes", ruta_distritos, True)
    else:
        ruta_distritos.unlink(missing_ok=True)  # no dejar el gráfico de un análisis anterior
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(franja.index, franja.laborable_por_dia, color="#2f6690", lw=2.5, label="Lunes a viernes")
    ax.plot(franja.index, franja.finde_por_dia, color="#d1495b", lw=2.5, label="Sábado y domingo")
    ax.set(xlabel="Hora", ylabel="Accidentes por día", xticks=list(horas))
    ax.set_ylim(bottom=0); ax.grid(alpha=.3); ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Media de accidentes por hora", loc="left", fontweight="bold")
    fig.tight_layout(); fig.savefig(salida / "laborable_y_finde.png", dpi=130); plt.close(fig)

    top = por_hora.sort_values(ascending=False).head(5)
    resumen = {
        "filtro_distrito": filtro, "anios": [int(a) for a in anual.index], "anios_incompletos": parciales,
        "datos_hasta": str(hasta.max().date()), "accidentes": len(acc), "personas_implicadas": len(df),
        "fallecidos_24h": int(acc.fallecidos.sum()), "accidentes_con_alcohol": int(acc.alcohol.sum()),
        "pct_accidentes_con_alcohol": round(float(acc.alcohol.mean() * 100), 2),
        "accidentes_con_drogas": int(acc.droga.sum()),
        "accidentes_por_anio": {int(k): int(v) for k, v in anual.accidentes.items()},
        "horas_con_mas_accidentes": {int(k): int(v) for k, v in top.items()}}
    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    a = anual.reset_index()[["anio", "accidentes", "personas", "con_alcohol", "pct_alcohol", "fallecidos"]]
    a["anio"] = [f"{x}*" if x in parciales else str(x) for x in a.anio]
    a.columns = ["Año", "Accidentes", "Personas", "Con alcohol", "% con alcohol", "Fallecidos (24 h)"]
    d = distritos.reset_index().head(10); d.columns = ["Distrito", "Accidentes", "Fallecidos (24 h)", "% con alcohol"]
    t = tipos.reset_index(); t.columns = ["Tipo", "Accidentes", "% sin alcohol", "% con alcohol", "Fallecidos (24 h)"]
    v = vehiculos.reset_index(); v.columns = [
        "Vehículo", "Accidentes", "Ocupantes", "Peatones", "Ocupantes fallecidos (24 h)", "Peatones fallecidos (24 h)"]
    partes = [
        "# Accidentes de tráfico en Madrid" + (f": {filtro}" if filtro else ""),
        f"Datos hasta el {hasta.max():%d/%m/%Y}. **{contar(len(acc), 'accidente', 'accidentes')}**, "
        f"{contar(len(df), 'persona implicada', 'personas implicadas')}, "
        f"{contar(acc.fallecidos.sum(), 'fallecido', 'fallecidos')} en las primeras 24 horas. En el "
        f"{num(acc.alcohol.mean() * 100, 1)} % de los accidentes hubo algún positivo en alcohol.",
        "## Por año", tabla_md(a)]
    if parciales:
        partes.append("\\* Año incompleto: no comparar su total con el de los demás.")
    partes += [
        "## Horas con más accidentes",
        "\n".join(f"- {h}:00 a {h}:59: {contar(n, 'accidente', 'accidentes')}" for h, n in top.items()),
        "## Tipo de accidente",
        "Los porcentajes reparten por tipo los accidentes sin y con algún positivo en alcohol.", tabla_md(t),
        "## Distritos con más accidentes", tabla_md(d),
        "## Vehículos", "Un accidente con varios tipos de vehículo cuenta en cada uno. "
        "El fichero asigna cada peatón al vehículo implicado en su atropello: no viajaba en él.", tabla_md(v),
        "## Notas",
        "- Un accidente es un número de expediente; el fichero original tiene una fila por persona.\n"
        "- Son recuentos, no riesgo: no hay datos de cuántos vehículos circulan a cada hora o en cada distrito.\n"
        "- Fuente: Ayuntamiento de Madrid, Policía Municipal, datos.madrid.es."]
    (salida / "resumen.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    return resumen


def main():
    # Si la salida va a otro programa, Windows no usa UTF-8 y las tildes se estropean.
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Analiza los accidentes de tráfico de Madrid.")
    p.add_argument("--anios", default="2019-2024", help="2024, 2022,2024 o 2019-2024")
    p.add_argument("--datos", type=Path, default=Path("datos"), help="carpeta con AAAA_Accidentalidad.csv")
    p.add_argument("--salida", type=Path, default=Path("resultados"), help="carpeta de resultados")
    p.add_argument("--descargar", action="store_true", help="descarga antes los CSV de datos.madrid.es")
    p.add_argument("--distrito", help="limita el análisis a un distrito")
    o = p.parse_args()
    anios = leer_anios(o.anios)
    if o.descargar:
        try:
            descargar(anios, o.datos)
        except OSError as e:
            sys.exit(f"No se pudo descargar de datos.madrid.es ({e}). Descarga los CSV a mano en {o.datos}/.")
    rutas = [o.datos / f"{a}_Accidentalidad.csv" for a in anios]
    faltan = [str(r) for r in rutas if not r.exists()]
    if faltan:
        sys.exit("Faltan ficheros: " + ", ".join(faltan) + ". Añade --descargar para bajarlos.")
    df = preparar(pd.concat([leer_csv(r) for r in rutas], ignore_index=True))
    hasta = df.groupby("anio").fecha.max()
    filtro = None
    if o.distrito:
        filtro = buscar_distrito(o.distrito, df.distrito.unique())
        df = df[df.distrito == filtro]
    print(json.dumps(analizar(df, o.salida, filtro, hasta), ensure_ascii=False, indent=2))
    print(f"Resultados en {o.salida}/")


if __name__ == "__main__":
    main()
