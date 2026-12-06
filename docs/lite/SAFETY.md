# Requisitos de seguridad

El supervisor del firmware conserva la autoridad final de armado, desarmado, parada de emergencia e inhibición de motores. Python puede solicitar transiciones. El firmware valida cada solicitud y decide la salida incluso si el host se bloquea.

## Política de seguridad

| Suceso | Requisito verificable |
|---|---|
| Inicio, reinicio o reconexión | Sin autoridad sobre motores hasta una nueva selección válida y armado explícito. Invalidar consignas y secuencias de la sesión previa. |
| Pérdida o atraso de consignas | Medir en el firmware la edad de la última consigna aceptada del modo activo. Los mensajes de posición, telemetría y comandos rechazados no renuevan ese temporizador. Inhibir según un plazo acotado y registrar la causa. Para modos 2 y 3 se propone retirar autoridad y solicitar parada segura, sin retener el empuje anterior. En modo 1 se evaluará la reacción original supervisada si la estimación sigue sana y hay una política validada. En caso de incertidumbre aplicar la política de inhibición aprobada. |
| Paquete inválido | Rechazar longitud, versión, modo, sesión, secuencia y valores fuera de límite o no finitos. Rechazar el vector completo al fallar un campo. Registrar contadores acotados, sin refrescar el watchdog. |
| Posición antigua, inválida o incoherente | Controlar por separado edad de llegada, captura y calidad de la estimación. Rechazar saltos incompatibles con la envolvente acordada. Una recepción o un duplicado no prueban frescura de captura. En modo 1, degradar o inhibir cuando el estado deje de ser fiable. En modos 2 y 3, notificar posición inválida y aplicar la política de riesgo de la sesión, sin impedir la recepción de observaciones futuras. Un fallo de IMU o supervisor tiene prioridad en todos los modos. |
| Cambio de modo | **Decisión aprobada:** solo se permite la transición con el dron desarmado. Invalidar la consigna previa y restablecer integradores, referencias y estado temporal antes de aceptar comandos del modo nuevo. Exigir confirmación, primera consigna válida y nuevo armado. Rechazar cambios armados y nunca interpretar un paquete de un modo como otro. |
| Parada de emergencia o desarmado | Prioridad sobre cualquier comando, incluso si sigue llegando con secuencia válida. La parada debe alcanzar el driver y descartar salidas pendientes. La recuperación será explícita, conforme a la máquina de estados original. |

## Condiciones del modo 3

El mando independiente prescinde de la estabilización automática y una diferencia entre motores puede generar giros o inclinaciones de inmediato. Reservarlo a sesiones autorizadas y a una envolvente aprobada. Validar en un simulador la actualización simultánea de los cuatro motores, el mapa M1–M4, la saturación, el significado del cero y la precedencia de la parada. Revisar tanto el control normal como las sobreescrituras de diagnóstico y comandos heredados. La puesta en marcha futura requiere separar pruebas sin hélices de cualquier vuelo y obtener autorización expresa para cada fase con hardware.

## Protecciones originales y brechas

- [`supervisor.c`](../../src/modules/src/supervisor.c) contiene umbrales de aviso de consigna a 500 ms y de apagado a 2.000 ms. Existe además watchdog de parada de emergencia de 1.000 ms una vez utilizado. Son valores observados del firmware original. Los plazos de Lite deben derivarse del periodo de envío, jitter, tiempo de detección y tiempo de actuación medidos por modo.
- [`supervisor_state_machine.c`](../../src/modules/src/supervisor_state_machine.c) contiene transiciones por giro, fallos y timeouts. [`stabilizer.c`](../../src/modules/src/stabilizer.c) solo llama al control de motores bajo `supervisorAreMotorsAllowedToRun()` y usa `motorsStop()` en la rama de inhibición. Algunos estados originales permiten que el driver funcione durante secuencias de armado. El permiso de aceptar actuación externa requiere además el estado y la sesión de Lite.
- [`motors.c`](../../src/drivers/src/motors.c) aplica sobreescrituras dentro de `motorsSetRatio()`. La prueba de parada debe verificar el valor efectivamente entregado al driver con sobreescrituras y mínimos presentes, además del valor anterior al driver.
- Confirmar la política de armado automático del perfil original. Lite propone armado explícito para las sesiones experimentales y preservar todas las protecciones existentes.

## Pruebas de aceptación

Inyectar ráfagas, pérdida total de radio, reloj desfasado, timestamps futuros, duplicados, reinicio, sesión anterior y cambio de modo concurrente con parada. Medir desde el último mensaje válido hasta la salida inhibida. Verificar de forma determinista prioridad de parada, límites y ausencia de reanudación espontánea. Documentar la respuesta propuesta ante pérdida en vuelo, sus riesgos y los plazos aprobados antes de planificar ensayos físicos.

## Regresión pendiente en el driver original

`motorsStop()` llama a `motorsSetRatio()` con la relación de parada de cada motor. `motorsSetRatio()` puede reemplazar esa relación cuando `motorPowerSet.enable` es 1 (por canal), 2 (M1 en todos los canales) o 3 (M1 con compensación de batería). Revisar además rutas como [MSP](../../src/modules/src/msp.c), que escribe esa habilitación. La prioridad de parada que ya prueba el modelo Python cubre el contrato, mientras que esta interacción se debe validar en C.

- Instrumentar la última escritura al backend con un driver simulado. Para `enable=0, 1, 2, 3`, cargar valores anteriores no nulos, provocar desarmado, parada de emergencia e inhibición por watchdog y verificar, en los cuatro canales, la relación devuelta por `powerDistributionStopRatio()`.
- Repetir con orden encolada y cambios de parámetros antes y durante el ciclo de inhibición. Comprobar que la compensación de batería, el mínimo de motor y la conservación de valores de diagnóstico no sustituyen la parada.
- Comprobar que el permiso se pierde al salir de la sesión y que ninguna referencia anterior reaparece al rearmar. Verificar por separado las salidas de diagnóstico autorizadas y los perfiles que las excluyan. El caso de Crazyflie 2.1 debe pasar antes de habilitar una ruta real.

## Hallazgos históricos en código C original

El banco de anfitrión compila los fuentes originales de supervisor CRTP, supervisor, máquina de estados, distribución de potencia y driver de motores. Sustituye el reloj y el envío CRTP y registra el valor de comparación PWM en una función de temporizador simulada. Las siguientes observaciones corresponden al perfil `cf2` con motores brushed y estados iniciales controlados. La ejecución no reproduce la planificación del RTOS, el enlace físico ni la etapa de potencia.

| Comprobación | Resultado | Corrección propuesta para revisión |
|---|---|---|
| Parada sobre una orden fresca en `Flying` | La máquina de estados retira permiso, limpia el armado y sustituye la orden por una consigna sin empuje. Un nuevo armado se rechaza en ese estado. | Conservar el comportamiento y repetir la regresión al modificar las rutas de salida. |
| Parada sobre una orden fresca en `Landed` | En el ciclo evaluado se conserva el permiso de motores y el empuje pendiente. Las transiciones de ese estado carecen de prioridad explícita de parada por emergencia. | Dar prioridad a la emergencia en todos los estados que permiten motores. Aplicar además una inhibición de salida que no dependa de la transición de estado. Probar concurrencia entre emergencia, desarmado y nueva orden. |
| `motorsStop()` con y sin `motorPowerSet` | Los cuatro canales escriben un valor de comparación de cero sin sobreescritura. Para cada valor de habilitación 1, 2 y 3, los cuatro canales escriben salidas distintas de cero durante la llamada de parada. Se observó el valor en el callback final de PWM. | Hacer que la salida de parada use una escritura final que no atraviese las sobreescrituras de diagnóstico ni el mínimo activo. Aplicar la puerta de inhibición a todas las rutas de salida y evaluar la sincronización con cualquier escritura concurrente. Mantener el significado de `powerDistributionStopRatio()` por backend. |
| Armado con mensaje vacío, incompleto y heredado | El vacío se rechaza. Si falta el argumento, el handler lee el siguiente byte de almacenamiento del objeto de recepción y puede activar el estado de armado cuando ya pasan las comprobaciones previas. En el banco se preparó ese almacenamiento de forma controlada. Los valores no nulos con longitud completa arman, según el protocolo original. | Validar longitud presente antes de leer el argumento, con una política de tolerancia al tamaño acordada. Si Lite ofrece solo cero y uno, hacerlo en la interfaz versionada. Verificar que entradas rechazadas no se entreguen al supervisor ni renueven autoridad. |
| Watchdog de emergencia y rollover | Se cumple el plazo normal de 1.000 ms. Una notificación con tick cero no activa el watchdog. Al notificar cerca del desbordamiento, la comparación de fecha límite puede declarar expiración prematura antes del wrap. | Separar flag de activación y último tick, calcular antigüedad por resta modular sin signo y probar los bordes de cero, deadline y rollover. |

El banco inicial registró estas regresiones como fallos del firmware original. La sección de correcciones indica su estado actual en Lite. Los ensayos de paquetes inválidos cubren el handler de armado y casos del modelo de contrato. Queda por probar el resto de decoders de consigna y localización en C. El decoder XYZ de esa revisión leía los campos antes de comprobar tamaño o finitud. Algunos decoders de consigna comprueban tamaño mediante `ASSERT`, cuyo efecto es distinto de rechazar el mensaje sin modificar el estado.

## Presupuesto temporal y aceptación propuesta

- **Firmware original.** El tick del RTOS es de 1 ms. `supervisorUpdate()` evalúa a 25 Hz, nominalmente cada 40 ms. Para una consigna antigua, el aviso se activa con edad estrictamente mayor de 500 ms y el timeout de Commander con edad mayor de 2.000 ms. En `Flying`, el aviso nivela roll y pitch y conserva control vertical. El timeout entra en el camino de excepción. Se verificaron ambos bordes en C. La recepción de una parada urgente establece un flag, que debe evaluarse en el supervisor. En los estados con cobertura, el periodo de 40 ms más la latencia de procesamiento y actuación explica el retardo esperado tras la recepción. Los fallos de estado y driver observados entonces impedían generalizar ese límite al firmware original.
- **Watchdog de emergencia.** En tiempos ordinarios el comparador vence al alcanzar 1.000 ms desde el último keepalive, con reevaluación en el siguiente ciclo del supervisor. No es el temporizador de ausencia de consignas. Arranque del watchdog, rollover y bloqueo deben validarse por separado.
- **Otros plazos del perfil.** Preflight de 30.000 ms, aterrizado de 3.000 ms y spin-up de 2.000 ms según los defaults de plataforma. Son condiciones de la máquina de estados, con un propósito distinto al presupuesto de pérdida de enlace.
- **Criterio para Lite.** Para cada modo, medir intervalo de consignas, jitter y retraso extremo de procesamiento. Elegir un timeout mayor que el intervalo máximo saludable observado más margen y menor que el límite de riesgo aprobado menos el peor retardo de detección y de backend. Medir desde el último mensaje válido, no desde cualquier tráfico. La salida deberá quedar inhibida dentro del presupuesto tras una parada urgente o un deadline vencido, alcanzar la relación de parada en todos los motores y mantenerla hasta una recuperación explícita autorizada.
- **Prueba reproducible.** Cubrir un tick antes del umbral, el tick exacto y el siguiente, fases distintas del ciclo del supervisor, posición caducada y reloj reiniciado o desbordado. Inyectar paquetes inválidos y órdenes concurrentes. Verificar por separado el momento de detección y la escritura final, y medir jitter en un futuro ensayo autorizado antes de aprobar valores de operación.

Fuentes. [Supervisor de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/supervisor/) · [Supervisor CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_supervisor/) · [`FreeRTOSConfig.h`](../../src/config/FreeRTOSConfig.h) · [Defaults de plataforma](../../src/platform/interface/platform_defaults.h)

## Correcciones aplicadas y verificadas en software

- [Driver de motores](../../src/drivers/src/motors.c). La parada escribe la relación de parada de cada motor mediante el mismo backend PWM o DShot, sin aplicar las sobreescrituras de diagnóstico. El camino de actuación ordinaria conserva su comportamiento. El banco verificó los cuatro canales con la sobreescritura desactivada y con cada una de las tres opciones de diagnóstico.
- [Supervisor](../../src/modules/src/supervisor.c) y [máquina de estados](../../src/modules/src/supervisor_state_machine.c). `Landed` trata la emergencia por delante de otras transiciones. El permiso de motores también comprueba la emergencia antes de la actualización periódica del supervisor. El [estabilizador](../../src/modules/src/stabilizer.c) inhibe la ruta existente de diagnóstico de salud en presencia de una emergencia. Se verificaron los cinco estados que pueden permitir actuación y el bloqueo de un nuevo armado.
- [Supervisor CRTP](../../src/modules/src/crtp_supervisor.c). La solicitud de armado requiere el argumento antes de acceder al almacenamiento del paquete. Se conserva la interpretación heredada del argumento presente. El watchdog distingue activación de un tick de valor cero y compara la edad por resta sin signo. La actualización y la lectura del reloj y la notificación usan una sección crítica. Una expiración observada o una orden de parada por parámetro queda enclavada. Un keepalive posterior o limpiar el parámetro no restablecen el permiso.
- Las 35 comprobaciones del banco anterior y ocho nuevas pasan. Las pruebas verifican código C en anfitrión y la última llamada a un callback PWM simulado. Las ramas DShot, los tiempos físicos, la latencia real de la sección crítica, todos los decodificadores CRTP y la concurrencia RTOS quedan fuera de esta evidencia.

Las correcciones conservan la máquina de estados, el watchdog de consignas, los mapas de motores y las rutas de configuración existentes. No se habilitó un modo de vuelo ni una interfaz nueva de actuación. [Resultados y ejecución](TESTING.md)

## Frontera de posición externa

Los paquetes XYZ con tamaño, versión, edad, coordenadas o desviación inválidas se rechazan antes de actualizar la medida. La pose heredada recibe validación estructural y numérica. El canal genérico conserva los comandos de seguridad anteriores. Las muestras XYZ válidas pueden caducar posteriormente en el consumidor EKF. Ningún mensaje de localización concede autoridad de actuación ni renueva el watchdog de consignas.

El límite inicial de 250 ms cubre edad aportada por el emisor y espera en el receptor. En los paquetes heredados solo se conoce el tiempo desde recepción. Ni el formato heredado ni v1 permiten verificar toda la demora extremo a extremo o que el emisor sea autorizado. La calidad del marco, la innovación y la reacción ante pérdida de posición durante operación requieren criterios y pruebas adicionales.

## Condiciones para validar la velocidad global

Las pruebas de contrato añadidas ejercitan ausencia o caducidad de posición antes del armado, consignas no finitas o incompletas, reordenamiento, timeout de mando mientras sigue llegando XYZ y parada frente a una consigna válida. La simulación usa parámetros del banco y no introduce una ruta en firmware.

El banco C comprobó que la consigna nula del supervisor en estado bloqueado deja a cero empuje, roll, pitch y yaw a la salida del PID y ancla el rumbo al estado estimado. Por separado, las regresiones C anteriores siguen verificando la retirada del permiso y el valor final de parada en el driver simulado. La coordinación por pérdida de calidad o frescura del EKF se definirá en una fase posterior. La posición válida no debe sustituir al heartbeat de consignas. Conservar prioridad de parada y desarmado ante cualquier transición y recuperación.

El decoder de velocidad original conserva valores no finitos de paquetes bien dimensionados. El banco verificó ese comportamiento sin ejecutar el PID con esos datos. Es una brecha pendiente en la frontera de una futura interfaz Lite. Se debe rechazar el paquete completo antes de renovar la consigna o el watchdog. El PID integra yaw como rumbo y su camino normal de velocidad puede solicitar empuje base incluso con velocidad cero. La pérdida de autoridad requiere una política explícita y supervisada. No debe inferirse una orden de parada a partir de una referencia de velocidad cero.

## Revisión de seguridad del perfil Lite candidato

Las variantes conservan el supervisor, sus mecanismos de parada y watchdog, la supervisión de decks, el driver de motores, la IMU y la alimentación. Al excluir High Level Commander solo desaparecen el productor de consignas de trayectorias, su registro CRTP y su almacenamiento. El arbitraje de bajo nivel conserva el descarte de consignas cuando el supervisor no permite volar y la decisión final de motores. El estado de supervisión marca el servicio de trayectorias como no disponible.

El oráculo de modo 1 se ejecuta únicamente en Python de pruebas. Exige evidencia posterior a la última generación de reinicio, EKF activo, rumbo confirmado, estado finito, cuaternión coherente, covarianza aceptable y vigencia independiente de actualización y posición. La política operativa y la aceptación del margen de latencia siguen pendientes. Las correcciones del supervisor conservan prioridad sobre cualquiera de estos criterios.

## Prioridad de seguridad en el banco del modo 1

La prueba de contrato valida sesión, secuencia y captura de la consigna de velocidad antes de renovar su vigencia. Un mensaje retrasado conserva su antigüedad original. Un replay, un timestamp futuro, un paquete incompleto y los mensajes de otra sesión se rechazan. Con el simulador de estado del EKF conectado, perder la validez revoca el permiso de modo 1 aunque sigan llegando posiciones. La recuperación exige consigna y armado nuevos.

En el banco C, una solicitud de emergencia entre actualizaciones del PID dejó al controlador con el último empuje interno y la puerta original del supervisor denegó la entrega a motores. En estado bloqueado, las consignas frescas repetidas quedaron anuladas y la salida PID se mantuvo en cero después de actualizarlo. Esta separación importa porque un PID puede retener valores entre sus ticks. Se conservan las regresiones de escritura final del driver y de watchdog. El ensayo no mide el tiempo físico de parada.

## Prioridad de inhibición en el contrato C de anfitrión

La recepción, la confirmación de rumbo, el armado y la lectura evalúan primero la instantánea de seguridad. La parada se enclava durante toda la instancia, incluso si llega junto a una consigna válida. La desconexión invalida la sesión. Si el EKF no es válido, su edad vence, cambia su generación o el supervisor retira el permiso, se descarta la referencia pendiente, se desarma el estado simulado y se invalida la confirmación del rumbo. El vencimiento de la consigna también descarta la referencia y desarma. Una consigna válida posterior solo queda pendiente para un armado nuevo y explícito. Toda lectura inhibida escribe ceros en los cuatro campos de su salida de prueba.

Las entradas de seguridad son sintéticas y los plazos del banco solo cubren casos límite. Falta validar la procedencia y frecuencia de la evidencia de salud del EKF, la sincronización de relojes y el presupuesto de fallo a inhibición. La evaluación también debe comprobar la coherencia de las lecturas con la ejecución asíncrona del supervisor real. Las 43 regresiones del supervisor, el watchdog y la salida de motores simulada se mantienen como suite independiente. [Pruebas](TESTING.md)

## Separación de diagnóstico ARM y autoridad

El perfil Lite enlaza el contrato y ejecuta una autoprueba con estado local durante el chequeo de arranque existente. La trama sintética y el resultado en memoria nunca entran al comandante, al PID ni a la salida física. El diagnóstico en vivo observa el mismo permiso que usa la rama original del estabilizador. La llamada al supervisor y su prioridad sobre las consignas originales se mantienen.

La observación compuesta no otorga permiso al modo 1. Para una integración posterior falta definir la publicación de generación, convergencia y salud del EKF y validar la correlación temporal con el supervisor y el enlace. El estado del supervisor seguirá prevaleciendo al consumir cada consigna. La parada, el desarmado y la recuperación explícita se prueban en el contrato compartido y las 43 regresiones del supervisor original se ejecutan por separado.

## Banco físico de lectura

Confirmar por separado la conexión del Crazyradio a Ubuntu en VMware, la retirada de las cuatro hélices con el Crazyflie apagado y el encendido del equipo inmóvil. Antes de transmitir, confirmar la URI exacta y la autorización del diagnóstico. El script valida además el nombre del modelo devuelto antes de crear un log temporal. Si falla la identificación, la recepción o el cierre, guardar el JSON parcial y revisar las condiciones antes de repetir. No se generan mensajes de armado, consignas, escrituras de parámetros o órdenes de bootloader.

Se usa el driver bajo de `cflib`. En la versión instalada, `Crazyflie.close_link()` de alto nivel emite una consigna cero. El cierre empleado termina el transporte sin invocar ese método. La lista de operaciones admite identificación en 13/1, eco en 15/0, tabla y lectura de parámetros en 2/0–1 y el bloque de telemetría en el puerto 5. El bloque es volátil y se borra al terminar si el enlace responde y su propiedad está confirmada. Si se pierde un ACK de creación o el enlace durante el cierre, el informe indica limpieza sin confirmar. No se resetea la tabla global ni se eliminan bloques ajenos.

El ensayo de referencia se realizó tras confirmar la retirada de las cuatro hélices y el encendido del equipo inmóvil. Se verificaron dos cierres del transporte. Después, el usuario confirmó el apagado y la desconexión del Crazyradio. El nodo USB con la ACL temporal dejó de existir. No se flasheó ningún dispositivo. [Referencia física](TESTING.md)

## Bloqueo de arranque del perfil de recursos

`CONFIG_MOTORS_REQUIRE_ARMING` está desactivado en el artefacto revisado. `AUTO_ARMING` solicita el armado al superar las comprobaciones previas. Antes de eso, `stabilizerTest()` llama a `motorsTest()`, que usa PWM para la prueba sonora con motores con escobillas. Retirar las hélices reduce el riesgo mecánico, pero el motor sigue alimentado durante la comprobación. La parada y el watchdog originales siguen enlazados. La lectura CRTP restringida no cambia el comportamiento de arranque. El artefacto no es apto para la prueba no actuante. [Supervisor](../../src/modules/src/supervisor.c) · [Prueba de motores](../../src/drivers/src/motors.c)

## Barreras del perfil lite-bench

El arranque llama al backend de banco, que solo marca la inicialización en RAM. La autoprueba comprueba ese indicador. Kbuild excluye el controlador físico de motores, el mapa operativo y el programador de ESC. En el CF21, el mapa operativo habitual usa M1 PA1/TIM2 CH2, M2 PB11/TIM2 CH4, M3 PA15/TIM2 CH1 y M4 PB9/TIM4 CH4. El backend de banco carece de acceso a GPIO, temporizadores, DMA, reset de ESC y alimentación de motores. Sus entradas de PWM y sonido se descartan. El chequeo de motores físico queda fuera de esta variante. [Backend](../../src/drivers/src/motors_bench.c) · [Mapa original](../../src/drivers/src/motors_def.c) · [Esquema de Bitcraze](https://www.bitcraze.io/documentation/hardware/crazyflie_2_1/crazyflie_2.1_schematics_rev.b.pdf)

| Ruta revisada | Comportamiento del perfil de banco |
|---|---|
| Armado y autoarmado | Se compila con `MOTORS_REQUIRE_ARMING`, por lo que la transición automática queda excluida. El supervisor rechaza todas las solicitudes positivas, incluidas las que llegan por el canal heredado. El desarmado sigue disponible. |
| Consignas, motorPowerSet y parada | El controlador PID y el supervisor se ejecutan. El permiso final siempre es falso y el backend rechaza cualquier efecto motor. Los parámetros de sobreescritura de motores no se registran. |
| Autoprueba, sonido y salud | La prueba de arranque del motor solo comprueba el backend. La autoprueba sintética del contrato usa estado local. Las pruebas de batería y hélices que requerían PWM no se ejecutan. El deck de buzzer no forma parte del perfil. |
| USB y diagnóstico | El passthrough ESC queda inactivo, sin notificación por USB ni entrada en su cola desde USB. Conserva sus reservas estáticas. La suite de radio solo consulta y usa un bloque temporal de log. |
| Watchdog, errores y reinicio | Los watchdogs originales y la parada enclavada siguen evaluándose. Las llamadas a `motorsStop()` desde fallo o aserción llegan al backend sin periféricos. Un reinicio vuelve a la misma configuración compilada si arranca esta imagen. |

Los pines no pasan al modo alternativo PWM desde el backend. Las pruebas de código no verifican niveles eléctricos en encendido, brownout, estado de reset, depuración o bootloader. Tampoco cubren un firmware anterior u oficial al que se vuelva, una imagen equivocada, periféricos externos ni fallos del hardware. Retirar hélices protege frente al giro y no aísla los motores de la energía. Antes de validar físicamente, se propone que el usuario confirme la retirada de las hélices y el aislamiento eléctrico de los cuatro motores con el equipo apagado y batería y USB desconectados. Bitcraze documenta los conectores M1–M4. Si el equipo no admite una desconexión segura, el ensayo debe permanecer pendiente hasta acordar un método. Verificar con instrumentación eléctrica durante arranque y reset requiere un ensayo aparte y confirmación de las intervenciones. [Componentes y conectores](https://www.bitcraze.io/documentation/system/platform/cf2-components/)

## Cierre de la primera sesión física

La verificación de lectura posterior al flasheo confirmó el hash autorizado y el diagnóstico confirmó ausencia de armado y permiso de motores. Se detuvo al primer fallo de recursos, sin repetir el ensayo ni restaurar firmware. El usuario confirmó equipo apagado, sin batería y con los cuatro motores todavía aislados. El Crazyradio se desconectó y la ACL temporal desapareció con el nodo USB. [Resultados físicos](TESTING.md)

## Revisión de liteRes tras el primer ensayo

La sonda lee handles de tareas estáticas con vida útil de todo el arranque. Un handle todavía ausente informa un valor centinela sin entrar a la API de pilas. Las etiquetas truncadas y los datos del paquete no seleccionan tareas. La auditoría ARM verifica que la búsqueda por nombre queda fuera de las imágenes instrumentadas. Las aserciones siguen habilitadas. El ELF del candidato conserva el backend sin periféricos, el rechazo de armado y la evaluación del watchdog y parada del supervisor.

La imagen instalada es la de la primera prueba y sigue apagada. La nueva imagen, aunque comprobada en software, requiere autorización y repetición de las confirmaciones de aislamiento, energía, objetivo y bootloader frío. [Punto de control](TESTING.md)

## Intento de validación del candidato corregido

La comprobación de UID del STM32 bloqueó el flasheo antes de escribir. Se mantuvo la comparación exacta con el UID anterior. El usuario confirmó el apagado y el aislamiento de los motores. El cargador cerró el enlace, el Crazyradio se desconectó y su ACL temporal desapareció. No se repitió la identificación tras la anomalía ni se restauró firmware. [Registro del punto de control](TESTING.md)

## Política permanente de hardware

La [política eléctrica, electrónica y física](HARDWARE_SAFETY.md) es obligatoria y complementa las barreras del firmware y el procedimiento de banco. Sustituye el carácter opcional de las precauciones anteriores. Para diagnósticos no actuantes son obligatorios los cuatro motores aislados y las cuatro hélices retiradas. Se requieren las listas de comprobación previa y posterior, revisión de la placa y revisiones de seguridad de cambios que afecten al hardware. El bloqueo previo a la programación sigue vigente.

## Comprobación fiable de identidad STM32

El campo heredado de GET_INFO 0x10 no acredita identidad. La parada previa sigue vigente hasta vincular inequívocamente la unidad física con los parámetros UID de aplicación y los controles de compatibilidad. La lectura de Flash solo acredita contenido. Las intervenciones físicas y una eventual programación conservan autorizaciones separadas. [Auditoría de identidad](STM32_IDENTITY.md)

## Parada del intento de programación del 6 de diciembre

Se confirmó la continuidad de la unidad Rev.B1 desde la lectura del UID de aplicación hasta el bootloader frío. El hash del contenido anterior coincidió en ese enlace. Se mantuvieron el aislamiento de M1–M4 y la retirada de hélices. La falta de confirmación de radio durante la carga del búfer detuvo la operación antes de solicitar una escritura de Flash. Se cerró el enlace y se confirmó la desconexión de la batería y del Crazyradio. El supervisor desarmado, las autopruebas y el EKF se comprobaron en la imagen anterior, antes de entrar al bootloader. Las verificaciones físicas del candidato corregido quedan pendientes. [Registro del intento](TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)

## Uso de herramientas oficiales de programación

La programación de `stm32-fw` y la recuperación emplean herramientas oficiales de Bitcraze sin modificaciones, conforme al procedimiento eléctrico y físico vigente. El cargador personalizado del último intento queda archivado como evidencia y fuera de los procedimientos físicos. Las barreras del firmware de banco y el aislamiento de los motores se mantienen en el arranque automático que puede seguir a `cfloader`. Una confirmación de radio, una respuesta de escritura del STM32, la coincidencia del SHA-256 leído y un arranque desarmado son comprobaciones distintas.

Se prohíbe ejecutar otra invocación o una recuperación automáticamente. Si la versión oficial no permite satisfacer una comprobación de identidad, integridad, retransmisión o seguridad eléctrica, se detiene el procedimiento para evaluación. Cualquier excepción para desarrollar o utilizar un cargador propio requiere justificación técnica y autorización expresa. [Política, auditoría y sustitución propuesta](HARDWARE_SAFETY.md#programación-y-recuperación)

En STM32 0x10, un reenvío interno puede volver a borrar un sector y programarlo parcialmente antes de cualquier nuevo fallo. Mantener la alimentación y el aislamiento físico durante todo el intento. Registrar el estado de Flash como desconocido si pudo iniciarse una escritura y no se verificó. El retorno satisfactorio de `cfloader` no acredita el arranque ni el SHA-256 del contenido. Ambos requieren comprobaciones independientes y la lectura posterior precisa una nueva transición confirmada al bootloader frío. [Evaluación y procedimiento](HARDWARE_SAFETY.md#programación-y-recuperación)
