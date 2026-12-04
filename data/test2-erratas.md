# test2: fe de erratas y procedencia

`casos_test2.jsonl` (41 casos, split `test2`) se congela con el sha256 de `casos_test2.sha256`.
Este fichero no se edita tras congelar: cualquier error posterior se anota aquí (append-only)
y se publica una tabla de sensibilidad, sin re-medir.

## Procedencia
- Textos y etiquetas (primer pase): escritos por Claude (Anthropic) en una sesión aparte; el esperado se
  expresa solo en artículos BOE (sin etiquetas CR-xx), como en `test`.
- Segundo pase de etiquetas **ciego** al primero (mismo tipo de agente, Claude, otra sesión):
  coinciden en el veredicto 41/44 casos; kappa de Cohen = 0,90 entre pases.
- `test2` se escribió tras conocer el fallo de `test`: no es independiente del diseño de las
  correcciones, solo de los casos concretos de `desarrollo` y de `test`.

## Casos excluidos antes de congelar (desacuerdo entre pases)
| id | motivo |
|---|---|
| U-27 | el segundo pase ciego no coincide en el veredicto: etiqueta dudosa |
| U-29 | el segundo pase ciego no coincide en el veredicto: etiqueta dudosa |
| U-44 | el segundo pase ciego no coincide en el veredicto: etiqueta dudosa |

Quedan 41/44 casos (acuerdo de veredicto 41/44). La exclusión se decidió solo por el desacuerdo
entre pases, sin ejecutar el sistema sobre ellos.

## Límites
- Autoría y etiquetas son de un LLM (Claude); el segundo pase es del mismo tipo de agente, así
  que los errores sistemáticos compartidos no se detectan con el acuerdo.
- Pendiente de revisión humana independiente (véase `docs/pendiente-unai.md`). Hasta entonces
  las etiquetas son «sin validar» (`validado: false`).
- 41 casos: la potencia es baja; con n=41 sin emparejar solo se detectan diferencias de unos 25-30 puntos; emparejando los mismos casos, de unos 17-20 puntos si entre el 15 y el 20 % de los casos cambia de veredicto (suposición mía, no medida).
- Se retiró de cada caso el campo libre `justificacion` del primer pase para mantener el
  esquema del repo.

## Erratas posteriores
- Declaración sobre el sistema medido: las cifras publicadas de `test2` son del commit `1f16ab3`,
  que tenía un defecto residual en la limpieza de la consulta (saludo «Estimada entidad ...» sin
  puntuación, «Gracias a ...» tomada por despedida y cifras largas borradas). Se arregló después
  (commit `20bf717`) y `test2` NO se remidió: las cifras corresponden al sistema con el defecto.
