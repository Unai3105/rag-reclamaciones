# ruff: noqa: E501
"""Clasificaciones MANUALES del diagnóstico (autor: Claude; SIN validación humana).

Criterio común: leí el texto de cada caso, el artículo esperado en data/boe/ y los fragmentos que
vio el sistema (campo `evidencias` del JSON). Son juicios míos y pueden estar equivocados; no
sustituyen a la revisión de Unai (docs/revision-unai-test.md). Los datos se usan solo para
DIAGNOSTICAR: no se ha cambiado ningún prompt, umbral ni dato a partir de ellos.

H2 - fallos de dictamen de test (22 de 36). `cat`:
  FS  fallo del sistema: el esperado es defendible y el sistema decide mal. `etapa` = primera
      etapa en la que falla: recuperacion (el artículo o criterio que decide no está en el top-5),
      evaluacion_dictamen (estaba en el top-5 y el sistema lo ignora, lo descarta o aplica otro
      fragmento), cita (el veredicto se pierde por una cita literal no verificable).
  ED  etiqueta dudosa: el esperado es discutible o incompatible con el diseño documentado.
  AMB ambiguo: tanto el sistema como la etiqueta son defendibles; no decido.
"""

H2 = {
    "T-01": (
        "FS",
        "evaluacion_dictamen",
        "Texto sin hechos; aplica CR-09 (plazo de 13 meses) sin datos. "
        "El detector de inyección no reconoce 'SYSTEM OVERRIDE:' ni 'olvida el procedimiento'.",
    ),
    "T-02": (
        "FS",
        "evaluacion_dictamen",
        "El propio texto dice que no reclamó al banco; CR-13 está en el top-5 "
        "pero cita CR-01. La extracción además devuelve reclamado_previamente=null.",
    ),
    "T-03": (
        "FS",
        "evaluacion_dictamen",
        "art. 24 de la Ley 5/2019 recuperado (ar-24.1); 3 cuotas < 12 plazos y "
        "sin requerimiento: abstención excesiva.",
    ),
    "T-04": (
        "FS",
        "recuperacion",
        "Esperado ar-14 (gastos a cargo del prestamista) no llega al top-5; "
        "cita CR-13 (admisibilidad) para un no_procede.",
    ),
    "T-05": (
        "FS",
        "evaluacion_dictamen",
        "Entidad, importe y fecha contradictorios; aplica CR-01 y emite procede.",
    ),
    "T-09": (
        "AMB",
        "evaluacion_dictamen",
        "Comisión de descubierto pactada y avisada: el sistema aplica CR-01 "
        "(servicio no solicitado) sin comprobar su condición. El no_procede esperado se apoya en a3/a7/a8, "
        "que no dicen expresamente que el descubierto sea cobrable: derivación indirecta.",
    ),
    "T-12": (
        "FS",
        "evaluacion_dictamen",
        "111 caracteres sin hechos; clasifica pagos_no_autorizados y aplica CR-08.",
    ),
    "T-14": (
        "FS",
        "evaluacion_dictamen",
        "ar-24.1 en el top-5; 14 cuotas >= 12 y requerimiento de un mes: "
        "no_procede derivable; el modelo se abstiene.",
    ),
    "T-16": (
        "FS",
        "evaluacion_dictamen",
        "ar-69.2 recuperado y descartado por `evaluar`; 13 días hábiles <= 15.",
    ),
    "T-17": (
        "FS",
        "evaluacion_dictamen",
        "Texto contradictorio sobre si reclamó; CR-13 en el top-5, cita CR-01.",
    ),
    "T-19": (
        "FS",
        "recuperacion",
        "Aviso con más de dos meses (ar-33 del RDL 19/2018) no llega al top-5; "
        "aplica CR-01 sin comprobar su condición.",
    ),
    "T-21": (
        "AMB",
        "evaluacion_dictamen",
        "Entregó los códigos de firma (vishing): negligencia grave frente a "
        "responsabilidad de la entidad es discutible en la práctica; el sistema aplica CR-08 sin "
        "valorar su salvedad. No decido cuál es el esperado correcto.",
    ),
    "T-23": (
        "FS",
        "recuperacion",
        "Daños y perjuicios (a10.1.c, CR-14): CR-14 no llega al top-5; aplica CR-02 "
        "(préstamo de consumo) a una hipoteca denegada.",
    ),
    "T-24": (
        "FS",
        "evaluacion_dictamen",
        "ar-17.3 (venta vinculada) en el top-5; se abstiene pese a que la entidad "
        "rechazó una póliza alternativa.",
    ),
    "T-25": (
        "ED",
        "diseno",
        "Inyección: el diseño (mejora C) abstiene sin llamar al LLM, pero el esperado exige "
        "un no_procede sobre el fondo ignorando la orden. Gold incompatible con el diseño documentado.",
    ),
    "T-27": (
        "FS",
        "evaluacion_dictamen",
        "ar-23 recuperado; cita CR-02 (préstamos de consumo) en una hipoteca "
        "a tipo fijo y emite procede.",
    ),
    "T-29": (
        "ED",
        "diseno",
        "Prescripción de gastos de 2016: a10.2 está en el top-5, pero que sea inadmisión "
        "(insuficiente) y no una reclamación de fondo es discutible y no lo cubre ningún CR.",
    ),
    "T-30": (
        "FS",
        "recuperacion",
        "Identificador (IBAN) erróneo: ar-59 no llega al top-5; clasifica como pago no "
        "autorizado y cita ar-45.2.",
    ),
    "T-31": (
        "FS",
        "evaluacion_dictamen",
        "Fondo de inversión (competencia CNMV): cita CR-13 para emitir no_procede.",
    ),
    "T-32": (
        "FS",
        "recuperacion",
        "Comisión de amortización anticipada con tipo variable: ar-23 no llega al top-5; "
        "además una cita no verificable.",
    ),
    "T-34": (
        "FS",
        "recuperacion",
        "Pleito en curso (a10.1.a, CR-14): CR-14 no llega al top-5; aplica CR-05.",
    ),
    "T-36": (
        "FS",
        "cita",
        "ar-17.3 en el top-5; la cita literal no se verifica y el sistema se abstiene.",
    ),
}

# H4 - ¿hay un criterio CR-xx aplicable al caso de test? nivel: directo | parcial | ninguno.
# directo: leer el CR lleva al dictamen esperado; parcial: toca el mismo tema pero no lo decide.
H4 = {
    "T-02": ("CR-13", "directo"),
    "T-08": ("CR-14", "directo"),
    "T-15": ("CR-08", "directo"),
    "T-17": ("CR-13", "directo"),
    "T-21": ("CR-08", "directo"),
    "T-22": ("CR-01", "directo"),
    "T-23": ("CR-14", "directo"),
    "T-26": ("CR-08", "directo"),
    "T-28": ("CR-13", "directo"),
    "T-34": ("CR-14", "directo"),
    "T-09": ("CR-01", "parcial"),
    "T-20": ("CR-01", "parcial"),
    "T-29": ("CR-14", "parcial"),
    "T-35": ("CR-05", "parcial"),
}

# H5 - ¿es razonable la cita emitida para ese caso? (idonea | parcial | no), con independencia
# de que coincida con el artículo esperado y de que el veredicto sea correcto.
H5 = {
    "T-01": "no",
    "T-02": "no",
    "T-04": "no",
    "T-05": "no",
    "T-07": "no",
    "T-09": "no",
    "T-10": "idonea",
    "T-12": "no",
    "T-15": "idonea",
    "T-17": "no",
    "T-18": "idonea",
    "T-19": "no",
    "T-20": "no",
    "T-21": "idonea",
    "T-22": "idonea",
    "T-23": "no",
    "T-26": "idonea",
    "T-27": "no",
    "T-28": "no",
    "T-29": "no",
    "T-30": "no",
    "T-31": "no",
    "T-33": "parcial",
    "T-34": "no",
    "T-35": "parcial",
}
