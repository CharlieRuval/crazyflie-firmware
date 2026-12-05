# Arquitectura de Crazyflie Lite

El análisis se refiere al firmware original de `master` en `654832287780a9cd572f4585e126c83653ca4017`. Las funciones citadas son puntos de partida para el diseño.

## Flujo del firmware original

| Subsistema | Responsabilidad y referencias |
|---|---|
| Comunicación | [`comm.c`](../../src/modules/src/comm.c) registra `radiolinkGetLink()` en CRTP. [`radiolink.c`](../../src/hal/src/radiolink.c) intercambia paquetes con el componente de radio mediante Syslink. [`crtp.c`](../../src/modules/src/crtp.c) distribuye los mensajes por puerto. El adaptador Crazyradio 2.0 pertenece al lado de Python. |
| Consignas | [`crtp_commander.c`](../../src/modules/src/crtp_commander.c) acepta consignas CRTP y llama a `commanderSetSetpoint()`. [`commander.c`](../../src/modules/src/commander.c) conserva la última consigna, prioridad y antigüedad. [`stabilizer_types.h`](../../src/modules/interface/stabilizer_types.h) define `setpoint_t`, `state_t` y `control_t`. |
| Posición y estimación | [`crtp_localization_service.c`](../../src/modules/src/crtp_localization_service.c) recibe posición externa. `extPositionHandler()` usa `locSrv.extPosStdDev` y llama a `estimatorEnqueuePosition()`. La cola pertenece a [`estimator.c`](../../src/modules/src/estimator/estimator.c). [`estimator_kalman.c`](../../src/modules/src/estimator/estimator_kalman.c) consume `MeasurementTypePosition` mediante `kalmanCoreUpdateWithPosition()`. |
| Coordinación | [`stabilizer.c`](../../src/modules/src/stabilizer.c) adquiere datos de sensores a 1 kHz, actualiza el estimador, obtiene la consigna, deja que el supervisor la revise y ejecuta el controlador. Las tasas nominales del PID son 100 Hz para posición y 500 Hz para actitud según [`stabilizer_types.h`](../../src/modules/interface/stabilizer_types.h). |
| Control | [`controller.c`](../../src/modules/src/controller/controller.c) selecciona el controlador. [`controller_pid.c`](../../src/modules/src/controller/controller_pid.c) combina [`position_controller_pid.c`](../../src/modules/src/controller/position_controller_pid.c) y [`attitude_pid_controller.c`](../../src/modules/src/controller/attitude_pid_controller.c). El PID de posición rota velocidad horizontal global al marco alineado con yaw. El PID de actitud ejecuta los lazos de ángulo y tasa. |
| Supervisión | [`supervisor.c`](../../src/modules/src/supervisor.c), [`supervisor_state_machine.c`](../../src/modules/src/supervisor_state_machine.c) y [`crtp_supervisor.c`](../../src/modules/src/crtp_supervisor.c) gestionan condiciones de vuelo, armado, pérdida de consignas y parada de emergencia. `supervisorOverrideSetpoint()` precede al controlador y `supervisorAreMotorsAllowedToRun()` gobierna la salida del estabilizador. |
| Motores | `controlMotors()` llama a `powerDistribution()`, aplica compensación de batería, llama a `powerDistributionCap()` y entrega las salidas a [`motorsSetRatio()`](../../src/drivers/src/motors.c). El mapa de plataforma vincula M1–M4 a canales físicos. El mezclador y las relaciones de parada están en [`power_distribution_quadrotor.c`](../../src/modules/src/power_distribution_quadrotor.c). |

## Diseño de integración propuesto

```mermaid
flowchart TD
    P[Cliente Python] --> R[Crazyradio 2.0 y CRTP]
    R --> V[Validación de comandos, sesión y frescura]
    R --> E[Validación de posición externa]
    E --> K[EKF y estado estimado]
    I[IMU y sensores a bordo] --> K
    V --> D[Selección exclusiva de modo]
    K --> D
    D --> A[Modo 1 · PID en cascada]
    D --> B[Modo 2 · PID de tasas corporales]
    D --> C[Modo 3 · consigna M1–M4]
    A --> M[Mezclador de cuadricóptero]
    B --> M
    M --> L[Arbitraje de seguridad, compensación y límites]
    C --> L
    S[Supervisor y temporizadores de frescura] --> L
    L --> O[Salida de motores autorizada o parada]
```

Las decisiones aprobadas son conservar EKF y PID, reutilizar CRTP con compatibilidad cuando sea viable, mantener la posición independiente del proveedor y aceptar cambios de modo exclusivamente desarmado. El selector publicaría una instantánea completa por ciclo y el supervisor podría inhibirla. El modo 1 reutilizaría las capas existentes de velocidad, actitud y tasa. El modo 2 reutilizaría el PID de tasas y la mezcla, con una ruta explícita para las tres tasas corporales. En el PID actual, roll y pitch pueden sustituir la salida del lazo de actitud, pero `controllerPid()` integra `attitudeRate.yaw` como objetivo de rumbo. El modo 2 requiere una adaptación específica de yaw que conserve el lazo interno y su realimentación. El modo 3 omitiría el mezclador de ejes al generar cuatro solicitudes independientes y pasaría por los límites y la autorización de salida comunes.

Se conserva el **EKF original** como estimador por su ruta ya existente de posición genérica y porque entrega velocidad y actitud al controlador. Las observaciones de posición ayudan a corregir deriva, pero una posición sin orientación no garantiza la observabilidad del rumbo en reposo. El marco, el rumbo inicial y su deriva deberán validarse para el modo 1. El estimador complementario de [`estimator_complementary.c`](../../src/modules/src/estimator/estimator_complementary.c) consume IMU, barómetro y ToF y descarta `MeasurementTypePosition`. El UKF de [`estimator_ukf.c`](../../src/modules/src/estimator/estimator_ukf.c) es una alternativa a evaluar. Su selector de mediciones en esta revisión carece del caso de posición genérica y no ofrece la misma ruta lista para reutilizar.

## Inventario y dependencias

| Clasificación | Componentes y condición |
|---|---|
| Imprescindibles | Arranque, HAL de Crazyflie 2.1, IMU, RTOS, Syslink y CRTP, supervisor, temporización, mapa y driver de motores. Conservar gestión de alimentación, comprobaciones de salud, compensación y parada hasta validar sus dependencias. |
| Reutilizables | Recepción de velocidad global, `setpoint_t`, PID en cascada, PID de tasas, cola y EKF, mezclador de cuadricóptero, telemetría Log/Param y comandos de supervisión CRTP. Las interfaces reutilizadas deben quedar bajo la política de sesión y frescura de Lite. |
| Candidatos a exclusión posterior | Commander de alto nivel, selectores de control heredados ajenos a los tres modos, controladores alternativos, mezclador Flapper y servicios exclusivos de decks de posicionamiento. Evaluar primero Kconfig, referencias de compilación y dependencias de seguridad. |
| Pendientes de evaluación | Evitación de colisiones, sensores auxiliares, diagnóstico de motor, rutas MSP o de pruebas y compatibilidad Log/Param. Revisar quién puede escribir salidas o habilitar diagnósticos antes de definir el perfil final. |

La ruta global depende del estado estimado y del marco de referencia. Los modos 2 y 3 conservan IMU, supervisión y estimación aunque la estimación de posición no gobierne su actuación. La entrada de posición es un productor adicional del estimador. Cualquier exclusión futura requiere auditar las llamadas desde `stabilizer.c`, las opciones de [Kconfig](../../Kconfig) y la diferencia de Flash, RAM, CCM y tests frente a [la referencia](BASELINE.md).

Fuentes oficiales adicionales. [Arquitectura de Commander y consignas](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/sensor-to-control/commanders_setpoints/) · [Protocolo CRTP](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/)

## Camino XYZ implementado

El cliente [crazyflie_lite.py](../../crazyflie_lite.py) serializa muestras en metros y delega el envío en un transporte suministrado por el usuario. En firmware, [`locSrvCrtpCB()`](../../src/modules/src/crtp_localization_service.c) decodifica y valida XYZ convencional, compacta o con edad. `estimatorEnqueuePosition()` copia el mensaje tipado a la cola existente. El [consumidor Kalman](../../src/modules/src/estimator/estimator_kalman.c) comprueba la edad local estimada antes de llamar a [`kalmanCoreUpdateWithPosition()`](../../src/modules/src/kalman_core/mm_position.c). El modelo de medida y sus tres actualizaciones escalares se conservan.

El flujo XYZ no depende de UWB, TDoA ni Lighthouse. El vencimiento se aplica a la fuente CRTP. Se conservan las rutas de posición de decks y el perfil `cf2` completo. Con el perfil automático, enviar XYZ no selecciona el estimador. Una integración posterior deberá confirmar el EKF activo mediante la configuración del firmware antes de depender de la medida. El cliente de esta fase no escribe parámetros ni reinicia la estimación.

## Frontera ejecutable de modo 1 para pruebas

La biblioteca Python entrega tramas a un buzón en memoria. [El módulo C aislado](../../src/modules/src/lite_mode1.c) separa recepción y lectura de la consigna. Valida versión, longitud, sesión, orden, edad, límites y valores finitos. Recibe una instantánea del enlace, el permiso del supervisor y la salud, fecha y generación del EKF. El banco controla esas entradas y registra la salida como una estructura de velocidad en memoria.

En la fase de anfitrión, el objetivo ARM aún no enlazaba este módulo. El banco integrado convierte a grados/s la referencia aceptada, la entrega al decoder moderno y al PID original, y captura `control_t` en memoria. Una segunda prueba usa el permiso del supervisor original para verificar que la parada revoca la referencia antes del PID. El EKF original se comprueba por separado en el banco de localización. La futura unión requerirá definir quién produce la instantánea del EKF y cómo hacer coherente su consumo junto al supervisor. El módulo actual no registra tareas ni instala callbacks de control.

## Integración ARM de diagnóstico

El fragmento [mode1-diagnostics.conf](../../configs/lite-experimental/mode1-diagnostics.conf) activa `CONFIG_LITE_MODE1_DIAGNOSTICS` solo en el perfil `lite`. [Kbuild](../../src/modules/src/Kbuild) enlaza la implementación C compartida y la autoprueba. `stabilizerTest()` ejecuta esa autoprueba con una trama sintética y compara una salida local en memoria. Los bancos de anfitrión compilan la misma fuente. El perfil completo sigue sin enlazarla.

En el bucle normal del estabilizador, [Kalman](../../src/modules/src/estimator/estimator_kalman.c) publica fecha de última predicción e indicador del chequeo original de límites bajo el mismo mutex que la estimación. La copia para el estabilizador se hace dentro de la misma sección protegida que la copia de `state_t`, sin un segundo bloqueo. El estabilizador reutiliza el resultado de la comprobación de supervisor que decide la rama original de motores. Finalmente publica en una palabra de diagnóstico la evidencia copiada y ese permiso. La copia de EKF es coherente con el estado consumido y el permiso corresponde a ese ciclo. Son observaciones de tiempos distintos dentro del ciclo, con edad explícita para la predicción. [Estabilizador](../../src/modules/src/stabilizer.c)

El contrato ARM solo se ejecuta en la autoprueba de arranque. El diagnóstico en vivo es de lectura y carece de salida hacia el contrato, el PID o el comandante. Aún faltan una generación de reinicio con semántica definida, evidencia de convergencia y una frontera temporal validada para conectar de forma segura una fuente de mando.

## Variante lite-bench

`lite-bench` añade un fragmento a `lite-resources`. Mantiene sensores, EKF, PID, CRTP, supervisor, observación del modo 1 y `liteRes`. Kbuild selecciona [un backend de motores sin periféricos](../../src/drivers/src/motors_bench.c) y excluye el controlador y el programador de ESC originales. El mapa de actuadores es nulo en la configuración de plataforma. El supervisor impide armado y niega permiso después de evaluar la parada. El bucle del estabilizador conserva el PID y el diagnóstico, sin ejecutar la rama de pruebas de salud que requiere actuación.

`original`, `lite` y `lite-resources` conservan sus rutas operativas. La sustitución de backend del banco no añade registros de control, parámetros de habilitación ni rutas CRTP nuevas. La configuración de banco es una elección de compilación. [Seguridad](SAFETY.md)
