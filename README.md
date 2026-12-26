
# Mecodex Cloud Automation

**Versión 1.1.0 | Proyecto académico de Computación Distribuida**

Plataforma distribuida para la automatización de estados de
cuenta y gestión preventiva de cartera de Mecodex ERP,
implementada mediante servicios de Amazon Web Services (AWS).

## 1. Información del proyecto

| Parámetro | Descripción |
|---|---|
| Asignatura | Computación Distribuida |
| Modalidad | Desarrollo individual |
| Entorno de nube | AWS Academy Learner Lab |
| Región AWS | us-east-1 |
| Versión | 1.1.0 |
| Estado | MVP implementado y desplegado |

### Enlaces

- Aplicación: [Mecodex Cloud Automation](http://100.53.110.150:5000)
- Repositorio: [GitHub](https://github.com/rooseveltfabian/mecodex-cloud-automation)

La disponibilidad de la aplicación depende de la vigencia
del laboratorio AWS Academy y de la dirección IP pública
asignada a la instancia EC2.

El repositorio es privado y requiere autorización de acceso.

## 2. Descripción

Mecodex Cloud Automation permite consultar información de
cartera directamente desde Mecodex ERP, identificar clientes
con créditos vencidos, generar estados de cuenta personalizados
en formato PDF, almacenarlos en Amazon S3 y enviarlos por
correo electrónico.

La solución distribuye las responsabilidades de presentación,
procesamiento, almacenamiento y notificación entre diferentes
componentes y servicios, utilizando una arquitectura híbrida
basada en contenedores y funciones serverless.

## 3. Objetivos

### Objetivo general

Diseñar, implementar y desplegar una solución de computación
distribuida que permita automatizar, bajo demanda, la generación,
el almacenamiento y el envío de estados de cuenta de Mecodex
mediante servicios de AWS.

### Objetivos específicos

- Integrar la API REST de Mecodex para consultar información
  actualizada de cartera.
- Implementar operaciones distribuidas mediante AWS Lambda.
- Generar documentos PDF personalizados.
- Almacenar documentos y registros de procesamiento en Amazon S3.
- Automatizar las notificaciones mediante Gmail SMTP.
- Desarrollar una interfaz web contenerizada.
- Desplegar la aplicación en Amazon EC2.
- Validar la integración, integridad y funcionamiento de los
  componentes mediante pruebas automatizadas.

## 4. Funcionalidades implementadas

- Consulta de indicadores de cartera.
- Consulta dinámica de clientes en mora.
- Búsqueda de clientes por nombre e identificación.
- Filtrado según disponibilidad de correo electrónico.
- Selección individual de clientes.
- Generación de estados de cuenta PDF.
- Generación y envío mediante una única operación.
- Envío de documentos previamente generados.
- Almacenamiento de PDF y registros JSON en Amazon S3.
- Consulta de historial documental.
- Filtrado de documentos por estado de notificación.
- Visualización y descarga de archivos PDF.
- Verificación de integridad mediante SHA-256.
- Bloqueo secuencial de envíos duplicados.
- Registro de errores y resultados de procesamiento.
- Monitorización mediante Amazon CloudWatch.

## 5. Arquitectura distribuida

La arquitectura integra componentes de infraestructura como
servicio (IaaS), procesamiento serverless y almacenamiento
de objetos, junto con servicios externos.

```mermaid
flowchart TB
    U["Usuario / Navegador web"]

    subgraph AWS["AWS Cloud - us-east-1"]

        subgraph EC2["Amazon EC2 - t3.micro"]
            D["Docker v1.1.0"]
            W["Flask + Gunicorn"]
            D --- W
        end

        L["AWS Lambda<br/>Python 3.12"]
        S["Amazon S3<br/>PDF, JSON y paquetes ZIP"]
        C["Amazon CloudWatch<br/>Logs y métricas"]
        I["AWS IAM<br/>LabRole"]

        W -->|"Boto3 / Invoke"| L
        W -->|"Consulta de documentos"| S
        L -->|"Almacenamiento y recuperación"| S
        L -->|"Registros de ejecución"| C

        I -.-> W
        I -.-> L
    end

    M["Mecodex ERP<br/>API REST + MySQL"]
    G["Gmail SMTP<br/>STARTTLS"]

    U -->|"HTTP - Puerto 5000"| D
    L -->|"HTTPS / REST"| M
    L -->|"SMTP - Puerto 587"| G
```

### Componentes de arquitectura

| Componente | Responsabilidad |
|---|---|
| Amazon EC2 | Alojamiento de la aplicación web. |
| Docker | Contenerización y portabilidad. |
| Flask | Backend web y API REST. |
| Gunicorn | Servidor WSGI. |
| AWS Lambda | Procesamiento bajo demanda. |
| Amazon S3 | Persistencia de PDF, JSON y paquetes de despliegue. |
| AWS IAM | Identidad y permisos de acceso. |
| Amazon CloudWatch | Registros y monitorización. |
| Amazon VPC | Infraestructura de red de EC2. |
| Mecodex API | Fuente de información de cartera. |
| Gmail SMTP | Notificaciones por correo electrónico. |

### Características de computación distribuida

- Separación de responsabilidades entre componentes.
- Comunicación remota mediante APIs.
- Procesamiento bajo demanda mediante funciones serverless.
- Persistencia independiente del ciclo de vida del contenedor.
- Identificación única de documentos mediante UUID.
- Trazabilidad de solicitudes mediante Request ID.
- Integración de servicios distribuidos en diferentes entornos.
- Gestión de errores de comunicación y procesamiento.

## 6. Tecnologías

### Backend

- Python 3.12.
- Flask.
- Jinja2.
- Gunicorn.
- Boto3.
- Requests.
- ReportLab.

### Frontend

- HTML.
- CSS.
- JavaScript.

### Infraestructura y desarrollo

- Amazon Web Services.
- Docker.
- Amazon Linux 2023.
- Git y GitHub.
- Pytest.
- Visual Studio Code.

## 7. Estructura del repositorio

```text
mecodex-cloud-automation/
├── docs/
├── lambda/
│   └── lambda_function.py
├── scripts/
│   ├── build_lambda.sh
│   ├── check_lambda_environment.py
│   ├── provision_lambda.py
│   └── provision_s3.py
├── services/
│   ├── account_statement_service.py
│   ├── document_service.py
│   ├── email_service.py
│   ├── lambda_service.py
│   ├── mecodex_api.py
│   ├── notification_service.py
│   ├── pdf_service.py
│   └── storage_service.py
├── tests/
├── web/
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   ├── templates/
│   └── app.py
├── .dockerignore
├── .env.example
├── .env.web.example
├── .gitignore
├── Dockerfile
├── Dockerfile.lambda
├── pytest.ini
├── requirements.txt
├── requirements-lambda.txt
└── README.md
```

## 8. Integración con Mecodex

La aplicación consume la API REST de Mecodex mediante HTTPS
y autenticación por token preconfigurado.

El procesamiento se restringe a la empresa autorizada para
las pruebas académicas.

El sistema recupera los clientes en mora y sus obligaciones,
permitiendo generar documentos a partir de la información
registrada en Mecodex.

Los destinatarios de correo electrónico se obtienen
directamente de la ficha del cliente.

La variable `EMAIL_TEST_MODE=true` identifica las
notificaciones como mensajes de prueba. No modifica ni
redirige la dirección del destinatario.

## 9. Operaciones AWS Lambda

| Operación | Descripción |
|---|---|
| consultar_cartera | Consulta consolidada de indicadores. |
| consultar_clientes_en_mora | Recuperación dinámica de clientes. |
| generar_estado_cuenta | Generación y almacenamiento de PDF. |
| enviar_estado_cuenta | Envío de un documento existente. |
| generar_y_enviar | Generación, almacenamiento y envío integral. |

### Configuración de Lambda

| Parámetro | Valor |
|---|---|
| Nombre | mecodex-generate-account-statement |
| Runtime | Python 3.12 |
| Arquitectura | x86_64 |
| Memoria | 512 MB |
| Timeout | 60 segundos |
| Región | us-east-1 |
| Rol IAM | LabRole |
| Handler | lambda_function.lambda_handler |
| Despliegue | Paquete ZIP mediante S3 |
| Invocación | Síncrona mediante Boto3 |

## 10. Almacenamiento en Amazon S3

El bucket se identifica mediante un prefijo configurable
y el identificador de la cuenta AWS.

```text
mecodex-cloud-automation-dev-{account_id}/
├── deployments/
│   └── {sha256}/
│       └── mecodex-lambda.zip
├── records/
│   └── {empresa}/{cliente}/{YYYY}/{MM}/{DD}/
│       └── {uuid}.json
├── statements/
│   └── {empresa}/{cliente}/{YYYY}/{MM}/{DD}/
│       └── {uuid}.pdf
└── tests/
```

### Controles implementados

- Bloqueo de acceso público al bucket.
- Cifrado del lado del servidor SSE-S3.
- Acceso mediante credenciales y roles IAM.
- Identificación documental mediante UUID.
- Verificación de integridad SHA-256.
- Registros JSON asociados a cada documento.

El historial documental permanece disponible
independientemente del ciclo de vida del contenedor,
mientras se conserve la infraestructura de AWS.

## 11. API REST de la aplicación web

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/` | Dashboard principal. |
| GET | `/health` | Disponibilidad de la aplicación. |
| GET | `/api/cartera` | Indicadores de cartera. |
| GET | `/api/clientes/en-mora` | Clientes en mora. |
| POST | `/api/estados-cuenta/generar` | Generación de PDF. |
| POST | `/api/estados-cuenta/generar-y-enviar` | Procesamiento integral. |
| POST | `/api/estados-cuenta/enviar` | Envío de documento existente. |
| GET | `/api/documentos` | Historial documental. |
| GET | `/api/documentos/<documento_id>` | Detalle documental. |
| GET | `/api/documentos/<documento_id>/pdf` | Visualización y descarga. |

## 12. Instalación local

Requisitos:

- Python 3.12.
- Docker.
- Git.
- Cuenta AWS con permisos correspondientes.
- Token autorizado de Mecodex.
- Credenciales SMTP autorizadas.

Clonar el repositorio:

```bash
git clone https://github.com/rooseveltfabian/mecodex-cloud-automation.git

cd mecodex-cloud-automation
```

Crear y activar el entorno virtual:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Instalar dependencias:

```bash
python -m pip install -r requirements.txt
```

Crear los archivos de configuración:

```bash
cp .env.example .env
cp .env.web.example .env.web
```

Configurar las credenciales y variables requeridas.

Los archivos de entorno con valores reales no deben
incorporarse al repositorio.

## 13. Aprovisionamiento de AWS

Verificar las credenciales, la región y el rol de ejecución:

```bash
python scripts/check_lambda_environment.py
```

Crear y configurar el bucket:

```bash
python scripts/provision_s3.py
```

Construir el paquete de Lambda:

```bash
bash scripts/build_lambda.sh
```

El paquete se genera en:

```text
dist/mecodex-lambda.zip
```

Desplegar AWS Lambda:

```bash
python scripts/provision_lambda.py
```

El mecanismo de aprovisionamiento realiza:

1. Validación del contenido del paquete ZIP.
2. Verificación de la cuenta y del rol IAM.
3. Validación de disponibilidad del bucket.
4. Cálculo del hash SHA-256.
5. Carga multipart del paquete en Amazon S3.
6. Verificación de integridad del objeto almacenado.
7. Creación o actualización de AWS Lambda.
8. Actualización de variables de entorno.
9. Verificación del estado y configuración final.
10. Comparación del hash del código desplegado.

### Restricciones de AWS Academy

El usuario programático del laboratorio puede presentar
restricciones sobre la operación `iam:PassRole`.

Cuando esto ocurre, la función Lambda puede crearse
inicialmente desde la consola autorizada de AWS Academy,
utilizando LabRole.

Posteriormente, los scripts permiten actualizar el código
y la configuración mediante Boto3.

## 14. Ejecución de la aplicación web

### Ejecución local

Con las dependencias instaladas y las credenciales AWS
configuradas:

```bash
python -m web.app
```

URL:

http://127.0.0.1:5000

### Ejecución mediante Docker

Construir la imagen:

```bash
docker build -t mecodex-cloud-automation:1.1.0 .
```

Ejecutar el contenedor:

```bash
docker run -d \
  --name mecodex-web \
  --env-file .env.web \
  -p 127.0.0.1:5001:5000 \
  mecodex-cloud-automation:1.1.0
```

URL:

http://127.0.0.1:5001

Verificar disponibilidad:

```bash
docker ps
docker logs --tail 50 mecodex-web
curl http://127.0.0.1:5001/health
```

## 15. Despliegue en Amazon EC2

La aplicación web fue desplegada en una instancia EC2
utilizando Docker y Gunicorn.

### Infraestructura implementada

| Parámetro | Valor |
|---|---|
| Instancia | mecodex-cloud-web |
| Tipo | t3.micro |
| Sistema operativo | Amazon Linux 2023 |
| Arquitectura | Linux/amd64 |
| Región | us-east-1 |
| Zona de disponibilidad | us-east-1c |
| Rol IAM | LabRole |
| Imagen Docker | mecodex-cloud-automation:1.1.0 |
| Puerto de aplicación | 5000 |
| Tamaño de imagen en EC2 | 201 MB |

### Configuración del entorno EC2

Ejemplo de archivo `.env.ec2`:

```dotenv
APP_NAME=Mecodex Cloud Automation
APP_ENV=development
APP_TIMEZONE=America/Bogota

AWS_REGION=us-east-1
AWS_DEFAULT_REGION=us-east-1
AWS_S3_BUCKET_PREFIX=mecodex-cloud-automation-dev

LAMBDA_FUNCTION_NAME=mecodex-generate-account-statement
LAMBDA_TIMEOUT=60

WEB_ENABLE_EMAIL_SEND=false
WEB_ALLOWED_ORIGINS=http://127.0.0.1:5000,http://localhost:5000
```

EC2 utiliza las credenciales temporales proporcionadas
por su rol IAM. No requiere credenciales estáticas de AWS
dentro del contenedor.

### Ejecución del contenedor

Configuración restringida recomendada:

```bash
docker run -d \
  --name mecodex-web \
  --restart unless-stopped \
  --env-file .env.ec2 \
  -p 127.0.0.1:5000:5000 \
  mecodex-cloud-automation:1.1.0
```

Para la presentación académica se utilizó temporalmente
una publicación en la interfaz pública de EC2, habilitando
el puerto TCP 5000 en el grupo de seguridad.

La aplicación pública permite realizar operaciones sobre
la empresa de pruebas sin autenticación propia.

Esta configuración es exclusiva del entorno demostrativo
y no debe utilizarse con datos de producción.

### Verificación

```bash
hostname
docker ps
docker images mecodex-cloud-automation
curl http://127.0.0.1:5000/health
```

Respuesta esperada:

```json
{
  "estado": "OPERATIVO",
  "servicio": "Mecodex Cloud Automation",
  "status": true
}
```

## 16. Pruebas automatizadas

Las pruebas incluyen escenarios unitarios, de integración,
almacenamiento, notificación, invocación remota y
funcionamiento de la aplicación web.

### Regresión del 26 de diciembre de 2026

```bash
RUN_EMAIL_SEND_TEST=false python -m pytest -q --tb=short
```

| Indicador | Resultado |
|---|---:|
| Pruebas recopiladas | 111 |
| Pruebas exitosas | 107 |
| Pruebas omitidas | 4 |
| Pruebas fallidas | 0 |
| Tiempo de ejecución | 50,43 segundos |
| Éxito sobre pruebas ejecutadas | 100% |

Este resultado corresponde a la regresión realizada
antes de incorporar la nueva prueba remota de consulta
de clientes.

### Pruebas remotas de AWS Lambda

```bash
RUN_EMAIL_SEND_TEST=false python -m pytest \
  tests/test_lambda_service.py -v -s --tb=short
```

Resultado obtenido:

- 3 pruebas exitosas.
- 2 pruebas omitidas intencionalmente.
- Tiempo de ejecución: 6,57 segundos.

### Pruebas con envío real

Ejecutar únicamente después de verificar que los
destinatarios registrados están autorizados:

```bash
RUN_EMAIL_SEND_TEST=true python -m pytest \
  tests/test_lambda_service.py \
  -k "enviar" \
  -v -s --tb=short
```

Resultado obtenido:

- 2 pruebas exitosas.
- 3 pruebas deseleccionadas.
- Tiempo de ejecución: 11,79 segundos.

Las cinco operaciones de Lambda fueron validadas
exitosamente en las dos ejecuciones complementarias.

## 17. Resultados de rendimiento

Mediciones obtenidas directamente de los registros
de ejecución de AWS Lambda.

| Operación | Duración | Memoria máxima |
|---|---:|---:|
| Consultar cartera | 315,69 ms | 89 MB |
| Consultar clientes | 235,52 ms | 108 MB |
| Generar PDF | 1.366,59 ms | 108 MB |
| Enviar correo | 2.298,72 ms | 132 MB |
| Generar y enviar | 2.524,72 ms | 146 MB |

El consumo máximo observado fue de 146 MB, equivalente
al 28,5% de la memoria asignada a Lambda.

Las mediciones corresponden a ejecuciones individuales,
no a pruebas de rendimiento bajo carga.

## 18. Resultados funcionales

Durante la validación del 26 de diciembre de 2026 se
obtuvieron los siguientes resultados:

| Indicador | Resultado |
|---|---:|
| Clientes con saldo | 20 |
| Clientes en mora | 20 |
| Créditos en mora | 166 |
| Clientes con correo registrado | 3 |
| Clientes sin correo registrado | 17 |
| Documentos recuperados del historial | 27 |
| Registros con estado ENVIADO | 13 |
| Documentos pendientes de envío | 6 |

El historial incluye documentos generados durante
pruebas reales y simuladas.

El estado ENVIADO representa la aceptación del mensaje
por el servidor SMTP. Adicionalmente, se verificó
la recepción efectiva de una notificación con su
archivo PDF adjunto en Gmail.

## 19. Seguridad y limitaciones

### Controles implementados

- HTTPS para la comunicación con Mecodex.
- STARTTLS para el envío mediante Gmail SMTP.
- Restricción de procesamiento a la empresa de pruebas.
- Almacenamiento privado en Amazon S3.
- Cifrado SSE-S3.
- Verificación de integridad SHA-256.
- Uso de roles IAM.
- Exclusión de credenciales del repositorio.
- Validación del origen de solicitudes de procesamiento.
- Identificación de mensajes académicos.
- Bloqueo secuencial de envíos duplicados.
- Control de reintentos ante errores confirmados.

### Limitaciones del prototipo

- Disponibilidad temporal de AWS Academy Learner Lab.
- Dirección IP pública no permanente.
- Acceso web demostrativo mediante HTTP.
- Ausencia de autenticación propia en la interfaz web.
- Ausencia de control de concurrencia distribuida.
- Ausencia de limitación de frecuencia de solicitudes.
- Uso de un token preconfigurado de Mecodex.
- Historial con registros reales y simulados.
- Procesamiento bajo demanda, sin programación periódica.
- Ausencia de pruebas de carga y alta disponibilidad.

El bloqueo de acceso público al bucket S3 no implica
que los documentos estén protegidos frente a usuarios
de la aplicación web pública.

La validación del origen de solicitudes tampoco
constituye un mecanismo de autenticación.

Se utilizan datos de una empresa de pruebas. La
exposición pública debe limitarse al periodo de
evaluación académica.

## 20. Trabajo futuro

- Autenticación y autorización por usuario y tenant.
- Implementación de HTTPS en la aplicación web.
- Gestión centralizada de secretos.
- Control de concurrencia mediante escrituras condicionales.
- Idempotencia de operaciones distribuidas.
- Limitación de frecuencia de solicitudes.
- Automatización periódica mediante Amazon EventBridge.
- Paginación del historial documental.
- Separación de registros de pruebas y producción.
- Integración con Amazon SES.
- Infraestructura permanente y alta disponibilidad.

## 21. Conclusiones

Mecodex Cloud Automation demuestra la implementación
de una arquitectura distribuida mediante la integración
de Amazon EC2, AWS Lambda, Amazon S3, IAM y CloudWatch.

La solución permite ejecutar operaciones de consulta,
generación de documentos, almacenamiento y notificación
utilizando componentes independientes que se comunican
mediante servicios remotos.

Las pruebas realizadas validaron la integración
funcional, la persistencia documental, la integridad
de los archivos y el funcionamiento de la aplicación
web desplegada en AWS.

El proyecto constituye un MVP funcional orientado
a demostrar los fundamentos de computación distribuida
en un entorno académico.
