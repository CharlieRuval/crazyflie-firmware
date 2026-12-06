# Registro de cambios de Crazyflie Lite

## 2026-12-04

- Se crea la rama `lite` a partir de `master`.
- Se añaden las instrucciones de trabajo, el estado del proyecto, el registro de cambios y el registro de decisiones.
- Se documentan el inventario de herramientas, las dependencias y las rutas de compilación y pruebas del firmware original.
- Se registra el bloqueo de autenticación HTTPS al publicar la rama.
- Se publica la rama `lite` en el fork y se configura su seguimiento de `origin/lite`.
- Se automatiza la referencia de compilación de `cf2` con Pixi y se documentan sus métricas y pruebas de software.

## Alcance funcional

- Se confirma Crazyflie 2.1 como plataforma y Crazyradio 2.0 como transporte de Python. Se documentan los tres modos de vuelo, la entrada independiente de posición, la arquitectura, los requisitos de seguridad y el plan de implementación.

## Infraestructura de pruebas

- Se registran las decisiones aprobadas y se añade `test_firmware.py` con simulación aislada, integración de las suites originales, timeout e informe JSON.
- Se documentan la comparación con la compilación original y los casos de regresión pendientes para `motorPowerSet`.

## Regresiones de seguridad en código C

- Se documentan las convenciones, el rumbo inicial, la reutilización de CRTP y los criterios temporales.
- Se añade un banco C de supervisor y motores con salida PWM simulada. Las regresiones reproducen fallos del firmware original y el informe mantiene su estado fallido.

## Correcciones de seguridad y alcance de optimización

- La parada prevalece sobre las sobreescrituras de diagnóstico y se aplica también desde el estado aterrizado. Se rechazan solicitudes de armado incompletas y se corrigen la activación y el cálculo de antigüedad del watchdog.
- Se amplía la cobertura de regresión en C y se registra el inventario MAP/ELF y los objetivos permanentes de reducción de recursos.

## Recepción de posición externa

- Se validan los formatos de posición CRTP existentes y se añade una variante XYZ con edad declarada. El EKF aplica el límite de edad al consumir observaciones del servicio.
- Se añade la biblioteca Python de posición externa y se integran pruebas de transporte, decodificación y actualización del EKF.
- Se documentan el perfil mínimo candidato y el impacto medido de la recepción XYZ.

## Validación de velocidad global y perfiles experimentales

- Se añaden regresiones de contrato y pruebas en C del decoder de velocidad global y el PID original, con salidas en memoria.
- Se miden dos perfiles experimentales de `cf2` con cambios de Kconfig y suites aplicables sin habilitar actuación.

## Consolidación del perfil Lite

- Se añaden exclusiones seleccionables de controladores, estimación complementaria, servicios de decks y High Level Commander, con comparación aislada y acumulada.
- Se documentan las métricas verificadas, las pruebas omitidas por Kconfig y las propuestas pendientes para el contrato del modo 1.

## Validación de interfaces del modo 1

- `lite` pasa a ser el perfil principal del banco de pruebas, con `original` disponible para la regresión completa.
- Se prueban la codificación de referencias SI, la frescura y recuperación tras pérdida de validez y la prioridad de seguridad entre actualizaciones del PID.
- Se registran las convenciones aprobadas, la traza sintética del PID y los recursos restantes en Lite.

## Contrato de modo 1 en anfitrión

- Añadidos el buzón Python de consignas SI y el validador C aislado de sesión, secuencia, frescura y autoridad simulada.
- Ampliado el banco con regresiones de compatibilidad binaria, inhibición y recuperación sin rearmado automático. [Pruebas](docs/lite/TESTING.md)

## Diagnóstico de modo 1 en ARM

- Incorporado el contrato C compartido al perfil Lite junto con una autoprueba de arranque y diagnóstico pasivo de EKF y supervisor.
- Añadida una auditoría de ELF/MAP y ampliado el banco de anfitrión. El contrato carece de receptor CRTP y de salida hacia el control del firmware. [Pruebas](docs/lite/TESTING.md)

## Preparación del banco físico de lectura

- Añadida la suite física optativa con identificación, eco, telemetría y JSON, junto con pruebas de protocolo sin radio.
- Añadida instrumentación de recursos en el perfil de banco `lite-resources`. La imagen se prepara para una autorización posterior de flasheo.
- Registrados dos ensayos físicos de lectura con firmware `2026.08 +4`, 60 ecos recibidos y telemetría a 10 Hz. [Referencia física](docs/lite/TESTING.md)

## Auditoría previa al flasheo

- Compilado e inspeccionado el candidato ARM y verificada la descarga de recuperación oficial. Se documentó el bloqueo por autoarmado y PWM de arranque. [Punto de control](docs/lite/TESTING.md)

## Perfil de diagnóstico lite-bench

- Añadido un perfil de recursos con backend sin periféricos, rechazo de armado y bloqueo de rutas de salud y passthrough actuantes.
- Verificadas las barreras en el anfitrión y en los artefactos ARM. Preparado el punto de control con aislamiento físico y recuperación. [Pruebas](docs/lite/TESTING.md)

## Primer arranque físico de Lite Bench

- Programado solo STM32 y cotejado el SHA-256 por lectura de vuelta. Arranque, supervisor y EKF verificados con los motores aislados.
- Caracterizada la comunicación inicial. La medición de recursos se detuvo por un fallo de la sonda de pila del estabilizador. [Resultados](docs/lite/TESTING.md)

## Corrección de la telemetría de pilas de Lite

- Sustituida la búsqueda por nombre por los handles de las tareas estáticas. Añadidas regresiones de callbacks y del ciclo del bloque de log.
- Preparada y auditada una nueva imagen de banco. El ensayo físico queda pendiente de un nuevo punto de autorización.

## Validación física bloqueada por identificación

- El cotejo del UID STM32 impidió escribir el candidato corregido. Se conservaron los registros y se cerró el banco físico.
- Preparadas la ventana opcional de 60 s y la interpretación del centinela de pila en el cliente de lectura.

## Intento autorizado de Lite Bench corregido

- Confirmados el UID de aplicación, el estado desarmado y el hash de la primera imagen Lite Bench en el bootloader frío.
- Detenido el intento por falta de confirmación de radio al cargar el primer búfer. La escritura y las ventanas de recursos quedaron sin ejecutar. Se conservaron los registros del ensayo. [Resultados](docs/lite/TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)

## Política de programación con herramientas oficiales

- Establecido `cfloader` de Bitcraze como primera opción de programación de `stm32-fw`. Auditadas las retransmisiones internas y retirada del uso físico la herramienta personalizada, que se conserva como evidencia. [Política y procedimiento propuesto](docs/lite/HARDWARE_SAFETY.md#programación-y-recuperación)
- Evaluados los duplicados de escritura en STM32 0x10 y los fallos de la CLI con siete casos simulados. Documentados el ensayo de enlace previo y la lectura de vuelta independiente. [Evaluación](docs/lite/HARDWARE_SAFETY.md#programación-y-recuperación)
