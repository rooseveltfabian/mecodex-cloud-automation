
import os
import re
import logging

from io import BytesIO

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    send_file,
)

from services.lambda_service import (
    LambdaService,
    LambdaServiceError,
)

from services.document_service import (
    DocumentService,
    DocumentServiceError,
    DocumentNotFoundError,
    DocumentIntegrityError,
)



logger = logging.getLogger(__name__)


def create_app(
    lambda_service=None,
    document_service=None,
):

    app = Flask(__name__)


    app.config.update(
        APP_NAME="Mecodex Cloud Automation",
        DEBUG=False,
        WEB_ENABLE_EMAIL_SEND=(
            os.getenv(
                "WEB_ENABLE_EMAIL_SEND",
                "false",
            ).lower() == "true"
        ),
        WEB_ALLOWED_ORIGINS={
            origen.strip().rstrip("/")
            for origen in os.getenv(
                "WEB_ALLOWED_ORIGINS",
                (
                    "http://127.0.0.1:5000,"
                    "http://localhost:5000,"
                    "http://127.0.0.1:5001,"
                    "http://localhost:5001"
                ),
            ).split(",")
            if origen.strip()
        },
        MAX_CONTENT_LENGTH=16 * 1024,
    )


    # Obtener el servicio de invocación.
    # Permite inyectar servicios simulados en las pruebas.

    def obtener_lambda_service():

        if lambda_service is not None:
            return lambda_service

        return LambdaService()


    def obtener_document_service():

        if document_service is not None:
            return document_service

        return DocumentService()

    # 1. Página principal

    @app.get("/")
    def dashboard():

        return render_template(
            "dashboard.html",
            app_name=app.config["APP_NAME"],
            email_enabled=app.config["WEB_ENABLE_EMAIL_SEND"],
        )

    # 2. Verificar disponibilidad de Flask

    @app.get("/health")
    def health():

        return jsonify({
            "status": True,
            "servicio": app.config["APP_NAME"],
            "estado": "OPERATIVO",
        }), 200

    # 3. Consultar indicadores de cartera

    @app.get("/api/cartera")
    def consultar_cartera():

        try:

            service = obtener_lambda_service()

            resultado = service.consultar_cartera()

            respuesta = resultado["respuesta"]

            if respuesta.get("status") is not True:

                logger.warning(
                    "Lambda no completó la consulta de cartera."
                )

                return jsonify({
                    "status": False,
                    "error": {
                        "codigo": "CONSULTA_NO_COMPLETADA",
                        "mensaje": (
                            "No fue posible consultar "
                            "la información de cartera."
                        ),
                    },
                }), 502

            return jsonify({
                "status": True,
                "request_id": respuesta.get(
                    "request_id"
                ),
                "resultado": respuesta["resultado"],
            }), 200

        except LambdaServiceError:

            logger.error(
                "Error de comunicación con AWS Lambda."
            )

            return jsonify({
                "status": False,
                "error": {
                    "codigo": "LAMBDA_NO_DISPONIBLE",
                    "mensaje": (
                        "No fue posible establecer "
                        "comunicación con AWS Lambda."
                    ),
                },
            }), 502

        except Exception as exc:

            logger.error(
                "Error interno de la aplicación: %s",
                type(exc).__name__,
            )

            return jsonify({
                "status": False,
                "error": {
                    "codigo": "ERROR_INTERNO",
                    "mensaje": (
                        "Ocurrió un error durante "
                        "el procesamiento de la solicitud."
                    ),
                },
            }), 500



    # Procesamiento de estados de cuenta

    def respuesta_error(codigo, mensaje, http_status):

        return jsonify({
            "status": False,
            "error": {
                "codigo": codigo,
                "mensaje": mensaje,
            },
        }), http_status


    @app.get("/api/clientes/en-mora")
    def consultar_clientes_en_mora():

        try:

            service = obtener_lambda_service()

            resultado = (
                service.consultar_clientes_en_mora()
            )

            respuesta = resultado["respuesta"]

            if respuesta.get("status") is not True:
                return respuesta_error(
                    "CONSULTA_NO_COMPLETADA",
                    "No fue posible consultar los clientes.",
                    502,
                )

            return jsonify({
                "status": True,
                "request_id": respuesta.get(
                    "request_id"
                ),
                "resultado": respuesta["resultado"],
            }), 200

        except LambdaServiceError:

            return respuesta_error(
                "LAMBDA_NO_DISPONIBLE",
                "No fue posible establecer comunicación "
                "con AWS Lambda.",
                502,
            )

        except Exception as exc:

            logger.error(
                "Error consultando clientes: %s",
                type(exc).__name__,
            )

            return respuesta_error(
                "ERROR_INTERNO",
                "No fue posible consultar los clientes.",
                500,
            )



    def procesar_estado_cuenta(operacion):

        # 1. Validar origen de la solicitud

        origen = request.headers.get("Origin")

        if origen not in app.config["WEB_ALLOWED_ORIGINS"]:

            return respuesta_error(
                "ORIGEN_NO_AUTORIZADO",
                "Origen de solicitud no autorizado.",
                403,
            )

        # 2. Validar formato de solicitud

        if not request.is_json:

            return respuesta_error(
                "FORMATO_INVALIDO",
                "La solicitud debe utilizar formato JSON.",
                415,
            )

        datos = request.get_json(silent=True)

        if not isinstance(datos, dict):

            return respuesta_error(
                "SOLICITUD_INVALIDA",
                "La solicitud no es válida.",
                400,
            )

        # 3. Validar identificador del cliente

        id_cliente = datos.get("id_cliente")

        if (
            isinstance(id_cliente, bool)
            or not isinstance(id_cliente, (str, int))
            or not re.fullmatch(
                r"[0-9]+",
                str(id_cliente).strip(),
            )
        ):
            return respuesta_error(
                "CLIENTE_INVALIDO",
                "Debe seleccionar un cliente válido.",
                400,
            )

        id_cliente = str(id_cliente).strip()


        # 4. Validar autorización de envío

        if operacion == "generar_y_enviar":

            if not app.config["WEB_ENABLE_EMAIL_SEND"]:

                return respuesta_error(
                    "ENVIO_DESHABILITADO",
                    "El envío de correos desde la web "
                    "se encuentra deshabilitado.",
                    403,
                )

            if datos.get("confirmar_envio") is not True:

                return respuesta_error(
                    "CONFIRMACION_REQUERIDA",
                    "Debe confirmar el envío del correo.",
                    400,
                )

        # 5. Invocar AWS Lambda

        try:

            service = obtener_lambda_service()

            if operacion == "generar_estado_cuenta":

                resultado = service.generar_estado_cuenta(
                    id_cliente=id_cliente,
                )

            else:

                resultado = service.generar_y_enviar(
                    id_cliente=id_cliente,
                )

            respuesta = resultado["respuesta"]

            # 6. Gestionar fallos funcionales

            if respuesta.get("status") is not True:

                procesamiento = respuesta.get("resultado")

                # Conservar la referencia del documento
                # cuando existe un fallo parcial.

                if (
                    operacion == "generar_y_enviar"
                    and isinstance(procesamiento, dict)
                    and procesamiento.get(
                        "procesamiento_completo"
                    ) is False
                    and procesamiento.get("generacion")
                ):

                    return jsonify({
                        "status": False,
                        "request_id": respuesta.get(
                            "request_id"
                        ),
                        "resultado": {
                            "procesamiento_completo": False,
                            "generacion": procesamiento[
                                "generacion"
                            ],
                            "envio": None,
                        },
                        "error": {
                            "codigo": "ENVIO_NO_COMPLETADO",
                            "mensaje": (
                                "El documento fue generado, "
                                "pero el envío no se completó. "
                                "Verifique su estado antes "
                                "de realizar otro intento."
                            ),
                        },
                    }), 502

                return respuesta_error(
                    "PROCESAMIENTO_NO_COMPLETADO",
                    "AWS Lambda no completó la operación.",
                    502,
                )

            # 7. Retornar resultado exitoso

            return jsonify({
                "status": True,
                "operacion": operacion,
                "request_id": respuesta.get(
                    "request_id"
                ),
                "resultado": respuesta["resultado"],
            }), 201

        except LambdaServiceError:

            logger.error(
                "No fue posible confirmar la ejecución "
                "de AWS Lambda."
            )

            return respuesta_error(
                "EJECUCION_NO_CONFIRMADA",
                "No fue posible confirmar el resultado "
                "de la operación. Consulte el historial "
                "antes de reintentar.",
                502,
            )

        except Exception as exc:

            logger.error(
                "Error de procesamiento web: %s",
                type(exc).__name__,
            )

            return respuesta_error(
                "ERROR_INTERNO",
                "Ocurrió un error durante el procesamiento.",
                500,
            )


    @app.post("/api/estados-cuenta/generar")
    def generar_estado_cuenta():

        return procesar_estado_cuenta(
            "generar_estado_cuenta"
        )


    @app.post("/api/estados-cuenta/generar-y-enviar")
    def generar_y_enviar():

        return procesar_estado_cuenta(
            "generar_y_enviar"
        )


    # Gestión documental

    def gestionar_error_documental(exc):

        if isinstance(exc, DocumentNotFoundError):

            return respuesta_error(
                "DOCUMENTO_NO_ENCONTRADO",
                "El documento solicitado no existe.",
                404,
            )

        if isinstance(exc, DocumentIntegrityError):

            logger.warning(
                "Inconsistencia de integridad documental."
            )

            return respuesta_error(
                "INTEGRIDAD_DOCUMENTAL_INVALIDA",
                "No fue posible verificar "
                "la integridad del documento.",
                409,
            )

        if isinstance(exc, DocumentServiceError):

            return respuesta_error(
                "DOCUMENTO_INVALIDO",
                "El identificador documental no es válido.",
                400,
            )

        logger.error(
            "Error de almacenamiento documental: %s",
            type(exc).__name__,
        )

        return respuesta_error(
            "ERROR_ALMACENAMIENTO",
            "No fue posible recuperar la información "
            "desde Amazon S3.",
            502,
        )


    @app.get("/api/documentos")
    def listar_documentos():

        try:

            service = obtener_document_service()

            documentos = service.listar_documentos()

            return jsonify({
                "status": True,
                "resultado": {
                    "total": len(documentos),
                    "documentos": documentos,
                },
            }), 200

        except Exception as exc:

            return gestionar_error_documental(exc)


    @app.get("/api/documentos/<documento_id>")
    def obtener_documento(documento_id):

        try:

            service = obtener_document_service()

            documento = service.obtener_documento(
                documento_id
            )

            return jsonify({
                "status": True,
                "resultado": documento,
            }), 200

        except Exception as exc:

            return gestionar_error_documental(exc)


    @app.get("/api/documentos/<documento_id>/pdf")
    def recuperar_pdf(documento_id):

        try:

            documento_id = (
                DocumentService.validar_documento_id(
                    documento_id
                )
            )

            service = obtener_document_service()

            contenido = service.descargar_pdf(
                documento_id
            )

            descargar = (
                request.args.get("descargar", "false")
                .lower() == "true"
            )

            return send_file(
                BytesIO(contenido),
                mimetype="application/pdf",
                as_attachment=descargar,
                download_name=(
                    f"estado_cuenta_{documento_id}.pdf"
                ),
                conditional=False,
                max_age=0,
            )

        except Exception as exc:

            return gestionar_error_documental(exc)



    @app.post("/api/estados-cuenta/enviar")
    def enviar_estado_cuenta():

        # 1. Validar origen de la solicitud.

        origen = request.headers.get("Origin")

        if origen not in app.config["WEB_ALLOWED_ORIGINS"]:

            return respuesta_error(
                "ORIGEN_NO_AUTORIZADO",
                "Origen de solicitud no autorizado.",
                403,
            )

        # 2. Verificar autorización de envío.

        if not app.config["WEB_ENABLE_EMAIL_SEND"]:

            return respuesta_error(
                "ENVIO_DESHABILITADO",
                "El envío de correos desde la web "
                "se encuentra deshabilitado.",
                403,
            )

        # 3. Validar formato de solicitud.

        if not request.is_json:

            return respuesta_error(
                "FORMATO_INVALIDO",
                "La solicitud debe utilizar formato JSON.",
                415,
            )

        datos = request.get_json(silent=True)

        if not isinstance(datos, dict):

            return respuesta_error(
                "SOLICITUD_INVALIDA",
                "La solicitud no es válida.",
                400,
            )

        # 4. Validar confirmación explícita.

        if datos.get("confirmar_envio") is not True:

            return respuesta_error(
                "CONFIRMACION_REQUERIDA",
                "Debe confirmar el envío del documento.",
                400,
            )

        # 5. Recuperar la referencia documental.

        try:

            documento_id = (
                DocumentService.validar_documento_id(
                    datos.get("documento_id")
                )
            )

            service = obtener_document_service()

            referencia = service.obtener_referencia_envio(
                documento_id
            )

        except Exception as exc:

            return gestionar_error_documental(exc)

        # 6. Validar estado actual del correo.

        if referencia["estado_correo"] not in (
            "PENDIENTE",
            "ERROR_ENVIO",
        ):

            return respuesta_error(
                "ENVIO_NO_PERMITIDO",
                "El estado actual del documento "
                "no permite realizar el envío.",
                409,
            )

        # 7. Invocar AWS Lambda.

        try:

            service = obtener_lambda_service()

            resultado = service.enviar_estado_cuenta(
                registro_key=referencia["registro_key"]
            )

            respuesta = resultado["respuesta"]

            if respuesta.get("status") is not True:

                return respuesta_error(
                    "ENVIO_NO_COMPLETADO",
                    "No fue posible completar el envío. "
                    "Verifique el estado del documento.",
                    502,
                )

            return jsonify({
                "status": True,
                "operacion": "enviar_estado_cuenta",
                "request_id": respuesta.get(
                    "request_id"
                ),
                "resultado": respuesta["resultado"],
            }), 200

        except LambdaServiceError:

            logger.error(
                "No fue posible confirmar "
                "el envío desde AWS Lambda."
            )

            return respuesta_error(
                "EJECUCION_NO_CONFIRMADA",
                "No fue posible confirmar el envío. "
                "Consulte el historial antes de reintentar.",
                502,
            )

        except Exception as exc:

            logger.error(
                "Error durante el envío web: %s",
                type(exc).__name__,
            )

            return respuesta_error(
                "ERROR_INTERNO",
                "Ocurrió un error durante el envío.",
                500,
            )



    # Evitar almacenamiento de respuestas financieras
    # en la caché del navegador.

    @app.after_request
    def configurar_respuesta(response):

        response.headers["Cache-Control"] = "no-store"

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        response.headers["X-Frame-Options"] = (
            "SAMEORIGIN"
            if request.endpoint == "recuperar_pdf"
            else "DENY"
        )

        return response

    return app


app = create_app()


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
    )
