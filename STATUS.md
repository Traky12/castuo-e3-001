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

*Candidata de reconciliación, 2027-01-01. Sin revisión independiente. No es una promoción ni una release.*

- Estado PyPI declarado: `Development Status :: 3 - Alpha`.
- Versión publicada: `0.1.3` (prerelease alpha de GitHub, commit `3f622a2c`). PyPI: no publicada (`invalid-publisher`). GHCR: publicada.
- Versión de `main` (`bee22c89ac45586f059074d02c2654fd026af407`): `pyproject.toml` declara `0.1.4`. Comprobación GitHub 2027-01-01: no existe tag ni release v0.1.4 (HTTP 404). El código corregido aún no está publicado como release. PyPI/GHCR no reconsultados en esta revisión; las observaciones anteriores son históricas.
- Objetivo siguiente: `0.1.4` alpha corregida; preparación en PR, publicación BLOCKED hasta evidencia exacta y revisión independiente.
- Criterio para Beta (propuesto, sin umbral validado): release publicada con el arreglo de seguridad, regresión automatizada, SBOM, firma verificable y publicación en PyPI.

Esta escala es la del producto (clasificador PyPI). No sustituye ni se mezcla con los gates de gobernanza de la tabla anterior ni con las escalas de otros repositorios.

## Evidencia de reverificación (alias Base64)

| Comprobación | Resultado | Entorno |
|---|---|---|
| `tests/test_e3bundle.py` sobre `main` `2334684` | 38 pasan, 36 subtests pasan | `python:3.12-slim`, Docker Linux |
| `test_noncanonical_base64_alias_cannot_count_same_key_twice` y `test_noncanonical_signature_base64_alias_is_rejected` contra el `scripts/e3bundle.py` de `v0.1.3` | 2 fallan: un bundle con una clave presentada bajo un alias Base64 da `VERIFIED` (exit 0) en lugar de rechazarse | mismo entorno |
| Tags que contienen el arreglo (`d17458c`) | ninguna | `git tag --contains` |

Lectura: `v0.1.3` es vulnerable a la reutilización de clave por alias Base64 y el arreglo existe solo en `main`. Limitaciones de aquella reverificación histórica: no se ejecutó la suite completa. El PR #149 obtuvo CI de paridad, tests y auditorías en el SHA anterior 9d945a93839233df1c2658d69ab9c01a2249f4dc; comprobar de nuevo en el nuevo SHA candidato.

## Alcance interno (por hacer en el repositorio)

- Arreglo Base64 en una release: pendiente (en `main`, sin release).
- Regresión automatizada: presente en `main`; sin release que la incluya.
- SBOM: el workflow package prepara SBOM runtime resuelto de wheel y distribuciones sin firmar; se debe comprobar el nuevo SHA y conservar/releer artefactos antes de publicación.
- Firma de la release: pendiente.
- Revocación de claves: el CLI en main incorpora trust store versionado y roles con rechazo de claves revocadas. No implica custodia o enrolamiento real.

## Incremento experimental (2027-01-01)

- 32/32 pruebas locales (16 transporte + 16 recuperación), Python 3.12.16, cryptography 51.0.1; CI exclusiva añadida, resultado a verificar en el nuevo head. No cambia el CLI ni el perfil de release.
- Contrato de preparación y custodia: [RELEASE-AND-CUSTODY](experiments/transport-v1/RELEASE-AND-CUSTODY.md). Sin publicación, escalado de permisos, HSM, witness real, identidad humana, aprobación ni cambio de gates.

## Seguimiento de empaquetado e integridad (2027-01-02)

- El PR #149 figura fusionado sin reviews aprobatorias; main `72077cc3f17e78a56f98a23fb89aace70aa43650` conserva el mismo árbol Git que candidato `1ddd567e71f79eed39afdfac989334ff28b410ff`. Sus cuatro workflows push consultados resultan success. No constituye revisión externa.
- Candidata: antes de retener distribuciones, verificar inventario exacto y hashes, preparar todos los archivos regulares del wheel/sdist y metadatos en un directorio aislado, rechazar rutas inseguras, enlaces y límites excedidos, ejecutar Gitleaks 8.30.1 con checksum de descarga fijado y política del repositorio. Sólo se informa conteo y resultado, sin coincidencias, secretos ni reportes brutos. Si el escáner no está disponible, falla o detecta coincidencias, no retener el paquete. No se publica nada.
- La primera candidata de scan (ba503e92e6dd73184d834f2ca208762ee350085b) registró 0 hallazgos de Gitleaks en el paquete construido, pero tuvo fallo en la prueba de barra invertida en las tres plataformas Windows. El escritor ZIP normaliza nombres en Windows; se valida ahora también el nombre original y se rechazan nombres no portables. Se reejecutan 21 regresiones sintéticas locales. La CI del nuevo SHA debe confirmar Windows y el nuevo paquete; conservar los resultados del primer SHA como históricos.
- El preparador pasa pruebas negativas sintéticas locales; se verificaron los cuatro hashes del artefacto anterior y la extracción acotada de 7/24/3 archivos wheel/sdist/metadatos. La descarga local del escáner expiró; no se declara scan limpio local del artefacto histórico. CI debe demostrar scan exact-head del nuevo paquete; autoridad, custodia, revisión y promoción permanecen bloqueadas. Resultado rule-based no garantiza ausencia de secretos, ni sustituye revisión de historial o dependencias.

## Alcance externo (no se cierra dentro del repositorio)

- Replay independiente: pendiente.
- Quórum de firmas humanas: 0/2.
- Atestación del runner: pendiente.
- Publicación en PyPI: bloqueada hasta que el publicador configure 2FA y el publisher pendiente.
