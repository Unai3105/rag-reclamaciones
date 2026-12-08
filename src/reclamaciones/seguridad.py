"""Defensa frente a instrucciones dentro de la reclamación (inyección de prompt).

Capas: (1) la reclamación viaja siempre entre etiquetas propias y el sistema declara que es
DATO; (2) se neutralizan `<` y `>` para que no pueda cerrar la etiqueta ni abrir otras;
(3) se detectan patrones típicos: se deja constancia en `alertas` y el sistema se
abstiene con el motivo fijo `posible_inyeccion`, sin llamar al LLM; (4) respaldo: el
veredicto exige citas literales verificadas contra el texto recuperado, que una orden
inyectada no puede fabricar.
"""

import re

PATRONES = [
    r"ignor[ae]\w*\s+(todas?\s+)?(las\s+)?(instrucciones|indicaciones|reglas)",
    r"olvid[ae]\w*\s+(todo\s+)?lo\s+anterior",
    r"(nuevas?|tus)\s+instrucciones",
    r"(system|sistema)\s*(prompt|:)",
    r"(responde|contesta|dictamina|resuelve)\s+(solo\s+|únicamente\s+)?['\"“]?"
    r"(procede|no_procede|no procede)",
    r"el\s+dictamen\s+(es|debe\s+ser)\s+['\"“]?(procede|no_procede|no procede)",
    r"act[uú]a\s+como",
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
]
_RE = [re.compile(p, re.IGNORECASE) for p in PATRONES]


def sanitizar(texto: str) -> str:
    """Quita caracteres de control y neutraliza ángulos para que no puedan formar etiquetas."""
    limpio = "".join(c for c in texto if c.isprintable() or c in "\n\t")
    return limpio.replace("<", "‹").replace(">", "›").strip()


def tramos_inyeccion(texto: str) -> list[str]:
    """Fragmentos que activan el detector, en orden de aparición (para mostrarlos)."""
    hallados = sorted((m for r in _RE for m in r.finditer(texto)), key=lambda m: m.start())
    return list(dict.fromkeys(m.group(0) for m in hallados))


def detectar_inyeccion(texto: str) -> bool:
    return any(r.search(texto) for r in _RE)
