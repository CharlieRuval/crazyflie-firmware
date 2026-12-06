# Banco de pruebas de Crazyflie Lite

Desde la raíz del repositorio, con los submódulos recursivos inicializados:

```bash
python3 test_firmware.py
python3 test_firmware.py --suite simulated
python3 test_firmware.py --suite official --timeout 600 --json .cache/crazyflie-lite/informe.json
```

La ejecución por defecto usa el perfil `lite` e incluye las suites Python, la compilación `cf2`, las pruebas oficiales y los bancos C del proyecto. `--profile original` ejecuta esa misma matriz con el perfil completo. `--suite official` ejecuta solo compilación y suites oficiales del perfil completo por defecto. La simulación usa la biblioteca estándar de Python. La fase oficial reutiliza [el script de referencia](../../tools/build/lite-baseline), Pixi y ambos archivos de bloqueo ya existentes. Puede necesitar red si los paquetes aún no están disponibles en la caché. Los targets oficiales necesitan que la ruta `build` esté libre mientras se ejecutan.

El informe muestra cada etapa como aprobada, fallida o no ejecutada. El JSON incluye estado por etapa, conteos observados, métricas de compilación, tiempo de ejecución, diagnósticos de timeout y rutas de los logs. De forma predeterminada, informe y logs se guardan bajo `.cache/crazyflie-lite/test-run.*`. El código de salida es 0 al aprobar todas las etapas seleccionadas, 1 cuando alguna falla, vence su tiempo o queda incompleta, 2 ante argumentos inválidos o fallo al escribir el informe y 130 en caso de interrupción de usuario. El tiempo máximo se aplica por subproceso, con hasta tres segundos para el cierre tras una señal de terminación.

## Qué comprueba cada capa

| Capa | Evidencia |
|---|---|
| Modelo de contrato Python | [`tests_lite/simulation.py`](../../tests_lite/simulation.py) inyecta reloj manual, transporte en memoria y salida falsa con historial. [`tests_lite/test_contract.py`](../../tests_lite/test_contract.py) comprueba rangos, valores especiales, mensajes defectuosos, transiciones, vencimientos, reconexión y prioridad de parada. |
| Firmware original | Se compila el perfil `cf2` y se ejecutan los targets oficiales `unit` y `test_python`. Se registran Flash, RAM, CCM, tamaño de binario, tiempos y hashes para comparar con [la referencia](BASELINE.md). |
| Regresión de seguridad en C | [`tests_lite/c/`](../../tests_lite/c/build_and_run) compila código original con el GCC nativo de Pixi y el `autoconf.h` del build de la misma ejecución. Inyecta reloj, recepción CRTP y el callback PWM sin radio ni dispositivos. El JSON incluye resultados individuales. |
| Actuación integrada y física | El hardware figura como `not_run`. La regresión C observa el argumento final del callback de PWM, sin ejecutar registros del microcontrolador, FreeRTOS real, etapas de potencia ni DShot. |

El modelo acepta mensajes lógicos serializados como JSON. El formato real de CRTP queda pendiente. Los plazos de 100 ms para comandos y 250 ms para posición, así como los límites auxiliares de velocidad lineal, tasa y posición, son únicamente parámetros del banco. Los modos de velocidad y tasas no calculan actuación en el modelo. El modo de motores escribe exclusivamente en memoria para poder observar precedencia y cortocircuitos de seguridad. Las pruebas no ejecutan el supervisor C de Lite, ni predicen dinámica, estabilidad o distancias de seguridad.

Para ampliar la cobertura de software, añade casos bajo `tests_lite/` con `unittest` y dobles sin hardware. Una fase física futura deberá usar un punto de entrada explícito y separado, con autorización previa. La ejecución actual no autodetecta radios ni importa `cflib`.

## Resultado de infraestructura inicial

La ejecución completa sobre el firmware de `8edf6ff4` aprobó 14 pruebas simuladas, 572 pruebas oficiales C y 23 pruebas oficiales Python. Las pruebas físicas quedaron sin ejecutar. También se verificaron el informe y el estado de salida 1 al forzar un timeout, y el estado 2 al introducir un plazo inválido.

| Métrica `cf2` | Referencia original | Esta fase |
|---|---:|---:|
| Binario | 310 064 bytes | 310 064 bytes |
| Flash | 309 608 bytes | 309 608 bytes |
| RAM principal | 102 764 bytes | 102 764 bytes |
| CCM | 55 640 bytes | 55 640 bytes |
| Compilación limpia con 24 trabajos | 10,379–13,558 s | 9,459 s |

El SHA-256 de `.config` coincide con la referencia. El SHA-256 de `cf2.bin` es `b768b04077055f108facc8e4e2abe6ae93814bab9f6c7266be466778411f6a6f`. La comparación byte a byte detectó 16 diferencias, todas localizadas en la cadena y los campos numéricos de revisión Git. Los avisos ya documentados de compilación de los bindings (Make, conversiones de puntero) y de NumPy se repitieron. La falta de etiquetas Git produjo el aviso habitual de versión `NA`.

## Resultado histórico de regresiones de seguridad en C

Sobre el firmware original compilado en `bf98043a`, pasaron la compilación `cf2`, las 14 pruebas simuladas, las 572 pruebas oficiales C y las 23 pruebas oficiales Python. La regresión C nueva ejecutó **35 comprobaciones: 19 aprobadas y 16 fallidas**. La ejecución completa devolvió 1 y las pruebas físicas quedaron sin ejecutar.

Doce fallos corresponden a los cuatro canales con los tres tipos de sobreescritura. Los cuatro restantes son el mensaje de armado incompleto, la parada en `Landed`, la activación del watchdog en el tick cero y la expiración prematura antes del wrap. En [Seguridad](SAFETY.md) se describen las condiciones del banco y las propuestas de corrección. La suite conserva estos fallos visibles en el informe y en el código de salida.

| Métrica `cf2` | Referencia original | Regresión actual |
|---|---:|---:|
| Binario | 310 064 bytes | 310 064 bytes |
| Flash | 309 608 bytes | 309 608 bytes |
| RAM principal | 102 764 bytes | 102 764 bytes |
| CCM | 55 640 bytes | 55 640 bytes |
| Compilación limpia con 24 trabajos | 10,379–13,558 s | 9,883 s |

El SHA-256 de `.config` coincide con [BASELINE.md](BASELINE.md). El binario tiene SHA-256 `e54e6e572f4dd61405686b624a51f4d8d9d14c3abc9b17e25caf93a70c7217eb`. La comparación con la referencia local limitó las diferencias a los campos de revisión Git y al indicador de árbol modificado, ya que el runner estaba en edición al compilar.

## Resultado tras las correcciones de seguridad

`python3 -B test_firmware.py` devolvió **0**. Pasaron 14 pruebas simuladas, 572 pruebas C oficiales, 23 pruebas Python oficiales y **43 comprobaciones C de seguridad**. Las 43 incluyen las 35 del banco original y ocho nuevas comprobaciones de bordes del watchdog, prioridad de emergencia y recuperación. El informe conserva el estado `not_run` para el hardware.

Con el mismo `cf2_defconfig` y la toolchain de la referencia, la compilación limpia tardó 9,786 s. El binario y Flash aumentaron 160 B y la RAM principal aumentó 32 B. El uso de CCM se mantuvo. El desglose de secciones, los denominadores y el inventario por módulo están en [OPTIMIZATION.md](OPTIMIZATION.md).

## Resultado de recepción de posición externa

`python3 -B test_firmware.py` devolvió **0**. Pasaron las **652 comprobaciones existentes** (14 de contrato simulado, 43 de seguridad C, 572 C oficiales y 23 Python oficiales) y **27 nuevas**.

| Capa nueva | Resultado y cobertura |
|---|---|
| Transporte Python | 7 aprobadas. Inyección en memoria, bytes de ambos formatos, unidades y signos, captura obsoleta, futura o duplicada y fallo de envío. |
| Decodificadores C | 15 aprobadas. Paquetes reales, edad, tamaños, valores no finitos, precisión en metros y compatibilidad compacta, de pose y de parada heredada. |
| EKF original en C | 5 aprobadas. Corrección XYZ, conservación del rumbo en el caso ensayado, vencimiento en cola, desbordamiento de reloj y ruta de deck sin cambio. |

El banco C incluye los fuentes originales y el módulo real de medida de posición. Simula el transporte, la cola a la entrada y el reloj. Ejecuta el despacho de posición del EKF con las rutinas numéricas reales. Las pruebas no reproducen la planificación RTOS, los retrasos del radio ni el comportamiento de vuelo. El informe conserva el estado `not_run` para hardware y separa `python_position` y `c_localization` de `simulated` y `c_safety`. [Banco C](../../tests_lite/c/localization_regression.c) · [Pruebas del cliente](../../tests_lite/test_external_position.py)

## Preparación del modo 1

La ejecución completa incorpora cinco casos de contrato y doce comprobaciones sobre C original, además de las 679 comprobaciones anteriores del perfil original. La opción `--profile {original,sin-loco,xyz}` selecciona la configuración de compilación a evaluar. `--suite simulated` ejecuta únicamente las suites Python. Los perfiles experimentales tienen log, MAP, ELF, hash, informe JSON y tiempo de compilación independientes.

| Capa | Evidencia |
|---|---|
| Contrato Python | Validez de consignas por eje, ausencia de posición al armar, reordenamiento, timeout con XYZ activa y parada prioritaria. El reloj y la salida son dobles. |
| C original en anfitrión | Decoders moderno y legado, rotación por rumbo, realimentación de velocidad y tasa, respuesta del mando vertical, integración de yaw y salida nula al inhibirla el supervisor. Se examina también la admisión de valores no finitos por el decoder original, sin entregarlos al PID. |
| Simulación del comportamiento físico | Esta fase usa estados sintéticos y observa consignas internas y salidas en memoria. Una simulación con dinámica de vuelo e incertidumbre de sensores queda pendiente. No hay evidencia de precisión de trayectoria o estabilidad de vuelo. |

El host GCC emite un aviso en `fullStateDecoder()` al compilar la unidad de traducción del decoder genérico. Ese camino no se ejecuta en las pruebas del modo 1. Ninguna de las pruebas nuevas carga módulos de radio ni enlaza un driver de motores en el ejecutable del PID.

### Resultados por perfil

| Perfil `cf2` | Contrato Python | Cliente XYZ Python | Unitarias C oficiales | Python oficiales | C seguridad | C XYZ y EKF | C modo 1 | Total aprobado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `original` | 19 | 7 | 572 | 23 | 43 | 20 | 12 | **696** |
| `sin-loco` | 19 | 7 | 553 | 23 | 43 | 20 | 12 | **677** |
| `xyz` | 19 | 7 | 441 | 23 | 43 | 20 | 12 | **565** |

El perfil original conserva las 679 comprobaciones anteriores y suma 17 nuevas. Los 19 casos específicos de TWR y TDoA quedan fuera del flujo oficial de `sin-loco`. En `xyz` quedan fuera además 112 casos específicos de Lighthouse. Son omisiones de configuración, sin fallos en las suites que se ejecutaron. Las pruebas Python originales y los bancos C de seguridad, localización y modo 1 pasan en las tres configuraciones. Las pruebas físicas quedaron sin ejecutar.

## Perfil Lite y disponibilidad del EKF

El oráculo de pruebas del modo 1 añade cuatro casos de disponibilidad, alineación, reinicio, edades independientes y validez numérica. Se verifica la recuperación con evidencia de la nueva generación. Los umbrales del oráculo son valores sintéticos, sin aplicación al firmware. Los candidatos con PID exclusivo añaden una prueba C de rechazo de la selección de un controlador alternativo.

Ejecutar desde la raíz con Pixi, uno a la vez porque las suites oficiales usan la ruta temporal `build/`.

```bash
for profile in original xyz pid ekf decks sin-hlc pid-ekf pid-ekf-decks lite; do
    python3 -B test_firmware.py --profile "$profile"
done
```

Durante la preparación se corrigieron dos problemas del banco: una ejecución coincidió con una edición del script y el test del selector se compilaba también en perfiles con bindings de controladores alternativos distintos en anfitrión. Las ejecuciones finales usan un script estable y enlazan el selector solo donde aplica la prueba PID exclusiva.

### Exclusiones justificadas

Todos los candidatos parten de `xyz`. Kconfig deja fuera de sus suites oficiales C 131 casos de controladores de decks de posicionamiento excluidos.

- Loco, TWR y TDoA (19 casos). Archivos `test_lps_twr_tag.c` y `test_tdoaEngine.c`.
- Lighthouse (112 casos). Archivos `test_lighthouse_core.c`, `test_lighthouse_deck_flasher.c`, `test_lighthouse_storage.c`, `test_lighthouse_geometry.c`, `test_pulse_processor.c`, `test_pulse_processor_v1.c` y `test_pulse_processor_v2.c`.

Los casos y archivos permanecen en la suite del perfil completo. Las pruebas autónomas de BCCam, encuadre CPX, planificador y controladores alternativos que admite el entorno anfitrión siguen ejecutándose según su configuración de pruebas. Su resultado no implica que esos servicios estén enlazados en Lite. Las pruebas físicas siguen fuera de la ejecución.

### Suites ejecutadas

| Perfil | Modelo Python | Cliente XYZ | C oficiales | Python oficiales | C seguridad | C localización | C modo 1 | Total aprobado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `original` | 23 | 7 | 572 | 23 | 43 | 20 | 12 | 700 |
| `xyz` | 23 | 7 | 441 | 23 | 43 | 20 | 12 | 569 |
| `pid` | 23 | 7 | 441 | 23 | 43 | 20 | 13 | 570 |
| `ekf` | 23 | 7 | 441 | 23 | 43 | 20 | 12 | 569 |
| `decks` | 23 | 7 | 441 | 23 | 43 | 20 | 12 | 569 |
| `sin-hlc` | 23 | 7 | 441 | 23 | 43 | 20 | 12 | 569 |
| `pid-ekf` | 23 | 7 | 441 | 23 | 43 | 20 | 13 | 570 |
| `pid-ekf-decks` | 23 | 7 | 441 | 23 | 43 | 20 | 13 | 570 |
| `lite` | 23 | 7 | 441 | 23 | 43 | 20 | 13 | 570 |

Todas las ejecuciones finales de `test_firmware.py` devolvieron 0. [Mediciones por perfil](OPTIMIZATION.md)

## Lite como perfil principal

```bash
python3 -B test_firmware.py
python3 -B test_firmware.py --profile original
```

El primer comando valida Lite y el segundo conserva la referencia completa. Para compilar sin ejecutar las suites, usa `tools/build/lite-baseline cf2 --profile lite`. El script fija la herramienta y el lock de Pixi, parte de `cf2_defconfig`, aplica los fragmentos Lite y verifica cada selección resuelta por Kconfig. Cada compilación genera un directorio con MAP, ELF, binario y hashes.

La traza C dura un segundo. Se prescribe una rampa de velocidad estimada X de 0 a 0,30 m/s y un rumbo que evoluciona a +30°/s, con consigna constante de 0,30 m/s y +30°/s. El PID integró **29,99992°** de referencia y la diferencia máxima respecto al rumbo sintético fue **0,03005°**. La salida de empuje permaneció finita y dentro de rango. Las velocidades y el rumbo medidos son entradas prescritas; la prueba comprueba la respuesta del controlador y su discretización, no estima el error de vuelo. Se comprobaron aparte la inhibición entre ticks del PID y la salida nula bloqueada ante consignas repetidas.

| Perfil | Modelo Python | Cliente XYZ | C oficiales | Python oficiales | C seguridad | C localización | C modo 1 | Total aprobado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `lite` | 29 | 7 | 441 | 23 | 43 | 20 | 18 | **581** |
| `original` | 29 | 7 | 572 | 23 | 43 | 20 | 17 | **711** |

Ambos comandos devolvieron 0. Se compararon los registros de Unity por archivo. Lite omite los 131 casos oficiales de los nueve archivos de Loco y Lighthouse detallados arriba y suma un caso C propio que comprueba el rechazo de controladores alternativos cuando solo se compila PID. El saldo es de 130 comprobaciones. El informe JSON conserva el estado `not_run` de la suite física en ambos perfiles.

## Contrato C aislado y cliente Python del modo 1

`python_mode1` cubre el buzón y codificador Python, el vector binario compartido con C, la validez de sesión y parámetros, y el rechazo de capturas y valores inválidos. `c_mode1_contract` construye un ejecutable de anfitrión con el propio validador C. Comprueba longitud, versión, valores, sesión, secuencia, reloj, límites exactos de edad, recuperación con armado explícito y prioridad del supervisor y de la parada. Su único resultado de control es una estructura de velocidad en memoria. Los casos de borde usan 100 ms para la consigna y 50 ms para la muestra del EKF como valores sintéticos. `c_mode1` y `c_safety` conservan la cobertura sobre los componentes originales.

Se usan los mismos comandos de los perfiles Lite y completo de la sección anterior. Con `--suite simulated` se ejecutan las suites Python y el informe marca las suites C como `not_run`. Los 131 casos oficiales de Loco y Lighthouse se conservan en el perfil completo. Las pruebas físicas siguen excluidas en ambos perfiles.

Dos casos adicionales en `c_mode1` recorren la referencia desde el contrato C hasta el PID original con una estimación sintética. Verifican empuje interno positivo y los signos esperados de cabeceo y yaw. Al activar la parada en el supervisor original, la lectura del contrato se inhibe y el PID recibe una consigna nula. El banco integrado no enlaza el driver de motores. El aviso de GCC sobre `quatdecompress` en el decoder original ya aparecía en la fase anterior y se conserva registrado.

| Perfil | Comprobaciones conservadas | Cliente modo 1 | Contrato C aislado | C integrado adicional | Total |
|---|---:|---:|---:|---:|---:|
| `lite` | 581 | 4 | 32 | 2 | **619** |
| `original` | 711 | 4 | 32 | 2 | **749** |

## Contrato compartido y auditoría ARM

`c_mode1_contract` compila en anfitrión la misma implementación que Kbuild y ejecuta la autoprueba de arranque con entradas sintéticas. También comprueba la palabra de diagnóstico con predicción ausente, cruce del contador y permiso del supervisor independiente. `c_mode1` mantiene las pruebas del contrato con el PID y el supervisor originales y salidas simuladas. El empaquetado del diagnóstico y la autoprueba se ejecutaron en anfitrión. La ejecución en STM32 y el comportamiento temporal de sus tareas quedan pendientes.

`arm_mode1` comprueba en el ELF y MAP que el contrato queda enlazado en Lite y ausente en el perfil completo. También comprueba la conservación de PID, EKF, supervisor y parada. La compilación ARM y la inspección de artefactos son comprobaciones estáticas. El conjunto físico figura como `not_run`.

| Perfil | Conservadas | Nuevas en C | Auditoría ELF/MAP | Total |
|---|---:|---:|---:|---:|
| `lite` | 619 | 3 | 1 | **623** |
| `original` | 749 | 3 | 1 | **753** |

En ambos perfiles se conservan las 43 regresiones de seguridad. Las exclusiones oficiales de Lighthouse y Loco de Lite siguen siendo las mismas. En el desensamblado Lite se comprobó la llamada de `stabilizerTest` a `liteMode1SelfTest`. El banco de software confirma el orden de las transiciones y la prioridad del supervisor, y la ejecución del camino de arranque en el microcontrolador sigue sin probarse.

## Diagnóstico físico sin hélices

El perfil habitual de `test_firmware.py` ejecuta solo software. El diagnóstico físico exige la URI exacta ya configurada y autorización expresa tras confirmar las intervenciones del apartado de seguridad. Pixi ya incluye `cflib` 0.1.31 en el lock. La detección USB se hace primero con `lsusb -d 1915:7777` en la VM, sin buscar drones. La enumeración USB y el permiso para abrir el dongle son comprobaciones distintas.

```bash
python3 -B test_firmware.py --suite physical --radio-uri "$URI_CONFIRMADA" \
    --confirm-no-propellers --json .cache/crazyflie-lite/physical.json
```

El informe registra la URI confirmada, identidad y versión devueltas por el firmware, versión de cflib, cierre del enlace, errores, 30 ecos con tamaño fijo y una ventana de telemetría de 5 s nominalmente a 10 Hz. Se guarda cada RTT válido, mediana, percentil 95 por rango más próximo y desviación típica poblacional. El contador de ecos sin respuesta dentro del plazo es pérdida observada de transacciones y no distingue radio, USB, sistema operativo ni tareas del firmware. La frecuencia recibida es el número de tramas válidas dividido por la duración observada. Se conservan el timestamp de firmware de 24 bits y el tiempo monotónico relativo de recepción. Para repetir, anotar distancia, canal, tasa, deck, batería y marco de ensayo, y cerrar los demás clientes antes de empezar. La conexión y el cierre de software se registran por separado de una desconexión provocada o de una reconexión.

### Ensayo de enlace previo a la programación

Propuesta de solo lectura para una futura sesión autorizada de Rev.B1 con los cuatro motores aislados. Mantener el mismo Crazyradio, puerto USB, asignación a VMware, posición física y condiciones de radio previstos para el flasheo. Verificar que Ubuntu ve el dongle y que hay acceso al nodo USB. Confirmar que no habrá suspensión ni reasignación del USB y cerrar otros clientes.

1. Con la aplicación en marcha, usar el driver oficial de radio de cflib y las funciones existentes `Diagnostics.identify()`, `read_stm32_uid()`, `read_supervisor()` y `measure_echo()`. Pedir 30 ecos a la URI confirmada y registrar los RTT individuales, mediana, p95, desviación, pérdidas, errores y cierre. Usar solo esas consultas. La suite física general intenta abrir `liteRes` si lo encuentra y la imagen anterior tiene un fallo conocido en esa ruta. [Diagnóstico existente](../../tools/diagnostics/physical.py) · [Fallo de la primera imagen](#primer-arranque-físico-de-lite-bench-5-de-diciembre-de-2026)
2. Con confirmación separada para el bootloader frío, aprovechar la lectura completa de la imagen instalada como prueba del enlace que se usará para programar. Registrar duración, número de páginas completas, SHA-256, errores y cierre. Una lectura incompleta, una pérdida observada de ecos, un error USB, una reconexión inesperada o una diferencia de identidad o contenido detienen el procedimiento. La lectura puede ocultar retransmisiones internas de fragmentos. Las medidas describen el enlace en reposo y no acreditan el margen durante el borrado de Flash ni la latencia unidireccional.

No ejecutar consignas, escrituras de parámetros, bloques de recursos ni pruebas de pérdida deliberada en este ensayo. [Procedimiento oficial evaluado](HARDWARE_SAFETY.md#procedimiento-recomendado-con-cfloader)

### Validación posterior de la imagen Lite en el STM32

1. Confirmar que el firmware instalado y el modelo se identifican y conservar la referencia física con el equipo inmóvil, sin hélices y con el deck documentado. Preparar una copia local de la versión oficial `cf2` a la que se podría volver.
2. Compilar con `tools/build/lite-baseline cf2 --profile lite-resources`. Guardar commit, configuración, SHA-256, ELF y MAP. Mantener `lite` como perfil de regresión y repetir los ensayos con condiciones y tasas equivalentes.
3. Tras autorización específica de flasheo, usar el bootloader de radio por la URI confirmada y seleccionar el binario `cf2.bin` para el destino `stm32-fw`. La actualización de nRF, Crazyradio o deck se trata por separado. Tras reiniciar, verificar versión, telemetría, autoprueba y que el equipo permanezca sin hélices y desarmado.
4. Si el arranque falla, detener los ensayos. Con autorización, entrar en modo frío de recuperación con el equipo aislado de otros Crazyflies, seleccionar una versión oficial compatible en CFclient y esperar el fin de programación antes de reiniciar. Repetir primero el diagnóstico de lectura. [Flasheo oficial](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/building-and-flashing/build/) · [Recuperación oficial](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/userguides/recovery-mode/)

Las pruebas de protocolo sin hardware verifican el bloqueo de puertos de actuación, el filtrado de respuestas de identificación y el borrado del bloque temporal propio. La validación en anfitrión no mide el enlace USB o radio. El ensayo físico se realizó tras confirmar las intervenciones. Las mediciones se registran abajo.

### Referencia física del 4 de diciembre de 2026

Crazyflie 2.1 inmóvil, sin hélices, en Ubuntu sobre VMware, con Crazyradio 2.0 y canal 80 a 2 Mbit/s. La distancia y la instalación efectiva del deck durante el ensayo no se midieron. USB enumeró `1915:7777` con descriptor `bcdDevice 5.02`. El dispositivo solo era legible inicialmente desde la cuenta. Se verificó una ACL de lectura y escritura temporal aplicada por el usuario al nodo. Tras apagar el dron y desconectar el Crazyradio, se comprobó que desapareció el nodo y, con él, la ACL.

El Crazyflie informó firmware **`2026.08 +4`** y protocolo **12** en las dos conexiones. Cada corrida creó y borró su bloque de log y cerró el transporte. No se registraron errores de enlace ni expiró el plazo global.

| Corrida | Ecos recibidos | Mediana RTT | p95 RTT | Desviación RTT | Telemetría | Batería |
|---|---:|---:|---:|---:|---:|---:|
| Inicial | 30/30 | 3,982 ms | 5,042 ms | 0,498 ms | 50 tramas en 5 s | 4,138 V |
| Reconexión | 30/30 | 4,024 ms | 4,826 ms | 0,484 ms | 50 tramas en 5 s | 4,128–4,133 V |

Se observó aceleración Z de **0,996 a 1,002 g** y giro Z de **−0,376 a +0,395 °/s** en conjunto, con valores redondeados. La lectura `stabilizer.estimator = 1` en la reconexión corresponde al estimador complementario de la enumeración del firmware. El valor cero de `kalman.varPX` no permite evaluar el EKF. El TOC no ofreció `liteDiag.observation` ni los contadores de `liteRes`. Los JSON locales se guardaron en `.cache/crazyflie-lite/physical-reference.json` y `.cache/crazyflie-lite/physical-reference-repeat.json`.

Regresión de preparación aprobada en `lite` (627 comprobaciones), `original` (757) y `lite-resources` (627). Cada perfil conservó las 43 regresiones de seguridad. Las cifras físicas describen dos ventanas cortas en reposo y no fijan plazos operativos.

### Punto de control previo al flasheo del 5 de diciembre de 2026

Objetivo identificado en el ensayo anterior como Crazyflie 2.1, target `cf2`, variante `CF21` con motores con escobillas y sensores BMI088 por I²C y BMP3xx. El artefacto `lite-resources` se compiló desde `911cdcd5` y pasó **627** comprobaciones, incluidas 43 regresiones de seguridad. El ELF confirma el PID y EKF originales, la autoprueba del contrato y la tabla `liteRes`. Los artefactos y el JSON quedan en `.cache/crazyflie-lite/`.

- Artefacto inspeccionado `.cache/crazyflie-lite/cf2.lite-resources.KM4c7pmQ/build/cf2.bin`, **189 348 B**, SHA-256 `5fb1ab7a3b8af3b81e19b01ac04a8a8ec006dcccb533d82bf9cfba972544368d`.
- Recuperación oficial descargada y cotejada con el SHA-256 publicado por GitHub. `.cache/crazyflie-lite/recovery-2026.08/cf2-2026.08.bin`, **306 720 B**, SHA-256 `9b745fe76da30e071ba8e04e6a8535d1dbd747d7ce6ca72d2d3ccf8c18978298`. Es una imagen oficial compatible de recuperación. El equipo reportó `2026.08 +4`, por lo que queda sin confirmar que sea una copia exacta de lo instalado. [Publicación oficial](https://github.com/bitcraze/crazyflie-firmware/releases/tag/2026.08)
- El procedimiento futuro usa `cfloader flash <cf2.bin-validado> stm32-fw -w <URI-confirmada>`. Si falla el arranque, con autorización se aísla el objetivo de otros Crazyflies, se solicita entrar manualmente al bootloader frío y se programa el binario oficial bruto con `cfloader flash <cf2-oficial.bin> stm32-fw`. La recuperación mantiene el alcance STM32. Antes de dejar arrancar firmware oficial con motores conectados hay que resolver sus efectos de arranque. [Herramienta y destinos](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/functional-areas/cfloader/)

**Punto de control bloqueado.** El perfil inspeccionado puede autoarmarse y el desensamblado ARM demuestra que `motorsTest()` llama a `motorsBeep()`. El diagnóstico de radio se mantiene de solo lectura, pero las condiciones no actuantes de arranque no se cumplen. No se conectó con el Crazyflie ni se ejecutaron flasheo, recuperación o mediciones dinámicas.

## Punto de control de lite-bench

Objetivo previsto Crazyflie 2.1 con escobillas, tipo `CF21`, STM32F405, BMI088 por I²C y BMP3xx. El candidato conserva el perfil de sensores de `cf2` y usa el backend sin periféricos. No se conectó ni encendió el dispositivo durante esta fase.

El artefacto se construyó desde la revisión limpia **`9b82eabe`** con `tools/build/lite-baseline cf2 --profile lite-bench`. La ruta es `.cache/crazyflie-lite/cf2.lite-bench.y7aJImH5/build/cf2.bin`, tamaño **178 528 B**, SHA-256 `067eed786090234021d85986c54b10e3e32bfde22173bd805f7b82d91745e086`. La configuración resuelta tiene SHA-256 `591e38c40090f615edb84d03ef38191470a3a64f154f250acdc6c113bb335b9e`.

El banco C verifica arranque, autoprueba, solicitudes máximas y fuera de rango, tonos, parada y reinicialización del backend real del perfil. La regresión C del supervisor cubre solicitudes válidas e incompletas, pérdida de comunicación, parada, watchdog y rechazo en estados preparados para volar. Se conservan las 43 regresiones de seguridad en cada perfil. En banco, tres aserciones esperan el bloqueo adicional al recibir armado válido, armado no canónico y al llegar al límite de watchdog todavía permisivo en operación. El banco integrado de modo 1 comprueba además que el supervisor veta la referencia aun con un estado de vuelo sintético. Se conservan los ensayos del PID aislado.

La auditoría ELF/MAP verifica el backend, el EKF, PID, supervisor, autoprueba del contrato e instrumentación. Comprueba también la ausencia del controlador físico y las rutas de sobreescritura, health y ESC. El objeto de banco carece de símbolos externos. El desensamblado de la imagen candidata muestra que el inicializador escribe un byte de SRAM y que PWM, parada y reset de ESC retornan sin tocar periféricos. El listado local queda en `.cache/crazyflie-lite/cf2.lite-bench.y7aJImH5/bench-disassembly.txt`. Los JSON de suites quedan en `.cache/crazyflie-lite/bench-regression-*.json`.

### Procedimiento propuesto tras autorización expresa

1. Revalidar SHA-256 y destino `stm32-fw`. Confirmar por separado el equipo apagado, retirada de hélices, aislamiento de los cuatro motores y conexión del Crazyradio a la VM. El aislamiento se mantiene durante programación, reinicios y recuperación. Aislar el objetivo de otros Crazyflies antes de entrar al bootloader frío para evitar que la búsqueda seleccione otro equipo.
2. Con confirmación del usuario, entrar directamente al bootloader frío. Así se evita arrancar primero el firmware instalado, que queda fuera de las barreras de Lite Bench. Ejecutar `.pixi/envs/default/bin/cfloader flash <ruta-del-candidato-verificado> stm32-fw`. Usar el binario bruto y un solo destino. No se elige nRF, Crazyradio ni firmware de deck. Evitar interrupciones de alimentación, enlace o USB durante la escritura.
3. Tras reiniciar, usar el diagnóstico de lectura. Confirmar identificación, arranque, EKF, supervisor desarmado y permiso de motores falso. Comparar varias ventanas en reposo con la referencia y confirmar por separado cualquier comprobación eléctrica. Cerrar el enlace y confirmar el apagado y la desconexión.
4. Si falla el arranque, detener el ensayo y solicitar autorización de recuperación. Mantener el aislamiento físico. Confirmar entrada al bootloader frío y usar el mismo destino `stm32-fw` con `.cache/crazyflie-lite/recovery-2026.08/cf2-2026.08.bin`, SHA-256 `9b745fe76da30e071ba8e04e6a8535d1dbd747d7ce6ca72d2d3ccf8c18978298`. Mantener los motores aislados también durante el arranque del firmware oficial, que puede actuar. La imagen oficial `2026.08` es compatible y no se ha verificado como copia exacta de `2026.08 +4`. [Destinos de cfloader](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/functional-areas/cfloader/) · [Recuperación de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-clients-python/master/userguides/recovery-mode/)

| Perfil | Comprobaciones aprobadas | C oficiales | Python oficiales | Regresiones C de seguridad | Pruebas específicas del backend |
|---|---:|---:|---:|---:|---:|
| `lite-bench` | 632 | 441 | 23 | 43 | 5 |
| `lite-resources` | 627 | 441 | 23 | 43 | — |
| `lite` | 627 | 441 | 23 | 43 | — |
| `original` | 757 | 572 | 23 | 43 | — |

Al validar el microcontrolador, la lectura del bit de armado puede hacerse por la consulta de estado CRTP 9/0 del supervisor. Esa consulta aún no forma parte del script de banco físico de la fase anterior. El permiso de motores se contrastará con `liteDiag.observation`. [Protocolo del supervisor](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/crtp/crtp_supervisor/)

En las primeras ejecuciones de `original`, GCC produjo dos errores internos en unidades distintas, el wrapper generado de Python y un mock oficial de Loco. Los registros iniciales quedan como `bench-regression-original-first.json` y `bench-regression-original-second.json`. Se repitió la suite con afinidad a un solo núcleo, sin cambiar el código ni la versión del compilador.

## Primer arranque físico de Lite Bench, 5 de diciembre de 2026

El usuario confirmó ausencia de alimentación, retirada de las cuatro hélices y desconexión de M1–M4. Ubuntu abrió el Crazyradio tras aplicar una ACL temporal. Se confirmó un único Crazyflie en bootloader frío. El cargador identificó el protocolo de familia CF2 `0x10`, destino `stm32 (0xFF)` con 1 024 páginas de 1 024 B y página inicial 16. Se leyó el UID del STM32 y se volvió a comparar en la misma conexión antes de escribir. Solo se programó `stm32-fw`. La lectura de vuelta de los **178 528 B autorizados** coincidió byte a byte y dio SHA-256 `067eed786090234021d85986c54b10e3e32bfde22173bd805f7b82d91745e086`. El otro MCU y los decks quedaron fuera de los destinos de programación.

Tras el reinicio, CRTP informó Crazyflie 2.1, protocolo 13 y etiqueta `NA` de la compilación sin tag. La lectura de vuelta identifica la imagen de forma más precisa que esa etiqueta. `system.selftestPassed=1`, `stabilizer.estimator=2` y la consulta de supervisor devolvió `0x0400`, que confirma ausencia de armado y permiso de vuelo en los bits de estado y High Level Commander deshabilitado. Cincuenta muestras de `liteDiag.observation` mostraron predicción presente, chequeo de límites aceptado, edad de 7 ms y permiso de motores falso. La covarianza `kalman.varPX` aumentó de 0,224 a 1,116 durante esa ventana sin una referencia externa de posición. Esto confirma evolución del estimador y no demuestra convergencia.

| Ensayo | Ecos recibidos | Mediana de RTT | p95 de RTT | Desviación de RTT | Telemetría |
|---|---:|---:|---:|---:|---:|
| Original inicial | 30/30 | 3,982 ms | 5,042 ms | 0,498 ms | 50 tramas en 5 s |
| Original reconexión | 30/30 | 4,024 ms | 4,826 ms | 0,484 ms | 50 tramas en 5 s |
| Lite Bench | 30/30 | 3,432 ms | 4,653 ms | 0,436 ms | 50 tramas en 5 s |

Los ensayos cortos permiten comparar RTT y frecuencia observada en reposo. No permiten atribuir causalidad al perfil, estimar latencia unidireccional ni fijar límites operativos. La batería de Lite Bench marcó 3,933–3,938 V.

Se detuvo el ensayo al activar el bloque `liteRes`. El TOC ofrecía sus seis señales, pero no se recibió ninguna trama de recursos ni confirmación de borrado de ese bloque. El enlace se cerró y el usuario confirmó apagado, desconexión de batería y retirada del Crazyradio. Se verificó la desaparición del nodo USB con la ACL. No se inició otra ventana ni se restauró firmware. Los datos originales se conservan en `.cache/crazyflie-lite/lite-bench-physical-2026-12-05.json` y el registro de programación en `.cache/crazyflie-lite/lite-bench-flash-2026-12-05.log`. Los registros de GCC de la etapa previa se conservaron.

`tools.diagnostics.lite_bench_read` distingue fallos de arranque, armado, EKF y recursos antes de continuar con cada ventana. Las cinco pruebas de protocolo sin hardware pasan, incluida la comprobación de que la consulta de supervisor usa el canal de información 9/0 y que la autoprueba se lee por 2/1. La herramienta conserva datos parciales en JSON cuando detecta una anomalía.

## Punto de control de la corrección liteRes

`c_resources` usa las funciones y la tabla de log reales de la sonda con dobles del kernel. Comprueba handles aún no publicados, una tarea ausente, contextos de nueve y diez caracteres, un contexto inválido y adquisiciones repetidas de los seis contadores. La prueba de protocolo ejecuta creación, inicio, adquisición de una trama de seis palabras y borrado del bloque. También mantiene las regresiones de borrado tras fallo de lectura y rechazo de un bloque ajeno.

El candidato limpio **`c05441f9`** está en `.cache/crazyflie-lite/cf2.lite-bench.7ixj0k9W/build/cf2.bin`, **178 304 B**, SHA-256 `06ab7bd7e782c014802ca3e6cf85cc4a442867856b416d9bbb67df42bb26903a`. ELF y MAP confirman ambos getters, la tabla liteRes y el backend de banco, y excluyen `xTaskGetHandle` y el controlador físico. El desensamblado comprueba que la rama nula genera `0xffffffff` sin invocar el kernel y que las llamadas de PWM, parada y reinicio de ESC retornan sin tocar periféricos. El listado local queda en `.cache/crazyflie-lite/cf2.lite-bench.7ixj0k9W/lite-res-safety-disassembly.txt`.

Para repetir el ensayo una vez autorizado, seguir el procedimiento de bootloader frío y revalidar el UID STM32 antes de programar únicamente `stm32-fw`. Mantener los motores eléctricamente aislados y verificar el hash por lectura de vuelta. Tras confirmar autoprueba, EKF activo y supervisor desarmado, repetir las ventanas de 5 y 15 s en reposo con la sonda a 1 Hz. Confirmar recepción de los seis valores y borrado del bloque después de cada ventana. Interpretar `UINT32_MAX` en los márgenes de pila como tarea no disponible. Ante una nueva anomalía, cerrar el enlace y detener el ensayo. La recuperación oficial `cf2-2026.08.bin` está disponible y su SHA-256 se volvió a verificar. Cualquier restauración requiere autorización específica.

| Perfil | Comprobaciones aprobadas | Regresiones C de seguridad | Regresiones C de recursos |
|---|---:|---:|---:|
| `lite-bench` | 639 | 43 | 5 |
| `lite-resources` | 634 | 43 | 5 |
| `lite` | 629 | 43 | — |
| `original` | 759 | 43 | — |

Los JSON locales se guardaron como `.cache/crazyflie-lite/lite-res-fix-<perfil>.json`. Por el antecedente de errores internos de GCC, `original` se ejecutó con afinidad a un núcleo. Se conservan los registros históricos. El hardware quedó fuera de todas las ejecuciones.

## Verificación física del candidato corregido, 5 de diciembre de 2026

Se verificó el SHA-256 autorizado del candidato `c05441f9` y la disponibilidad de la imagen oficial de recuperación. El usuario confirmó las cuatro hélices retiradas, los cuatro motores aislados y un único Crazyflie en bootloader. Ubuntu abrió el Crazyradio con la ACL temporal. El bootloader informó protocolo `0x10`, STM32 de 1 024 páginas de 1 024 B y página inicial 16. **El UID leído difirió en tres bytes del registrado en el ensayo anterior.** La comprobación de identidad abortó antes de invocar la escritura. La geometría coincidió, pero no identifica por sí sola el dispositivo. La causa de la diferencia no se determinó.

No se ejecutaron escritura, lectura de vuelta ni ventanas de diagnóstico. Los UID completos se conservan en el JSON local `.cache/crazyflie-lite/lite-bench-corrected-preflash-2026-12-05.json` y se mantiene el registro de la comprobación en `.cache/crazyflie-lite/lite-bench-corrected-flash-2026-12-05.log`. Se confirmó apagado, desconexión de la batería y retirada del Crazyradio. Desapareció el nodo USB con la ACL temporal.

El cliente de diagnóstico prepara las ventanas de 5 y 15 s y admite `--extended` para añadir 60 s de recursos a 1 Hz solo si las anteriores pasan. Comprueba los intervalos entre tramas, la relación entre reloj e inactividad, el borrado del bloque y vuelve a consultar supervisor y autoprueba. Los valores brutos se conservan en JSON. En el resumen de pilas, `UINT32_MAX` se representa como `null`. La prueba de software cubre el centinela, el cruce del contador de log de 24 bits y el rechazo de un salto de muestra. Estas verificaciones de anfitrión no validan la adquisición física del candidato.

## Auditoría de identidad STM32 sin hardware

Se reprodujeron ambas cadenas GET_INFO con cflib 0.1.31 y tramas sintéticas. Las pruebas del lector de aplicación cubren orden de bytes y palabras, metadatos de solo lectura, TOC incompleto o ambiguo, respuesta incompleta y patrones de ausencia. Quedan pendientes el UID de aplicación de la unidad y una nueva lectura de Flash, ambas con autorización específica de diagnóstico físico. [Auditoría](STM32_IDENTITY.md)

## Identificación física de solo lectura del 6 de diciembre de 2026

Tres lecturas del UID STM32 concordaron, incluida una tras reconexión. Las consultas de aplicación mostraron supervisor desarmado, autopruebas aprobadas y EKF activo. Se verificó por lectura el SHA-256 de los 178 528 bytes de la primera imagen Lite Bench. No se escribieron parámetros, no se programó firmware ni se ejecutaron las ventanas de recursos. Se cerraron los tres enlaces, el equipo quedó apagado y sin batería y se verificó la desaparición del nodo USB con la ACL temporal. [Condiciones, evidencia y registros](STM32_IDENTITY.md)

## Intento autorizado de Lite Bench corregido, 6 de diciembre de 2026

Se verificaron los hashes del artefacto `c05441f9` de 178 304 B y de la recuperación oficial `2026.08`. En la aplicación del Crazyflie 2.1 Rev.B1 coincidió el UID completo con la referencia local. CRTP devolvió protocolo 13 y etiqueta `NA`, el supervisor informó `0x0400` y se confirmaron la autoprueba y el EKF. En 50 tramas de batería, `pm.state=0` y `pm.vbat` estuvo entre 4,117 y 4,123 V. El bloque temporal se borró correctamente.

Se mantuvo la custodia de la unidad durante la transición al bootloader frío. En el enlace de programación se verificaron el destino STM32 `0xFF`, el protocolo CF2 `0x10`, las 1 024 páginas de 1 024 B, la página inicial 16 y las 10 páginas de búfer. La lectura de los 178 528 B previos devolvió SHA-256 `067eed786090234021d85986c54b10e3e32bfde22173bd805f7b82d91745e086`, que corresponde a la primera imagen Lite Bench.

La herramienta local empleó el cargador de cflib 0.1.31 para leer Flash y una ruta de escritura de envío único, ya que el método estándar puede reenviar `WRITE_FLASH` si falta su respuesta. Nueve controles con transporte simulado comprobaron el envío único, la parada por confirmación ausente o negativa y los límites de páginas. En hardware faltó una confirmación del Crazyradio durante `LOAD_BUFFER` en la primera tanda. Se cerró el enlace antes de emitir `WRITE_FLASH`. El registro conserva cero páginas confirmadas y ninguna solicitud de escritura. El mensaje de error del controlador no distingue la causa del fallo; la ruta de envío único queda sin validar físicamente. [Protocolo del bootloader de Bitcraze](https://github.com/bitcraze/crazyflie2-stm-bootloader#protocol)

| Comprobación | Resultado |
|---|---|
| UID de aplicación, hardware, supervisión y batería | Verificados antes de entrar al bootloader |
| Geometría y contenido anterior de Flash | Verificados en el enlace de bootloader |
| Carga del primer búfer temporal | Detenida por falta de confirmación |
| Programación y lectura de vuelta del candidato | No ejecutadas |
| Arranque del candidato, ecos y ventanas de 5, 15 y 60 s de `liteRes` | No ejecutados |

El directorio local ignorado `.cache/crazyflie-lite/corrected-validation/` conserva `01-application.json` con las 50 muestras originales, `02-programming.json` con las comprobaciones y la parada, `02-programming.log` y el script del intento. El UID completo sigue en el registro local de identidad. La desconexión de la batería y del Crazyradio se confirmó individualmente y Ubuntu verificó la ausencia del nodo USB con la ACL. Cualquier ensayo posterior requiere revisar la comunicación y obtener autorización específica.
