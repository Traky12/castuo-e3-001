# Integración con CASTÚO-SYSTEM

`e3bundle` es la herramienta pública de verificación de integridad y autoría de paquetes de evidencia utilizada por CASTÚO-SYSTEM.

## Propósito

CASTÚO-SYSTEM requiere poder registrar, conservar y verificar evidencias de operaciones de campo, incluso en entornos con conectividad irregular. `e3bundle` proporciona un mecanismo reproducible para empaquetar, firmar y verificar dichas evidencias sin depender de un servicio centralizado durante la verificación.

## Responsabilidades

| Componente | Responsabilidad |
|---|---|
| `CASTÚO-SYSTEM` | Define el caso de uso, la hoja de ruta, los criterios de aceptación, las decisiones de promoción y el estado del proyecto |
| `e3bundle` | Genera manifiestos, calcula hashes SHA-256, valida firmas Ed25519 y permite verificar paquetes sin conexión |
| `castuo-system.es` | Comunica el estado público, los límites del proyecto y los enlaces a evidencia verificable |

## Flujo de evidencia

1. CASTÚO-SYSTEM registra un resultado técnico, una decisión de gobernanza, una prueba o un resultado de piloto.
2. Se seleccionan únicamente los ficheros no sensibles que deben formar parte del paquete de evidencia.
3. `e3bundle` genera un manifiesto con hashes SHA-256 de los ficheros incluidos.
4. El manifiesto se firma mediante Ed25519 conforme a la política de claves configurada.
5. Cualquier verificador puede comprobar el paquete sin conexión mediante `e3bundle`.
6. CASTÚO-SYSTEM evalúa si la evidencia es suficiente para avanzar de fase.
7. `castuo-system.es` actualiza el estado público únicamente cuando existe evidencia verificable y una decisión de gobernanza registrada.

## Criterios de evidencia

Una evidencia solo puede utilizarse para actualizar el estado público o promover una fase si cumple, como mínimo, los siguientes requisitos:

- Incluye un manifiesto con hashes SHA-256.
- Incluye una firma Ed25519 válida.
- Puede verificarse sin conexión mediante `e3bundle`.
- Identifica la versión de `e3bundle`, la fecha de generación y el responsable de la evidencia.
- No incluye secretos, credenciales, datos personales, claves privadas ni información confidencial.
- Indica claramente qué afirma y qué no afirma la evidencia.

## Límites de la verificación

La verificación correcta de un paquete mediante `e3bundle` demuestra que:

- Los ficheros incluidos coinciden con el manifiesto.
- Las firmas cumplen la política de claves configurada por quien verifica.
- El paquete no ha sido alterado después de su firma, siempre que las claves y la política de verificación sean fiables.

La verificación **no** demuestra por sí sola que:

- El dato original sea exacto, completo o de alta calidad.
- El origen del dato sea auténtico.
- El producto cumpla una norma, reglamento o certificación.
- Un piloto haya sido validado.
- El sistema esté listo para producción.

## Estado de integración

| Elemento | Estado |
|---|---|
| Verificación offline de integridad y firmas | Disponible en e3bundle alpha |
| Captura offline | En desarrollo |
| Sincronización | En desarrollo |
| Piloto validado en campo | Pendiente |
| Revisión independiente | Pendiente |
| Promoción E3-001 | Bloqueada hasta disponer de evidencia suficiente |


## UAVcor / SUBER UAV — límites de interoperabilidad

UAVcor es el nombre de la iniciativa/vertical forestal; SUBER UAV es la capacidad sectorial que actualmente vive en `castuo-agro-edge/capabilities/suber-uav/`. Este repositorio sigue siendo el verificador offline E3; no se convierte en el runtime UAV ni en la autoridad de identidad del núcleo.

### Referencias

- [Coordinación UAVcor en CASTÚO-SYSTEM #855](https://github.com/Traky12/Castuo-system/issues/855).
- [Índice multirrepositorio CASTÚO-SYSTEM PR #856](https://github.com/Traky12/Castuo-system/pull/856).
- [Edge export issue #40](https://github.com/Traky12/castuo-agro-edge/issues/40).
- [Edge implementation/ensayos PR #63](https://github.com/Traky12/castuo-agro-edge/pull/63).
- [EvidenceObject 2.0 schema](https://github.com/Traky12/castuo-evidence/blob/master/schemas/evidence-object-2.0.schema.json).

### Límite del verificador

El verificador E3 comprueba integridad del contenido respecto al manifiesto y firmas según la política de confianza configurada. No determina por sí solo que una medición sea verdadera, que el sensor estuviera calibrado, que una misión estuviera autorizada, que el dato pertenezca a una parcela concreta ni que una persona haya aprobado la operación.

### Estado exacto de la cadena

- Edge `main` contiene un exportador determinista de eventos sintéticos/locales (`evidence_bridge/bridge/export_pack.py`, blob `668b86ae112d953bccd250ca4723e9ebe1fef943`). La salida se declara `EXPORTED_LOCAL_UNREVIEWED`, con promoción `BLOCKED`.
- Esto no demuestra todavía la conformidad de la salida con EvidenceObject 2.0 ni una ejecución del verificador E3 sobre el mismo paquete producido por Edge.
- La demo PR #112 está fusionada en una rama de pruebas, no en `main`; no se presenta como integración del productor de campo.
- INT-UAV en el HEAD de Edge PR #63 declara 0 PASS, 3 FAIL y 7 BLOCKED.
- Por tanto, el recorrido Edge → EvidenceObject 2.0 → E3 → recepción Core sigue en PLAN/BLOCKED.

La futura suite de compatibilidad debe fijar el SHA del productor, el SHA del schema, el SHA del verificador y las fixtures; incluir éxito, alteración, firma inválida, clave desconocida/revocada, replay, duplicado, orden incorrecto, tenant/alcance mezclado y origen sintético mal etiquetado. Ninguna verificación E3 autoriza un vuelo ni aprueba una decisión operativa.
