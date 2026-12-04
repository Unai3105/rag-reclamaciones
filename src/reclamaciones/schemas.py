"""Salida estructurada (Pydantic) del dictamen."""

from typing import Literal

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


class Campos(BaseModel):
    producto: str | None = None
    entidad: str | None = None
    importe_eur: float | None = None
    fecha_hechos: str | None = None
    pretension: str | None = None
    reclamado_previamente_a_la_entidad: bool | None = None
    datos_faltantes: list[str] = Field(default_factory=list)

    @field_validator("datos_faltantes", mode="before")
    @classmethod
    def _null_es_lista_vacia(cls, v):
        return [] if v is None else v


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
