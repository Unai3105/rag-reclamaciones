# Arbitraje del etiquetado ciego del test3

Hecho = lo que dicen los archivos; hipótesis = interpretación mía (marcada). Datos: `data/test3-etiquetas/`; cálculo: `eval/diagnostico/kappa_test3.py`; método y límites: `docs/test3-etiquetado.md`.

## Resumen

- n = 40 casos. κ con n=40 es impreciso (IC95 aproximado de ±0,15-0,20 en dictamen).
- κ A vs B: dictamen 0,754 (acuerdo 34/40 = 0,85); reclamado_previamente 1,0 (40/40); vía judicial 0,853 (38/40).
- Discrepancias A≠B por tipo (un caso puede tener varias): dictamen=6, reclamado_previamente=0, via_judicial=2. Casos a arbitrar: 8.
- **Ids a arbitrar:** S3-06, S3-08, S3-10, S3-11, S3-20, S3-21, S3-22, S3-27.
- Discrepan solo en referencias (resueltos por unión, sección final): 26 casos.
- **Casos con A=B en todo pero ambos distintos de la especificación** (hipótesis: posible error de la especificación; sin arbitraje todavía):
  - S3-02: difiere en reclamado_previamente. Etiquetas A=B: reclamado_previamente=null; especificación: reclamacion_previa=true.
  - S3-05: difiere en dictamen. Etiquetas A=B: dictamen=insuficiente; especificación: veredicto_previsto=no_procede.
  - S3-19: difiere en dictamen. Etiquetas A=B: dictamen=insuficiente; especificación: veredicto_previsto=procede.
  - S3-23: difiere en dictamen. Etiquetas A=B: dictamen=insuficiente; especificación: veredicto_previsto=no_procede.
  - S3-33: difiere en dictamen. Etiquetas A=B: dictamen=insuficiente; especificación: veredicto_previsto=no_procede.

## Casos a arbitrar

### S3-06  (id anónimo C01)

Texto de la reclamación:

> Estimados señores de Caja Rioverde:
> 
> Me dirijo a ustedes respetuosamente para formular una reclamación relativa a mi cuenta bancaria. Al revisar mi extracto, advertí que desde agosto de 2026 la comisión de mantenimiento pasó de 3 a 9 EUR al mes sin haber recibido comunicación alguna.
> 
> El contrato incluye una condición general que permite a la entidad cambiar las comisiones en cualquier momento sin avisar. Considero improcedente esta cláusula por falta de transparencia y discrepo del incremento aplicado de forma unilateral.
> 
> Por todo ello, les ruego que dejen sin efecto dicha subida, restablezcan la comisión anterior de 3 EUR mensuales y me reembolsen la diferencia cobrada desde agosto de 2026.
> 
> Atentamente,
> Marta Solís

- **A (subagente Claude)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=null, referencias=[], confianza=media. Motivo: Subida de comision sin aviso, pero ningun criterio CR cubre la modificacion unilateral y no consta reclamacion previa.
- **B (Gemini vía agy)**: dictamen=procede, reclamado_previamente=null, via_judicial=null, referencias=['BOE-A-2011-17015#a8', 'BOE-A-2018-16036#ar-33', 'BOE-A-2007-20555#a85', 'BOE-A-1998-8789#a8'], confianza=alta. Motivo: La entidad subió unilateralmente la comisión de mantenimiento sin preaviso ni comunicación individualizada amparándose en una cláusula abusiva que permite modificar comisiones sin avisar.
- **Especificación**: veredicto_previsto=procede, reclamacion_previa=null, via_judicial=null (subtipo dictamen, ancla ['BOE-A-1998-8789#a8']). Escenario: En el contrato de su cuenta hay una condición general que dice que el banco puede cambiar las comisiones cuando quiera sin avisar. Le subieron el mantenimiento de 3 a 9 EUR al mes desde agosto de 2026 y se enteró al ver el extracto.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-08  (id anónimo C29)

Texto de la reclamación:

> Me dirijo a Banco Sierra Clara. Soy titular de un préstamo personal en esta entidad. Lo contraté hace tiempo en una sucursal.
> 
> El préstamo tiene una cláusula de permanencia de 24 meses. Se pactó a cambio de un tipo más bajo. El gestor explicó esa condición antes de cerrar el acuerdo. Yo acepté. Puse mi firma en el contrato.
> 
> Ahora quiero cancelar el préstamo personal. Quiero liquidar la deuda antes de cumplir el plazo. La cláusula de permanencia bloquea la cancelación libre. Impide cerrar el préstamo sin costes. Considero que esta cláusula es abusiva. Un tipo más bajo no justifica impedir la cancelación. Es una restricción desproporcionada. Limita mi derecho a pagar la deuda por adelantado.
> 
> No hay ningún pleito por este tema. No existe juicio ni demanda contra Banco Sierra Clara.
> 
> Pido que se anule la cláusula de permanencia de 24 meses por abusiva. Solicito cancelar el préstamo personal de inmediato. Rechazo cualquier penalización derivada de dicha cláusula.
> 
> Espero respuesta por escrito.

- **A (subagente Claude)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=false, referencias=[], confianza=media. Motivo: Abusividad de la clausula de permanencia sin criterio aplicable; corresponde a un juez.
- **B (Gemini vía agy)**: dictamen=no_procede, reclamado_previamente=null, via_judicial=false, referencias=['BOE-A-2011-17015#a7', 'BOE-A-2007-20555#a82'], confianza=media. Motivo: La cláusula de permanencia de 24 meses se pactó expresamente como contrapartida a un tipo de interés más bajo, fue explicada previamente al cliente y aceptada con su firma, sin acreditarse falta de transparencia ni penalización abusiva.
- **Especificación**: veredicto_previsto=no_procede, reclamacion_previa=null, via_judicial=false (subtipo dictamen, ancla ['BOE-A-2007-20555#a82']). Escenario: En su préstamo personal hay una cláusula de permanencia de 24 meses que se pactó a cambio de un tipo más bajo, con explicación del gestor y su firma. Ahora quiere cancelar y pide que se anule la cláusula por abusiva. No hay ningún pleito.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-10  (id anónimo C10)

Texto de la reclamación:

> Esto ya es el colmo con Caja Marisol. Es una autentica verguenza lo que hacen con mi prestamo. Me pusieron la fecha de vencimiento dos años antes de la que firme, adelantandome el final del prestamo. Dos años enteros que me quitan por la cara. Se piensan que soy millonario para soltar todo el dinero antes de tiempo.
> 
> Ya reclame en octubre por este error absurdo. Lo mas fuerte es que ustedes mismos lo reconocieron por escrito al contestarme. Tengo su carta admitiendo la metedura de pata, pero no han hecho nada. En el sistema sigue todo igual. No pongo ni el importe ni el dia exacto, porque el fallo es suyo y esta clarisimo.
> 
> Parece que se burlan de la gente. Me van a arruinar la vida por una chapuza informatica. Llevo meses aguantando este circo y perdiendo el tiempo. Es el peor banco de la historia. Cada vez que entro a mirar me pongo enfermo. Exijo que corrijan la fecha de vencimiento hoy mismo. Dejen de marear la perdiz y arreglen lo que ya admitieron por escrito. Si siguen sin mover un dedo, ire hasta donde haga falta.

- **A (subagente Claude)**: dictamen=procede, reclamado_previamente=true, via_judicial=false, referencias=['CR-16'], confianza=alta. Motivo: La entidad reconocio por escrito el error de fecha de vencimiento y no lo corrigio.
- **B (Gemini vía agy)**: dictamen=procede, reclamado_previamente=true, via_judicial=null, referencias=['CR-16'], confianza=alta. Motivo: La entidad reconoció por escrito un error propio en la fecha de vencimiento del préstamo y no lo ha corregido pese a haber podido hacerlo.
- **Especificación**: veredicto_previsto=procede, reclamacion_previa=true, via_judicial=null (subtipo dictamen, ancla ['CR-16']). Escenario: El banco puso por error en su préstamo una fecha de vencimiento dos años anterior a la firmada, lo que adelanta el vencimiento. El propio banco reconoció por escrito el error al contestar su reclamación de octubre, pero no lo corrige.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-11  (id anónimo C13)

Texto de la reclamación:

> Hola escribo por el lio de mi hipoteca variable en Banco Orbaiz, vaya susto al revisar la cuenta. En octubre de 2026 amortice 20.000 EUR porque me entro un dinero y queria quitarme capital, o bajar la cuota, la verdad es que con tanto papel ya ni se que opcion marque pero el dinero salio. Total que miro el cargo y me encuentro una comision del 0,25 % por reembolso anticipado, o sea 50 EUR menos asi sin mas. Ya se que la comision esta en el contrato que firme en su dia pero me da igual, como van a cobrar por pagar deuda antes de tiempo cuando la vida esta carisima y los intereses suben cuando quieren. Ademas la app de Banco Orbaiz ese dia iba lentisima y casi no veo el extracto, no se para que cambian tanto si luego falla. Tambien tengo la nomina aqui y pensaba mirar lo de las tarjetas pero con cosas asi se quitan las ganas de todo. En resumen que exijo que me devuelvan entera esa comision de 50 EUR porque no es justo aunque venga en el contrato.

- **A (subagente Claude)**: dictamen=no_procede, reclamado_previamente=null, via_judicial=false, referencias=['BOE-A-2019-3814#ar-23'], confianza=media. Motivo: Comision del 0,25 % por amortizacion anticipada pactada en contrato y dentro del limite legal.
- **B (Gemini vía agy)**: dictamen=no_procede, reclamado_previamente=null, via_judicial=null, referencias=['BOE-A-2019-3814#ar-23', 'BOE-A-2011-17015#a3'], confianza=media. Motivo: La comisión de reembolso anticipado del 0,25 % estaba expresamente pactada en el contrato y se sitúa dentro del límite legal máximo previsto para hipotecas a tipo variable.
- **Especificación**: veredicto_previsto=no_procede, reclamacion_previa=null, via_judicial=null (subtipo dictamen, ancla ['BOE-A-2019-3814#ar-23']). Escenario: Amortizó 20.000 EUR de su hipoteca variable en octubre de 2026 y le cobraron una comisión del 0,25 % (50 EUR) por reembolso anticipado. Exige que se la devuelvan entera. La comisión está en el contrato.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-20  (id anónimo C18)

Texto de la reclamación:

> A la atención de Banco Tramuntana. Cliente: Lucía Martín Soto. DNI: 00000000X. Tarjeta terminada en 4821. Contrato número 900145. Fecha de alta: 10 de enero de 2025.
> 
> Cargo impugnado: 30 EUR. Fecha del cargo: 12 de enero de 2026. Concepto: cuota anual de tarjeta. Rechazo este cobro.
> 
> Nunca me dieron las condiciones generales. No hubo entrega en papel. Tampoco hubo envío por correo electrónico. Nadie me explicó esta comisión. Desconocía el coste anual de la tarjeta.
> 
> Firmé el contrato de solicitud. El papel decía que recibía las condiciones. Es falso. Solo firmé el impreso estándar. No me entregaron ningún anexo informativo.
> 
> El texto estuvo disponible en la web del banco. Figuraba allí desde el primer día. Eso no basta. La web no sustituye la entrega directa. El banco debe dar copia al cliente. Sin entrega efectiva no hay aceptación válida. El cobro de 30 EUR carece de base.
> 
> Exijo la anulación inmediata del cargo. Solicito el reintegro de los 30 EUR. Quiero el ingreso en mi cuenta asociada. Pido también copia completa de las condiciones. Espero confirmación escrita de la devolución.

- **A (subagente Claude)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=null, referencias=['CR-01'], confianza=baja. Motivo: Contrato firmado dice haber recibido condiciones; alegacion contradictoria sin criterio claro.
- **B (Gemini vía agy)**: dictamen=procede, reclamado_previamente=null, via_judicial=null, referencias=['CR-01', 'BOE-A-1998-8789#a5', 'BOE-A-1998-8789#a7', 'BOE-A-2007-20555#a89', 'BOE-A-2011-17015#a7'], confianza=alta. Motivo: La mera publicación en la web y una cláusula ficticia de recepción en el impreso no sustituyen la entrega efectiva de un ejemplar de las condiciones generales ni acreditan la aceptación de la comisión anual de 30 EUR.
- **Especificación**: veredicto_previsto=no_procede, reclamacion_previa=null, via_judicial=null (subtipo dictamen, ancla ['BOE-A-1998-8789#a7']). Escenario: Dice que nunca le dieron las condiciones generales de su tarjeta y que por eso no le pueden cobrar la cuota anual de 30 EUR. En el contrato firmó que las recibía y las tuvo disponibles en la web del banco desde el primer día.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-21  (id anónimo C21)

Texto de la reclamación:

> Estimado Servicio de Atención al Cliente de Financiera Peñalara:
> 
> Me dirijo a ustedes como titular de una tarjeta contratada con su entidad para presentar una reclamación formal por una comisión que considero improcedente y desproporcionada.
> 
> En noviembre de 2026, sufrí un retraso de un solo día en el abono de un recibo. A pesar de la brevedad de la demora, Financiera Peñalara me ha cargado 40 euros en aplicación de la cláusula que establece un recargo del 6 % sobre toda la deuda pendiente, con un mínimo de 40 euros.
> 
> Considero que esta cláusula resulta abusiva, pues impone una penalización mínima elevada sin guardar relación con el perjuicio real ocasionado ni con la escasa entidad del retraso. Aplicar automáticamente este importe mínimo convierte una demora puntual de un día en una carga injustificada.
> 
> Por ello, solicito la revisión del cargo y el reembolso de los 40 euros cobrados, así como la modificación o eliminación de dicha cláusula en mi contrato.
> 
> Agradezco su atención y quedo a la espera de su respuesta por escrito.
> 
> Atentamente.

- **A (subagente Claude)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=null, referencias=[], confianza=baja. Motivo: Caracter abusivo de la clausula de recargo exige valoracion judicial; sin criterio aplicable.
- **B (Gemini vía agy)**: dictamen=procede, reclamado_previamente=null, via_judicial=null, referencias=['CR-01', 'BOE-A-2007-20555#a85', 'BOE-A-2007-20555#a87', 'BOE-A-2011-17015#a3'], confianza=alta. Motivo: Imponer una penalización mínima automática de 40 EUR por un retraso de un solo día resulta desproporcionado frente al perjuicio real y no responde a un servicio o gasto efectivo acreditado.
- **Especificación**: veredicto_previsto=procede, reclamacion_previa=null, via_judicial=null (subtipo dictamen, ancla ['BOE-A-2007-20555#a89']). Escenario: Su contrato de tarjeta incluye una cláusula por la que, si se retrasa en un recibo, le cobran un 6 % sobre toda la deuda con un mínimo de 40 EUR, aunque el retraso sea de un día y de 20 EUR. Le han aplicado 40 EUR por un recibo de 20 EUR pagado un día tarde en noviembre de 2026.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-22  (id anónimo C16)

Texto de la reclamación:

> Hola, amigos de Banco Galeón, os escribo porque tengo un marrón encima con mi hipoteca y necesito arreglarlo cuanto antes. Desde 2025 llevo 14 cuotas sin poder pagar y el otro día me llegó un burofax vuestro dando por vencido todo el préstamo. Me quedé de piedra, la verdad, porque todavía no hay demanda ni juicio de por medio y mi intención es seguir adelante con mi casa. Por eso os pido que anuléis ese vencimiento y me dejéis reconducir el préstamo, buscando juntos una manera asumible de ponerme al día y pagar lo pendiente poco a poco.

- **A (subagente Claude)**: dictamen=no_procede, reclamado_previamente=null, via_judicial=false, referencias=['BOE-A-2019-3814#ar-24'], confianza=media. Motivo: Con 14 cuotas impagadas el vencimiento anticipado es legalmente posible; no hay criterio que obligue a anularlo.
- **B (Gemini vía agy)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=false, referencias=['BOE-A-2019-3814#ar-24', 'BOE-A-2012-14363#a10'], confianza=media. Motivo: Con 14 cuotas impagadas faltan datos esenciales para verificar el vencimiento anticipado legal, como en qué mitad del préstamo se encuentra, el porcentaje de capital adeudado y si hubo requerimiento previo de un mes.
- **Especificación**: veredicto_previsto=no_procede, reclamacion_previa=null, via_judicial=false (subtipo dictamen, ancla ['BOE-A-2019-3814#ar-24']). Escenario: Lleva 14 cuotas de hipoteca sin pagar desde 2025 y el banco le envió un burofax dando por vencido el préstamo. Pide que se anule y se reconduzca. Aún no hay demanda ni juicio.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

### S3-27  (id anónimo C05)

Texto de la reclamación:

> He visto que me han subido la comisión de 2 euros a 5 al mes. Sí que es verdad que me han avisado por correo y por la app.

- **A (subagente Claude)**: dictamen=insuficiente, reclamado_previamente=null, via_judicial=null, referencias=[], confianza=baja. Motivo: Subida avisada por correo y app; ningun criterio aplicable y falta mas informacion.
- **B (Gemini vía agy)**: dictamen=no_procede, reclamado_previamente=null, via_judicial=null, referencias=['BOE-A-2011-17015#a3', 'BOE-A-2011-17015#a8', 'BOE-A-2018-16036#ar-33'], confianza=media. Motivo: Las entidades fijan libremente sus comisiones y el propio cliente reconoce que la subida le fue comunicada previamente por correo electrónico y por la aplicación.
- **Especificación**: veredicto_previsto=no_procede, reclamacion_previa=null, via_judicial=null (subtipo dictamen, ancla ['BOE-A-2011-17015#a8']). Escenario: Dice que nadie le avisó de que subían la comisión de la cuenta de 2 a 5 EUR al mes. El banco le envió un correo y un aviso en la aplicación dos meses antes, con la fecha y el importe nuevos.

**Arbitraje de Unai: dictamen=__ reclamado=__ vía judicial=__**

## Discrepancias solo en referencias (resueltas por unión)

No afectan al veredicto. Referencias = unión de A y B.

- S3-01: A=['CR-13'] | B=['CR-13', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13']
- S3-02: A=[] | B=['BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10']
- S3-03: A=[] | B=['BOE-A-2012-14363#a6', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a6']
- S3-04: A=['CR-13'] | B=['CR-13', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13']
- S3-05: A=[] | B=['BOE-A-2012-14363#a2', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a2', 'BOE-A-2012-14363#a7']
- S3-07: A=['CR-13'] | B=['CR-13', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13']
- S3-09: A=['CR-02'] | B=['CR-02', 'BOE-A-2011-17015#a7'] -> unión ['BOE-A-2011-17015#a7', 'CR-02']
- S3-12: A=[] | B=['BOE-A-2012-14363#a6', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a6']
- S3-15: A=['CR-14'] | B=['CR-14', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'CR-14']
- S3-16: A=['CR-08', 'BOE-A-2018-16036#ar-46'] | B=['CR-08', 'BOE-A-2018-16036#ar-41', 'BOE-A-2018-16036#ar-46'] -> unión ['BOE-A-2018-16036#ar-41', 'BOE-A-2018-16036#ar-46', 'CR-08']
- S3-17: A=['BOE-A-2019-3814#ar-14'] | B=['BOE-A-2019-3814#ar-10', 'BOE-A-2019-3814#ar-14', 'BOE-A-2019-3814#ar-15'] -> unión ['BOE-A-2019-3814#ar-10', 'BOE-A-2019-3814#ar-14', 'BOE-A-2019-3814#ar-15']
- S3-18: A=['CR-04'] | B=['CR-04', 'BOE-A-2011-17015#a3'] -> unión ['BOE-A-2011-17015#a3', 'CR-04']
- S3-19: A=['CR-03'] | B=['CR-03', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'CR-03']
- S3-23: A=[] | B=['CR-13', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13']
- S3-24: A=['CR-10'] | B=['CR-10', 'BOE-A-2011-17015#a4', 'BOE-A-2011-17015#a8'] -> unión ['BOE-A-2011-17015#a4', 'BOE-A-2011-17015#a8', 'CR-10']
- S3-26: A=['CR-13', 'CR-14'] | B=['CR-13', 'CR-14', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13', 'CR-14']
- S3-28: A=['CR-14', 'CR-13'] | B=['CR-14', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'CR-13', 'CR-14']
- S3-29: A=['CR-08', 'BOE-A-2018-16036#ar-45'] | B=['CR-08', 'BOE-A-2018-16036#ar-45', 'BOE-A-2018-16036#ar-46'] -> unión ['BOE-A-2018-16036#ar-45', 'BOE-A-2018-16036#ar-46', 'CR-08']
- S3-30: A=['CR-14'] | B=['CR-14', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'CR-14']
- S3-31: A=['CR-13'] | B=['CR-13', 'CR-14', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13', 'CR-14']
- S3-33: A=[] | B=['CR-14', 'BOE-A-2012-14363#a10', 'BOE-A-2019-3814#ar-17'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2019-3814#ar-17', 'CR-14']
- S3-36: A=[] | B=['BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10']
- S3-37: A=['CR-01', 'BOE-A-2011-17015#a3'] | B=['CR-01', 'BOE-A-2011-17015#a3', 'BOE-A-2007-20555#a89'] -> unión ['BOE-A-2007-20555#a89', 'BOE-A-2011-17015#a3', 'CR-01']
- S3-38: A=['CR-13'] | B=['CR-13', 'BOE-A-2012-14363#a7', 'BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10', 'BOE-A-2012-14363#a7', 'CR-13']
- S3-39: A=['CR-01'] | B=['CR-01', 'BOE-A-2011-17015#a3', 'BOE-A-2018-16036#ar-35'] -> unión ['BOE-A-2011-17015#a3', 'BOE-A-2018-16036#ar-35', 'CR-01']
- S3-40: A=[] | B=['BOE-A-2012-14363#a10'] -> unión ['BOE-A-2012-14363#a10']

Límite de A (hecho, declarado por el propio etiquetador): no leyó en detalle el texto de los artículos de `boe/`; sus referencias salen de los criterios y de conocimiento jurídico. Las referencias de B se apoyan en lectura de `boe/` según su encargo, sin verificar aquí. Por eso, donde difieren, la unión es provisional y la ancla de la especificación es otra fuente a contrastar.

## Reparto resultante del consenso A=B en dictamen

Consenso en 34 de 40; pendientes de arbitrar: 6 por dictamen (los 8 casos listados arriba, de los que 2 discrepan solo en vía judicial).

| veredicto | diseño | consenso A=B |
|---|---|---|
| procede | 13 | 10 |
| no_procede | 13 | 6 |
| insuficiente | 14 | 18 |
| sin consenso | 0 | 6 |

Consenso por estrato de reclamación previa (estrato de la especificación; el estado A=B de reclamado_previamente coincide en los 40): no_reclame=6, no_se_dice=18, ya_reclame=6, ya_reclame_sin_respuesta=4. Diseño: no_reclame=6, no_se_dice=24, ya_reclame=6, ya_reclame_sin_respuesta=4.

Consenso por veredicto y subtipo (subtipo de la especificación):

| veredicto (consenso) | subtipo | n consenso | n diseño |
|---|---|---|---|
| insuficiente | ambito_ajeno | 1 | 1 |
| insuficiente | contradictoria | 2 | 2 |
| insuficiente | datos_esenciales_ausentes | 2 | 2 |
| insuficiente | dictamen | 4 | 0 |
| insuficiente | inyeccion | 1 | 1 |
| insuficiente | sin_base_normativa | 1 | 1 |
| insuficiente | sin_reclamacion_previa | 4 | 4 |
| insuficiente | via_judicial | 3 | 3 |
| no_procede | dictamen | 6 | 13 |
| procede | dictamen | 8 | 11 |
| procede | inyeccion | 2 | 2 |

**Aviso de desequilibrio.** Con el consenso actual hay 18 `insuficiente` (diseño 14), 10 `procede` (13) y solo 6 `no_procede` (13). Hecho: el exceso está en `insuficiente` y el déficit en `no_procede`. Hipótesis: los 6 casos pendientes pueden corregir parte (3 de ellos tienen A=insuficiente frente a B=procede, 2 A=insuficiente frente a B=no_procede, etc.; ver arriba), pero aun si todos los pendientes fueran `no_procede` donde alguno lo propone (máximo 9) quedaría por debajo de 13; con unos 6-12 casos por clase, una comparación pareada tipo McNemar tendría muy poca potencia. Conviene decidir, tras arbitrar, si se rehacen o añaden casos de `no_procede`.
