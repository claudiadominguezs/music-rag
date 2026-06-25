# Music RAG: buscador semántico de partituras musicales

Music RAG es un sistema RAG para la búsqueda semántica y recomendación de partituras musicales a
partir de consultas en lenguaje natural. Combina información textual,
estructural y vectorial para recuperar partituras relevantes y generar
respuestas justificadas.

Este repositorio contiene el código desarrollado para el Trabajo Fin de Grado
*Aplicación de técnicas de vectorización y RAG al contexto musical*, realizado
en el Grado en Matemáticas de la Universidad Politécnica de Madrid.

![Demo de Music RAG](docs/images/demo_streamlit.png)

## Qué incluye

- Extracción de metadatos estructurales desde ABC: compás, tonalidad,
  compases, acordes, alteraciones, repeticiones y grupos irregulares.
- Estimación multimodal de dificultad a partir de metadatos y renderizados de
  la partitura.
- Índice Elasticsearch con campos textuales, estructurados, semánticos sparse
  y vectoriales.
- Recuperación léxica, semántica, densa textual y musical mediante CLaMP3.
- Filtros estructurados, query rewriting y reranking opcionales.
- Generación RAG de recomendaciones justificadas.
- Interfaz Streamlit para explorar resultados, ABC, audio sintético, vídeo de
  YouTube y recursos visuales disponibles.

## Estructura

```text
src/
  dataset_enrichment/  enriquecimiento del corpus
  rag_system/          búsqueda, generación y segmentación
  evaluation/          lógica y métricas de evaluación
  shared/              lectores y utilidades comunes

entrypoints/
  apps/                interfaz Streamlit
  examples/            scripts ejecutables de ejemplo

data/
  input/               golden datasets y colección reducida
  output/enriched/     colección enriquecida final seleccionada
```

Los datos incluidos y los recursos excluidos se documentan en
[`data/README.md`](data/README.md).

## Requisitos

- Python 3.12 o compatible.
- Node.js 20 o compatible, necesario para el renderizado y reproductor ABC.
- Elasticsearch configurado con URL de acceso y API key.
- Una clave de OpenAI para embeddings textuales y los componentes basados en
  modelo de lenguaje.

La recuperación semántica requiere además un endpoint de inferencia ELSER
configurado en Elasticsearch. CLaMP3 es opcional y exige instalar por separado
su entorno y pesos.

## Instalación

```bash
git clone <URL-DEL-REPOSITORIO>
cd music-rag

python -m venv .venv
```

Activación del entorno:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# Linux o macOS
source .venv/bin/activate
```

Instala las dependencias Python y Node:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm install
```

## Configuración

Duplica `.env.example` como `.env` y rellena las credenciales:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux o macOS
cp .env.example .env
```

Las variables necesarias son:

```env
OPENAI_API_KEY=...
ES_LOCAL_URL=http://localhost:9200
ES_LOCAL_API_KEY=...
ELASTIC_SEMANTIC_INFERENCE_ID=.elser-2-elasticsearch
```


## Crear e indexar la colección

El siguiente comando crea el índice e ingiere la colección enriquecida final.
Por defecto también calcula embeddings textuales con OpenAI, por lo que puede
generar coste de API.

```bash
python entrypoints/examples/index_enriched_dataset.py
```

Las opciones de indexación se concentran al principio de
`entrypoints/examples/index_enriched_dataset.py`. Para una prueba sin embeddings
textuales, cambia:

```python
INDEX_TEXT_EMBEDDINGS = False
```

La opción `INDEX_MUSIC_EMBEDDINGS` solo debe activarse si CLaMP3 se ha
instalado y configurado mediante `CLAMP3_ROOT` y `CLAMP3_PYTHON`.


## Uso opcional de CLaMP3

La recuperación musical densa no funciona únicamente con este repositorio: requiere una instalación externa de CLaMP3 y sus pesos. Por ese motivo, el sistema está preparado para funcionar en modo texto aunque CLaMP3 no esté configurado.

Para activar esta parte, configura en `.env`:

```env
CLAMP3_ROOT=/ruta/al/repositorio/externo/de/CLAMP3
CLAMP3_PYTHON=/ruta/al/python/que/ejecuta/CLAMP3
CLAMP3_MODEL_NAME=clamp3
```

`CLAMP3_ROOT` es la ruta a la carpeta donde está descargado o instalado el repositorio externo de CLaMP3. Esa carpeta debe contener, al menos, `code/extract_clamp3.py`.

`CLAMP3_PYTHON` indica qué ejecutable de Python debe usarse para lanzar los scripts de CLaMP3. Se deja como variable independiente porque CLaMP3 puede necesitar un entorno propio con sus dependencias. Si CLaMP3 funciona con el mismo entorno que este proyecto, puede dejarse como `python`; si tiene un entorno aparte, debe apuntar al Python de ese entorno, por ejemplo `/ruta/a/CLaMP3/.venv/bin/python` o `C:\ruta\a\CLaMP3\.venv\Scripts\python.exe`.

Para procesar partituras ABC también se utiliza el preprocesado incluido en CLaMP3. Los pesos y recursos de este modelo no se distribuyen con el TFG, por lo que deben obtenerse por los canales autorizados y respetando sus condiciones de uso.

Una vez configurado, la indexación musical se activa cambiando en `entrypoints/examples/index_enriched_dataset.py`:

```python
INDEX_MUSIC_EMBEDDINGS = True
```

En la interfaz Streamlit, la opción `Music dense` aparece desactivada si `CLAMP3_ROOT` no apunta a una instalación válida. Esto permite probar el sistema completo con recuperación textual aunque no se disponga de CLaMP3.

## Ejecutar la demo

Con Elasticsearch activo y el índice creado:

```bash
streamlit run entrypoints/apps/search_frontend.py
```

La aplicación queda disponible normalmente en `http://localhost:8501`.
Las pestañas de PDF e imágenes se muestran solo cuando existen assets
renderizados locales; su ausencia no impide recuperar, recomendar o consultar
el ABC de una obra. La estrategia `Music dense` se desactiva automáticamente
cuando CLaMP3 no está configurado.

## Ejemplo de consulta por terminal

```bash
python entrypoints/examples/run_example_rag.py
```

## Evaluación

La lógica reutilizable de evaluación se conserva en `src/evaluation/`. Los
experimentos, informes y resultados históricos no se incluyen en esta entrega:
las configuraciones evaluadas y sus resultados se documentan en la memoria del
TFG. Se incluyen los conjuntos *golden* principales para consultar el diseño de
la evaluación.

## Datos, modelos y atribución

El corpus procede de WikiMT-X. La versión incluida se conserva con fines de
reproducibilidad académica; debe revisarse la licencia de la fuente antes de
redistribuir o reutilizar las partituras.

Los pesos y recursos de CLaMP3 no se incluyen. La integración multimodal está
pensada para experimentación y requiere obtener dichos recursos por los canales
oficiales y respetar sus condiciones de uso.

## Cómo citar

Si utilizas este código o te basas en este trabajo con fines académicos, por favor cita el TFG:

```bibtex
@mastersthesis{dominguez2026musicrag,
  title  = {Aplicación de técnicas de vectorización y RAG al contexto musical},
  author = {Domínguez Sánchez, Claudia},
  school = {Escuela Politécnica de Enseñanza Superior (EPES)},
  year   = {2026},
  type   = {Trabajo Fin de Grado}
}
```

## Derechos de uso

El código se distribuye bajo una licencia propia de uso personal, académico y
de investigación no comercial. Se permite ejecutarlo, estudiarlo y realizar
modificaciones privadas para esos fines, siempre conservando la atribución a la
autora. La explotación comercial, la redistribución pública y la publicación de
versiones modificadas requieren autorización expresa de Claudia Domínguez
Sánchez. Los datos, las partituras, los modelos externos y los recursos
multimedia asociados conservan además sus propias condiciones de uso.
