
# Mecodex Cloud Automation

## Descripción

Proyecto académico de Computación Distribuida orientado
a la automatización de estados de cuenta y gestión
preventiva de cartera mediante servicios de AWS.

La solución se integrará con Mecodex ERP para identificar
clientes con cuotas de crédito vencidas, generar estados
de cuenta en formato PDF, enviarlos por correo electrónico
y almacenar los documentos en Amazon S3.

## Objetivo

Diseñar, desarrollar y desplegar una solución distribuida
que permita automatizar la generación y el envío de estados
de cuenta, tanto de manera programada como manual.

## Arquitectura

La solución contempla los siguientes componentes:

- Mecodex ERP: API REST y MySQL.
- Amazon EC2.
- AWS Lambda.
- Amazon S3.
- Amazon EventBridge.
- AWS IAM.
- Amazon CloudWatch.
- Amazon VPC.
- Gmail SMTP.

## Tecnologías

- Python 3.12.
- Flask.
- Bootstrap.
- ReportLab.
- Boto3.
- Docker.
- Git y GitHub.

## Instalación local

Crear el entorno virtual:

    python3.12 -m venv .venv

Activar el entorno virtual:

    source .venv/bin/activate

Instalar las dependencias:

    python -m pip install -r requirements.txt

Crear el archivo de configuración local:

    cp .env.example .env

## Contexto académico

- Asignatura: Computación Distribuida.
- Modalidad: desarrollo individual.
- Disponibilidad: 24 horas de trabajo.
- Entorno de nube: AWS Academy Learner Lab.

## Estado del proyecto

En desarrollo.

La arquitectura corresponde a la solución propuesta.
Las funcionalidades serán implementadas y validadas
durante la ejecución del proyecto.



## Delimitación temporal del alcance

Para la primera versión del MVP se utilizará un JWT
preconfigurado para consumir la API REST de Mecodex.

No se implementarán mecanismos de inicio de sesión,
administración de usuarios ni renovación automática
de tokens.

La aplicación web estará destinada exclusivamente
a pruebas en un entorno de acceso restringido.

Estas funcionalidades se aplazan para una futura
versión del proyecto, priorizando la generación de
estados de cuenta PDF, el almacenamiento en Amazon S3,
el envío de correos electrónicos y la automatización
mediante servicios de AWS.


## Integración de estados de cuenta

El componente `AccountStatementService` centraliza la orquestación de los servicios de consulta de cartera, generación de documentos PDF y almacenamiento en Amazon S3.

### Funcionalidades implementadas

- Consulta de información de cartera mediante la API REST de Mecodex.
- Identificación de clientes y créditos en mora.
- Generación individual de estados de cuenta en formato PDF.
- Asignación de identificadores únicos mediante UUID.
- Almacenamiento privado de documentos en Amazon S3.
- Generación de registros JSON asociados al procesamiento.
- Verificación de integridad de los documentos mediante SHA-256.
- Identificación de disponibilidad de correo electrónico.

### Resultados de las pruebas de integración

La prueba integral permitió consultar 25 clientes en mora desde Mecodex y procesar cinco créditos correspondientes al cliente seleccionado, utilizando datos de prueba derivados de la estructura de la respuesta original.

El documento generado tuvo un tamaño de 3.261 bytes y se verificó su almacenamiento, recuperación e integridad en Amazon S3. La prueba finalizó exitosamente en 1,74 segundos.

### Consideraciones y limitaciones

- El entorno AWS Academy Sandbox no garantiza la persistencia de recursos entre sesiones.
- La infraestructura puede reconstruirse mediante el script `scripts/provision_s3.py`.
- Las pruebas de almacenamiento utilizan información ficticia para proteger los datos personales y financieros de los clientes.
- La generación de documentos es independiente de la disponibilidad de correo electrónico.
- El manejo de fallos parciales y la autorización de acceso por tenant deberán fortalecerse antes de un despliegue en producción.
- El envío de correos electrónicos y la automatización mediante AWS Lambda corresponden a etapas posteriores.


## Integración de notificaciones por correo electrónico

Mecodex Cloud Automation incorpora un mecanismo de notificación automatizada mediante Gmail SMTP, que permite enviar estados de cuenta previamente generados y almacenados en Amazon S3.

### Componentes implementados

- `EmailService`: construcción de mensajes, incorporación de documentos PDF adjuntos y envío mediante una conexión cifrada STARTTLS.
- `NotificationService`: recuperación de documentos desde Amazon S3, verificación de integridad, control de estados de envío y actualización de registros JSON.

### Controles de seguridad

- Autenticación SMTP mediante contraseña de aplicación.
- Configuración de credenciales mediante variables de entorno.
- Redirección de destinatarios mediante modo seguro de pruebas.
- Verificación de integridad de documentos mediante SHA-256.
- Bloqueo de envíos duplicados en ejecuciones secuenciales.
- Control de reintentos ante errores confirmados.
- Bloqueo de reintentos cuando el resultado del envío es incierto.
- Autorización explícita para ejecutar pruebas con envío real.

### Resultados de integración

Se validó exitosamente el flujo integral de generación, almacenamiento, recuperación y envío de un estado de cuenta PDF utilizando Amazon S3 y Gmail SMTP.

La prueba generó un documento de 3.051 bytes, verificó su integridad, registró la aceptación del mensaje por el servidor SMTP y actualizó el registro JSON asociado con el estado ENVIADO.

El procesamiento finalizó en 4,65 segundos y se comprobó el bloqueo de un segundo intento de envío.

### Limitaciones

El alcance académico contempla el envío controlado de documentos ficticios a destinatarios autorizados para pruebas.

La autorización de destinatarios reales por tenant, el control de concurrencia entre procesos y la recuperación ante fallos parciales deberán fortalecerse antes de un despliegue en producción.

El estado ENVIADO representa la aceptación del mensaje por el servidor SMTP y no constituye una confirmación de lectura o entrega definitiva.


## Automatización mediante AWS Lambda

Mecodex Cloud Automation incorpora una arquitectura serverless que permite ejecutar remotamente las operaciones de consulta de cartera, generación de estados de cuenta, almacenamiento de documentos y notificación mediante correo electrónico.

### Arquitectura de ejecución distribuida

La función AWS Lambda establece comunicación directa con la API remota de Mecodex mediante HTTPS y autenticación por token. Los documentos generados se almacenan en un bucket privado de Amazon S3 y las notificaciones se procesan mediante Gmail SMTP utilizando una conexión cifrada STARTTLS.

### Operaciones disponibles

| Operación | Descripción |
|---|---|
| `consultar_cartera` | Consulta y consolidación de indicadores de cartera desde Mecodex. |
| `generar_estado_cuenta` | Generación del documento PDF y almacenamiento en Amazon S3. |
| `enviar_estado_cuenta` | Recuperación, verificación y envío de un documento previamente generado. |
| `generar_y_enviar` | Ejecución integral de generación, almacenamiento y envío mediante una única invocación. |

### Configuración de AWS Lambda

- Nombre: `mecodex-generate-account-statement`.
- Runtime: Python 3.12.
- Arquitectura: x86_64.
- Memoria asignada: 512 MB.
- Timeout: 60 segundos.
- Región: us-east-1.
- Manejador: `lambda_function.lambda_handler`.
- Rol de ejecución: LabRole.
- Tipo de despliegue: paquete ZIP.
- Tipo de invocación: síncrona mediante Boto3.

### Empaquetado de dependencias

Se utiliza Docker y la imagen oficial de AWS Lambda para Python 3.12, garantizando la compatibilidad de las dependencias con el entorno Linux de ejecución.

Archivos asociados:

- `Dockerfile.lambda`: definición del entorno de construcción.
- `requirements-lambda.txt`: dependencias requeridas por Lambda.
- `scripts/build_lambda.sh`: construcción, validación y empaquetado automatizado.

Para generar el paquete de despliegue:

```bash
chmod +x scripts/build_lambda.sh
./scripts/build_lambda.sh
```

El paquete se genera en `dist/mecodex-lambda.zip`.

### Aprovisionamiento de infraestructura

El proyecto incorpora scripts para automatizar el aprovisionamiento y la configuración de los recursos AWS:

```bash
python scripts/check_lambda_environment.py
python scripts/provision_s3.py
python scripts/provision_lambda.py
```

El aprovisionamiento de Lambda incluye la validación del paquete ZIP, la disponibilidad del bucket, el rol de ejecución, las variables de entorno y la integridad SHA-256 del código desplegado.

El script detecta funciones existentes y actualiza el código o la configuración únicamente cuando se identifican cambios.

### Restricciones de AWS Academy

Durante el despliegue se identificó que el usuario programático awsstudent no cuenta con autorización iam:PassRole sobre LabRole.

Como alternativa autorizada, la función Lambda se creó inicialmente desde la consola de AWS Academy. Posteriormente, se utilizó Boto3 para desplegar el código y actualizar automáticamente su configuración.

La infraestructura del entorno académico es temporal. Por esta razón, los scripts de aprovisionamiento permiten reconstruir los recursos cuando se inicia una nueva sesión o se asigna una cuenta diferente.

### Cliente de invocación

El componente `services/lambda_service.py` permite invocar remotamente las operaciones disponibles mediante Boto3, gestionar errores de comunicación y recuperar las respuestas y los registros de ejecución.

### Resultados de rendimiento

Las pruebas funcionales realizadas directamente sobre AWS Lambda permitieron obtener las siguientes mediciones:

| Operación | Duración | Memoria máxima utilizada |
|---|---:|---:|
| Consultar cartera | 311,80 ms | 88 MB |
| Generar estado de cuenta | 858,75 ms | 104 MB |
| Enviar estado de cuenta | 2.319,13 ms | 130 MB |
| Generar y enviar | 2.349,03 ms | 118 MB |

Las mediciones corresponden a ejecuciones individuales y no representan pruebas de rendimiento bajo carga.

### Pruebas de regresión

El 24 de diciembre de 2026 se ejecutó la suite completa de pruebas:

```bash
RUN_EMAIL_SEND_TEST=false python -m pytest tests/ -v -s
```

Resultados:

- 47 pruebas recopiladas.
- 43 pruebas exitosas.
- 4 pruebas omitidas intencionalmente.
- 0 pruebas fallidas.
- Tiempo total: 38,30 segundos.

Las pruebas omitidas corresponden a envíos reales de correo electrónico, los cuales requieren autorización explícita y fueron validados individualmente.

### Seguridad y limitaciones

- Almacenamiento privado en Amazon S3 con cifrado SSE-S3.
- Verificación de integridad de documentos mediante SHA-256.
- Comunicación HTTPS con la API de Mecodex.
- Comunicación SMTP cifrada mediante STARTTLS.
- Uso del rol IAM de ejecución para acceder a los servicios AWS.
- Exclusión de credenciales y archivos sensibles del repositorio y del paquete ZIP.
- Generación y almacenamiento de documentos ficticios en el entorno académico.
- Envío exclusivo a destinatarios autorizados para pruebas.
- Control de duplicados en ejecuciones secuenciales.
- Recuperación de referencias de documentos ante fallos parciales de notificación.

Para un despliegue en producción será necesario fortalecer la gestión de secretos, la autorización por tenant, el control de concurrencia, la idempotencia de las operaciones de negocio y la recuperación ante fallos parciales.

## Aplicación web Mecodex Cloud Automation

El proyecto incorpora una aplicación web desarrollada con Flask, Jinja2, HTML, CSS y JavaScript, que permite interactuar con los servicios distribuidos implementados en AWS.

### Funcionalidades

- Consulta de indicadores de cartera mediante AWS Lambda.
- Generación remota de estados de cuenta en formato PDF.
- Generación y envío de documentos mediante una única invocación.
- Consulta del historial de documentos almacenados en Amazon S3.
- Filtrado de documentos por estado de notificación.
- Visualización y descarga de archivos PDF.
- Consulta de información detallada de cada documento.
- Envío de documentos previamente generados.
- Actualización automática del historial después del procesamiento.
- Manejo de errores de comunicación, procesamiento y almacenamiento.
- Validación de integridad documental mediante SHA-256.

### Ejecución local

Desde la raíz del repositorio, con las dependencias instaladas y las credenciales de AWS configuradas:

```bash
python -m web.app
```

La aplicación estará disponible en:

http://127.0.0.1:5000/

### API REST

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/` | Dashboard principal. |
| GET | `/health` | Comprobación de disponibilidad de Flask. |
| GET | `/api/cartera` | Consulta remota de indicadores de cartera. |
| POST | `/api/estados-cuenta/generar` | Generación de estado de cuenta. |
| POST | `/api/estados-cuenta/generar-y-enviar` | Procesamiento integral de generación y envío. |
| POST | `/api/estados-cuenta/enviar` | Envío de un documento existente. |
| GET | `/api/documentos` | Consulta del historial documental. |
| GET | `/api/documentos/<documento_id>` | Consulta individual del documento. |
| GET | `/api/documentos/<documento_id>/pdf` | Visualización y descarga de PDF. |

### Contenerización mediante Docker

La aplicación web se ejecuta dentro de un contenedor Docker basado en Python 3.12, utilizando Gunicorn como servidor WSGI.

Características de la imagen:

- Imagen: `mecodex-cloud-automation:1.0.0`.
- Imagen base: `python:3.12-slim`.
- Servidor WSGI: Gunicorn.
- Usuario de ejecución sin privilegios de administrador.
- Puerto interno: 5000.
- Puerto externo: 5001.
- Publicación restringida a la interfaz local.
- Health check automatizado.
- Credenciales suministradas durante la ejecución.
- Envíos de correo deshabilitados por defecto.

### Configuración del entorno Docker

Crear el archivo de configuración a partir de la plantilla:

```bash
cp .env.web.example .env.web
```

Configurar las credenciales temporales de AWS Academy y verificar la región, el nombre de la función Lambda y el prefijo del bucket S3.

El archivo `.env.web` contiene información sensible y no debe incluirse en el repositorio.

### Construcción de la imagen

```bash
docker build -t mecodex-cloud-automation:1.0.0 .
```

### Ejecución del contenedor

```bash
docker run -d \
    --name mecodex-web \
    --env-file .env.web \
    -p 127.0.0.1:5001:5000 \
    mecodex-cloud-automation:1.0.0
```

Acceder a la aplicación mediante:

http://127.0.0.1:5001/

### Verificación del contenedor

```bash
docker ps
docker logs mecodex-web
curl http://127.0.0.1:5001/health
```

### Administración del contenedor

```bash
docker stop mecodex-web
docker start mecodex-web
docker restart mecodex-web
docker rm -f mecodex-web
```

Los documentos permanecen almacenados en Amazon S3 independientemente del ciclo de vida del contenedor, mientras se conserve la infraestructura AWS correspondiente.

Cuando las credenciales temporales de AWS Academy expiren, será necesario actualizar `.env.web` y recrear el contenedor.

### Resultados de la contenerización

La imagen Docker fue construida y ejecutada exitosamente sobre una arquitectura ARM64.

Durante las pruebas realizadas se obtuvieron los siguientes resultados:

| Indicador | Resultado |
|---|---|
| Versión Python | 3.12.16 |
| Arquitectura | aarch64 |
| Tamaño de imagen | 340 MB |
| Tiempo de construcción inicial | 22,4 segundos |
| Tiempo de reconstrucción con caché | 0,6 segundos |
| Health check | Exitoso |
| Conexión AWS mediante STS | Exitosa |
| Invocación remota de Lambda | Exitosa |
| Recuperación de documentos desde S3 | Exitosa |

### Pruebas finales de regresión

El 24 de diciembre de 2026 se ejecutó la suite completa de pruebas automatizadas:

```bash
RUN_EMAIL_SEND_TEST=false python -m pytest tests/ -v -s
```

Resultados obtenidos:

- 103 casos de prueba recopilados.
- 99 pruebas exitosas.
- 4 pruebas omitidas intencionalmente.
- 0 pruebas fallidas.
- Tiempo total de ejecución: 35,79 segundos.
- Tasa de éxito de las pruebas ejecutadas: 100%.

Las pruebas omitidas corresponden a operaciones de envío real de correo electrónico que requieren autorización explícita y fueron validadas individualmente durante el desarrollo.

### Seguridad y limitaciones del alcance académico

La aplicación utiliza información real para la consulta consolidada de cartera, pero la generación y el envío de documentos se restringen al cliente ficticio `DEMO-LAMBDA`.

Los envíos se realizan exclusivamente al destinatario autorizado mediante el modo seguro de pruebas.

Los registros documentales de demostración incluyen resultados de pruebas con SMTP real y simulado.

La aplicación web no incorpora autenticación propia, por lo que su ejecución está limitada al entorno local.

Para una futura implementación en producción será necesario incorporar autenticación y autorización por tenant, gestión centralizada de secretos, control de concurrencia, idempotencia de operaciones de negocio, paginación documental y una estrategia de infraestructura permanente.