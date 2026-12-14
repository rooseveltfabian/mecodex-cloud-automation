
import base64
import binascii
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image
)


class PDFService:

    COLOR_PRINCIPAL = colors.HexColor("#17365D")
    COLOR_SECUNDARIO = colors.HexColor("#F1F5F9")
    COLOR_MORA = colors.HexColor("#B91C1C")

    @staticmethod
    def formatear_moneda(valor):

        numero = Decimal(str(valor or 0))

        resultado = f"{numero:,.2f}"

        resultado = (
            resultado
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

        return f"${resultado}"

    @staticmethod
    def texto(valor):

        if valor is None or valor == "":
            return "-"

        return escape(str(valor))

    def obtener_logo(self, empresa):

        logo = empresa.get("logo")

        if not logo:
            return None

        try:

            if "," in logo:
                logo = logo.split(",", 1)[1]

            datos_logo = base64.b64decode(
                logo,
                validate=True
            )

            imagen = Image(BytesIO(datos_logo))

            imagen._restrictSize(
                30 * mm,
                22 * mm
            )

            return imagen

        except (ValueError, TypeError, binascii.Error, OSError):

            return None

    def generar_estado_cuenta(
        self,
        empresa,
        cliente,
        fecha_hora
    ):

        buffer = BytesIO()

        documento = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="Estado de cuenta"
        )

        estilos = getSampleStyleSheet()

        estilos.add(
            ParagraphStyle(
                name="TituloEmpresa",
                fontName="Helvetica-Bold",
                fontSize=14,
                leading=17,
                textColor=self.COLOR_PRINCIPAL
            )
        )

        estilos.add(
            ParagraphStyle(
                name="TituloDocumento",
                fontName="Helvetica-Bold",
                fontSize=18,
                leading=22,
                alignment=TA_CENTER,
                textColor=colors.white
            )
        )

        estilos.add(
            ParagraphStyle(
                name="Subtitulo",
                fontName="Helvetica-Bold",
                fontSize=11,
                leading=15,
                textColor=self.COLOR_PRINCIPAL
            )
        )

        estilos.add(
            ParagraphStyle(
                name="TextoPequeno",
                fontName="Helvetica",
                fontSize=8,
                leading=11
            )
        )

        elementos = []

        # -----------------------------------------
        # 1. INFORMACION DE LA EMPRESA
        # -----------------------------------------

        nombre_empresa = self.texto(
            empresa.get("nombre")
        )

        identificacion = self.texto(
            empresa.get("documento")
        )

        digito = empresa.get("digito_verificacion")

        if digito is not None and str(digito) != "":
            identificacion += f"-{self.texto(digito)}"

        informacion_empresa = [
            Paragraph(
                nombre_empresa,
                estilos["TituloEmpresa"]
            ),
            Paragraph(
                f"Identificación: {identificacion}",
                estilos["TextoPequeno"]
            ),
            Paragraph(
                f"Dirección: {self.texto(empresa.get('direccion'))}",
                estilos["TextoPequeno"]
            ),
            Paragraph(
                f"Teléfono: {self.texto(empresa.get('telefono'))}",
                estilos["TextoPequeno"]
            ),
            Paragraph(
                f"Correo: {self.texto(empresa.get('correo'))}",
                estilos["TextoPequeno"]
            )
        ]

        logo = self.obtener_logo(empresa)

        if logo:

            encabezado = Table(
                [[logo, informacion_empresa]],
                colWidths=[35 * mm, 139 * mm]
            )

        else:

            encabezado = Table(
                [[informacion_empresa]],
                colWidths=[174 * mm]
            )

        encabezado.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0)
            ])
        )

        elementos.append(encabezado)
        elementos.append(Spacer(1, 12))

        # -----------------------------------------
        # 2. TITULO DEL DOCUMENTO
        # -----------------------------------------

        titulo = Table(
            [[
                Paragraph(
                    "ESTADO DE CUENTA",
                    estilos["TituloDocumento"]
                )
            ]],
            colWidths=[174 * mm]
        )

        titulo.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1),
                 self.COLOR_PRINCIPAL),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
            ])
        )

        elementos.append(titulo)
        elementos.append(Spacer(1, 8))

        elementos.append(
            Paragraph(
                f"<b>Fecha de corte:</b> {self.texto(fecha_hora)}",
                estilos["Normal"]
            )
        )

        elementos.append(Spacer(1, 12))

        # -----------------------------------------
        # 3. INFORMACION DEL CLIENTE
        # -----------------------------------------

        elementos.append(
            Paragraph(
                "Información del cliente",
                estilos["Subtitulo"]
            )
        )

        datos_cliente = [
            ("Nombre", cliente.get("nombre")),
            ("Identificación", cliente.get("documento")),
            ("Teléfono", cliente.get("telefono")),
            ("Dirección", cliente.get("direccion")),
            ("Correo electrónico", cliente.get("correo"))
        ]

        filas_cliente = [
            [
                Paragraph(
                    f"<b>{etiqueta}</b>",
                    estilos["TextoPequeno"]
                ),
                Paragraph(
                    self.texto(valor),
                    estilos["TextoPequeno"]
                )
            ]
            for etiqueta, valor in datos_cliente
        ]

        tabla_cliente = Table(
            filas_cliente,
            colWidths=[45 * mm, 129 * mm]
        )

        tabla_cliente.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (0, -1),
                 self.COLOR_SECUNDARIO),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1),
                 0.3, colors.lightgrey)
            ])
        )

        elementos.append(tabla_cliente)
        elementos.append(Spacer(1, 14))

        # -----------------------------------------
        # 4. RESUMEN FINANCIERO
        # -----------------------------------------

        elementos.append(
            Paragraph(
                "Resumen de obligaciones",
                estilos["Subtitulo"]
            )
        )

        resumen = [
            [
                "Saldo total pendiente",
                self.formatear_moneda(
                    cliente.get("total_deuda")
                )
            ],
            [
                "Valor en mora",
                self.formatear_moneda(
                    cliente.get("total_mora")
                )
            ],
            [
                "Facturas pendientes",
                str(cliente.get(
                    "total_facturas_pendientes", 0
                ))
            ],
            [
                "Créditos en mora",
                str(cliente.get("creditos_mora", 0))
            ]
        ]

        tabla_resumen = Table(
            resumen,
            colWidths=[100 * mm, 74 * mm]
        )

        tabla_resumen.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1),
                 self.COLOR_SECUNDARIO),
                ("FONTNAME", (0, 0), (-1, -1),
                 "Helvetica"),
                ("FONTNAME", (0, 0), (-1, 0),
                 "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1),
                 "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 1), (-1, 1),
                 self.COLOR_MORA),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
            ])
        )

        elementos.append(tabla_resumen)
        elementos.append(Spacer(1, 14))

        # -----------------------------------------
        # 5. DETALLE DE CREDITOS
        # -----------------------------------------

        elementos.append(
            Paragraph(
                "Detalle de créditos pendientes",
                estilos["Subtitulo"]
            )
        )

        creditos = cliente.get("creditos", [])

        if creditos:

            encabezados = [
                "Venta",
                "Fecha venc.",
                "Saldo",
                "Cuotas atras.",
                "Días atraso",
                "Valor mora"
            ]

            filas = [encabezados]

            for credito in creditos:

                filas.append([
                    str(credito.get("numero_venta", "-")),
                    str(credito.get("fecha_vencimiento", "-")),
                    self.formatear_moneda(
                        credito.get("saldo")
                    ),
                    str(credito.get("cuotas_atrasadas", 0)),
                    str(credito.get("dias_atraso", 0)),
                    self.formatear_moneda(
                        credito.get("valor_mora")
                    )
                ])

            tabla_creditos = Table(
                filas,
                colWidths=[
                    18 * mm,
                    29 * mm,
                    37 * mm,
                    25 * mm,
                    25 * mm,
                    40 * mm
                ],
                repeatRows=1
            )

            tabla_creditos.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0),
                     self.COLOR_PRINCIPAL),
                    ("TEXTCOLOR", (0, 0), (-1, 0),
                     colors.white),
                    ("FONTNAME", (0, 0), (-1, 0),
                     "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1),
                     "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("ALIGN", (2, 1), (2, -1), "RIGHT"),
                    ("ALIGN", (5, 1), (5, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                     [colors.white, self.COLOR_SECUNDARIO]),
                    ("GRID", (0, 0), (-1, -1),
                     0.3, colors.lightgrey),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
                ])
            )

            for indice, credito in enumerate(
                creditos, start=1
            ):

                if credito.get("en_mora") is True:

                    tabla_creditos.setStyle(
                        TableStyle([
                            ("TEXTCOLOR",
                             (3, indice),
                             (5, indice),
                             self.COLOR_MORA)
                        ])
                    )

            elementos.append(tabla_creditos)

        else:

            elementos.append(
                Paragraph(
                    "No se encontraron créditos pendientes.",
                    estilos["Normal"]
                )
            )

        elementos.append(Spacer(1, 18))

        # -----------------------------------------
        # 6. MENSAJE FINAL
        # -----------------------------------------

        elementos.append(
            Paragraph(
                "Agradecemos revisar sus obligaciones "
                "pendientes y gestionar oportunamente "
                "el pago de las cuotas vencidas. "
                "Si ya realizó el pago, por favor "
                "comuníquese con nuestra empresa.",
                estilos["Normal"]
            )
        )

        # -----------------------------------------
        # 7. PIE DE PAGINA
        # -----------------------------------------

        def agregar_pie_pagina(canvas, doc):

            canvas.saveState()

            canvas.setFont("Helvetica", 8)

            canvas.setFillColor(colors.grey)

            canvas.drawString(
                18 * mm,
                10 * mm,
                "Generado mediante Mecodex Cloud Automation"
            )

            canvas.drawRightString(
                A4[0] - 18 * mm,
                10 * mm,
                f"Página {doc.page}"
            )

            canvas.restoreState()

        documento.build(
            elementos,
            onFirstPage=agregar_pie_pagina,
            onLaterPages=agregar_pie_pagina
        )

        pdf_bytes = buffer.getvalue()

        buffer.close()

        return pdf_bytes
