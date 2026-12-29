# Ciclo de vida de claves E3-001

## Estado actual

El archivo `trust/e3-001-trust-store.json` empieza deliberadamente con `keys: []`. Por tanto, las firmas Ed25519 autocontenidas dentro de un paquete **no autentican por sí solas** a un runner ni a un revisor, y la validación de evidencia externa debe detenerse en `BLOCKED` hasta que existan identidades aprobadas y verificadas fuera del paquete.

Esta política no altera la demo sintética: puede devolver `DEMO_VALIDATED`, pero nunca `VERIFIED_FOR_G2`, `oneV=true` ni autorización de promoción.

## Modelo de confianza

Cada entrada aprobada registra:

- `key_id`: identificador único e inmutable de esa versión de clave.
- `subject_id`: identidad exacta del runner o revisor.
- `role`: `runner`, `reviewer` o `publisher`; la clave de publicación debe ser distinta de las claves de runner y revisor.
- `public_key_b64`: clave pública Ed25519 en Base64 canónico; nunca una clave privada.
- `status`: `trusted` o `revoked`.
- `approved_by` y `approval_ref`: responsable y referencia de revisión que autorizó el alta.
- Si se revoca: `revocation_ref` y `revocation_reason`.

Los validadores rechazan identidades no inscritas, claves que no coinciden, claves revocadas, duplicados y más de una clave activa por identidad y rol. El cortafuegos del snapshot exige que `public_verification.key_id` y su clave pública coincidan con una entrada activa `role: publisher`; una clave incluida por el propio snapshot no crea confianza. Las claves públicas no se deben copiar del paquete candidato para incorporarlas al trust store: deben comprobarse mediante un canal externo y un procedimiento de prueba de posesión.

## Alta y separación de funciones

1. Verificar la identidad y el control de la clave por un canal independiente del paquete que se evaluará.
2. Crear una propuesta de cambio limitada al trust store con huella, identidad, rol, propósito, responsable y evidencia de aprobación.
3. Exigir una revisión distinta del proponente; el autor no puede autoaprobar el alta ni aprobar la publicación que depende de ella.
4. Comprobar que una misma clave no se comparte entre runner y revisores y que los revisores no reutilizan claves entre identidades.
5. Fusionar sólo después de que las revisiones requeridas y las comprobaciones del repositorio hayan pasado.

La entrada en el trust store es una decisión de confianza, no un resultado de CI. El commit que la incorpora y su revisión constituyen parte de la procedencia de esa decisión.

## Inscripción de la clave publicadora

La clave publicadora debe registrarse bajo `role: publisher` con `subject_id` igual al `key_id` publicado (por defecto, `CASTUO-E3-SNAPSHOT-SIGNER-1`). No añadas esa entrada hasta que la clave privada real haya sido provisionada por el propietario y la huella pública se haya comprobado por un canal distinto del snapshot.

Para derivar únicamente la clave pública en un entorno controlado donde el gestor de secretos ya haya expuesto el secreto a una variable de entorno, este patrón no imprime la clave privada:

```python
import base64
import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

raw = base64.b64decode(os.environ["CASTUO_SNAPSHOT_SIGNING_KEY_B64"], validate=True)
if len(raw) == 32:
    private_key = Ed25519PrivateKey.from_private_bytes(raw)
else:
    private_key = serialization.load_pem_private_key(raw, password=None)
public_key = private_key.public_key().public_bytes(
    serialization.Encoding.Raw, serialization.PublicFormat.Raw
)
print(base64.b64encode(public_key).decode("ascii"))
```

La salida es material público. Comprueba su huella con el custodio y la referencia de aprobación antes de añadir la entrada al trust store mediante una propuesta revisada por otra persona. No uses una clave generada dentro de una demo, no copies la clave del snapshot candidato para confiar en ella y no guardes el valor privado en comandos, logs ni historial de shell. Si todavía no existe una clave aprobada, deja la lista vacía y mantén el firewall bloqueado.

## Rotación y revocación

- **Rotación normal:** generar una clave nueva fuera del repositorio; verificar su titularidad; añadir una entrada nueva con nuevo `key_id`; aprobarla mediante revisión; y marcar como `revoked` la anterior en un cambio auditado. No se reutilizan IDs ni se reescribe el historial.
- **Compromiso o sospecha:** revocar inmediatamente la clave afectada mediante un cambio de emergencia revisado por una segunda persona, registrar motivo y referencia del incidente y volver a evaluar los paquetes firmados con esa clave.
- **Regla de evaluación:** las claves revocadas no satisfacen el umbral de confianza. No se confía en `signed_at` autocertificado para demostrar que una firma se creó antes de la revocación; sin una marca temporal de confianza, el tiempo declarado no resuelve esa duda.
- **Custodia:** las claves privadas permanecen en el dispositivo del titular o en un gestor de secretos aprobado. Nunca se guardan en Git, paquetes de evidencia, páginas web, informes de verificación ni logs.

La clave privada de publicación del snapshot tiene un uso y un límite distintos: debe permanecer únicamente en el environment protegido `public-snapshot`, disponible sólo para el job publicador aprobado. La clave pública correspondiente se inscribe como `role: publisher` tras verificar la huella por un canal externo y revisar la propuesta. No se introduce una clave real ni se desbloquea la publicación de forma automática.

## Límites de la afirmación

El trust store enlaza las claves autorizadas con identidades/roles aceptados por el proceso de gobernanza. No demuestra por sí solo independencia social, ausencia de conflicto de interés, calidad de la revisión, veracidad de los datos, validación de campo, seguridad completa o preparación para producción. Esos aspectos requieren evidencia separada.

**Estado conservador:** mientras el registro esté vacío o no haya claves verificadas, la validación externa y la publicación de snapshots permanecen bloqueadas. No se añadirán claves ficticias para conseguir un resultado verde.


## Uso desde el CLI de e3bundle

El CLI puede consumir el mismo formato versionado `castuo.e3-001.trust-store.v1` que utiliza el validador de evidencia externa:

```bash
e3bundle verify evidence/ \
  --trusted-key-store trust/e3-001-trust-store.json \
  --min-signatures 3 \
  --require-role reviewer=2 \
  --require-role runner=1 \
  --strict
```

- `--trusted-key-store` vincula exactamente `signer_id`, `role` y la clave pública Ed25519 inscrita.
- Sólo las entradas `status: trusted` cuentan. Las claves revocadas, desconocidas o con rol/identidad/clave discordante no satisfacen el umbral.
- `--require-role` es repetible y exige claves distintas por rol. Dos runners no satisfacen un quorum de dos reviewers.
- `--trusted-keys` sigue disponible para compatibilidad con el mapa heredado `signer_id → public_key_b64`, pero es mutuamente excluyente con `--trusted-key-store` y no ofrece revocación ni quorum por rol.
- La verificación permanece offline y de solo lectura. El CLI no crea, aprueba, rota ni revoca claves.
- El informe JSON identifica `trust_source`, `trusted_key_ids`, recuentos por rol y umbrales solicitados.

Los campos `approved_by` y `approval_ref` son metadatos de procedencia; el CLI no puede comprobar la identidad humana ni la independencia del aprobador. La prueba de posesión, comprobación de identidad y aprobación deben existir fuera del paquete y ser revisadas por una persona distinta del proponente.

**Compatibilidad de superficies:** la Action compuesta puede pasar el trust store y los umbrales al CLI. La demo de navegador mantiene su verificación local existente y todavía no evalúa este registro ni los umbrales por rol. Por tanto, no debe presentarse como equivalente funcional de la nueva política de roles; la paridad existente se limita al perfil común de integridad y firmas. Esa extensión del navegador requiere un incremento separado y pruebas de paridad antes de anunciarla.

El registro de confianza público de este repositorio permanece vacío. Las claves y los aprobadores sintéticos usados en CI son fixtures efímeros y nunca se incorporan a `trust/e3-001-trust-store.json`.