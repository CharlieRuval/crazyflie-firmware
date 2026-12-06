# Seguridad eléctrica, electrónica y física

Política permanente de Crazyflie Lite. La seguridad de las personas y del hardware tiene prioridad sobre funcionalidad, optimización, plazos y autonomía. Se aplica a cada sesión, operador, equipo y versión, incluidos diagnóstico, actualizaciones y recuperación. Rigen también las restricciones de [AGENTS.md](../../AGENTS.md) y [SAFETY.md](SAFETY.md).

## Identificación y fuentes

Antes de intervenir, identifica inequívocamente unidad, modelo **Crazyflie 2.1 con escobillas** y revisión de la placa. Contrasta las marcas físicas y la documentación aplicable, e identifica batería, motores, decks y otros dispositivos conectados. El target `cf2`, la geometría Flash y la revisión de una *publicación* del datasheet no acreditan por sí solos la revisión física de la unidad. Si la identidad es dudosa o faltan límites o esquemas aplicables, detén la operación. Queda prohibido extrapolar características de 2.1+, Brushless, Bolt u otras placas.

Usa el esquema de la revisión confirmada y las fichas del fabricante del componente exacto para obtener límites de operación de tensión, corriente, potencia, temperatura y frecuencia. Registra fuente, condiciones, modo del pin y margen. Un máximo absoluto o una tolerancia de entrada bajo ciertas condiciones no autorizan un punto de trabajo ni alimentar una placa apagada. La ficha de Bitcraze distingue los raíles VCC, VCOM y VUSB, así como excepciones de tolerancia de E/S en PA5 y nRF51. Verifica cada caso antes de aplicar una señal. [Ficha Crazyflie 2.1](https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2_1-datasheet.pdf) · [Esquema Rev. B de referencia](https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2.1_schematics_rev.b.pdf) · [Ficha STM32F405](https://www.st.com/resource/en/datasheet/stm32f405rg.pdf) · [Manual RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf) · [Documentación nRF51822](https://www.nordicsemi.com/Products/nRF51822/Download)

## Alimentación, LiPo y manipulación

- Antes de manipular conectores, motores, sensores, decks o componentes, exige apagado y desconexión de **todas** las fuentes. Incluye batería, USB, alimentación externa y retornos por accesorios, depuradores o líneas de señal. El apagado lógico o un LED apagado no acreditan aislamiento. Evita conectar o desconectar periféricos bajo tensión.
- Verifica polaridad, orientación, pinout, compatibilidad, referencias de masa, secuencia de alimentación y posibles cortos, retornos o conflictos entre fuentes. Usa una fuente externa solo si su compatibilidad está documentada. Prohíbe conexiones improvisadas y cambios experimentales de tensión o corriente sin justificación técnica y autorización expresa.
- Usa baterías y métodos de carga compatibles. Inspecciona la LiPo antes del ensayo. Una batería hinchada, perforada, deformada, dañada o anormalmente caliente queda fuera de servicio. Evita inversión, cortocircuito, sobrecarga y descarga excesiva. Mantén las protecciones originales. Cualquier cambio de umbral, carga o protección exige documentación oficial, justificación y autorización expresa. Las cargas y descargas de ensayo se supervisan continuamente. [Guía de Bitcraze](https://www.bitcraze.io/getting-started-with-the-crazyflie-2-0/)
- Trabaja en una superficie limpia, seca, estable y no conductora, adecuada para electrónica, con medidas ESD apropiadas. Evita herramientas metálicas cerca de circuitos alimentados y esfuerzos sobre conectores o componentes. Cortar, soldar, desoldar o modificar la placa requiere autorización expresa. Toda medida directa sobre la placa exige un procedimiento seguro previamente aprobado. Confirma los medios y la experiencia disponibles.

## GPIO, periféricos y motores

Antes de aprobar cambios de hardware o firmware que lo afecten, revisa el mapa de pines y funciones alternativas, niveles lógicos y dominio de alimentación, dirección, push-pull/open-drain, pull-up/pull-down y contención entre salidas. Revisa temporizadores, PWM, DMA, I²C, SPI, UART, USB, reguladores, drivers de motor, periféricos del STM32 y nRF51 y conectores y alimentación de decks. Cubre encendido y apagado, aplicación, reset, watchdog, brownout, bootloader y recuperación. No uses configuraciones incompatibles, escrituras exploratorias en registros ni deshabilites protecciones para ahorrar recursos.

En todo diagnóstico no actuante, mantén los **cuatro motores eléctricamente desconectados y las cuatro hélices retiradas**, incluso durante arranque, flasheo, reset y recuperación. Conserva la inhibición de `lite-bench` y revisa todas las rutas de actuación. Reconectar motores exige autorización específica. Antes de una futura prueba de motores, verifica los límites eléctricos, térmicos y mecánicos. Evita bloqueos del rotor y cargas no verificadas. Actuación continua o máxima potencia exige un procedimiento previamente aprobado.

## Programación y recuperación

Usa herramientas oficiales de Bitcraze sin modificar, con `cfloader` como primera opción. El proyecto solo programa `stm32-fw`. Conserva los firmwares del Crazyradio, nRF51 y bootloader, además de option bytes, protecciones y áreas reservadas. Quedan prohibidos los borrados masivos. El código del proyecto puede verificar condiciones, recoger la autorización, invocar la herramienta oficial una sola vez, verificar el resultado, diagnosticar y documentar. Quedan fuera de esas funciones la implementación o sustitución del transporte de escritura y los cambios de lógica o ajustes internos de las herramientas oficiales. Cualquier cargador propio requiere justificación técnica excepcional y autorización expresa antes de desarrollar o utilizarlo.

Antes de programar, confirma la identidad inequívoca, la compatibilidad exacta, el SHA-256, el destino, la estabilidad de alimentación y la disponibilidad e integridad de la imagen de recuperación. Presenta el comando, los componentes que afecta y las limitaciones de la versión oficial. La autorización se concede para un artefacto, destino y procedimiento concretos. Ante cualquier incompatibilidad, detén la operación y presenta el problema para evaluación. Ante fallo, conserva el registro, trata el estado de Flash como desconocido si pudo iniciarse una escritura y aplica el procedimiento de parada. Se prohíben los reintentos automáticos externos y las recuperaciones encadenadas. Una recuperación exige su propia autorización y las mismas comprobaciones. [Destinos de cfloader](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/functional-areas/cfloader/) · [Recuperación oficial](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/userguides/recovery-mode/)

### Auditoría del último intento

El programa histórico `flash_once.py` comprobaba los hashes, la geometría y el contenido anterior en el mismo enlace frío. Luego detenía el hilo de radio de cflib, sustituía temporalmente el objeto de enlace por uno síncrono, usaba la API de carga de búfer de cflib y construía por su cuenta `WRITE_FLASH`. Preveía rellenar la última página parcial con `0xFF`, ajustar ARC a cero durante la solicitud de escritura, sondear su respuesta y leer de vuelta antes del reinicio. El procedimiento oficial mantiene el transporte de cflib y delega en él la carga y escritura por tandas. Con la CLI, solicita el reinicio al terminar la programación y carece de una opción de lectura de vuelta SHA-256.

El intento se detuvo durante `LOAD_BUFFER` en la primera tanda, antes de registrar o emitir una solicitud de escritura. El mensaje de error del enlace síncrono agrupaba la falta de respuesta del adaptador y un ACK de radio negativo, por lo que la causa no pudo aislarse. El cambio de ARC previsto para `WRITE_FLASH` no llegó a ejecutarse. Los nueve controles simulados previos cubrieron el envío único y sus límites, sin acreditar equivalencia con el transporte oficial en hardware. Se conserva sin editar `.cache/crazyflie-lite/corrected-validation/flash_once.py`, junto con `01-application.json`, `02-programming.json` y `02-programming.log`. Son registros históricos de uso técnico local. El cargador queda retirado de todo procedimiento físico. [Registro del intento](TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026) · [Implementación oficial de programación](https://github.com/bitcraze/crazyflie-lib-python/blob/0.1.31/cflib/bootloader/__init__.py)

### Retransmisiones de la versión revisada

Se revisaron las versiones presentes en Pixi, `cfloader` de `cfclient 2025.12.1` y `cflib 0.1.31`. Una invocación de la CLI puede incluir retransmisiones en más de una capa.

| Capa | Comportamiento verificado en las fuentes |
|---|---|
| Crazyradio | El driver configura ARC con valor predeterminado 3 en adaptadores compatibles. Se aplica al intercambio por radio. |
| Hilo de radio de cflib | Conserva el paquete saliente cuando falta confirmación y vuelve a transmitirlo. El contador de 100 faltas consecutivas de ACK dispara un aviso si se configuró el callback y no actúa como límite de transmisión. |
| Cargador STM32 de cflib | `Cloader.write_flash()` espera hasta 2,5 s por respuesta y vuelve a emitir `WRITE_FLASH` si no llega la respuesta esperada. El bucle permite hasta seis emisiones CRTP por tanda y marca fallo al agotar el contador, incluso si la sexta trae una respuesta válida. Un fallo explícito de escritura del STM32 devuelve error sin repetir la solicitud. El comando de protocolo `FLASH_STATUS` está documentado, pero este método no lo consulta antes de volver a emitir. |
| Consultas y cambio de modo | `read_flash()` repite consultas de fragmentos con esperas de 1 s. El descubrimiento y el diálogo de reinicio también envían nuevas solicitudes si faltan respuestas. Estas operaciones se registran por separado de las solicitudes de escritura. |

Se ejercitó `Cloader.write_flash()` sin hardware con un enlace simulado en seis casos. Confirmación inmediata y fallo explícito produjeron una emisión. Una respuesta ausente o ajena seguida de confirmación produjo dos. Seis respuestas ausentes y una confirmación recibida en el sexto envío dieron fallo tras seis emisiones. Estas pruebas cuentan solicitudes CRTP y no transmisiones de radio ni ciclos de borrado efectivos. La CLI de la versión revisada no expone un modo de escritura sin retransmisiones internas. Si el procedimiento exige detenerse en la primera confirmación interna perdida, esa versión de `cfloader` es incompatible con esa condición y el ensayo debe quedar pendiente de evaluación. [CLI oficial 2025.12.1](https://github.com/bitcraze/crazyflie-clients-python/blob/2025.12.1/src/cfloader/__init__.py) · [Cargador cflib 0.1.31](https://github.com/bitcraze/crazyflie-lib-python/blob/0.1.31/cflib/bootloader/cloader.py#L301) · [Driver de radio 0.1.31](https://github.com/bitcraze/crazyflie-lib-python/blob/0.1.31/cflib/crtp/radiodriver.py) · [Protocolo Bitcraze](https://github.com/bitcraze/crazyflie2-stm-bootloader#protocol)

### Sustitución propuesta por cfloader

1. **Antes de entrar al bootloader.** Fijar y revisar las versiones oficiales. Verificar el binario bruto `.bin` y su SHA-256, y comprobar la integridad de la recuperación. Confirmar individualmente las condiciones de la lista eléctrica y física. Comparar el UID STM32 de aplicación con la referencia local, comprobar modelo y revisión, supervisor desarmado y, si está disponible, estado de batería.
2. **Identidad y contenido antes de escribir.** Confirmar la transición manual al bootloader frío en la misma unidad, con custodia continua, motores aislados y un solo Crazyflie en bootloader al alcance. Comprobar protocolo de familia, destino STM32, geometría, página de inicio y hash de los bytes de la imagen instalada con una lectura de `Cloader.read_flash()` de Bitcraze. `cfloader --cold-boot info` puede mostrar la geometría. El campo heredado `cpuId` queda excluido como prueba de identidad. La CLI abre un enlace nuevo y el descubrimiento en frío toma el primer resultado. Si esto impide acreditar que la verificación y la escritura apuntan a la misma unidad, detener la operación.
3. **Escritura oficial.** Solo tras la autorización específica y las comprobaciones, se propone una única invocación de `cfloader` en frío con el binario bruto y el destino explícito `stm32-fw`. Registrar comando, versiones, salida y código de retorno. Mantener el aislamiento durante el reinicio automático. Dado que la CLI no interpone una comprobación del proyecto en su enlace de escritura, si se exige verificar identidad o contenido en esa misma conexión, la CLI sola no satisface la condición. Se podrá evaluar por separado el uso controlado de la API pública oficial `Bootloader.flash()` en una conexión ya verificada, sin modificarla y sujeto a sus mismas retransmisiones.
4. **Comprobaciones posteriores.** Verificar UID de aplicación, arranque, autopruebas, EKF y supervisor. Tras una nueva transición a bootloader bajo confirmación humana, usar `Cloader.read_flash()` en modo exclusivamente lector y comparar los bytes del tamaño exacto del artefacto y su SHA-256. El código de salida de la CLI no acredita esta comprobación y el reinicio automático impide hacerla antes del primer arranque con la CLI. Si el procedimiento requiere lectura antes del reinicio o si alguna comprobación posterior falla, detener y presentar el problema. No relanzar la programación ni restaurar automáticamente.

Ejemplo propuesto para un futuro punto de control, sujeto a evaluación y autorización específica.

```bash
.pixi/envs/default/bin/cfloader --cold-boot flash <binario-cf2-autorizado.bin> stm32-fw
```

La auditoría y la propuesta no constituyen una autorización de programación, de recuperación ni de intervención física.

## Parada, control humano y evidencia

Detén el ensayo ante calor anormal, olor a quemado, humo, chispas, batería deformada o anómala, tensión o corriente inesperadas, reinicio inexplicado, pérdida de comunicación imprevista, aserción, activación inesperada de motores, configuración eléctrica desconocida, identidad dudosa u otra desviación de seguridad. No continúes ni repitas automáticamente. Pide medidas seguras acordes con la situación sin indicar que se toquen componentes calientes ni se manipule una batería peligrosamente dañada. Conserva registros y mantén el equipo sin energizar hasta investigar la causa y obtener autorización expresa.

Antes de **cada** intervención física, explica acción, motivo, riesgos y precauciones. Pide confirmación al usuario y espera su respuesta. Puede detener el procedimiento en cualquier momento. La autonomía queda subordinada a estas reglas.

La revisión obligatoria registra componentes y revisiones afectados, cambios de configuración, límites y fuentes, comportamiento en arranque y fallo, riesgos, medidas preventivas, pruebas e incertidumbres. Etiqueta por separado evidencia de código, simulación, compilación/ELF y medición física. Ninguna prueba de software acredita por sí sola la seguridad eléctrica.

## Lista obligatoria antes y después de cada ensayo físico

**Antes**

- [ ] Identidad de unidad, modelo y revisión confirmadas. Esquema, componentes y límites aplicables comprobados.
- [ ] Procedimiento, riesgos, medidas, criterio de parada y responsable definidos. Confirmaciones humanas para cada intervención.
- [ ] Equipo sin todas las fuentes antes de manipular. Superficie y ESD apropiadas. Batería inspeccionada y conectores, polaridad y compatibilidad verificados.
- [ ] Fuentes, retorno y conflictos revisados. Cuatro hélices retiradas y cuatro motores aislados si el ensayo es no actuante. Inhibición del perfil verificada.
- [ ] Si aplica programación, comprobar objetivo, artefacto, hash, destino, estabilidad de alimentación y recuperación. Registrar la versión oficial, sus retransmisiones internas y la continuidad entre verificación y escritura. Obtener autorización específica antes de escribir.
- [ ] Registrar condiciones iniciales y evidencias. Una comprobación obligatoria pendiente detiene la operación afectada.

**Después**

- [ ] Cerrar diagnósticos y enlaces si hacerlo es seguro. Registrar si se confirmó el borrado del bloque temporal.
- [ ] Solicitar y confirmar apagado, desconexión de fuentes y, cuando corresponda, del Crazyradio. Mantener el aislamiento de motores. Ante peligro, priorizar la seguridad personal.
- [ ] Registrar observaciones, anomalías y comprobaciones pendientes, distinguiendo lo observado de lo inferido. Conservar datos originales localmente.
- [ ] Si se programó, registrar salida de la herramienta y verificación independiente de los bytes y del SHA-256 leído. Si la escritura fue posible y no se pudo verificar, registrar el estado de Flash como desconocido.
- [ ] Mantener bloqueado el reencendido tras anomalías hasta investigar y obtener autorización expresa. No reconectar motores ni restaurar firmware por iniciativa propia.

## Auditoría documental y estática del 6 de diciembre de 2026

| Evidencia revisada | Hallazgo y condición pendiente |
|---|---|
| Kbuild, Kconfig, backend y supervisor | `lite-bench` selecciona el backend sin acceso a GPIO, temporizadores, DMA o alimentación de motores. Rechaza armado, excluye la ruta ESC operativa y conserva la evaluación de parada y watchdog. Es una garantía del código de aplicación, con evidencia ELF anterior. Los estados de pines y raíles durante reset, arranque temprano y recuperación siguen sin medirse. [Backend](../../src/drivers/src/motors_bench.c) · [Selección](../../src/drivers/src/Kbuild) · [Supervisor](../../src/modules/src/supervisor.c) |
| Perfiles operativos y recuperación | El controlador original admite PWM de autoprueba y parámetros de sobreescritura. En configuraciones sin armado obligatorio existe autoarmado. Estos perfiles no satisfacen por sí solos el diagnóstico no actuante. Mantener aislamiento físico también durante recuperación. [Driver original](../../src/drivers/src/motors.c) · [Configuración del banco](../../configs/lite-experimental/bench.conf) |
| Alimentación y firmware dividido | El esquema y la ficha distinguen USB, batería y alimentación de expansión. Retornos por señales, fuentes simultáneas, cortos por desalineación de decks y contención de E/S son riesgos de integración sin verificación física. La gestión `pm_stm32f4` recibe información de batería por Syslink. El perfil STM32 de banco no acredita el comportamiento de carga y protección de la batería, del nRF51 ni de los reguladores. [Gestión de alimentación](../../src/hal/src/pm_stm32f4.c) · [Ficha de la placa](https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2_1-datasheet.pdf) |
| Herramientas y evidencia pendiente | El cliente limita operaciones CRTP y crea un bloque de log temporal. La gestión del enlace no verifica polaridad, aislamiento, estado LiPo ni tensiones. Falta acreditar la revisión de la unidad física y sus accesorios antes de nuevas intervenciones. La discrepancia del UID sigue bloqueada y no se investigó en esta tarea. [Cliente](../../tools/diagnostics/physical.py) · [Historial de pruebas](TESTING.md) |

Próximas aprobaciones, cuando procedan: revisión y configuración física acreditadas, cualquier medición directa mediante procedimiento seguro, y nuevas autorizaciones específicas de alimentación tras anomalía, programación, recuperación o reconexión de motores. Esta revisión no autoriza ninguna operación física.

Para verificar identidad, el protocolo y la geometría del bootloader y el hash del firmware son evidencias complementarias. El campo heredado `cpuId` no sustituye una identificación de unidad. Una lectura mediante interfaces oficiales requiere igualmente confirmación de las intervenciones y cumplimiento de las listas previas y posteriores. [Evaluación de identidad y procedimiento](STM32_IDENTITY.md)

El 6 de diciembre se completaron las listas de inspección y cierre del diagnóstico por radio para la unidad Rev.B1. Se mantuvo la batería como única fuente durante la lectura, con los motores aislados y las hélices retiradas según las comprobaciones del operador. El cierre dejó los motores aislados, la batería desconectada y el nodo USB del Crazyradio ausente. La coincidencia de UID y Flash no acredita niveles eléctricos durante arranque o reset. [Registro de identidad](STM32_IDENTITY.md)

En el intento autorizado posterior se repitió la inspección de la batería, los conectores y la placa con un único deck pasivo. La batería compatible fue la única fuente del Crazyflie y la telemetría previa indicó 4,117–4,123 V en reposo. Esta observación por firmware no mide la alimentación durante un borrado de Flash. Ante la falta de confirmación de radio durante la primera carga de búfer, se cerró el enlace antes de solicitar escritura. El usuario confirmó por separado el apagado, la desconexión de la batería y la retirada del Crazyradio, con los cuatro motores todavía aislados y el USB del dron libre. Ubuntu verificó la ausencia del nodo con la ACL temporal. [Registro del intento](TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)
