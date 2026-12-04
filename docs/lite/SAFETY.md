# Requisitos de seguridad

El supervisor del firmware conserva la autoridad final de armado, desarmado, parada de emergencia e inhibición de motores. Python puede solicitar transiciones. El firmware valida cada solicitud y decide la salida incluso si el host se bloquea.

## Política propuesta

| Suceso | Requisito verificable |
|---|---|
| Inicio, reinicio o reconexión | Sin autoridad sobre motores hasta una nueva selección válida y armado explícito. Invalidar consignas y secuencias de la sesión previa. |
| Pérdida o atraso de consignas | Medir en el firmware la edad de la última consigna aceptada del modo activo. Los mensajes de posición, telemetría y comandos rechazados no renuevan ese temporizador. Inhibir según un plazo acotado y registrar la causa. Para modos 2 y 3 se propone retirar autoridad y solicitar parada segura, sin retener el empuje anterior. En modo 1 se evaluará la reacción original supervisada si la estimación sigue sana y hay una política validada. En caso de incertidumbre aplicar la política de inhibición aprobada. |
| Paquete inválido | Rechazar longitud, versión, modo, sesión, secuencia y valores fuera de límite o no finitos. Rechazar el vector completo al fallar un campo. Registrar contadores acotados, sin refrescar el watchdog. |
| Posición antigua, inválida o incoherente | Controlar por separado edad de llegada, captura y calidad de la estimación. Rechazar saltos incompatibles con la envolvente acordada. Una recepción o un duplicado no prueban frescura de captura. En modo 1, degradar o inhibir cuando el estado deje de ser fiable. En modos 2 y 3, notificar posición inválida y aplicar la política de riesgo de la sesión, sin impedir la recepción de observaciones futuras. Un fallo de IMU o supervisor tiene prioridad en todos los modos. |
| Cambio de modo | Propuesta inicial de transición solo desarmado. Invalidar la consigna previa y restablecer integradores, referencias y estado temporal antes de aceptar comandos del modo nuevo. Exigir confirmación, primera consigna válida y nuevo armado. Rechazar cambios armados y nunca interpretar un paquete de un modo como otro. |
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
