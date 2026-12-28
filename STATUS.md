# Public E3-001 status

| Gate | State |
|---|---|
| Protocol frozen | READY |
| Public templates | AVAILABLE |
| Independent foreign replay | PENDING |
| Runner attestation | PENDING |
| Signed human review | PENDING · quorum 0/2 |
| G2 | REVIEW_REQUIRED |
| staging-rls handoff | BLOCKED |
| `oneR` | false |
| `oneV` | false |
| `oneA` | false |
| Promotion | BLOCKED |

The public repository describes the protocol and acceptance contract. It does not contain a completed independent replay or human signatures. Those artifacts must be produced by external operators and submitted through a governed evidence review.

## Madurez de producto

*Borrador de línea base, 2026-12-04. Sin revisión independiente. No es una promoción ni una release.*

- Estado PyPI declarado: `Development Status :: 3 - Alpha`.
- Versión publicada: `0.1.3` (prerelease alpha de GitHub, commit `3f622a2c`). PyPI: no publicada (`invalid-publisher`). GHCR: publicada.
- Versión de `main` (`2334684`): `pyproject.toml` sigue en `0.1.3`. `main` está 68 commits por delante de la tag `v0.1.3` y contiene un arreglo de seguridad que ninguna release incluye.
- Objetivo siguiente: `0.1.4` (no creada).
- Criterio para Beta (propuesto, sin umbral validado): release publicada con el arreglo de seguridad, regresión automatizada, SBOM, firma verificable y publicación en PyPI.

Esta escala es la del producto (clasificador PyPI). No sustituye ni se mezcla con los gates de gobernanza de la tabla anterior ni con las escalas de otros repositorios.

## Evidencia de reverificación (alias Base64)

| Comprobación | Resultado | Entorno |
|---|---|---|
| `tests/test_e3bundle.py` sobre `main` `2334684` | 38 pasan, 36 subtests pasan | `python:3.12-slim`, Docker Linux |
| `test_noncanonical_base64_alias_cannot_count_same_key_twice` y `test_noncanonical_signature_base64_alias_is_rejected` contra el `scripts/e3bundle.py` de `v0.1.3` | 2 fallan: un bundle con una clave presentada bajo un alias Base64 da `VERIFIED` (exit 0) en lugar de rechazarse | mismo entorno |
| Tags que contienen el arreglo (`d17458c`) | ninguna | `git tag --contains` |

Lectura: `v0.1.3` es vulnerable a la reutilización de clave por alias Base64 y el arreglo existe solo en `main`. Limitaciones: no se ha ejecutado la suite completa (solo `test_e3bundle.py`), ni la paridad CLI/navegador, ni en otro sistema operativo.

## Alcance interno (por hacer en el repositorio)

- Arreglo Base64 en una release: pendiente (en `main`, sin release).
- Regresión automatizada: presente en `main`; sin release que la incluya.
- SBOM: pendiente.
- Firma de la release: pendiente.
- Revocación de claves: no implementada (el CLI no tiene lista de revocación). Siguiente incremento tras la release.

## Alcance externo (no se cierra dentro del repositorio)

- Replay independiente: pendiente.
- Quórum de firmas humanas: 0/2.
- Atestación del runner: pendiente.
- Publicación en PyPI: bloqueada hasta que el publicador configure 2FA y el publisher pendiente.
