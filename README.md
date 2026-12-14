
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
