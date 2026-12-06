# Decisiones de Crazyflie Lite

## 2026-12-04 — Rama de desarrollo

El desarrollo se realiza en `lite`, creada desde `master`. Mantener `master` como referencia permite comparar los cambios de Lite con el punto de partida del fork.

## 2026-12-04 — Referencia y validación del firmware

Se establecerá una referencia del comportamiento original antes de cambiar el firmware para poder detectar regresiones. El script `test_firmware.py` centralizará las pruebas automatizadas. Se distinguirán las comprobaciones de software de las que requieran el Crazyflie físico para que cada resultado indique qué se ha validado.

## Preparación reproducible del entorno

Para la primera compilación local se propone reutilizar el lock original de Pixi. Para repetir la compilación y ambas suites con el entorno de CI se propone fijar la imagen oficial por digest. La ruta nativa con Python 3.14 queda como alternativa sujeta a validar las extensiones SWIG y las dependencias de pruebas. La plataforma `cf2` sirve de ejemplo hasta confirmar la plataforma de referencia.

## Entorno adoptado para la referencia cf2

Se conserva el lock de Bitcraze para compilar y se añade un entorno bloqueado para Ruby, SWIG y las dependencias Python de las pruebas oficiales. Ambas instalaciones quedan dentro del repositorio. La referencia usa `cf2_defconfig`, el destino oficial de la familia confirmada, y registra el perfil de hélices que trae por defecto. Los ajustes para la compilación de anfitrión se aplican solo al invocar los targets de pruebas.

## Alcance funcional confirmado

Crazyflie Lite se destina a Crazyflie 2.1 con control desde Python mediante Crazyradio 2.0. El producto ofrecerá tres modos de vuelo y una interfaz de posición externa independiente del modo y del proveedor.

## Decisiones técnicas aprobadas

- Colectivo del modo 2 y mandos individuales del modo 3 normalizados de 0 a 1. Los mandos de motores representan actuación. La calibración de fuerza queda fuera de este contrato.
- Conservar el EKF y el PID originales. Reutilizar CRTP y mantener la compatibilidad cuando sea posible.
- Permitir cambios de modo exclusivamente desarmado y mantener la independencia del sistema externo de posicionamiento.

## Decisiones pendientes

El [plan de implementación](docs/lite/IMPLEMENTATION_PLAN.md) enumera los puntos pendientes sobre signos por eje, inicialización de rumbo, protocolo, autorización de actuación, plazos de seguridad, límites operativos y recorte de módulos. Los plazos y rangos auxiliares del [modelo de pruebas](docs/lite/TESTING.md) son valores de prueba y no forman parte del contrato de vuelo.

## Criterios para revisar la seguridad original

Se mantiene el código original. Las regresiones de seguridad nuevas constituyen un criterio de aceptación antes de habilitar cualquier actuación experimental. Se propone revisar la puerta de salida, la longitud de comandos de armado, la cobertura de parada en todos los estados y la aritmética del watchdog. Quedan por aprobar el plazo de reacción por modo, el alcance de compatibilidad heredada, los signos de la API y el criterio de alineación y salud del rumbo.

## Recursos y correcciones de seguridad

Se amplía el alcance de Lite a reducir binario, Flash, RAM principal, CCM, CPU, tareas, módulos y dependencias innecesarias. Los objetivos orientativos aprobados quedan sujetos a viabilidad: −20 % de binario y −40 % tanto de RAM principal como de CCM frente a la referencia. Se conservan estabilidad, precisión del control y seguridad. Los criterios de medición y los candidatos se registran en [OPTIMIZATION.md](docs/lite/OPTIMIZATION.md).

Las cuatro correcciones se aplican en las rutas existentes de supervisión, watchdog y driver. El perfil actual conserva todos sus componentes y capacidades. Las exclusiones y la reducción de reservas se evaluarán separadamente después de obtener datos de uso y márgenes.

## Posición XYZ en esta fase

Se conserva el formato CRTP de Bitcraze y se usa una extensión Lite v1 en el canal 3 de localización, libre en el checkout de partida. La edad máxima inicial de 250 ms es un ajuste experimental y no un plazo operativo aprobado. El firmware usa el reloj de recepción y la edad declarada para validar el consumo en cola. Quedan pendientes negociación de compatibilidad, frescura durante el transporte, procedencia de las muestras y condiciones de rumbo y salud del estimador. La ruta de XYZ genérica no necesita TDoA, pero el perfil actual conserva sus módulos.

## Modo 1 y variantes de compilación

Se mantiene el PID original para la evaluación de velocidad global. La interfaz futura deberá validar edad, marco, unidades y valores de consigna antes de renovarla. Quedan por aprobar el método de alineación inicial, umbrales de validez y recuperación del EKF, compatibilidad del decoder de yaw y el mecanismo de secuencia y edad verificable. Los perfiles `sin-loco` y `xyz` son experimentales. En esa fase, la selección por defecto era `original`.

## Perfil mínimo Lite y aprobación del modo 1

El perfil `lite` combina exclusiones por Kconfig y conserva la compilación completa `original` como referencia. Las exclusiones se miden individualmente frente a `xyz` y se comprueba la compilación acumulada. Se retienen los mecanismos de supervisión, las IMU y los servicios de respaldo cuya necesidad sigue en evaluación. [Inventario y mediciones](docs/lite/OPTIMIZATION.md)

Se propone una API Python en m/s y rad/s con marco global fijo y yaw positivo dextrógiro. Quedan para aprobación la tolerancia de alineación, la compatibilidad con el decoder que invierte yaw, las ventanas de validez y recuperación del EKF y la política de sesión, latencia y pérdida de mando. [Propuesta de contrato](docs/lite/INTERFACES.md)

## Convenciones aprobadas y perfil principal de pruebas

Las velocidades lineales se expresan en m/s y el yaw en rad/s sobre un marco global fijo y dextrógiro con +Z hacia arriba. La adaptación CRTP conserva las convenciones internas de Bitcraze y compensa el signo del formato heredado. El modo 1 requiere un rumbo inicial conocido y un EKF válido y reciente. El adaptador de esta fase solo se ejecuta en el banco.

`lite` pasa a ser el perfil principal de pruebas específicas. `original` se conserva como referencia de regresión. Las tolerancias de alineación y deriva, las ventanas de validez y recuperación, la incertidumbre de reloj y el uso de compatibilidad heredada en operación siguen pendientes de validación y aprobación. [Contrato del modo 1](docs/lite/INTERFACES.md)

## Interfaz de modo 1 ejecutable en anfitrión

Se concretan la confirmación explícita del rumbo, el requisito de EKF válido y reciente, el orden por sesión y secuencia, la frescura desde captura y la recuperación sin rearmado automático. Para el banco se elige un buzón binario privado con reloj compartido y una máquina de estado C enlazada solo en anfitrión. Los 3° y 2° siguen siendo valores exploratorios. Quedan por validar el transporte real, el presupuesto de reloj y latencia, la convergencia del EKF y la medición de deriva. [Contrato](docs/lite/INTERFACES.md)

## Integración ARM de solo diagnóstico

La implementación del contrato pasa a Kbuild con una opción exclusiva del perfil Lite. Se comparte código fuente con el anfitrión. En ARM, una autoprueba usa datos sintéticos y una salida local, mientras que el estabilizador publica de forma pasiva una observación coherente con la copia del EKF y el permiso del mismo ciclo. La propuesta CRTP de 29 bytes requiere acordar negociación, semántica de sesión y reinicio, incertidumbre de reloj y evidencia de salud del EKF. [Arquitectura](docs/lite/ARCHITECTURE.md) · [Interfaces](docs/lite/INTERFACES.md)

## Banco de lectura y recursos dinámicos

Se usa el transporte de bajo nivel de cflib porque el cierre de la API de alto nivel envía una consigna. La suite física es optativa y requiere confirmar URI y retirada de hélices. La instrumentación de heap, pila e inactividad queda en el perfil `lite-resources`, separado de Lite predeterminado. El RTT y la recepción de telemetría no resuelven por sí solos el sincronismo ni la edad de captura. [Pruebas](docs/lite/TESTING.md) · [Recursos](docs/lite/OPTIMIZATION.md)

El enlace de referencia se caracterizó en reposo sin hélices. Se conservan las mediciones de RTT y sus condiciones como referencia de comparación. La evidencia disponible no fija aún los límites de edad, espera o recuperación del modo 1. [Referencia física](docs/lite/TESTING.md)

## Punto de control de flasheo

El candidato de recursos pasa las pruebas de anfitrión y la auditoría de enlace, pero no se presenta para autorización de flasheo mientras conserve autoarmado y PWM de arranque con motores conectados. Se propone revisar una variante no actuante con armado explícito y barrera de salida verificada, conservando el perfil de referencia. La imagen oficial `2026.08` se verificó como recuperación de STM32. [Punto de control](docs/lite/TESTING.md)

## Variante no actuante de banco

Se separa `lite-bench` de los perfiles operativos mediante selección de backend en compilación, rechazo de armado y conservación de la parada y watchdog originales. Para el primer diagnóstico se propone aislamiento de motores y entrada fría para que el firmware anterior, el bootloader y el firmware oficial de recuperación queden cubiertos por una barrera física. Quedan pendientes autorización, comprobación eléctrica y mediciones dinámicas. [Seguridad](docs/lite/SAFETY.md)

## Corrección pendiente de la sonda de pila

La ventana de recursos se interrumpió al activar `liteRes`. El análisis confirmó que buscar la tarea por su nombre completo excede el límite de FreeRTOS. La siguiente revisión debe estudiar pasar los handles de tarea existentes y cubrir ese camino con una regresión. El firmware instalado sigue siendo el artefacto autorizado y cualquier nueva programación requiere su propio punto de control. [Recursos](docs/lite/OPTIMIZATION.md)

## Identificadores de la sonda liteRes

Se conservan los handles de creación del estabilizador y Kalman durante todo el arranque. Esta opción evita nombres ambiguos, no requiere tareas auxiliares y mantiene un único lugar de publicación por tarea. La ausencia de handle se informa mediante un centinela. La frecuencia de 1 Hz sigue siendo un parámetro de diagnóstico y su coste se medirá cuando se autorice la prueba física.

## Discrepancia de identidad en bootloader

El cotejo exacto con el UID del ensayo anterior bloqueó la escritura del candidato corregido. La coincidencia de protocolo y geometría no basta para continuar. Queda pendiente confirmar inequívocamente la identidad del STM32 antes de retomar el procedimiento, sin sustituir el UID esperado por el observado sin aclarar la discrepancia. [Punto de control](docs/lite/TESTING.md)

## Seguridad eléctrica, electrónica y física permanente

La política de hardware y las listas previas y posteriores se aplican a cada sesión, unidad y revisión. Se exige trazabilidad de la revisión física, fuentes oficiales, límites, riesgos y evidencias. La inhibición por software complementa el aislamiento físico. Las intervenciones y cada artefacto de flasheo requieren sus propias confirmaciones y autorizaciones. [Política y auditoría](docs/lite/HARDWARE_SAFETY.md)

## Fuente de identidad STM32

Se propone usar los parámetros de solo lectura `cpu.id0/id1/id2`, vinculados a la unidad física, y mantener por separado los controles de modelo, geometría, destino y hash. La investigación de GET_INFO no sustituye el control previo de identidad ni autoriza escritura o acceso físico. [Evidencia y procedimiento](docs/lite/STM32_IDENTITY.md)

## Referencia local de identidad de la unidad Rev.B1

Se acepta como referencia de esta unidad el UID de aplicación verificado en dos conexiones. Su valor completo queda fuera de Git. La continuidad física al bootloader y el hash de contenido son controles complementarios. Se conserva el registro de los valores heredados discrepantes y se exige una nueva aprobación antes de programar. [Registro](docs/lite/STM32_IDENTITY.md)

## Confirmación de escritura en el banco

El intento con envío único se detuvo durante la primera carga de búfer y antes de pedir una escritura en Flash. Un ACK de radio y una confirmación STM32 de `WRITE_FLASH` son comprobaciones distintas. Se conserva el programa como evidencia histórica y queda prohibido su uso físico. [Registro del intento](docs/lite/TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)

## Programación oficial y mínima modificación

Se adopta `cfloader` de Bitcraze sin modificaciones para la programación del proyecto. El alcance se limita a `stm32-fw`, con verificación de identidad, integridad, seguridad eléctrica y recuperación. El equipo dedica el desarrollo a Crazyflie Lite y limita la automatización a comprobaciones, autorización, ejecución controlada, verificación, diagnóstico y registro. Se conservan intactos el Crazyradio, nRF51 y bootloader. Un cargador propio es una excepción que requiere justificación técnica y aprobación explícita previa.

La evaluación de software recomienda una única invocación en frío, seguida de una comprobación de arranque y una lectura independiente mediante la API oficial. La autorización del ensayo debe contemplar las retransmisiones internas y el reinicio automático. El cliente puede repetir la misma solicitud y el STM32 0x10 puede volver a ejecutar el borrado y la escritura. Si el punto de control exige parar ante la primera respuesta interna perdida, comprobar en el mismo enlace de escritura o leer antes del reinicio, la CLI evaluada es incompatible y se mantiene la parada. Queda pendiente la sesión física autorizada. [Evaluación y procedimiento](docs/lite/HARDWARE_SAFETY.md#programación-y-recuperación)
