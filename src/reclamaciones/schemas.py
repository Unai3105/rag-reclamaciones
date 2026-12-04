"""Salida estructurada (Pydantic) del dictamen."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Veredicto = Literal["procede", "no_procede", "insuficiente"]

TIPOS = (
    "comisiones",
    "pagos_no_autorizados",
    "hipoteca",
    "prestamo_consumo",
    "cuentas",
    "herencias",
    "avales_financiacion",
    "procedimiento",
    "otros",
)


class Clasificacion(BaseModel):
    tipo: Literal[TIPOS]  # type: ignore[valid-type]


_NO_CONSTA = {
    "", "null", "none", "no_consta", "no consta", "desconocido", "unknown", "n/a", "na", "n.a.",
    "no se menciona", "no mencionado", "no especificado", "sin datos",
}  # fmt: skip


def _tri_estado(v):
    """«No consta» (o similar) es desconocido (None), no un «no»; el resto lo valida pydantic."""
    if isinstance(v, str):
        t = v.strip().casefold()
        if t in _NO_CONSTA:
            return None
    return v


class Campos(BaseModel):
    producto: str | None = None
    entidad: str | None = None
    importe_eur: float | None = None
    fecha_hechos: str | None = None
    pretension: str | None = None
    reclamado_previamente_a_la_entidad: bool | None = None
    via_judicial_en_curso: bool | None = None
    datos_faltantes: list[str] = Field(default_factory=list)

    @field_validator("reclamado_previamente_a_la_entidad", "via_judicial_en_curso", mode="before")
    @classmethod
    def _no_consta_es_none(cls, v):
        return _tri_estado(v)

    @field_validator("datos_faltantes", mode="before")
    @classmethod
    def _null_es_lista_vacia(cls, v):
        return [] if v is None else v


class FechaPartes(BaseModel):
    dia: int | None
    mes: int | None
    anio: int | None


class CamposExtraidos(BaseModel):
    """Lo que el LLM devuelve en la extracción. Todos los campos son obligatorios (admiten null).

    La fecha viaja en partes: el modelo no compone texto ISO, lo hace `a_campos()` por código.
    """

    producto: str | None
    entidad: str | None
    importe_eur: float | None
    fecha_hechos: FechaPartes | None
    pretension: str | None
    reclamado_previamente_a_la_entidad: bool | None
    via_judicial_en_curso: bool | None
    datos_faltantes: list[str]

    @field_validator("reclamado_previamente_a_la_entidad", "via_judicial_en_curso", mode="before")
    @classmethod
    def _no_consta_es_none(cls, v):
        return _tri_estado(v)

    def a_campos(self) -> Campos:
        datos = self.model_dump(exclude={"fecha_hechos"})
        return Campos(**datos, fecha_hechos=fecha_iso(self.fecha_hechos))


def fecha_iso(f: FechaPartes | None) -> str | None:
    """AAAA-MM-DD, AAAA-MM o AAAA según las partes conocidas; None si falta el año o no existe."""
    if f is None or f.anio is None:
        return None
    if f.mes is None:
        return f"{f.anio:04d}" if 1 <= f.anio <= 9999 else None
    try:
        date(f.anio, f.mes, f.dia or 1)
    except ValueError:
        return None
    return f"{f.anio:04d}-{f.mes:02d}" + (f"-{f.dia:02d}" if f.dia else "")


def json_schema(modelo: type[BaseModel]) -> dict[str, Any]:
    """JSON Schema del modelo con los `$ref` resueltos (el decodificador de Ollama los evita)."""
    esquema = modelo.model_json_schema()
    defs = esquema.pop("$defs", {})

    def resolver(nodo: Any) -> Any:
        if isinstance(nodo, dict):
            if "$ref" in nodo:
                return resolver(defs[nodo["$ref"].rsplit("/", 1)[-1]])
            return {k: resolver(v) for k, v in nodo.items()}
        if isinstance(nodo, list):
            return [resolver(v) for v in nodo]
        return nodo

    return resolver(esquema)


class Cita(BaseModel):
    fragment_id: str
    cita_literal: str


class Evidencia(BaseModel):
    fragment_id: str
    norma: str
    articulo: str
    texto: str
    score: float = 0.0
    alias_ids: list[str] = Field(default_factory=list)


class Dictamen(BaseModel):
    dictamen: Veredicto
    abstain: bool
    motivo: str
    razonamiento: str = ""
    citas: list[Cita] = Field(default_factory=list)
    cita_hechos: str = ""  # fragmento literal de la reclamación que respalda la premisa
    evidencias: list[Evidencia] = Field(default_factory=list)
    clasificacion: str | None = None
    campos: Campos | None = None
    servicio_degradado: bool = False
    alertas: list[str] = Field(default_factory=list)
    trazas: list[dict] = Field(default_factory=list)
    aviso: str = "Dictamen de demostración generado automáticamente; no es asesoramiento legal."

    @model_validator(mode="after")
    def _coherencia(self) -> "Dictamen":
        if self.abstain and self.dictamen != "insuficiente":
            raise ValueError("abstain=true exige dictamen=insuficiente")
        if self.dictamen != "insuficiente" and (self.abstain or not self.citas):
            raise ValueError("procede/no_procede exigen al menos una cita y abstain=false")
        return self
