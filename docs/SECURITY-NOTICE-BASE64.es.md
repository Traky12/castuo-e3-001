# Aviso de seguridad: alias Base64 no canónicos en e3bundle

**Fecha de revisión:** 28/12/2026  
**Versión afectada:** `v0.1.3` (alfa publicada de GitHub y su imagen GHCR)

## Resumen

La versión `v0.1.3` no aplica la comprobación corregida de canonicalidad Base64 para los campos de clave pública y firma Ed25519. Una misma clave podía presentarse con representaciones Base64 alternativas y contabilizarse más de una vez al evaluar un umbral de multifirma. En el caso reproducido, el verificador podía devolver `VERIFIED` (código de salida 0) cuando el umbral debía rechazarse.

El problema está descrito en el [CHANGELOG](../CHANGELOG.md#security-advisory-affects-013) y en el [estado público E3-001](../STATUS.md).

## Alcance y tratamiento

- No utilices la CLI `v0.1.3`, la GitHub Action de esa tag ni la imagen GHCR `0.1.3` para decisiones que dependan de umbrales de multifirma.
- La corrección está incorporada en `main` mediante el commit [`d17458c`](https://github.com/Traky12/castuo-e3-001/commit/d17458cd0dac6985f69004a03221deea853964f3).
- `0.1.4` es una versión candidata no publicada. No se debe instalar ni recomendar como versión corregida hasta que exista una release y se acrediten CI exact-commit, empaquetado, controles de seguridad y revisión independiente.
- El HEAD consultado de `main` el 28/12/2026 fue `21c0a9faa49c60b3854bc99627b309e477e4fad9`; la consulta no devolvió estados CI ni ejecuciones de workflow asociados a ese commit. Por tanto, este aviso no declara la corrección validada por CI.
- No se atribuye aquí un identificador GHSA ni una fecha de publicación de advisory para este defecto concreto sin evidencia pública verificable.

## Límite de la evidencia

La corrección del código en `main` y la existencia de pruebas de regresión no equivalen a CI satisfactorio, release publicada, revisión independiente ni validación de producción. Un resultado `VERIFIED` tampoco demuestra que el contenido de un paquete sea verdadero.

**Estado:** `v0.1.3` afectada · corrección en `main` · `0.1.4` no publicada · promoción bloqueada.
