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
