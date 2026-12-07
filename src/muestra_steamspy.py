"""Muestra estratificada de SteamSpy para contrastar los propietarios del dataset de Kaggle.

Uso (desde la raíz del repositorio):
    python src/muestra_steamspy.py --probar      # 5 juegos: comprueba si SteamSpy responde
    python src/muestra_steamspy.py               # muestra completa (se puede interrumpir y reanudar)
    python src/muestra_steamspy.py --comparar    # solo recalcula el contraste con lo ya descargado
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

# --- Parámetros ---
KAGGLE = Path("data/kaggle/steam_games_dataset/games.csv")
RAW = Path("data/raw/steamspy_muestra")
IDS = Path("data/processed/muestra_ids.csv")
OUT = Path("data/processed/muestra_steamspy.csv")
RES = Path("resultados")
FECHA_DESCARGA = pd.Timestamp("2026-11-10")
MADUREZ_MESES = 12
ANIOS = range(2018, 2026)
POR_CELDA = 35            # juegos por año y grupo (8 años x 3 grupos x 35 = 840 como máximo)
UMBRAL = 20_000
SEMILLA = 42
PAUSA = 1.1               # segundos entre peticiones (SteamSpy: ~1 por segundo en appdetails)
MAX_FALLOS_SEGUIDOS = 8
URL = "https://steamspy.com/api.php"


def rango(texto):
    """'20,000 .. 50,000' o '0 - 20000' -> (20000, 50000)."""
    n = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", str(texto))]
    return (n[0], n[1]) if len(n) >= 2 else (np.nan, np.nan)


def crear_muestra():
    cols = pd.read_csv(KAGGLE, nrows=0).columns.tolist()
    cols = sum([["Discount", "DLC count"] if c == "DiscountDLC count" else [c] for c in cols], [])
    usar = ["AppID", "Name", "Release date", "Estimated owners", "Genres"]
    df = pd.read_csv(KAGGLE, header=0, names=cols, usecols=usar).drop_duplicates("AppID")
    df["fecha"] = pd.to_datetime(df["Release date"], errors="coerce", format="mixed")
    df["anio"] = df["fecha"].dt.year
    r = df["Estimated owners"].apply(rango)
    df["owners_min_kaggle"] = r.str[0]
    df["owners_max_kaggle"] = r.str[1]
    limite = FECHA_DESCARGA - pd.DateOffset(months=MADUREZ_MESES)
    df = df[(df["fecha"] <= limite) & df["anio"].isin(ANIOS) & df["Genres"].notna()
            & df["Genres"].str.contains("Indie", na=False) & df["owners_min_kaggle"].notna()].copy()
    df["grupo"] = np.select([df["owners_max_kaggle"] == 0, df["owners_min_kaggle"] < UMBRAL],
                            ["0 - 0", "0 - 20000"], default=">= 20000")
    partes = [g.sample(min(POR_CELDA, len(g)), random_state=SEMILLA)
              for _, g in df.groupby(["anio", "grupo"])]
    ids = pd.concat(partes)[["AppID", "Name", "anio", "grupo", "Estimated owners",
                             "owners_min_kaggle", "owners_max_kaggle"]]
    IDS.parent.mkdir(parents=True, exist_ok=True)
    ids.to_csv(IDS, index=False)
    print(f"Muestra creada: {len(ids)} juegos -> {IDS}")
    return ids


def descargar(ids, limite=None):
    RAW.mkdir(parents=True, exist_ok=True)
    pendientes = [int(a) for a in ids["AppID"] if not (RAW / f"{int(a)}.json").exists()]
    if limite:
        pendientes = pendientes[:limite]
    print(f"Pendientes: {len(pendientes)} de {len(ids)}")
    fallos = 0
    for i, appid in enumerate(pendientes, 1):
        try:
            r = requests.get(URL, params={"request": "appdetails", "appid": appid},
                             timeout=(10, 60), headers={"User-Agent": "TFM-UNIR-academico"})
            if r.status_code == 200:
                (RAW / f"{appid}.json").write_text(json.dumps(r.json()), encoding="utf-8")
                fallos = 0
            else:
                fallos += 1
                print(f"  appid {appid}: HTTP {r.status_code}")
        except (requests.exceptions.RequestException, ValueError) as e:
            fallos += 1
            print(f"  appid {appid}: {type(e).__name__}")
        if fallos >= MAX_FALLOS_SEGUIDOS:
            print(f"\nSteamSpy parece estar bloqueando las peticiones ({fallos} fallos seguidos).")
            print("Se detiene. Lo descargado se conserva; vuelve a lanzar el script más tarde.")
            return False
        if fallos:
            time.sleep(min(60, 10 * fallos))
        else:
            time.sleep(PAUSA)
        if i % 50 == 0:
            print(f"  {i}/{len(pendientes)} descargados")
    return True


def construir_tabla(ids):
    filas = []
    for f in RAW.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        lo, hi = rango(d.get("owners", ""))
        filas.append({"AppID": int(f.stem), "owners_steamspy": d.get("owners"),
                      "owners_min_steamspy": lo, "owners_max_steamspy": hi,
                      "con_datos": d.get("name") not in (None, "")})
    tabla = ids.merge(pd.DataFrame(filas), on="AppID", how="inner")
    tabla.to_csv(OUT, index=False)
    return tabla


def comparar(tabla):
    t = tabla[tabla["con_datos"] & tabla["owners_min_steamspy"].notna()].copy()
    print(f"\nJuegos de la muestra: {len(tabla)} | con respuesta de SteamSpy: {len(t)}")
    t["mismo_rango"] = (t["owners_min_kaggle"] == t["owners_min_steamspy"]) & \
                       (t["owners_max_kaggle"] == t["owners_max_steamspy"])
    t["clase_kaggle"] = t["owners_min_kaggle"] >= UMBRAL
    t["clase_steamspy"] = t["owners_min_steamspy"] >= UMBRAL
    t["misma_clase"] = t["clase_kaggle"] == t["clase_steamspy"]

    por_grupo = t.groupby("grupo").agg(n=("AppID", "size"), mismo_rango=("mismo_rango", "mean"),
                                        misma_clase=("misma_clase", "mean")).round(3)
    por_anio = t.groupby("anio").agg(n=("AppID", "size"), mismo_rango=("mismo_rango", "mean"),
                                      misma_clase=("misma_clase", "mean")).round(3)
    print("\nAcuerdo por grupo de Kaggle:\n", por_grupo)
    print("\nAcuerdo por año:\n", por_anio)
    print("\nClase (>= umbral): filas = Kaggle, columnas = SteamSpy")
    print(pd.crosstab(t["clase_kaggle"], t["clase_steamspy"], margins=True))
    cero = t[t["grupo"] == "0 - 0"]
    if len(cero):
        print("\nJuegos «0 - 0» de Kaggle: propietarios según SteamSpy")
        print(cero["owners_steamspy"].value_counts(normalize=True).round(3).head(5))
    RES.mkdir(exist_ok=True)
    pd.concat({"grupo": por_grupo, "anio": por_anio}).to_csv(RES / "contraste_steamspy.csv")
    print(f"\nGuardado: {RES / 'contraste_steamspy.csv'}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--probar", action="store_true")
    p.add_argument("--comparar", action="store_true")
    a = p.parse_args()
    ids = pd.read_csv(IDS) if IDS.exists() else crear_muestra()
    if a.comparar:
        comparar(construir_tabla(ids)); return
    if a.probar:
        ok = descargar(ids.sample(5, random_state=1), limite=5)
        n = len(list(RAW.glob("*.json")))
        print("\nResultado de la prueba:", "SteamSpy responde" if n else "sin respuestas", f"({n} archivos)")
        return
    if descargar(ids):
        comparar(construir_tabla(ids))
    else:
        print("Ejecuta '--comparar' si quieres ver el contraste con lo descargado hasta ahora.")


if __name__ == "__main__":
    main()
