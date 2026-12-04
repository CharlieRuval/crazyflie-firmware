# Interfaces y convenciones

## Marcos y unidades

- **Global.** Marco fijo dextrógiro, Z hacia arriba, con origen y orientación horizontal declarados al iniciar la sesión. Python transforma las observaciones del proveedor y expresa las consignas del modo 1 en ese mismo marco. Cambiar origen, orientación o proveedor con una calibración diferente invalida el estado anterior.
- **Cuerpo.** Marco dextrógiro de Crazyflie 2.x, X hacia delante, Y hacia la izquierda y Z hacia arriba. Para las tasas del modo 2 se propone signo positivo por regla de la mano derecha alrededor de cada eje. El adaptador convierte rad/s a grados/s en el límite del PID y trata explícitamente el signo histórico de pitch. `controllerPid()` usa `gyro.x, -gyro.y, gyro.z` para el lazo de tasas. Las pruebas deben fijar esa conversión y comprobar también el signo de yaw en la mezcla.
- **Yaw del modo 1.** Propuesta de velocidad de cambio del rumbo respecto al marco global, positiva al girar el morro hacia la izquierda. Se integra como consigna de rumbo en el PID existente. El yaw corporal del modo 2 representa la componente Z de la velocidad angular, que puede diferir de la derivada de rumbo con inclinación.
- **Empuje del modo 2.** Escalar adimensional aprobado `collective` en `[0, 1]` que solicita el mando colectivo antes de mezclar. Cero solicita salida sin empuje. Uno es el extremo superior de la escala de mando y queda sujeto a la envolvente autorizada, saturación y compensación. La escala no representa newtons, RPM, altura ni una relación lineal de fuerza. Unidades físicas requerirían calibración con motor, hélice y batería y una interfaz versionada. `controllerPid()` usa el mando heredado cuando el eje Z está deshabilitado y `powerDistribution()` admite la mezcla heredada.
- **Motores del modo 3.** Los cuatro mandos adimensionales aprobados en `[0, 1]` corresponden al orden lógico M1, M2, M3, M4 del firmware. Propuesta de medir y aprobar el significado de la escala en el punto anterior a la compensación de batería, con cero explícito y límite de salida validado. La salida de parada del supervisor tiene prioridad sobre cualquier mínimo activo.

Fuentes de convenciones y API actual. [Coordenadas Crazyflie 2.x](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/) · [API de Commander](https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/api/cflib/crazyflie/commander/)

## Adaptación del protocolo

Se ha aprobado reutilizar CRTP y preservar la compatibilidad cuando sea viable. Los detalles de transporte de la tabla son propuestas.

| Flujo | Interfaz original | Propuesta Lite |
|---|---|---|
| Velocidad global | `velocityWorldType` y `velocityDecoder()`, en [`crtp_commander_generic.c`](../../src/modules/src/crtp_commander_generic.c), usan m/s y yaw en grados/s. Existe un decoder legado que invierte yaw. | Reutilizar la semántica y la traducción a `setpoint_t`; verificar versión y signo con el decoder que se acepte. Si el mensaje antiguo se admite, aplicarle la misma autorización y una política explícita de frescura. |
| Tasas y colectivo | Los formatos RPYT y de tasas mezclan convenciones heredadas. El PID existente integra el yaw de tasa como referencia de rumbo. | Mensaje tipado con tres tasas corporales y colectivo, asociado al modo y a una sesión válida. Adaptación expresa al lazo de tasas. |
| Motores | `motorPowerSet`, en [`motors.c`](../../src/drivers/src/motors.c), sustituye la salida al entrar en `motorsSetRatio()`, incluso en la ruta de `motorsStop()`. | Una consigna atómica con los cuatro valores. La interfaz de vuelo no usa estos parámetros. Auditar toda ruta de sobrescritura para que una parada prevalezca en el perfil Lite. |
| Posición | [`extPositionHandler()`](../../src/modules/src/crtp_localization_service.c) recibe tres flotantes en metros en puerto 6, canal 0. Encola con una desviación configurada y guarda el tick de recepción. Existen también formatos compactos y de pose. | Reutilizar servicio y cola, validar tamaño y valores antes de interpretar el paquete. El formato de tres flotantes no expresa edad de captura ni secuencia. Para detectar retransmisión, cola y retraso del proveedor, se propone una extensión con versión, secuencia y prueba de edad de captura, con tratamiento explícito de relojes y reinicios. |
| Supervisión | [`crtp_supervisor.c`](../../src/modules/src/crtp_supervisor.c) recibe solicitudes de armado y parada. | Reutilizar la autoridad del supervisor y exponer confirmación de estado, modo, validez de estimador, edad de ambos flujos y motivo de rechazo o inhibición. |

El contrato lógico de consignas incluiría tipo, versión, identificador de sesión y secuencia monotónica. Las tres consignas se enviarían con semántica de muestra más reciente. Selección de modo, armado y desarmado requieren confirmación explícita. Los campos binarios, el puerto o canal, la compatibilidad con mensajes originales y el presupuesto de tráfico se decidirán tras comprobar límites de CRTP y la versión de `cflib`. La secuencia ayuda a detectar orden y repetición, y por sí sola no autentica al emisor.

Fuentes oficiales. [Localización CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_localization/) · [Consignas genéricas CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_generic_setpoint/) · [API de posición externa](https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/api/cflib/crazyflie/extpos/)

## API Python conceptual

| Operación | Contrato |
|---|---|
| `connect(uri)`, `capabilities()` | Abrir transporte por `cflib`, negociar versión y consultar estado antes de aceptar comandos. URI y selección de radio inyectables. |
| `select_mode(mode)`, `arm()`, `disarm()`, `emergency_stop()` | Solicitudes explícitas con resultado del supervisor. Reconectar nunca arma ni recupera consignas automáticamente. |
| `send_world_velocity(vx, vy, vz, yaw_rate)` | Validar valores finitos y marco acordado. Mantener rad/s en la API pública. |
| `send_body_rates(roll_rate, pitch_rate, yaw_rate, collective)` | Validar tasas corporales y colectivo de acuerdo con el perfil activo. |
| `send_motor_commands(m1, m2, m3, m4)` | Validar el vector completo y transmitirlo en una única consigna. |
| `publish_position(sample)` | Aceptar una observación genérica con coordenadas globales, tiempo de captura y, si se acuerda, calidad. Funciona con cualquier modo o desarmado. |
| `status()`, `close()` | Consultar confirmaciones, salud y causas de rechazo. El cierre intenta liberar el mando. El firmware conserva su propia protección ante cierre abrupto. |

Separar cliente, transporte, validación y proveedor de posición. Una interfaz de proveedor intercambiable permite usar datos sintéticos, reproducciones o adaptadores específicos fuera del firmware. Un transporte simulado debe reproducir pérdida, latencia, reordenamiento y desconexión.

## Límites de conversión y pruebas propuestas

El eje positivo de pitch por regla de la mano derecha alrededor de +Y apunta el morro hacia abajo. La convención Euler histórica de Crazyflie usa el signo opuesto para pitch. En el PID, la realimentación de tasas es `gyro.x, -gyro.y, gyro.z`; el adaptador propuesto traduce `(p, q, r)` a `(p, -q, r) × 180/π` en la frontera del lazo original. La tasa corporal Z usa el signo positivo del eje Z. La consigna de rumbo del modo 1 usa yaw positivo hacia la izquierda, con conversión a grados/s antes del decoder moderno o al construir la consigna interna. El cambio posterior de signo de yaw en `controllerPid()` pertenece a la convención del actuador y queda encapsulado. [`controller_pid.c`](../../src/modules/src/controller/controller_pid.c) · [Coordenadas Crazyflie 2.x](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/)

El lazo lineal aplica la rotación horizontal `Rz(-yaw)` dentro de `positionController()`. Se propone enviar el vector global sin rotarlo previamente. Con yaw de +90°, una referencia global +X debe producir una componente lateral de cuerpo −Y en ese lazo. Para una fuente externa calibrada, Python aplicaría la rotación y la traslación al punto de posición y solo la rotación al vector velocidad. La geometría del proveedor queda fuera del firmware. [`position_controller_pid.c`](../../src/modules/src/controller/position_controller_pid.c)

### Inicialización del rumbo

En el EKF original, `kalman.initialYaw` se expresa en radianes y su valor por defecto es cero. Al reiniciar la estimación, `kalmanCoreInit()` inicializa el cuaternión con ese valor y usa una matriz identidad en el primer paso de predicción. Una medida de posición XYZ sin orientación carece de una observación directa del rumbo, en particular en reposo. El valor cero significa que el eje X inicial del cuerpo coincide con +X del marco elegido, como condición asumida. No establece por sí solo una alineación con el sistema externo. [`estimator_kalman.c`](../../src/modules/src/estimator/estimator_kalman.c) · [`kalman_core.c`](../../src/modules/src/kalman_core/kalman_core.c) · [Valores por defecto del EKF](../../src/modules/interface/kalman_core/kalman_core_params_defaults.h)

Propuesta para Lite: declarar el marco y el rumbo inicial con el dron desarmado, a partir de una alineación conocida o referencia de orientación independiente del proveedor. Habilitar el modo global solo tras verificar el estado del EKF y la alineación. Un cambio de marco o una reinicialización invalida la sesión activa. Quedan por fijar la tolerancia de rumbo, el criterio de convergencia y el tratamiento de deriva.

| Prueba futura | Resultado esperado |
|---|---|
| Inyección por eje de ±π/2 rad/s | Magnitud de 90 grados/s en el límite del PID. Signos coherentes con el eje elegido y el pitch histórico. |
| Velocidad global +X, +Y y +Z a yaw 0°, +90° y −90° | Rotación horizontal una vez, Z invariante y ninguna inversión de signo por duplicar la conversión. |
| Tasas con actitud inclinada y cruce del rumbo por ±π | La tasa Z corporal conserva significado. El modo global integra rumbo sin salto al envolver el ángulo. |
| Reinicio del EKF con yaw 0 y π/2 y una secuencia XYZ fija | Confirmar cuaternión inicial y observar sensibilidad a inicialización incorrecta. XYZ estacionaria no se trata como prueba de rumbo correcto. |
| Fuente externa sintética con rotación y traslación conocidas | Posición y velocidad llegan en el mismo marco global. Tras cambiar calibración se invalidan consignas antiguas. |
| Reproducción del paquete moderno y del legado de velocidad | Se verifican el signo de yaw, la unidad y el decoder negociado antes de confiar en su equivalencia. |

## Matriz de compatibilidad CRTP

| Interfaz original | Reutilización y límites |
|---|---|
| Transporte CRTP y consultas de solo lectura (supervisor, Log y Param) | Reutilizar framing y consultas sin cambiar el formato. Las escrituras de parámetros que conceden autoridad o alteran diagnósticos requieren revisión aparte. |
| Localización XYZ original | Mantener el formato de tres flotantes para compatibilidad. La admisión en Lite requiere validación de longitud, valores y autoridad del origen. El formato original permite medir edad desde recepción y carece de timestamp de captura. La compatibilidad con captura fresca exige un canal de datos versionado o una política explícita y limitada de compatibilidad. Ningún mensaje debe identificar un proveedor concreto. |
| Velocidad global moderna y legado | El formato puede conservarse con una frontera común de validación. El decoder legado invierte yaw. Ninguno aporta frescura de captura o secuencia de sesión. La negociación debe identificar el decoder y bloquear una degradación que salte el contrato Lite. |
| Supervisor CRTP | Mantener las consultas y la semántica pública de parada y watchdog. Antes de usar el armado existente como frontera de Lite, corregir la comprobación de longitud. El contrato de Bitcraze define cualquier valor no nulo como armado. Si Lite exige valores canónicos, la validación estricta debe estar versionada. |
| Stop de Commander y aviso de cese de consignas | La consigna de stop vacía el setpoint; el aviso meta relaja la prioridad. La parada de emergencia del supervisor tiene una semántica distinta y debe dominar ambos caminos. |
| Tasas corporales completas, motores individuales y muestras con edad verificable | No hay un contrato original equivalente que cubra el significado, frescura y autoridad propuestos. Los campos, negociación, límites y reuso de canales siguen pendientes. |

Referencias oficiales. [Supervisor CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_supervisor/) · [Protocolo CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/) · [API de supervisor en Python](https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/api/cflib/crazyflie/supervisor/)

## Contrato XYZ disponible

| Variante | Puerto / canal | Carga útil |
|---|---|---|
| Compatible con Bitcraze | 6 / 0 | 12 bytes, tres flotantes IEEE 754 little endian en orden X, Y, Z. Fecha local de referencia al recibir. |
| Lite v1 | 6 / 3 | 15 bytes, formato `<BHfff`: versión 1, edad en ms sin signo, X, Y, Z. |

`CrazyflieLite(transport, clock_ns=...)` acepta una abstracción `send_packet(port, channel, payload)`. `publish_position(ExternalPosition(x, y, z, captured_ns))` usa v1. Para un receptor original, `legacy=True` solicita explícitamente el formato 6/0. No hay negociación ni fallback automático. El tiempo de captura debe proceder del mismo reloj monotónico del host. El cliente verifica orden, rechaza captura futura o caducada y redondea la edad hacia arriba antes de serializarla. La marca de último envío solo avanza si el transporte retorna sin error.

Los ejes y signos se preservan en el paquete. La transformación de proveedor a marco global dextrógiro con Z arriba se hace aguas arriba en Python. El receptor admite coordenadas finitas hasta ±1 000 m como límite numérico y una desviación configurada finita positiva en el intervalo `[10⁻⁶, 1000]` m. Rechaza edad a partir de 250 ms, incluida la acumulada en cola. Son límites iniciales del banco y la implementación, sujetos a validación operativa. [Formato original de localización](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_localization/) · [Marco Crazyflie 2.x](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/)

El firmware interpreta edad v1 como declarada al serializar y suma el tiempo local en cola mediante diferencia del contador. El paquete no aporta sincronización de relojes, tiempo de transporte, identidad de sesión ni secuencia. Quedan pendientes detección de repeticiones y demoras en tránsito, límites de innovación y política para aceptar la compatibilidad 6/0 durante operación. Las rutas heredadas de pose se mantienen y validan tamaños y valores antes de encolar, pero no adquieren edad de captura. El banco verificó que una corrección XYZ sintética conserva el rumbo inicial del cuaternión en el caso ensayado. Posición estacionaria por sí sola no determina el rumbo.

## Criterios de preparación para el modo 1

La convención propuesta conserva los metros y m/s en el marco global fijo, con Z hacia arriba. Python expone la tasa de yaw en rad/s. El decoder CRTP moderno espera grados/s con signo positivo de rumbo hacia la izquierda y el legado invierte ese signo. El PID convierte la velocidad horizontal global una sola vez, por `Rz(-yaw)`. El banco C verificó +X global a rumbos de 0°, +90° y −90° y la integración de +90°/s a 500 Hz, incluida la envoltura del ángulo. [Decoder de velocidad](../../src/modules/src/crtp_commander_generic.c) · [PID](../../src/modules/src/controller/controller_pid.c) · [Sistema de coordenadas Crazyflie](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/)

El rumbo inicial del EKF debe referirse al mismo marco que XYZ y la consigna. Una desalineación de ángulo `δ` desvía el vector horizontal. Para una referencia de magnitud `v`, la diferencia de vectores por ese error es `2·v·sin(|δ|/2)`. Declarar origen, +X y rumbo inicial con el dron desarmado, y comprobar la coherencia con una alineación conocida. XYZ en reposo carece de observación directa del rumbo. Una reinicialización, cambio de marco o pérdida de alineación invalida el permiso anterior. Se debe confirmar también que la referencia integrada de yaw nace del rumbo actual al entrar en modo 1. El PID observado la reinicializa en el camino de empuje nulo. [Inicialización Kalman](../../src/modules/src/kalman_core/kalman_core.c)

| Criterio | Evidencia verificable propuesta antes de conceder autoridad |
|---|---|
| EKF disponible | Confirmar que el estimador activo sea Kalman. Observar actualización y predicción en progreso, dentro de una ventana y una edad máxima acordadas. Correlacionar con la generación del último reinicio. |
| Estado válido | Confirmar posición, velocidad, actitud y covarianzas finitas y dentro de límites aprobados, cuaternión coherente, sin reinicio pendiente ni aviso de estado fuera de rango. Las variables `kalman.var*`, `stateEstimate` y las tasas publicadas sirven para diagnóstico y para contrastar esos criterios. |
| Convergencia y rumbo | Exigir una ventana de observaciones aceptadas después de inicializar o reiniciar. Evaluar estabilidad de covarianza, innovación y error de rumbo frente a la tolerancia aprobada. Registrar el momento en que la medida se fusiona. `locSrv.tick` solo indica recepción y no prueba convergencia. |
| Datos externos válidos | Verificar edad, orden, marco, calidad y límites. No reautorizar automáticamente tras caducidad, reinicio o pérdida de enlace. Validar también la consigna de velocidad antes de llamar al PID. |

La variante XYZ Lite v1 suma edad declarada al serializar y permanencia local en cola. Carece de un timestamp sincronizado o de una prueba de tránsito. Una retransmisión o un reordenamiento con edad declarada baja puede aparentar frescura. El formato heredado solo permite contar desde recepción. El cliente Python rechaza capturas repetidas o anteriores dentro de su instancia. Una observación nueva de las mismas coordenadas puede ser legítima. Se propone negociar una secuencia por sesión y una política de timestamp y edad que descarte duplicados, retrasos y muestras de una sesión anterior sin renovar el permiso. Los plazos máximos, covarianzas, innovación, número de muestras y tolerancia de rumbo se deben fijar con evidencia antes de operar. [Cliente XYZ](../../crazyflie_lite.py) · [Telemetría del EKF](../../src/modules/src/estimator/estimator_kalman.c)

## Propuesta para aprobación del contrato del modo 1

| Decisión | Convención propuesta | Justificación y aceptación |
|---|---|---|
| Velocidad lineal | `vx, vy, vz` en m/s en el marco global fijo y dextrógiro de las observaciones XYZ. +Z vertical hacia arriba. El origen y +X se declaran al inicializar la sesión. | Python transforma del proveedor a ese marco antes de enviar. El PID aplica `Rz(-yaw)` una sola vez. Verificar los ejes con los rumbos ensayados de 0°, +90° y −90°. |
| Tasa de yaw | Derivada del rumbo global en rad/s en Python, positiva al girar +X hacia +Y alrededor del +Z. Con +Z hacia el observador, se ve en sentido antihorario. Convertir a grados/s en el adaptador CRTP. | El decoder moderno conserva el signo y el legado lo invierte. Seleccionar explícitamente el formato. Si se autoriza el legado, invertir una vez antes de serializar. [Decoders originales](../../src/modules/src/crtp_commander_generic.c) · [PID](../../src/modules/src/controller/controller_pid.c) |
| Compatibilidad | Conservar el protocolo original en el perfil completo. En Lite, aceptar un formato heredado como mando solo si atraviesa la frontera de validación y una política autorizada de sesión y frescura. | Los formatos actuales no incluyen edad verificable ni secuencia de mando. Una referencia bien dimensionada con algún valor no finito se debe rechazar antes de entrar al PID. |
| Rumbo inicial | Confirmar una alineación de rumbo conocida respecto al marco global antes de autorizar modo 1, con posición, eje +X y respaldo de calibración identificados. Anclar la referencia integrada al rumbo estimado confirmado. | Una posición estática XYZ no observa el rumbo. Usar la tolerancia de rumbo derivada del presupuesto de error horizontal. Ante cambio de marco, reinicio o pérdida de alineación, invalidar autorización y confirmar nuevamente. |
| Validez y recuperación del EKF | Exigir Kalman seleccionado, estado y covarianzas finitos y dentro de límites, cuaternión consistente, predicción y actualización recientes y una ventana de observaciones efectivamente fusionadas tras el último reinicio. | Hacer que la generación de reinicio acompañe a la evidencia de posición. Una entrada nueva no debe reactivar por sí sola el modo. Volver a autorizar explícitamente tras converger en la generación actual. [Estimador](../../src/modules/src/estimator/estimator_kalman.c) · [Monitor de Kalman](../../src/modules/src/kalman_supervisor.c) |
| Edad y orden | Identificador de sesión y secuencia monotónica por flujo. Rechazar repeticiones, orden regresivo, salto no admisible y datos de otra sesión antes de actualizar la marca de vigencia. | Una secuencia no mide demoras. Añadir timestamp con correspondencia entre relojes y margen de incertidumbre, o limitar explícitamente el retardo extremo a extremo mediante una política validada. Cambiar de sesión después de reinicio o reconexión. |

Para una muestra con relojes correlacionados, usar una cota conservadora de la edad comparando el instante local de consumo con el instante de captura transformado y sumando la incertidumbre de la correlación. Rechazar marcas incompatibles con el reloj, muestras vencidas y observaciones no finitas antes de renovar la autorización. La variante XYZ v1 actual cubre edad declarada y cola local. Un paquete retrasado o repetido puede aparentar frescura y una nueva captura de las mismas coordenadas puede ser legítima. Las pruebas del cliente confirman el orden por marca local. Las pruebas de contrato confirman orden por secuencia y recuperación sin rearmado automático. Son verificaciones independientes.

Se presentan para aprobación el convenio Python y el uso de compatibilidad heredada, el método y la tolerancia de alineación, los umbrales de covarianza e innovación y las ventanas de validez y recuperación. Los valores empleados por el oráculo de pruebas son parámetros sintéticos. Falta aprobar el presupuesto de pérdida de enlace y la reacción operativa de cada estado.

Fuentes de la propuesta de convergencia y compatibilidad. [Selección de estimador y controlador](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/sensor-to-control/configure_estimator_controller/) · [Estimadores y supervisor de Kalman](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/sensor-to-control/state_estimators/) · [Marco de referencia de Crazyflie 2.x](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/)

## Convenciones aprobadas y calibración pendiente

Python representa `vx, vy, vz` en m/s y la tasa de yaw en rad/s, en un marco global fijo y dextrógiro con +Z hacia arriba. El yaw positivo gira +X hacia +Y. El adaptador convierte a grados/s para conservar el PID y las convenciones internas de Bitcraze. Para CRTP moderno conserva el signo. Para el decoder legado invierte una vez el valor en el paquete. El banco verificó los mismos bytes de referencia en Python y en el dispatcher genérico C. El codificador de esta fase solo vive en las pruebas. [Decoder original](../../src/modules/src/crtp_commander_generic.c) · [Marco Crazyflie 2.x](https://www.bitcraze.io/documentation/system/platform/cf2-coordinate-system/)

El rumbo inicial conocido y un estado del EKF válido y reciente son requisitos aprobados. Como hipótesis para los próximos ensayos se propone **una desalineación inicial de hasta 3° y una deriva adicional de hasta 2°** en cada ventana de validación. Para una referencia horizontal de 0,50 m/s, un error total de 5° implica una diferencia de vector de unos 0,044 m/s. La magnitud y el presupuesto de 0,05 m/s son valores ilustrativos para dimensionar el banco. Al aprobar la envolvente, recalcular la tolerancia con la velocidad máxima y el error admisible y medir la deriva con una referencia independiente de rumbo. Una observación XYZ estática no basta para hacerlo. La duración de la ventana y las tolerancias operativas siguen pendientes.

Se propone exigir evolución reciente de predicción y actualización, estado y covarianzas finitos, cuaternión coherente y observaciones efectivamente fusionadas después del último reinicio. Usar covarianza e innovación en relación con ruido y frecuencia del proveedor en escenarios nominales y con fallos. Tras caducidad o reinicio, descartar la autoridad anterior. Una recuperación exige evidencia de la nueva generación, una consigna válida y un armado nuevo. Los valores del oráculo de prueba no fijan los umbrales de vuelo.

La vigencia de la consigna debe contarse desde la captura, con una cota que incluya incertidumbre de reloj. El modelo comparte reloj entre los extremos para aislar las pruebas de secuencia, sesión y demora. Los formatos CRTP de velocidad existentes no contienen sesión, secuencia ni timestamp. Corregir su signo no resuelve esa limitación. Una futura integración deberá negociar capacidades y decidir si acepta esos formatos solo bajo un mecanismo adicional de vigencia. Se mantiene la compatibilidad original en el perfil completo.

## Contrato ejecutable del modo 1 en anfitrión

[`SimulatedMode1`](../../crazyflie_lite.py) publica instancias de `WorldVelocity` en un buzón de memoria propio. `drain()` permite al banco entregar o retener las tramas. `CrazyflieLite.publish_position` conserva su API y la independencia del proveedor de XYZ. Posición y mando son flujos distintos. La trama privada de **33 bytes** usa orden little-endian y formato `<BIIQffff`, con versión 1, sesión positiva de 32 bits, secuencia de 32 bits, captura monotónica en milisegundos de 64 bits y cuatro valores binary32 en SI. El reloj se comparte en el banco. La secuencia y la captura deben aumentar dentro de la sesión. La desconexión exige una sesión nueva con un identificador superior. No se asignó ningún puerto CRTP a este formato.

[`liteMode1Align`](../../tools/lite/mode1.c) recibe una confirmación explícita de rumbo finito en radianes en `[-π, π]` para la generación actual del EKF. El banco verifica la confirmación y su vigencia, sin estimar el rumbo ni contrastarlo con una referencia externa. La salida C mantiene el marco global fijo y +Z arriba, con yaw en rad/s y signo positivo de +X hacia +Y. Las anteriores pruebas del PID y de los decodificadores CRTP conservan la cobertura de conversión a grados/s y del signo heredado.

Los límites de consigna y las edades máximas se inyectan como política del banco. Su intervalo válido de edad incluye cero y excluye el límite. Falta definir el transporte real, la relación e incertidumbre entre relojes y la evidencia de EKF que alimentaría el validador. El formato heredado carece de los metadatos requeridos por este contrato. Las tolerancias de 3° de alineación y 2° de deriva se mantienen como hipótesis de ensayo y el código no las usa para conceder autoridad.
