
"use strict";

const botonConsultar = document.getElementById(
    "btn-consultar"
);

const mensaje = document.getElementById(
    "mensaje"
);

const formatoNumero = new Intl.NumberFormat(
    "es-CO"
);


function mostrarMensaje(texto, tipo = "") {

    mensaje.textContent = texto;

    mensaje.className = "message";

    if (tipo) {

        mensaje.classList.add(tipo);

    }

}


function actualizarIndicador(id, valor) {

    const elemento = document.getElementById(id);

    elemento.textContent = formatoNumero.format(valor);

}


function limpiarIndicadores() {

    const indicadores = [
        "total-clientes",
        "clientes-mora",
        "creditos-mora",
        "clientes-correo",
        "clientes-sin-correo",
        "fecha-corte",
        "request-id"
    ];

    indicadores.forEach((id) => {

        document.getElementById(id).textContent = "—";

    });

}


async function consultarCartera() {

    botonConsultar.disabled = true;

    botonConsultar.textContent = "Consultando...";

    mostrarMensaje(
        "Consultando información mediante AWS Lambda..."
    );

    limpiarIndicadores();

    try {

        const response = await fetch(
            "/api/cartera",
            {
                method: "GET",
                headers: {
                    "Accept": "application/json"
                },
                cache: "no-store"
            }
        );

        const data = await response.json();

        if (!response.ok || data.status !== true) {

            throw new Error(
                data.error?.mensaje ||
                "No fue posible consultar la cartera."
            );

        }

        const cartera = data.resultado;

        actualizarIndicador(
            "total-clientes",
            cartera.total_clientes_con_saldo
        );

        actualizarIndicador(
            "clientes-mora",
            cartera.total_clientes_en_mora
        );

        actualizarIndicador(
            "creditos-mora",
            cartera.total_creditos_en_mora
        );

        actualizarIndicador(
            "clientes-correo",
            cartera.clientes_en_mora_con_correo
        );

        actualizarIndicador(
            "clientes-sin-correo",
            cartera.clientes_en_mora_sin_correo
        );

        document.getElementById(
            "fecha-corte"
        ).textContent = cartera.fecha_corte;

        document.getElementById(
            "request-id"
        ).textContent = data.request_id || "—";

        mostrarMensaje(
            "Consulta de cartera completada correctamente.",
            "success"
        );

    } catch (error) {

        limpiarIndicadores();

        mostrarMensaje(
            error.message ||
            "Ocurrió un error durante la consulta.",
            "error"
        );

    } finally {

        botonConsultar.disabled = false;

        botonConsultar.textContent = "Consultar cartera";

    }

}


botonConsultar.addEventListener(
    "click",
    consultarCartera
);




const botonGenerar = document.getElementById(
    "btn-generar"
);

const botonGenerarEnviar = document.getElementById(
    "btn-generar-enviar"
);

const mensajeProcesamiento = document.getElementById(
    "mensaje-procesamiento"
);

const panelResultado = document.getElementById(
    "panel-resultado"
);


function mostrarMensajeProcesamiento(
    texto,
    tipo = ""
) {

    mensajeProcesamiento.textContent = texto;

    mensajeProcesamiento.className = "message";

    if (tipo) {

        mensajeProcesamiento.classList.add(tipo);

    }

}


function asignarResultado(id, valor) {

    document.getElementById(id).textContent =
        valor ?? "—";

}


function mostrarResultadoProcesamiento(data) {

    const resultado = data.resultado;

    const generacion =
        resultado.generacion || resultado;

    const documento =
        resultado.envio || generacion;

    asignarResultado(
        "resultado-documento-id",
        documento.documento_id
    );

    asignarResultado(
        "resultado-cliente",
        documento.id_cliente
    );

    asignarResultado(
        "resultado-estado",
        documento.estado
    );

    const estadoCorreo =
        resultado.procesamiento_completo === false
            ? "POR VERIFICAR"
            : documento.estado_correo;

    asignarResultado(
        "resultado-correo",
        estadoCorreo
    );

    asignarResultado(
        "resultado-tamano",
        `${formatoNumero.format(
            documento.pdf.size
        )} bytes`
    );

    asignarResultado(
        "resultado-bucket",
        documento.pdf.bucket
    );

    asignarResultado(
        "resultado-fecha",
        generacion.fecha_generacion
    );

    asignarResultado(
        "resultado-request-id",
        data.request_id
    );

    panelResultado.hidden = false;

}


async function procesarEstadoCuenta(enviar = false) {

    // Confirmar antes de iniciar un envío real.

    if (enviar) {

        const confirmado = window.confirm(
            "Se generará un estado de cuenta ficticio " +
            "y se enviará al correo autorizado. " +
            "¿Desea continuar?"
        );

        if (!confirmado) {

            return;

        }

    }

    botonGenerar.disabled = true;

    botonGenerarEnviar.disabled = true;

    panelResultado.hidden = true;

    mostrarMensajeProcesamiento(
        enviar
            ? "Generando documento y procesando envío..."
            : "Generando estado de cuenta..."
    );

    const endpoint = enviar
        ? "/api/estados-cuenta/generar-y-enviar"
        : "/api/estados-cuenta/generar";

    try {

        const response = await fetch(endpoint, {

            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json"
            },

            body: JSON.stringify({
                id_cliente: "DEMO-LAMBDA",
                confirmar_envio: enviar
            }),

            cache: "no-store"

        });

        const data = await response.json();

        // Mostrar información disponible ante fallos parciales.

        if (
            data.resultado?.procesamiento_completo === false &&
            data.resultado?.generacion
        ) {

            mostrarResultadoProcesamiento(data);

            // Actualizar automáticamente el historial.
            await cargarHistorial();

        }

        if (!response.ok || data.status !== true) {

            throw new Error(
                data.error?.mensaje ||
                "No fue posible confirmar la operación."
            );

        }

        mostrarResultadoProcesamiento(data);

        mostrarMensajeProcesamiento(
            enviar
                ? "Documento generado y correo aceptado por SMTP."
                : "Estado de cuenta generado correctamente.",
            "success"
        );

        // Actualizar automáticamente el historial.
        await cargarHistorial();

    } catch (error) {

        mostrarMensajeProcesamiento(
            error.message ||
            "Ocurrió un error durante el procesamiento.",
            "error"
        );

    } finally {

        botonGenerar.disabled = false;

        botonGenerarEnviar.disabled = false;

    }

}


botonGenerar.addEventListener(
    "click",
    () => procesarEstadoCuenta(false)
);

botonGenerarEnviar.addEventListener(
    "click",
    () => procesarEstadoCuenta(true)
);




const botonActualizarHistorial =
    document.getElementById("btn-actualizar-historial");

const filtroEstado =
    document.getElementById("filtro-estado");

const historialBody =
    document.getElementById("historial-body");

const mensajeHistorial =
    document.getElementById("mensaje-historial");

const panelDetalleDocumento =
    document.getElementById("panel-detalle-documento");

const detalleDocumento =
    document.getElementById("detalle-documento");

const panelVisorPDF =
    document.getElementById("panel-visor-pdf");

const visorPDF =
    document.getElementById("visor-pdf");


let documentosHistorial = [];


function mostrarMensajeHistorial(texto, tipo = "") {

    mensajeHistorial.textContent = texto;

    mensajeHistorial.className = "message";

    if (tipo) {

        mensajeHistorial.classList.add(tipo);

    }

}


function formatearFechaDocumento(fecha) {

    if (!fecha) {

        return "—";

    }

    const date = new Date(fecha);

    if (Number.isNaN(date.getTime())) {

        return "—";

    }

    return new Intl.DateTimeFormat("es-CO", {

        dateStyle: "short",
        timeStyle: "short",
        timeZone: "America/Bogota"

    }).format(date);

}


function crearCelda(fila, texto) {

    const celda = document.createElement("td");

    celda.textContent = texto ?? "—";

    fila.appendChild(celda);

    return celda;

}


function crearBotonAccion(texto, callback) {

    const boton = document.createElement("button");

    boton.type = "button";

    boton.className = "action-link";

    boton.textContent = texto;

    boton.addEventListener("click", callback);

    return boton;

}


function crearEstadoDocumento(estado) {

    const elemento = document.createElement("span");

    elemento.className = "document-status";

    elemento.textContent = estado || "DESCONOCIDO";

    if (estado === "ENVIADO") {

        elemento.classList.add("status-enviado");

    } else if (estado === "PENDIENTE") {

        elemento.classList.add("status-pendiente");

    } else if (
        estado === "ERROR_ENVIO" ||
        estado === "ENVIO_INCIERTO"
    ) {

        elemento.classList.add("status-error");

    }

    return elemento;

}


function actualizarResumenHistorial() {

    const enviados = documentosHistorial.filter(

        documento => documento.estado_correo === "ENVIADO"

    ).length;

    const pendientes = documentosHistorial.filter(

        documento => documento.estado_correo === "PENDIENTE"

    ).length;

    document.getElementById(
        "historial-total"
    ).textContent = documentosHistorial.length;

    document.getElementById(
        "historial-enviados"
    ).textContent = enviados;

    document.getElementById(
        "historial-pendientes"
    ).textContent = pendientes;

}


function renderizarHistorial() {

    historialBody.replaceChildren();

    const estado = filtroEstado.value;

    const documentos = documentosHistorial.filter(

        documento =>
            estado === "TODOS" ||
            documento.estado_correo === estado

    );

    if (documentos.length === 0) {

        const fila = document.createElement("tr");

        const celda = crearCelda(
            fila,
            "No se encontraron documentos."
        );

        celda.colSpan = 6;

        historialBody.appendChild(fila);

        return;

    }

    documentos.forEach(documento => {

        const fila = document.createElement("tr");

        const id = documento.documento_id;

        const celdaDocumento = crearCelda(
            fila,
            id.slice(0, 8)
        );

        celdaDocumento.title = id;

        crearCelda(
            fila,
            documento.id_cliente
        );

        crearCelda(
            fila,
            formatearFechaDocumento(
                documento.fecha_generacion
            )
        );

        const celdaEstado = document.createElement("td");

        celdaEstado.appendChild(
            crearEstadoDocumento(
                documento.estado_correo
            )
        );

        fila.appendChild(celdaEstado);

        crearCelda(
            fila,
            `${formatoNumero.format(
                documento.tamano_pdf
            )} bytes`
        );

        const celdaAcciones = document.createElement("td");

        const acciones = document.createElement("div");

        acciones.className = "table-actions";

        acciones.appendChild(
            crearBotonAccion(
                "Detalle",
                () => consultarDetalleDocumento(id)
            )
        );

        acciones.appendChild(
            crearBotonAccion(
                "Visualizar",
                () => visualizarDocumentoPDF(id)
            )
        );

        const enlaceDescarga =
            document.createElement("a");

        enlaceDescarga.className = "action-link";

        enlaceDescarga.textContent = "Descargar";

        enlaceDescarga.href =
            `/api/documentos/${encodeURIComponent(id)}` +
            "/pdf?descargar=true";

        acciones.appendChild(enlaceDescarga);

        if (
            ["PENDIENTE", "ERROR_ENVIO"].includes(
                documento.estado_correo
            )
        ) {

            acciones.appendChild(
                crearBotonAccion(
                    "Enviar",
                    () => enviarDocumentoExistente(id)
                )
            );

        }

        celdaAcciones.appendChild(acciones);

        fila.appendChild(celdaAcciones);

        historialBody.appendChild(fila);

    });

}


async function cargarHistorial() {

    botonActualizarHistorial.disabled = true;

    botonActualizarHistorial.textContent =
        "Consultando...";

    mostrarMensajeHistorial(
        "Recuperando documentos desde Amazon S3..."
    );

    try {

        const response = await fetch(
            "/api/documentos",
            {
                headers: {
                    "Accept": "application/json"
                },
                cache: "no-store"
            }
        );

        const data = await response.json();

        if (!response.ok || data.status !== true) {

            throw new Error(
                data.error?.mensaje ||
                "No fue posible recuperar el historial."
            );

        }

        documentosHistorial =
            data.resultado.documentos;

        actualizarResumenHistorial();

        renderizarHistorial();

        mostrarMensajeHistorial(

            `${documentosHistorial.length} documentos ` +
            "recuperados correctamente.",

            "success"

        );

    } catch (error) {

        documentosHistorial = [];

        renderizarHistorial();

        [
            "historial-total",
            "historial-enviados",
            "historial-pendientes"
        ].forEach(id => {

            document.getElementById(id).textContent = "—";

        });

        mostrarMensajeHistorial(
            error.message,
            "error"
        );

    } finally {

        botonActualizarHistorial.disabled = false;

        botonActualizarHistorial.textContent =
            "Actualizar historial";

    }

}


async function consultarDetalleDocumento(id) {

    panelDetalleDocumento.hidden = true;

    try {

        const response = await fetch(

            `/api/documentos/${encodeURIComponent(id)}`,

            {
                headers: {
                    "Accept": "application/json"
                },
                cache: "no-store"
            }

        );

        const data = await response.json();

        if (!response.ok || data.status !== true) {

            throw new Error(
                data.error?.mensaje ||
                "No fue posible consultar el documento."
            );

        }

        const documento = data.resultado;

        const campos = [

            ["Documento ID", documento.documento_id],

            ["Cliente", documento.id_cliente],

            ["Estado", documento.estado],

            ["Estado del correo", documento.estado_correo],

            ["Fecha de generación",
                formatearFechaDocumento(
                    documento.fecha_generacion
                )
            ],

            ["Fecha de envío",
                formatearFechaDocumento(
                    documento.fecha_envio
                )
            ],

            ["Intentos de envío",
                documento.intentos_envio
            ],

            ["Tamaño del PDF",
                `${formatoNumero.format(
                    documento.tamano_pdf
                )} bytes`
            ],

            ["SHA-256", documento.sha256]

        ];

        detalleDocumento.replaceChildren();

        campos.forEach(([etiqueta, valor]) => {

            const grupo = document.createElement("div");

            const dt = document.createElement("dt");

            const dd = document.createElement("dd");

            dt.textContent = etiqueta;

            dd.textContent = valor ?? "—";

            grupo.append(dt, dd);

            detalleDocumento.appendChild(grupo);

        });

        panelDetalleDocumento.hidden = false;

        panelDetalleDocumento.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        mostrarMensajeHistorial(
            error.message,
            "error"
        );

    }

}


function visualizarDocumentoPDF(id) {

    visorPDF.src =
        `/api/documentos/${encodeURIComponent(id)}/pdf`;

    panelVisorPDF.hidden = false;

    panelVisorPDF.scrollIntoView({
        behavior: "smooth"
    });

}


function cerrarVisorPDF() {

    visorPDF.src = "about:blank";

    panelVisorPDF.hidden = true;

}


botonActualizarHistorial.addEventListener(
    "click",
    cargarHistorial
);


filtroEstado.addEventListener(
    "change",
    renderizarHistorial
);


document.getElementById(
    "btn-cerrar-detalle"
).addEventListener("click", () => {

    panelDetalleDocumento.hidden = true;

});


document.getElementById(
    "btn-cerrar-visor"
).addEventListener(
    "click",
    cerrarVisorPDF
);



let envioDocumentoEnCurso = false;


async function enviarDocumentoExistente(id) {

    if (envioDocumentoEnCurso) {

        return;

    }

    if (
        botonGenerar.disabled ||
        botonGenerarEnviar.disabled
    ) {

        return;

    }

    const confirmado = window.confirm(

        "Se enviará el estado de cuenta existente " +
        "al correo autorizado para pruebas.\n\n" +
        "No se generará un nuevo documento.\n\n" +
        "¿Desea continuar?"

    );

    if (!confirmado) {

        return;

    }

    envioDocumentoEnCurso = true;

    botonGenerar.disabled = true;

    botonGenerarEnviar.disabled = true;

    mostrarMensajeHistorial(
        "Procesando envío mediante AWS Lambda..."
    );

    let mensajeFinal = "";

    let tipoMensaje = "error";

    try {

        const response = await fetch(
            "/api/estados-cuenta/enviar",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },

                body: JSON.stringify({
                    documento_id: id,
                    confirmar_envio: true
                }),

                cache: "no-store"
            }
        );

        const data = await response.json();

        if (!response.ok || data.status !== true) {

            throw new Error(
                data.error?.mensaje ||
                "No fue posible confirmar el envío."
            );

        }

        mensajeFinal =
            "Documento enviado correctamente. " +
            "Correo aceptado por SMTP.";

        tipoMensaje = "success";

    } catch (error) {

        mensajeFinal =
            error.message +
            " Verifique el estado antes de reintentar.";

    } finally {

        try {

            panelDetalleDocumento.hidden = true;

            await cargarHistorial();

            // Conservar cualquier error de actualización
            // del historial junto al resultado del envío.

            if (
                mensajeHistorial.classList.contains(
                    "error"
                )
            ) {

                mensajeFinal +=
                    " " + mensajeHistorial.textContent;

                tipoMensaje = "error";

            }

            mostrarMensajeHistorial(
                mensajeFinal,
                tipoMensaje
            );

        } finally {

            envioDocumentoEnCurso = false;

            botonGenerar.disabled = false;

            botonGenerarEnviar.disabled = false;

        }

    }

}
