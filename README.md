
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