# Independent review call — e3bundle alpha v0.1.3

**Status:** invitation draft · no reviewer appointed · no response recorded  
**Review target:** public source tag `v0.1.3`, commit `3f622a2cfd5cf1826d22d9266b542710d8b0faf1`  
**Repository:** https://github.com/Traky12/castuo-e3-001

## English

### Request

We are inviting an independent technical review of the public e3bundle v0.1.3 alpha. The request is deliberately bounded to the public source repository and the synthetic fixtures shipped with the pinned tag.

We would value either a reviewer with hands-on experience in Python security engineering, cryptographic protocol implementation, software supply-chain assurance or reproducible builds, or a referral to an individual or research group interested in a small, evidence-led review.

### Scope

Please assess only what can be reproduced from the pinned public commit:

- SHA-256 manifest parsing and file-integrity checks;
- handling of missing, modified, undeclared and unsafe paths;
- Ed25519 signature verification and canonical encoding;
- configured trusted-key and distinct-key threshold behaviour;
- JSON/text reporting and exit-code behaviour;
- reproducibility of the documented synthetic CLI examples.

The exact commands and expected results are in [the bounded reproduction kit](REPRODUCTION-KIT-v0.1.3.md). Please record the exact commit, platform, Python version, commands, output, exit codes and discrepancies in the [report template](REPRODUCTION-REPORT-TEMPLATE.md).

### Exclusions and limits

- No access to private repositories, private infrastructure, customer data, credentials or internal endpoints is requested or offered.
- No field data, UAV flights, animal studies, NeuroCompanion data or pilot access are in scope.
- This is not a request for certification, regulatory conformity, legal advice, production approval, penetration-test attestation or endorsement.
- Cryptographic verification does not prove that the underlying evidence is true or that a public key belongs to a named real-world person.
- The reviewer must not use or request secrets or private keys.

### Reviewer independence

Please disclose any authorship, employment, financial, advisory, family or other relationship that could reasonably affect independence. The PR author and the reviewer must be different people. The reviewer must not approve their own contribution or report.

A report is counted only after a real external reviewer has submitted it and the maintainer has accepted it against the stated criteria. A meeting, message, issue comment, star, fork or informal statement is not a reproduction report.

### Acceptance criteria

A report can be considered for acceptance only when it:

1. identifies the pinned source commit and execution environment;
2. reproduces the valid synthetic fixture as `VERIFIED` with exit code 0;
3. reproduces the tampered fixture as `FAILED` with a hash-mismatch finding and exit code 1;
4. records the create/sign/verify/tamper exercise if that part was attempted;
5. includes commands and redacted outputs sufficient for another person to inspect;
6. discloses conflicts and clearly states limitations;
7. is reviewed and accepted by a maintainer other than the report author.

An optional cryptographic signature may bind the report bytes to a key. It does not by itself establish the key holder's real-world identity or reviewer independence.

### How to respond

Please reply through your institution's or project's normal public contact route. Do not send private keys, credentials, personal data or confidential reports through a public issue.

**This is an invitation draft. No organisation or individual listed in the outreach matrix has accepted or endorsed the review.**

---

## Español

### Solicitud

Invitamos a una revisión técnica independiente de la versión alfa pública e3bundle v0.1.3. El alcance se limita deliberadamente al repositorio público y a los ejemplos sintéticos incluidos en el tag fijado.

Nos interesa una persona con experiencia práctica en ingeniería de seguridad Python, implementación criptográfica, aseguramiento de cadena de suministro o compilaciones reproducibles, o una recomendación de una persona o grupo de investigación que pueda estar interesado en una revisión acotada y basada en evidencia.

### Alcance

Solicitamos evaluar únicamente lo que pueda reproducirse desde el commit público fijado:

- lectura del manifiesto SHA-256 y comprobación de integridad;
- tratamiento de archivos ausentes, modificados, no declarados y rutas inseguras;
- verificación Ed25519 y codificación canónica;
- comportamiento de claves de confianza y umbrales de claves distintas;
- informes JSON/texto y códigos de salida;
- reproducibilidad de los ejemplos sintéticos CLI documentados.

Los comandos y resultados esperados están en el [kit de reproducción acotada](REPRODUCTION-KIT-v0.1.3.md). El informe debe registrar commit exacto, sistema, versión de Python, comandos, salida, códigos de salida y discrepancias mediante la [plantilla de informe](REPRODUCTION-REPORT-TEMPLATE.md).

### Exclusiones y límites

- No se solicita ni se ofrece acceso a repositorios privados, infraestructura privada, datos de clientes, credenciales ni endpoints internos.
- No se incluyen datos de campo, vuelos UAV, ensayos animales, datos de NeuroCompanion ni acceso a pilotos.
- No se solicita certificación, conformidad regulatoria, asesoría legal, aprobación de producción, atestación de pentest ni respaldo institucional.
- La verificación criptográfica no demuestra que la evidencia subyacente sea verdadera ni que una clave pública pertenezca a una persona real identificada.
- La persona revisora no debe solicitar ni utilizar secretos o claves privadas.

### Independencia de la revisión

Se deben declarar relaciones de autoría, empleo, financiación, asesoría, familiares o cualquier otra relación que pueda afectar razonablemente a la independencia. El autor del PR y quien revisa deben ser personas distintas. Nadie puede aprobar su propia contribución o informe.

Solo se contabilizará un informe cuando lo entregue un tercero real y el mantenedor lo acepte conforme a los criterios publicados. Una reunión, mensaje, comentario, estrella, fork o declaración informal no constituye un informe de reproducción.

### Criterios de aceptación

Un informe solo podrá aceptarse cuando:

1. identifique el commit fijado y el entorno de ejecución;
2. reproduzca el ejemplo sintético válido como `VERIFIED`, código 0;
3. reproduzca el ejemplo manipulado como `FAILED`, con hallazgo de hash mismatch y código 1;
4. registre el ejercicio crear/firmar/verificar/manipular cuando se haya ejecutado;
5. aporte comandos y salidas saneadas que permitan inspección;
6. declare conflictos y limitaciones;
7. lo revise y acepte un mantenedor distinto del autor del informe.

Una firma criptográfica opcional puede vincular los bytes del informe a una clave. Por sí sola no acredita la identidad real del titular de la clave ni la independencia de la persona revisora.

### Respuesta

Responda mediante el canal público habitual de su institución o proyecto. No envíe claves privadas, credenciales, datos personales ni informes confidenciales mediante issues públicos.

**Este documento es un borrador de convocatoria. Ninguna organización o persona de la matriz de contacto ha aceptado ni respaldado esta revisión.**
