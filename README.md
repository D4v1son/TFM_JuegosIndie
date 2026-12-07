# Auge del Indie: análisis predictivo y visualización del mercado de videojuegos independientes

Repositorio del Trabajo Fin de Estudios del Máster Universitario en Análisis y Visualización de Datos Masivos (UNIR).

- **Autor:** David Vicente Moya
- **Director:** Diego Fernández García

## ¿De qué trata?

El trabajo estudia qué factores se asocian al éxito comercial de un videojuego independiente (*indie*) en Steam y cómo ha evolucionado su presencia en el mercado. Para ello se combinan:

1. Un **análisis exploratorio** de datos históricos de Steam.
2. Un **modelo predictivo** del éxito comercial.
3. Un **contraste** de los propietarios estimados con una muestra de SteamSpy.
4. Un **dashboard interactivo** en Power BI para explorar el mercado y los resultados del modelo.

## Estado del proyecto

| Parte | Estado |
|---|---|
| Análisis exploratorio del dataset de Kaggle | Hecho |
| Modelo predictivo (versión base) | Hecho |
| Contraste de propietarios con una muestra de SteamSpy | Hecho |
| Dashboard interactivo (Power BI) | Primera versión hecha; no publicado en línea |
| Memoria | En redacción |

## Resultados principales

- La proporción de juegos indie (sobre los juegos con género informado) se mantiene estable en torno al 71 % entre 2015 y 2025, mientras que la proporción de juegos con menos de 10 reseñas crece de forma continua.
- Con variables previas al lanzamiento, los modelos discriminan el éxito de forma moderada (AUC-ROC de 0,59 a 0,64 en el periodo de prueba). Al añadir las reseñas sube a 0,87-0,88, pero esa configuración es un diagnóstico y no un predictor útil antes de publicar.
- El número de idiomas admitidos es la variable previa al lanzamiento más asociada al éxito.
- En una muestra de 767 juegos, la clase de éxito coincide entre Kaggle y SteamSpy en el 97,7 % de los casos. El tramo «0 - 0» de Kaggle corresponde a datos ausentes en la práctica totalidad de los casos.

Los resultados completos y su interpretación están en la memoria. Las tablas generadas se guardan en `resultados/`.

## Estructura del repositorio

```
notebooks/    Cuadernos de análisis
              kaggle_eda.ipynb       análisis exploratorio
              modelo_baseline.ipynb  modelado, sensibilidad al umbral y exportación para el dashboard
src/          Scripts auxiliares
              muestra_steamspy.py    muestra estratificada de SteamSpy y contraste con Kaggle
dashboard/    Archivo de Power BI (.pbix) y su exportación a PDF
figuras/      Figuras generadas por los cuadernos
resultados/   Tablas de resultados (métricas, sensibilidad, importancia, contraste con SteamSpy)
data/         Datos locales (no se incluyen en el repositorio)
```

## Datos

Los datos no se incluyen por su tamaño. Hay que descargarlos y colocarlos así:

1. Descargar el [Steam Games Dataset](https://www.kaggle.com/datasets/fronkongames/steam-games-dataset) (autor: FronkonGames, licencia MIT).
2. Guardar `games.csv` en `data/kaggle/steam_games_dataset/`.

La versión usada en el trabajo se descargó el 10-11-2026 (última actualización en Kaggle: 08-11-2026). Contiene estimaciones de propietarios por rangos, no ventas reales.

El script `src/muestra_steamspy.py` descarga de la API pública de SteamSpy una muestra de unos 770 juegos (en `data/raw/` y `data/processed/`, que no se incluyen). Respeta el límite de peticiones de la fuente y puede reanudarse.

## Cómo reproducir el análisis

1. Crear el entorno (Python 3.11):
   ```
   conda env create -f environment.yml
   conda activate tfm_indie
   ```
2. Colocar los datos como se indica arriba.
3. Ejecutar `notebooks/kaggle_eda.ipynb` (análisis exploratorio; guarda las figuras en `figuras/`).
4. Ejecutar `notebooks/modelo_baseline.ipynb` (modelos, sensibilidad e importancia de variables; guarda las tablas en `resultados/` y los datos del dashboard en `data/processed/`).
5. (Opcional) Contrastar con SteamSpy, desde la raíz del repositorio:
   ```
   python src/muestra_steamspy.py --probar    # comprueba si SteamSpy responde
   python src/muestra_steamspy.py             # muestra completa (reanudable)
   ```
6. Abrir `dashboard/` con Power BI Desktop. El panel lee los archivos de `data/processed/` y `resultados/`, por lo que hay que regenerarlos (paso 4) y actualizar el origen de datos si cambian de ubicación.

## Decisiones principales del análisis

- **Definición de indie:** presencia del género *Indie* (`Genres`); la etiqueta (`Tags`) se usa como análisis de sensibilidad. Los juegos sin género informado (cerca del 7 %) se consideran de condición desconocida y se excluyen.
- **Periodo descriptivo:** 2010-2025 (2026 está incompleto).
- **Variable objetivo:** el límite inferior del rango de propietarios es de al menos 20.000. Se prueban también 50.000 y 100.000. El tramo «0 - 0» se trata como no éxito.
- **Madurez:** el modelado usa solo juegos publicados al menos 12 meses antes de la descarga.
- **Evaluación:** partición temporal (entrenamiento hasta 2022, prueba posterior), validación cruzada estratificada, y Accuracy, F1-score y AUC-ROC.
- **Variables:** configuración A, solo variables previas al lanzamiento, y configuración B, que añade las reseñas.

## Licencia

- **Código:** MIT.
- **Datos:** los del conjunto de Kaggle se rigen por su licencia (MIT); no se redistribuyen aquí.

## Cita

Vicente Moya, D. (2026). *Auge del Indie: análisis predictivo y visualización del mercado de videojuegos independientes* [Software]. GitHub. https://github.com/D4v1son/TFM_JuegosIndie
