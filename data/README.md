# Datos incluidos

El repositorio conserva solo los ficheros necesarios para entender el proyecto, ejecutar una demostración reducida y consultar o reutilizar los conjuntos de evaluación del TFG.

## Colecciones

- `input/reduced/dataset_reduced_50_items.jsonl`: subconjunto de 50
  partituras, útil para pruebas rápidas de enriquecimiento, segmentación e
  indexación.
- `output/enriched/all_wikimt-x-difficulty-enriched.jsonl`: versión final
  enriquecida de la colección empleada en la evaluación principal. Incluye
  metadatos estructurales, dificultad estimada y el leadsheet ABC de cada obra.

## Conjuntos de evaluación

- `input/evaluation/golden_retrieval_dataset_v2.json`: 100 consultas para la
  evaluación principal de recuperación.
- `input/evaluation/golden_generation_dataset_v2.json`: casos con respuesta
  de referencia para evaluar la generación RAG.
- `input/evaluation/golden_chunk_dataset_poc_50.json` y
  `golden_global_dataset_poc_50.json`: pruebas de concepto de recuperación
  por fragmentos sobre la colección reducida.

## Material no incluido

No se incluyen salidas intermedias de enriquecimiento, índices de
Elasticsearch, cachés, resultados masivos de evaluación, pesos de modelos,
archivos MIDI ni renderizados de todas las partituras, ya que son archivos generados 
durante la ejecución, dependen del entorno o son demasiado pesados para incluirlos
en el repositorio.

