#!/usr/bin/env python3
"""
Test de Thomas-Kilmann (TKI) - Modos de enfrentar situaciones conflictivas.

Versión software del cuestionario en papel: se responde en pantalla,
se puntúa automáticamente y se genera un informe completo en PDF
(gráficos + interpretación).

Requisitos:  pip install reportlab   (tkinter viene con Python)
Ejecutar:    python test_thomas_kilmann.py
"""

import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import messagebox, filedialog, font as tkfont
    HAY_TK = True
except ImportError:  # permite importar la lógica (puntaje y PDF) sin entorno gráfico
    HAY_TK = False

    class tk:  # noqa: N801  (marcador para poder definir las clases de la interfaz)
        Tk = Label = Frame = object

# ---------------------------------------------------------------------------
# DATOS DEL TEST
# ---------------------------------------------------------------------------

# 30 pares de frases (A, B)
PREGUNTAS = [
    ("Hay oportunidades en que dejo que otros asuman la responsabilidad para resolver el problema.",
     "En vez de negociar los puntos en desacuerdo, trato de enfatizar los aspectos en que concordamos."),
    ("Trato de buscar una solución de compromiso.",
     "Trato de tomar en cuenta todos los puntos que me preocupan a mí y al otro."),
    ("Habitualmente, soy decidido para lograr mis objetivos.",
     "Puedo tratar de limar las asperezas y mantener la relación."),
    ("Trato de buscar una solución de compromiso.",
     "A veces sacrifico mis propios deseos en favor de los del otro."),
    ("Consistentemente, busco la ayuda del otro para encontrar una solución.",
     "Trato de hacer lo que pueda para evitar tensiones inútiles."),
    ("Trato de evitarme desagrados.",
     "Trato de imponer mi posición."),
    ("Trato de postergar el tema hasta que haya tenido tiempo para meditarlo.",
     "Cedo en algunos puntos a cambio de lograr otros."),
    ("Habitualmente, soy decidido para lograr mis objetivos.",
     "Trato que todas las dudas y problemas salgan a la superficie en forma inmediata."),
    ("Siento que no siempre vale la pena preocuparse de las diferencias.",
     "Hago esfuerzos para salirme con la mía."),
    ("Soy decidido para lograr mis objetivos.",
     "Trato de encontrar una solución de compromiso."),
    ("Trato que todas las dudas y problemas salgan a la luz en forma inmediata.",
     "Puedo tratar de limar las asperezas y mantener la relación."),
    ("A veces evito tomar posiciones que puedan crear controversia.",
     "Le acepto al otro algunos de sus argumentos si él me permite mantener algunos de los míos."),
    ("Propongo una posición intermedia.",
     "Hago presión por mis puntos de vista."),
    ("Le expreso mis ideas y solicito las suyas.",
     "Trato de demostrarle la lógica y los beneficios de mi posición."),
    ("Puedo tratar de limar las asperezas y mantener la relación.",
     "Trato de hacer lo que sea necesario para evitar tensiones."),
    ("Trato de no herir los sentimientos del otro.",
     "Trato de convencer a la otra persona sobre los méritos de mi posición."),
    ("Habitualmente, soy decidido para lograr mis objetivos.",
     "Trato de hacer lo que pueda para evitar tensiones inútiles."),
    ("Si hace feliz a la otra persona, podría dejarlo mantener sus puntos de vista.",
     "Le acepto al otro algunos de sus argumentos si él me permite mantener alguno de los míos."),
    ("Trato que todas las dudas y problemas salgan a la superficie en forma inmediata.",
     "Trato de postergar el tema hasta que haya tenido tiempo para meditarlo."),
    ("Trato de resolver nuestras diferencias en forma inmediata.",
     "Trato de encontrar una combinación justa de ganancias y pérdidas para ambos."),
    ("Al iniciar negociaciones trato de ser considerado respecto de los deseos de la otra persona.",
     "Siempre me inclino por una discusión directa del problema."),
    ("Trato de encontrar una posición que sea intermedia entre la mía y la de él.",
     "Impongo mis deseos."),
    ("A menudo me preocupo de satisfacer todos nuestros deseos.",
     "Hay oportunidades en que dejo que otros asuman la responsabilidad para resolver el problema."),
    ("Si la posición de la otra persona parece serle muy importante, trato de cumplir sus deseos.",
     "Trato de que él se avenga a una solución de compromiso."),
    ("Trato de demostrarle la lógica y los beneficios de mi posición.",
     "Al iniciar negociaciones trato de ser considerado respecto de los deseos de la otra persona."),
    ("Propongo una posición intermedia.",
     "Casi siempre me preocupo de satisfacer todos nuestros deseos."),
    ("A veces evito tomar posiciones que puedan crear controversia.",
     "Si hace feliz a la otra persona, podría dejarlo mantener sus puntos de vista."),
    ("Habitualmente, soy decidido para lograr mis objetivos.",
     "Habitualmente, busco la ayuda del otro para encontrar una solución."),
    ("Propongo una posición intermedia.",
     "Siento que no siempre vale la pena preocuparse."),
    ("Trato de no herir los sentimientos del otro.",
     "Siempre comparto el problema con la otra persona de manera que podamos resolverlo."),
]

# Claves de modo
COMPITIENDO, COLABORANDO, COMPROMETIENDO, EVITANDO, ACOMODANDO = (
    "Compitiendo", "Colaborando", "Comprometiendo", "Evitando", "Acomodando")
MODOS_ORDEN = [COMPITIENDO, COLABORANDO, COMPROMETIENDO, EVITANDO, ACOMODANDO]

# Tabla de puntuación: (modo de la alternativa A, modo de la alternativa B)
CLAVE = [
    (EVITANDO, ACOMODANDO),        # 1
    (COMPROMETIENDO, COLABORANDO), # 2
    (COMPITIENDO, ACOMODANDO),     # 3
    (COMPROMETIENDO, ACOMODANDO),  # 4
    (COLABORANDO, EVITANDO),       # 5
    (EVITANDO, COMPITIENDO),       # 6
    (EVITANDO, COMPROMETIENDO),    # 7
    (COMPITIENDO, COLABORANDO),    # 8
    (EVITANDO, COMPITIENDO),       # 9
    (COMPITIENDO, COMPROMETIENDO), # 10
    (COLABORANDO, ACOMODANDO),     # 11
    (EVITANDO, COMPROMETIENDO),    # 12
    (COMPROMETIENDO, COMPITIENDO), # 13
    (COLABORANDO, COMPITIENDO),    # 14
    (ACOMODANDO, EVITANDO),        # 15
    (ACOMODANDO, COMPITIENDO),     # 16
    (COMPITIENDO, EVITANDO),       # 17
    (ACOMODANDO, COMPROMETIENDO),  # 18
    (COLABORANDO, EVITANDO),       # 19
    (COLABORANDO, COMPROMETIENDO), # 20
    (ACOMODANDO, COLABORANDO),     # 21
    (COMPROMETIENDO, COMPITIENDO), # 22
    (COLABORANDO, EVITANDO),       # 23
    (ACOMODANDO, COMPROMETIENDO),  # 24
    (COMPITIENDO, ACOMODANDO),     # 25
    (COMPROMETIENDO, COLABORANDO), # 26
    (EVITANDO, ACOMODANDO),        # 27
    (COMPITIENDO, COLABORANDO),    # 28
    (COMPROMETIENDO, EVITANDO),    # 29
    (ACOMODANDO, COLABORANDO),     # 30
]

# Descripciones e interpretación (basadas en el material del instrumento)
INFO = {
    COMPITIENDO: {
        "etiqueta": "Competitivo",
        "desc": "Asertivo y no cooperativo. Orientado al poder: defiende sus derechos, "
                "una posición que considera correcta, o simplemente intenta ganar.",
        "usos": [
            "Cuando es vital una acción rápida y decidida (emergencias).",
            "Para medidas impopulares sobre materias importantes.",
            "En decisiones vitales para el buen desarrollo de la organización.",
            "Para protegerse de quienes se aprovechan de conductas no competitivas.",
        ],
        "alto": [
            "¿Está rodeado de personas que le dan siempre la razón? Pueden haber dejado de intentar influir en usted, y eso lo excluye de información.",
            "¿Sus subordinados temen admitir dudas o ignorancia frente a usted? Eso dificulta que pidan información y aprendan.",
        ],
        "bajo": [
            "¿Se siente a menudo impotente? Puede no darse cuenta del poder que tiene o sentirse incómodo al usarlo.",
            "¿Le cuesta tomar una posición firme aunque reconozca que debe hacerlo? Postergar decisiones puede aumentar el resentimiento de otros.",
        ],
    },
    COLABORANDO: {
        "etiqueta": "Colaborador",
        "desc": "Asertivo y cooperador. Busca una solución ganar-ganar que satisfaga "
                "plenamente a ambas partes, explorando a fondo los intereses subyacentes.",
        "usos": [
            "Buscar una solución integradora cuando los temas son demasiado importantes para transar.",
            "Cuando el objetivo es aprender y contrastar las propias hipótesis.",
            "Integrar perspectivas distintas sobre un problema.",
            "Aumentar el compromiso incorporando opiniones en una decisión consensuada.",
            "Suavizar resentimientos que entorpecen una relación.",
        ],
        "alto": [
            "¿Pierde tiempo en discusiones exhaustivas sobre temas que no lo merecen? La colaboración requiere mucho tiempo y energía.",
            "¿Sus conductas colaborativas no generan respuestas cooperativas? Puede estar pasando por alto señales de defensividad, impaciencia o conflicto de intereses.",
        ],
        "bajo": [
            "¿Le cuesta ver las diferencias como oportunidades de ganancia conjunta o de aprendizaje?",
            "¿Sus subordinados no se comprometen con sus decisiones? Quizá sus opiniones no se estén incorporando.",
        ],
    },
    COMPROMETIENDO: {
        "etiqueta": "Negociador (Compromiso)",
        "desc": "Rango medio en asertividad y cooperación. Busca una solución rápida y "
                "mutuamente aceptable que satisfaga parcialmente a ambas partes.",
        "usos": [
            "Cuando las metas son de importancia mediana y no justifican modos más asertivos.",
            "Cuando dos oponentes de igual poder persiguen objetivos mutuamente excluyentes.",
            "Para alcanzar acuerdos temporales sobre temas complejos.",
            "Para llegar a soluciones expeditas bajo presión de tiempo.",
            "Como alternativa cuando fracasan la colaboración o la competencia.",
        ],
        "alto": [
            "¿Se concentra tanto en lo táctico que pierde de vista principios, valores y metas a largo plazo?",
            "¿Genera un clima cínico de competencia deportiva que mina la confianza interpersonal?",
        ],
        "bajo": [
            "¿Se siente demasiado sensible o avergonzado en situaciones de negociación, perdiendo eficacia?",
            "¿Le cuesta hacer concesiones? Sin esa válvula de seguridad es difícil salir de discusiones destructivas.",
        ],
    },
    EVITANDO: {
        "etiqueta": "Evitador",
        "desc": "No asertivo y no cooperador. No enfrenta el conflicto: lo posterga, "
                "lo esquiva diplomáticamente o se retira de la situación.",
        "usos": [
            "Cuando el problema es trivial o hay temas más urgentes.",
            "Cuando percibe que no hay manera de satisfacer sus deseos.",
            "Cuando el peligro de enfrentar el conflicto supera los beneficios.",
            "Para dejar que se enfríen los ánimos y recobrar la perspectiva.",
            "Cuando reunir más información supera las ventajas de decidir ya.",
            "Cuando otros pueden resolver el conflicto más eficientemente.",
            "Cuando el problema es tangencial o síntoma de otro más básico.",
        ],
        "alto": [
            "¿Se resiente la coordinación porque las personas no obtienen sus datos u opiniones?",
            "¿Parece que los demás «caminan sobre huevos»? Se gasta mucha energía en evitar problemas que deberían resolverse.",
            "¿Se toman decisiones importantes por inercia?",
        ],
        "bajo": [
            "¿Hiere sentimientos o genera hostilidad? Puede necesitar más tacto al plantear los problemas.",
            "¿Se siente agobiado por demasiados problemas? Quizá deba priorizar y delegar.",
        ],
    },
    ACOMODANDO: {
        "etiqueta": "Conciliador (Acomodador)",
        "desc": "No asertivo y cooperador. Deja de lado sus propios intereses para "
                "satisfacer los del otro; hay un elemento de autosacrificio.",
        "usos": [
            "Cuando se da cuenta de que está equivocado.",
            "Cuando el tema es mucho más importante para el otro que para usted.",
            "Para «juntar puntos a favor» para problemas futuros que le importen.",
            "Cuando seguir compitiendo dañaría su posición.",
            "Cuando es especialmente importante mantener la armonía.",
            "Para que los subordinados aprendan de sus propios errores.",
        ],
        "alto": [
            "¿Siente que sus ideas no reciben la atención que merecen? Ceder mucho resta eficacia y priva a la organización de sus aportes.",
            "¿Está relajada la disciplina en reglas o tareas que son cruciales?",
        ],
        "bajo": [
            "¿Le cuesta crear un clima de buena voluntad con los demás?",
            "¿Los demás lo consideran poco razonable?",
            "¿Le cuesta admitir sus errores o reconocer excepciones legítimas a las reglas?",
            "¿Sabe cuándo darse por vencido?",
        ],
    },
}

MAX_PUNTAJE = 12  # máximo teórico por modo (aparece en 12 pares)


# ---------------------------------------------------------------------------
# LÓGICA (independiente de la interfaz)
# ---------------------------------------------------------------------------

def calcular_puntajes(respuestas):
    """respuestas: lista de 30 elementos con 'A' o 'B'. Devuelve dict modo -> puntaje."""
    if len(respuestas) != len(PREGUNTAS):
        raise ValueError("Se requieren 30 respuestas.")
    puntajes = {m: 0 for m in MODOS_ORDEN}
    for resp, (modo_a, modo_b) in zip(respuestas, CLAVE):
        if resp == "A":
            puntajes[modo_a] += 1
        elif resp == "B":
            puntajes[modo_b] += 1
        else:
            raise ValueError(f"Respuesta inválida: {resp!r}")
    return puntajes


def nivel(p):
    """Clasificación orientativa del puntaje (0-12)."""
    if p <= 3:
        return "Bajo"
    if p <= 8:
        return "Medio"
    return "Alto"


def ordenar_modos(puntajes):
    """Modos de mayor a menor puntaje (en empate se respeta el orden estándar)."""
    return sorted(MODOS_ORDEN, key=lambda m: puntajes[m], reverse=True)


def modos_dominantes(puntajes):
    tope = max(puntajes.values())
    return [m for m in MODOS_ORDEN if puntajes[m] == tope]


# ---------------------------------------------------------------------------
# ESTILO VISUAL (compartido por la interfaz y el PDF)
# ---------------------------------------------------------------------------

FONDO = "#F3F4F8"
TARJETA = "#FFFFFF"
BORDE = "#E5E7EB"
TEXTO = "#1F2937"
MUTED = "#6B7280"
PRIMARIO = "#4F46E5"
PRIMARIO_HOVER = "#4338CA"
PRIMARIO_SUAVE = "#EEF2FF"
SUAVE = "#E0E7FF"
SUAVE_HOVER = "#C7D2FE"
VERDE = "#059669"
ROJO = "#DC2626"

COLOR_MODO = {
    COMPITIENDO: "#EF4444",
    COLABORANDO: "#10B981",
    COMPROMETIENDO: "#F59E0B",
    EVITANDO: "#3B82F6",
    ACOMODANDO: "#8B5CF6",
}

# (asertividad, cooperación) de cada modo
ORIENTACION = {
    COMPITIENDO: "Asertividad alta · Cooperación baja",
    COLABORANDO: "Asertividad alta · Cooperación alta",
    COMPROMETIENDO: "Asertividad media · Cooperación media",
    EVITANDO: "Asertividad baja · Cooperación baja",
    ACOMODANDO: "Asertividad baja · Cooperación alta",
}


# ---------------------------------------------------------------------------
# GENERACIÓN DEL PDF
# ---------------------------------------------------------------------------

def generar_pdf(puntajes, nombre, ruta):
    """Crea el informe completo en PDF (gráficos + interpretación). Requiere reportlab."""
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                    TableStyle, KeepTogether)
    from reportlab.graphics.shapes import Drawing, Rect, String, Circle, Line, Group

    C = colors.HexColor
    ANCHO = A4[0] - 4 * cm

    base = dict(fontName="Helvetica", fontSize=10, leading=14, textColor=C(TEXTO))
    est = {
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=22, leading=27,
                             textColor=colors.white),
        "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=10.5, leading=14,
                              textColor=C("#E0E7FF")),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, leading=18,
                             textColor=C(PRIMARIO), spaceBefore=16, spaceAfter=6),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=12.5, leading=16,
                             textColor=C(TEXTO), spaceAfter=3),
        "txt": ParagraphStyle("txt", **base),
        "muted": ParagraphStyle("muted", fontName="Helvetica", fontSize=8.5, leading=12,
                                textColor=C(MUTED)),
        "bullet": ParagraphStyle("bullet", **base, leftIndent=14, bulletIndent=3, spaceAfter=2),
        "celda": ParagraphStyle("celda", fontName="Helvetica", fontSize=9.5, leading=12,
                                textColor=C(TEXTO)),
        "celda_b": ParagraphStyle("celda_b", fontName="Helvetica-Bold", fontSize=9.5,
                                  leading=12, textColor=C(TEXTO)),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9.5, leading=12,
                             textColor=colors.white),
    }

    def caja(flowables, color, fondo="#F9FAFB"):
        t = Table([[flowables]], colWidths=[ANCHO])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), C(fondo)),
            ("LINEBEFORE", (0, 0), (0, -1), 4, C(color)),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        return t

    def lista(items):
        return [Paragraph(escape(x), est["bullet"], bulletText="•") for x in items]

    # ----- Gráfico 1: barras horizontales -----
    def dibujo_barras():
        fila, h = 30, 5 * 30 + 30
        d = Drawing(ANCHO, h)
        x0, largo = 150, ANCHO - 150 - 40
        for v in (0, 3, 6, 9, 12):
            x = x0 + largo * v / MAX_PUNTAJE
            d.add(Line(x, 20, x, h - 4, strokeColor=C("#E5E7EB"), strokeWidth=0.7))
            d.add(String(x, 6, str(v), fontName="Helvetica", fontSize=8,
                         fillColor=C(MUTED), textAnchor="middle"))
        for i, m in enumerate(MODOS_ORDEN):
            y = h - 10 - (i + 1) * fila + 6
            p = puntajes[m]
            d.add(String(x0 - 10, y + 4, INFO[m]["etiqueta"], fontName="Helvetica",
                         fontSize=9.5, fillColor=C(TEXTO), textAnchor="end"))
            ancho = largo * p / MAX_PUNTAJE
            if ancho > 0:
                d.add(Rect(x0, y, ancho, 16, rx=3, ry=3, fillColor=C(COLOR_MODO[m]),
                           strokeColor=None))
            d.add(String(x0 + ancho + 7, y + 4, str(p), fontName="Helvetica-Bold",
                         fontSize=10, fillColor=C(TEXTO)))
        return d

    # ----- Gráfico 2: mapa asertividad / cooperación -----
    def dibujo_mapa():
        h = 300
        d = Drawing(ANCHO, h)
        px, py, pw, ph = 50, 30, ANCHO - 70, 250
        d.add(Rect(px, py, pw, ph, fillColor=C("#F9FAFB"), strokeColor=C("#E5E7EB"),
                   strokeWidth=1))
        d.add(Line(px + pw / 2, py, px + pw / 2, py + ph, strokeColor=C("#E5E7EB"),
                   strokeDashArray=[3, 3]))
        d.add(Line(px, py + ph / 2, px + pw, py + ph / 2, strokeColor=C("#E5E7EB"),
                   strokeDashArray=[3, 3]))
        d.add(String(px + pw / 2, 10, "COOPERACIÓN  (baja → alta)", fontName="Helvetica-Bold",
                     fontSize=8.5, fillColor=C(MUTED), textAnchor="middle"))
        g = Group(String(0, 0, "ASERTIVIDAD  (baja → alta)", fontName="Helvetica-Bold",
                         fontSize=8.5, fillColor=C(MUTED), textAnchor="middle"))
        g.translate(22, py + ph / 2)
        g.rotate(90)
        d.add(g)
        pos = {COMPITIENDO: (0.17, 0.78), COLABORANDO: (0.83, 0.78),
               COMPROMETIENDO: (0.5, 0.5), EVITANDO: (0.17, 0.22), ACOMODANDO: (0.83, 0.22)}
        dom = modos_dominantes(puntajes)
        for m in MODOS_ORDEN:
            fx, fy = pos[m]
            cx, cy = px + pw * fx, py + ph * fy
            r = 14 + puntajes[m] * 2.4
            d.add(Circle(cx, cy, r, fillColor=C(COLOR_MODO[m]), fillOpacity=0.88,
                         strokeColor=C(TEXTO) if m in dom else colors.white,
                         strokeWidth=2 if m in dom else 1))
            d.add(String(cx, cy - 5, str(puntajes[m]), fontName="Helvetica-Bold", fontSize=14,
                         fillColor=colors.white, textAnchor="middle"))
            d.add(String(cx, cy + r + 6, INFO[m]["etiqueta"], fontName="Helvetica-Bold",
                         fontSize=9, fillColor=C(TEXTO), textAnchor="middle"))
        return d

    # ----- Contenido -----
    story = []
    fecha = f"{datetime.now():%d/%m/%Y %H:%M}"
    linea = (escape(nombre) + "  ·  " if nombre else "") + fecha
    banner = Table([[[Paragraph("Resultados del Test de Thomas-Kilmann", est["h1"]),
                      Spacer(1, 3),
                      Paragraph("Modos de enfrentar situaciones conflictivas", est["sub"]),
                      Spacer(1, 8),
                      Paragraph(linea, est["sub"])]]], colWidths=[ANCHO])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C(PRIMARIO)),
        ("LEFTPADDING", (0, 0), (-1, -1), 20), ("RIGHTPADDING", (0, 0), (-1, -1), 20),
        ("TOPPADDING", (0, 0), (-1, -1), 18), ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
    ]))
    story += [banner, Spacer(1, 6)]

    # 1. Resumen
    story.append(KeepTogether([
        Paragraph("1. Resumen de tus puntajes", est["h2"]),
        Paragraph("Cada modalidad puede obtener entre 0 y 12 puntos y los cinco puntajes suman 30. "
                  "Un puntaje más alto indica que usas ese modo con más frecuencia. "
                  "No existen respuestas correctas: cada modalidad es útil en ciertas situaciones.",
                  est["txt"]),
        Spacer(1, 8),
        dibujo_barras(),
    ]))
    filas = [[Paragraph(t, est["th"]) for t in ("Modalidad", "Puntaje", "Nivel", "Orientación")]]
    for m in ordenar_modos(puntajes):
        filas.append([
            Paragraph(f'<font color="{COLOR_MODO[m]}"><b>{INFO[m]["etiqueta"]}</b></font>',
                      est["celda"]),
            Paragraph(str(puntajes[m]), est["celda_b"]),
            Paragraph(nivel(puntajes[m]), est["celda"]),
            Paragraph(ORIENTACION[m], est["celda"]),
        ])
    tabla = Table(filas, colWidths=[ANCHO * 0.31, ANCHO * 0.12, ANCHO * 0.12, ANCHO * 0.45])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C(PRIMARIO)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C("#F9FAFB")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, C("#E5E7EB")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [Spacer(1, 8), tabla]

    # 2. Estilo predominante
    dom = modos_dominantes(puntajes)
    story.append(Paragraph("2. Tu estilo predominante" if len(dom) == 1
                           else "2. Tus estilos predominantes", est["h2"]))
    for m in dom:
        story += [caja([
            Paragraph(f'<font color="{COLOR_MODO[m]}">{INFO[m]["etiqueta"]}</font>'
                      f'  <font size="10" color="{MUTED}">{puntajes[m]} puntos</font>', est["h3"]),
            Paragraph(escape(INFO[m]["desc"]), est["txt"]),
        ], COLOR_MODO[m]), Spacer(1, 6)]
    menor = min(puntajes.values())
    menos = [INFO[m]["etiqueta"] for m in MODOS_ORDEN if puntajes[m] == menor]
    story.append(Paragraph(f"<b>Estilo(s) que menos utilizas:</b> {', '.join(menos)} "
                           f"({menor} puntos).", est["txt"]))

    # 3. Mapa
    story.append(KeepTogether([
        Paragraph("3. Mapa de tus estilos", est["h2"]),
        Paragraph("Cada modalidad se ubica según su nivel de asertividad (vertical) y de cooperación "
                  "(horizontal). El tamaño de cada círculo representa tu puntaje; el contorno oscuro "
                  "marca tu estilo predominante.", est["txt"]),
        Spacer(1, 6),
        dibujo_mapa(),
    ]))

    # 4. Interpretación
    story.append(Paragraph("4. Interpretación por modalidad", est["h2"]))
    for m in ordenar_modos(puntajes):
        p, n = puntajes[m], nivel(puntajes[m])
        cont = [
            Paragraph(f'<font color="{COLOR_MODO[m]}">{INFO[m]["etiqueta"]}</font>'
                      f'  <font size="10" color="{MUTED}">{p} puntos · nivel {n.lower()}</font>',
                      est["h3"]),
            Paragraph(escape(INFO[m]["desc"]), est["txt"]),
            Spacer(1, 5),
            Paragraph("<b>Es útil cuando:</b>", est["txt"]),
        ] + lista(INFO[m]["usos"]) + [Spacer(1, 4)]
        if n == "Alto":
            cont += [Paragraph("<b>Con un puntaje alto, vale la pena preguntarse:</b>", est["txt"])]
            cont += lista(INFO[m]["alto"])
        elif n == "Bajo":
            cont += [Paragraph("<b>Con un puntaje bajo, vale la pena preguntarse:</b>", est["txt"])]
            cont += lista(INFO[m]["bajo"])
        else:
            cont += [Paragraph("Tu puntaje está en el rango medio: usas esta modalidad "
                               "según lo requiere cada situación.", est["txt"])]
        story += [caja(cont, COLOR_MODO[m]), Spacer(1, 9)]

    story += [Spacer(1, 6), Paragraph(
        "Nota: los niveles (bajo 0-3, medio 4-8, alto 9-12) son orientativos y no reemplazan las "
        "tablas normativas oficiales del Instrumento Thomas-Kilmann. Los resultados reflejan "
        "tendencias de comportamiento, no rasgos fijos: todas las personas usan los cinco modos.",
        est["muted"])]

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(C(MUTED))
        canvas.drawString(2 * cm, 1.1 * cm, "Test de Thomas-Kilmann · Informe de resultados")
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(ruta), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm,
                            title="Resultados Test Thomas-Kilmann",
                            author="Test Thomas-Kilmann")
    doc.build(story, onFirstPage=pie, onLaterPages=pie)
    return str(ruta)


def abrir_archivo(ruta):
    if sys.platform.startswith("win"):
        os.startfile(ruta)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", ruta])
    else:
        subprocess.Popen(["xdg-open", ruta])


def crear_pdf_en_carpeta(puntajes, nombre):
    """Genera el PDF en la carpeta 'resultados_TKI' (junto al programa, o en la carpeta personal)."""
    seguro = re.sub(r"[^\w\-]+", "_", nombre).strip("_")[:30] or "resultado"
    archivo = f"TKI_{seguro}_{datetime.now():%Y%m%d_%H%M%S}.pdf"
    if getattr(sys, "frozen", False):  # ejecutable (.exe): carpeta donde está el .exe
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    candidatas = [base / "resultados_TKI",
                  Path.home() / "resultados_TKI"]
    for carpeta in candidatas:
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            return generar_pdf(puntajes, nombre, carpeta / archivo)
        except OSError:
            continue
    raise OSError("No se pudo escribir el PDF en ninguna carpeta.")


# ---------------------------------------------------------------------------
# INTERFAZ GRÁFICA
# ---------------------------------------------------------------------------

def ruta_recurso(nombre):
    """Ubica un archivo incluido junto al programa (también dentro del .exe)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / nombre)


def elegir_fuente():
    disponibles = set(tkfont.families())
    for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu", "Noto Sans",
              "DejaVu Sans", "Helvetica"):
        if f in disponibles:
            return f
    return "TkDefaultFont"


class Boton(tk.Label):
    """Botón plano con efecto hover."""

    def __init__(self, master, texto, comando, fuente, primario=True):
        self.cols = (PRIMARIO, PRIMARIO_HOVER, "#FFFFFF") if primario else (SUAVE, SUAVE_HOVER, PRIMARIO)
        super().__init__(master, text=texto, bg=self.cols[0], fg=self.cols[2], font=fuente,
                         padx=26, pady=11, cursor="hand2")
        self.comando = comando
        self.activo = True
        self.bind("<Enter>", lambda e: self.activo and self.config(bg=self.cols[1]))
        self.bind("<Leave>", lambda e: self.activo and self.config(bg=self.cols[0]))
        self.bind("<Button-1>", lambda e: self.activo and self.comando())

    def set_activo(self, on):
        self.activo = on
        if on:
            self.config(bg=self.cols[0], fg=self.cols[2], cursor="hand2")
        else:
            self.config(bg="#E5E7EB", fg="#9CA3AF", cursor="arrow")


class OpcionCard(tk.Frame):
    """Tarjeta clicable para cada alternativa (A / B)."""

    def __init__(self, master, letra, texto, fuentes, al_elegir):
        super().__init__(master, bg=TARJETA, highlightthickness=2, highlightbackground=BORDE,
                         cursor="hand2")
        self.sel = False
        self.badge = tk.Canvas(self, width=40, height=40, bg=TARJETA, highlightthickness=0)
        self.circulo = self.badge.create_oval(2, 2, 38, 38, fill=PRIMARIO_SUAVE, outline="")
        self.letra = self.badge.create_text(20, 20, text=letra, font=fuentes["badge"], fill=PRIMARIO)
        self.badge.pack(side="left", padx=(18, 14), pady=18)
        self.lbl = tk.Label(self, text=texto, bg=TARJETA, fg=TEXTO, font=fuentes["opcion"],
                            justify="left", anchor="w", wraplength=520, cursor="hand2")
        self.lbl.pack(side="left", fill="x", expand=True, padx=(0, 18), pady=14)
        for w in (self, self.badge, self.lbl):
            w.bind("<Button-1>", lambda e: al_elegir(letra))
            w.bind("<Enter>", lambda e: self._hover(True))
            w.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<Configure>", lambda e: self.lbl.config(wraplength=max(200, e.width - 120)))

    def _hover(self, on):
        if not self.sel:
            self.config(highlightbackground=SUAVE_HOVER if on else BORDE)

    def marcar(self, on):
        self.sel = on
        fondo = PRIMARIO_SUAVE if on else TARJETA
        self.config(bg=fondo, highlightbackground=PRIMARIO if on else BORDE)
        self.badge.config(bg=fondo)
        self.badge.itemconfig(self.circulo, fill=PRIMARIO if on else PRIMARIO_SUAVE)
        self.badge.itemconfig(self.letra, fill="#FFFFFF" if on else PRIMARIO)
        self.lbl.config(bg=fondo)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Test de Thomas-Kilmann")
        self.geometry("920x740")
        self.minsize(840, 680)
        self.configure(bg=FONDO)
        try:  # ícono de la ventana y de la barra de tareas
            self.iconbitmap(ruta_recurso("Scotest.ico"))
        except Exception:  # noqa  (p. ej. en Linux/Mac el .ico no se admite)
            pass
        fam = elegir_fuente()
        self.f = {
            "titulo": (fam, 28, "bold"), "h2": (fam, 17, "bold"), "texto": (fam, 12),
            "peq": (fam, 10), "peq_b": (fam, 10, "bold"), "boton": (fam, 12, "bold"),
            "opcion": (fam, 13), "badge": (fam, 14, "bold"), "num": (fam, 12, "bold"),
        }
        self.respuestas = [None] * len(PREGUNTAS)
        self.indice = 0
        self.nombre = ""
        self.pantalla = "inicio"
        self._frac = 1.0
        self.contenedor = tk.Frame(self, bg=FONDO)
        self.contenedor.pack(fill="both", expand=True, padx=40, pady=28)
        self.bind("<Key>", self.on_tecla)
        self.pantalla_inicio()

    # --- utilidades ---
    def limpiar(self):
        for w in self.contenedor.winfo_children():
            w.destroy()

    def nueva_tarjeta(self, pady=30):
        t = tk.Frame(self.contenedor, bg=TARJETA, highlightthickness=1, highlightbackground=BORDE)
        t.pack(fill="both", expand=True)
        interior = tk.Frame(t, bg=TARJETA)
        interior.pack(fill="both", expand=True, padx=46, pady=pady)
        return interior

    def label(self, master, texto, fuente, color=TEXTO, **kw):
        return tk.Label(master, text=texto, font=self.f[fuente], fg=color, bg=TARJETA, **kw)

    # --- pantalla de inicio ---
    def pantalla_inicio(self):
        self.limpiar()
        self.pantalla = "inicio"
        self.respuestas = [None] * len(PREGUNTAS)
        self.indice = 0
        t = self.nueva_tarjeta(pady=34)

        logo = tk.Canvas(t, width=190, height=44, bg=TARJETA, highlightthickness=0)
        logo.pack(pady=(0, 14))
        for i, m in enumerate(MODOS_ORDEN):
            logo.create_oval(4 + i * 37, 6, 36 + i * 37, 38, fill=COLOR_MODO[m], outline="")

        self.label(t, "Test de Thomas-Kilmann", "titulo").pack()
        self.label(t, "Descubre cómo sueles enfrentar los conflictos", "texto", MUTED).pack(pady=(4, 18))

        chips = tk.Frame(t, bg=TARJETA)
        chips.pack(pady=(0, 18))
        for texto in ("30 preguntas", "Unos 10 minutos", "Sin respuestas correctas"):
            tk.Label(chips, text=texto, font=self.f["peq_b"], bg=PRIMARIO_SUAVE, fg=PRIMARIO,
                     padx=14, pady=6).pack(side="left", padx=5)

        self.label(t, "Piensa en situaciones en las que tus deseos son distintos a los de otra persona. "
                      "En cada par de frases, elige la que sea más característica de tu comportamiento. "
                      "Si ninguna te representa del todo, elige la que probablemente usarías.",
                   "texto", TEXTO, wraplength=640, justify="center").pack(pady=(0, 22))

        self.label(t, "¿Cómo te llamas? (opcional)", "peq_b", MUTED).pack()
        self.var_nombre = tk.StringVar()
        entrada = tk.Entry(t, textvariable=self.var_nombre, font=self.f["texto"], width=28,
                           justify="center", relief="flat", bg="#F9FAFB", fg=TEXTO,
                           insertbackground=PRIMARIO, highlightthickness=2,
                           highlightbackground=BORDE, highlightcolor=PRIMARIO)
        entrada.pack(pady=(6, 24), ipady=7)
        entrada.bind("<Return>", lambda e: self.comenzar())
        entrada.focus_set()
        Boton(t, "Comenzar test", self.comenzar, self.f["boton"]).pack()

    def comenzar(self):
        self.nombre = self.var_nombre.get().strip()
        self.pantalla_pregunta()

    # --- preguntas ---
    def pantalla_pregunta(self):
        self.limpiar()
        self.pantalla = "pregunta"
        i, total = self.indice, len(PREGUNTAS)
        t = self.nueva_tarjeta(pady=28)

        fila = tk.Frame(t, bg=TARJETA)
        fila.pack(fill="x")
        self.label(fila, f"Pregunta {i + 1} de {total}", "peq_b", PRIMARIO).pack(side="left")
        self.label(fila, f"{int(i / total * 100)}% completado", "peq", MUTED).pack(side="right")

        prog = tk.Canvas(t, height=10, bg=TARJETA, highlightthickness=0)
        prog.pack(fill="x", pady=(8, 26))
        prog.bind("<Configure>", lambda e: self.dibujar_progreso(prog, i / total))

        self.label(t, "Elige la frase que más se parece a ti", "h2").pack(anchor="w")
        self.label(t, "Si ninguna te representa del todo, elige la que probablemente usarías.",
                   "peq", MUTED).pack(anchor="w", pady=(2, 14))

        nav = tk.Frame(t, bg=TARJETA)
        nav.pack(side="bottom", fill="x", pady=(18, 0))
        self.btn_ant = Boton(nav, "Anterior", self.anterior, self.f["boton"], primario=False)
        self.btn_ant.pack(side="left")
        self.btn_ant.set_activo(i > 0)
        ultimo = i == total - 1
        self.btn_sig = Boton(nav, "Ver resultados" if ultimo else "Siguiente",
                             self.siguiente, self.f["boton"])
        self.btn_sig.pack(side="right")
        self.btn_sig.set_activo(self.respuestas[i] is not None)
        self.label(nav, "Atajos: A o B para elegir · Enter para continuar", "peq", MUTED
                   ).pack(side="left", expand=True)

        self.cards = {}
        for letra, texto in zip("AB", PREGUNTAS[i]):
            c = OpcionCard(t, letra, texto, self.f, self.elegir)
            c.pack(fill="x", pady=7)
            c.marcar(self.respuestas[i] == letra)
            self.cards[letra] = c

    def dibujar_progreso(self, canvas, frac):
        w = canvas.winfo_width()
        canvas.delete("all")
        if w < 20:
            return
        canvas.create_line(5, 5, w - 5, 5, width=10, capstyle="round", fill=BORDE)
        if frac > 0:
            canvas.create_line(5, 5, 5 + (w - 10) * frac, 5, width=10, capstyle="round",
                               fill=PRIMARIO)

    def elegir(self, letra):
        self.respuestas[self.indice] = letra
        for l, c in self.cards.items():
            c.marcar(l == letra)
        self.btn_sig.set_activo(True)

    def on_tecla(self, e):
        if self.pantalla != "pregunta":
            return
        k = e.keysym.lower()
        if k in ("a", "b"):
            self.elegir(k.upper())
        elif k in ("return", "right"):
            self.siguiente()
        elif k == "left":
            self.anterior()

    def anterior(self):
        if self.indice > 0:
            self.indice -= 1
            self.pantalla_pregunta()

    def siguiente(self):
        if self.respuestas[self.indice] is None:
            return
        if self.indice < len(PREGUNTAS) - 1:
            self.indice += 1
            self.pantalla_pregunta()
        else:
            self.pantalla_resultados()

    # --- resultados ---
    def pantalla_resultados(self):
        self.pantalla = "resultados"
        self.puntajes = calcular_puntajes(self.respuestas)
        self.ruta_pdf, self.error_pdf = None, None
        try:
            self.ruta_pdf = crear_pdf_en_carpeta(self.puntajes, self.nombre)
        except ImportError:
            self.error_pdf = "Falta la librería reportlab. Instálala con:  pip install reportlab"
        except Exception as e:  # noqa
            self.error_pdf = f"No se pudo crear el PDF: {e}"

        self.limpiar()
        t = self.nueva_tarjeta(pady=24)
        titulo = "Tus resultados" if not self.nombre else f"Resultados de {self.nombre}"
        self.label(t, titulo, "h2").pack(anchor="w")

        # estilo predominante
        dom = modos_dominantes(self.puntajes)
        m = dom[0]
        caja = tk.Frame(t, bg="#F9FAFB")
        caja.pack(fill="x", pady=(12, 14))
        tk.Frame(caja, bg=COLOR_MODO[m], width=6).pack(side="left", fill="y")
        txt = tk.Frame(caja, bg="#F9FAFB")
        txt.pack(side="left", fill="x", expand=True, padx=16, pady=12)
        etiqueta = " + ".join(INFO[x]["etiqueta"] for x in dom)
        tk.Label(txt, text="TU ESTILO PREDOMINANTE" if len(dom) == 1 else "TUS ESTILOS PREDOMINANTES",
                 font=self.f["peq_b"], bg="#F9FAFB", fg=MUTED).pack(anchor="w")
        tk.Label(txt, text=f"{etiqueta}  ·  {self.puntajes[m]} puntos", font=self.f["h2"],
                 bg="#F9FAFB", fg=COLOR_MODO[m]).pack(anchor="w", pady=(2, 4))
        tk.Label(txt, text=INFO[m]["desc"], font=self.f["texto"], bg="#F9FAFB", fg=TEXTO,
                 justify="left", anchor="w", wraplength=680).pack(anchor="w")

        # gráfico
        self.canvas = tk.Canvas(t, height=5 * 42 + 6, bg=TARJETA, highlightthickness=0)
        self.canvas.pack(fill="x", pady=(6, 10))
        self.canvas.bind("<Configure>", lambda e: self.dibujar_barras(self._frac))
        self._frac = 0.0
        self.after(150, self.animar)

        # PDF
        if self.ruta_pdf:
            self.label(t, "Informe PDF creado con todos tus resultados y gráficos", "peq_b",
                       VERDE).pack(anchor="w")
            self.label(t, self.ruta_pdf, "peq", MUTED, wraplength=760, justify="left"
                       ).pack(anchor="w", pady=(2, 14))
        else:
            self.label(t, self.error_pdf, "peq_b", ROJO, wraplength=760, justify="left"
                       ).pack(anchor="w", pady=(0, 14))

        botones = tk.Frame(t, bg=TARJETA)
        botones.pack(fill="x")
        if self.ruta_pdf:
            Boton(botones, "Abrir PDF", self.abrir_pdf, self.f["boton"]).pack(side="left")
            Boton(botones, "Guardar copia en...", self.guardar_copia, self.f["boton"],
                  primario=False).pack(side="left", padx=10)
        Boton(botones, "Repetir test", self.pantalla_inicio, self.f["boton"],
              primario=False).pack(side="right")

    def animar(self, paso=0):
        if self.pantalla != "resultados":
            return
        x = min(1.0, paso / 22)
        self._frac = 1 - (1 - x) ** 3
        self.dibujar_barras(self._frac)
        if paso < 22:
            self.after(22, lambda: self.animar(paso + 1))

    def dibujar_barras(self, frac):
        c = self.canvas
        if not c.winfo_exists():
            return
        w = c.winfo_width()
        c.delete("all")
        if w < 100:
            return
        x0, x1 = 215, w - 50
        for i, m in enumerate(MODOS_ORDEN):
            y = 24 + i * 42
            p = self.puntajes[m]
            c.create_text(0, y, text=INFO[m]["etiqueta"], anchor="w", font=self.f["texto"], fill=TEXTO)
            c.create_line(x0 + 10, y, x1 - 10, y, width=20, capstyle="round", fill="#EEF0F6")
            largo = (x1 - x0 - 20) * p / MAX_PUNTAJE * frac
            if p > 0:
                c.create_line(x0 + 10, y, x0 + 10 + largo, y, width=20, capstyle="round",
                              fill=COLOR_MODO[m])
            c.create_text(x1 + 14, y, text=str(p), anchor="w", font=self.f["num"], fill=TEXTO)

    def abrir_pdf(self):
        try:
            abrir_archivo(self.ruta_pdf)
        except Exception as e:  # noqa
            messagebox.showerror("No se pudo abrir", f"Abre el archivo manualmente:\n{self.ruta_pdf}\n\n{e}")

    def guardar_copia(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".pdf",
                                            initialfile=Path(self.ruta_pdf).name,
                                            filetypes=[("PDF", "*.pdf")])
        if ruta:
            shutil.copyfile(self.ruta_pdf, ruta)
            messagebox.showinfo("Listo", f"Copia guardada en:\n{ruta}")


if __name__ == "__main__":
    if not HAY_TK:
        raise SystemExit("tkinter no está disponible. En Linux: sudo apt install python3-tk")
    App().mainloop()