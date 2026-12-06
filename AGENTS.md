# Instrucciones del proyecto Crazyflie Lite

## Contexto

- El objetivo es desarrollar una versión Lite del firmware de Crazyflie a partir del firmware oficial de Bitcraze.
- El usuario está aprendiendo a utilizar Codex.
- El desarrollo se realiza desde una máquina virtual Ubuntu dedicada al proyecto.
- Se utiliza VS Code y Codex Local.
- Explica en español las acciones importantes y sus motivos.

## Permisos

- Puedes leer, crear, editar y mover archivos dentro del repositorio.
- Puedes ejecutar comandos en la terminal dentro de los permisos establecidos.
- Solicita autorización antes de modificar archivos externos al repositorio, instalar dependencias del sistema, utilizar sudo o ampliar permisos.
- No modifiques tu propia configuración de seguridad.
- No utilices herramientas alternativas para eludir restricciones.
- No expongas credenciales.
- Solicita autorización antes de realizar operaciones destructivas.

## Git y GitHub

- Trabaja exclusivamente sobre la rama `lite`.
- Conserva la rama `master` sin modificaciones.
- Gestiona autónomamente las operaciones habituales de Git autorizadas.
- Realiza commits descriptivos después de validar cambios funcionales.
- Publica los cambios validados y documentados en la rama `lite` del fork mediante las operaciones autorizadas.
- No realices force push, eliminaciones de ramas ni operaciones destructivas sin autorización.
- No modifiques innecesariamente los submódulos.

## Automatización

- Ejecuta autónomamente todas las tareas que estén dentro de los permisos concedidos.
- Automatiza la compilación, las pruebas y la documentación.
- Investiga y corrige los errores encontrados.
- No declares una tarea completada si no se ha podido validar.
- Diferencia los resultados verificados de las suposiciones.
- Evita solicitar al usuario acciones que puedas ejecutar autónomamente.

## Investigación

- Utiliza la búsqueda web cuando sea necesario.
- Prioriza la documentación oficial de Bitcraze.
- Consulta foros, GitHub y otras fuentes técnicas relevantes.
- Revisa el código externo antes de utilizarlo.
- Documenta las fuentes relevantes.
- No compartas información privada con servicios externos.

## Optimización de recursos

- Minimiza el tamaño del binario, el uso de Flash, RAM principal y CCM y la carga de CPU. Reduce la complejidad eliminando tareas, módulos y dependencias que se demuestren innecesarios.
- Usa como objetivos orientativos respecto a la referencia original una reducción del 20 % del binario y del 40 % tanto de RAM principal como de CCM. Verifica su viabilidad con mediciones.
- Conserva la estabilidad, la precisión del control y la seguridad. Valida cada cambio con compilaciones comparables y pruebas de regresión.
- Distingue mediciones verificadas de estimaciones. Mide márgenes y picos en cargas representativas antes de dimensionar pilas, heap, buffers o colas.

## Pruebas

- El firmware deberá disponer de un script de pruebas automatizadas llamado `test_firmware.py` en la raíz del repositorio.
- Cada nueva funcionalidad deberá validarse mediante las pruebas correspondientes.
- Distingue entre pruebas de software y pruebas sobre hardware real.
- Establece una referencia del comportamiento original antes de modificar el firmware.

## Hardware y seguridad

- Cuando necesites una acción física sobre el Crazyflie, solicita al usuario que la realice y detén la ejecución hasta recibir confirmación.
- No asumas el estado de conexión o alimentación del dron.
- Solicita autorización antes de flashear el firmware o activar los motores.
- Prioriza las pruebas sin hélices y sin vuelo.
- No desactives protecciones de seguridad sin autorización expresa.

### Política eléctrica y física obligatoria

- La protección de personas y hardware prevalece sobre la autonomía, funcionalidad, plazos y optimización. Aplica [HARDWARE_SAFETY.md](docs/lite/HARDWARE_SAFETY.md) en todas las sesiones, equipos y versiones, junto con las restricciones existentes.
- Identifica unidad, modelo Crazyflie 2.1 con escobillas y revisión física. Usa el esquema oficial aplicable y fichas de fabricante. No extrapoles límites de otros modelos ni inventes límites. Si faltan datos o la identidad es dudosa, detente.
- Antes de manipular hardware, verifica ausencia de batería, USB, fuentes externas y retornos. Revisa polaridad, orientación, compatibilidad y conflictos de alimentación. Prohíbe conexiones improvisadas y manipulación bajo tensión.
- Usa LiPo y carga compatibles, inspecciona la batería y supervisa ensayos de carga o descarga. Conserva protecciones. Toda modificación de carga, umbrales o tensión/corriente requiere fundamento y autorización expresa.
- Revisa GPIO, niveles, multiplexación, pull-ups, pull-downs, PWM, DMA, buses, reguladores, drivers y decks durante arranque y fallo. Documenta límites y evidencia de revisión antes de aprobar cambios con impacto en hardware. Una prueba de software no garantiza seguridad eléctrica.
- Mantén los cuatro motores aislados y las cuatro hélices retiradas durante pruebas no actuantes, programación y recuperación del banco. Conserva la inhibición de `lite-bench`. La reconexión, las pruebas actuantes y las modificaciones físicas requieren la autorización específica que corresponda.
- Para cada artefacto de flasheo verifica objetivo, compatibilidad, SHA-256, alimentación, recuperación y destino. Exige autorización expresa nueva. Limita la programación del proyecto a `stm32-fw`. Prohíbe borrados masivos y cambios de áreas reservadas.
- Aplica medidas ESD y manipulación segura. No fuerces conectores. No pidas mediciones directas ni modificaciones físicas sin procedimiento seguro y autorización aplicable. Confirma los medios y experiencia del usuario.
- Explica acción, motivo, riesgos y precauciones antes de cada intervención física. Solicita confirmación y espera. Ante anomalía o petición de parada, detén el ensayo. No reenergices tras una anomalía hasta investigar y obtener autorización expresa.
- Completa y registra la lista obligatoria previa y posterior de la política. Diferencia auditoría de código, pruebas simuladas, compilación y mediciones.

### Herramientas de programación

- Usa las herramientas oficiales de Bitcraze para programar y recuperar el Crazyflie. Prioriza `cfloader` sin modificaciones. Un cargador propio solo puede desarrollarse o utilizarse con justificación técnica excepcional y autorización expresa del usuario.
- Limita las herramientas propias a comprobaciones previas, gestión de autorizaciones, ejecución controlada de herramientas oficiales, comprobaciones posteriores, diagnóstico y documentación. Usa las interfaces oficiales sin cambiar la lógica de `cfloader`, `cflib` ni del bootloader. Conserva el firmware del Crazyradio, nRF51 y bootloader. Aplica la mínima modificación de componentes oficiales.
- Documenta las retransmisiones internas de la versión oficial que se vaya a usar. Ejecuta una sola invocación por autorización. No añadas reintentos automáticos externos ni recuperaciones encadenadas. Si una limitación oficial impide cumplir una comprobación o regla de seguridad, detente y presenta el problema para evaluación.
- Conserva el cargador personalizado del último intento y sus registros como evidencia histórica local. Su ejecución sobre hardware queda prohibida. Aplica el [procedimiento y la auditoría](docs/lite/HARDWARE_SAFETY.md#programación-y-recuperación).

## Documentación y continuidad

- Actualiza `PROJECT_STATUS.md` al finalizar cada tarea relevante.
- Registra los cambios en `CHANGELOG_LITE.md`.
- Registra las decisiones técnicas y sus justificaciones en `DECISIONS.md`.
- Documenta cada nueva funcionalidad en el repositorio.
- Al iniciar una nueva sesión, lee estos archivos para recuperar el contexto.
- Registra las tareas pendientes, los bloqueos y los resultados de las pruebas.
- No almacenes conversaciones completas ni credenciales en Git.
