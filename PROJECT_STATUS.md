# Estado de Crazyflie Lite

## 2026-12-04

- Fase de inicialización documental. La rama `lite` parte de `master` en el commit `654832287780a9cd572f4585e126c83653ca4017`.
- El árbol de trabajo estaba limpio antes de crear la rama. Esta fase se limita a los cuatro documentos de coordinación.
- Validación de esta fase mediante revisión de la documentación y comprobaciones de Git. La compilación y las pruebas de software y hardware quedan pendientes de la fase de referencia.

## Preparación de Git y del entorno

- La identidad de Git facilitada por el usuario se configuró y verificó a nivel local. La rama activa era `lite` y el árbol estaba limpio al iniciar la fase. `master` conserva el commit de referencia.
- El primer intento de publicación por HTTPS quedó bloqueado por falta de autenticación. Tras configurar GitHub CLI, `git push -u origin lite` creó la rama remota y configuró `origin/lite` como rama de seguimiento.
- El entorno comprobado es Ubuntu 26.04.1 LTS amd64 con Git 2.53.0, Python 3.14.4, Bash 5.3.9, sed 4.9 y binutils nativo 2.46. Los 13 submódulos recursivos están inicializados en las revisiones registradas.
- Faltan en el PATH Make, GCC/G++ nativos, GCC y binutils ARM, Ruby, Rake, SWIG, Docker, Pixi y Nix. No se detectaron instalados los paquetes `python3-dev` y `python3-venv`. Python ve PyYAML 6.0.3 y setuptools 78.1.1. Están ausentes NumPy, pytest, pip y ensurepip.
- Se revisaron `README.md`, `Makefile`, `scripts/kconfig/Makefile`, `tools/make/targets.mk`, los scripts de `tools/build`, las pruebas, `pixi.toml`, `pixi.lock`, `flake.nix` y los flujos de CI y release. La CI ejecuta pruebas C y Python y compila con `bitcraze/builder`. Los pushes a `lite` no activan el disparador de push que está configurado para `master`.
- Compilación base: GNU Make, GCC nativo para Kconfig, Git, Bash, utilidades de shell, Python 3.7 o posterior, GCC ARM bare-metal, binutils ARM y Newlib con `nano.specs` y `nosys.specs`. Kconfig trae los fuentes generados para la configuración por defecto. Ncurses de desarrollo se reserva para `menuconfig`. El analizador ELF de esta revisión usa la biblioteca estándar de Python.
- Pruebas de software: `make unit` usa GCC nativo con AddressSanitizer, Ruby, Rake y los submódulos Unity/CMock. `make test_python` requiere SWIG, GCC nativo, cabeceras del intérprete y NumPy, pytest, PyYAML y setuptools. El target de ruedas añade la preparación del empaquetado. El cliente Crazyflie y las herramientas de flasheo quedan fuera de esta referencia.
- ARM: Bitcraze documenta GCC 10.3 como referencia mínima histórica. El lock de Pixi para Linux x86-64 fija xPack 13.3.1.1.1, GCC nativo 14.3.0, Make 4.4.1 y Python 3.13.12. Ubuntu Resolute ofrece GCC ARM 14.2.rel1. La compilación con 14.2 y las extensiones SWIG en Python 3.14 quedan por validar. La versión 3.14 cumple el mínimo documentado para los scripts de compilación.
- Tras autorizar la preparación: usar `pixi install --locked` con una versión registrada de Pixi, ejecutar `pixi run --locked make cf2_defconfig` y `pixi run --locked make -j"$(nproc)"` para Crazyflie 2.x. El manifiesto de Pixi incluye cfclient y queda corto para ambas suites de pruebas. Para reproducir la CI completa, fijar `bitcraze/builder` por digest y ejecutar `make cf2_defconfig && ./tools/build/build UNIT_TEST_STYLE=min` dentro del contenedor. Registrar commit base, submódulos, versiones, configuración y resultados.
- Ruta nativa alternativa: preparar `build-essential git python3 gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi`; añadir `ruby rake swig python3-dev python3-venv` para pruebas y `libncurses-dev` para el menú. Crear `python3 -m venv .venv` y usar `.venv/bin/python -m pip` para instalar un conjunto fijado de dependencias de pruebas tras comprobarlo con Python 3.14. Usar `make test_python PYTHON=.venv/bin/python`. El módulo `venv` es visible, pero falta `ensurepip` para crear un entorno normal con pip.
- Sin compilación ni pruebas ejecutadas en esta fase. La instalación sigue pendiente de autorización.

### Fuentes

- [Compilación de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/building-and-flashing/build/)
- [Entorno Pixi de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/building-and-flashing/pixi/)
- [Pruebas unitarias de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/development/unit_testing/)
- [Dockerfile oficial de Bitcraze Builder](https://raw.githubusercontent.com/bitcraze/docker-builder/master/src/Dockerfile)
- [GCC ARM en Ubuntu Resolute](https://packages.ubuntu.com/ca/resolute/gcc-arm-none-eabi)
- [Archivo de bloqueo de Pixi](https://pixi.prefix.dev/latest/workspace/lockfile/)

## Referencia de compilación cf2

- Se preparó el entorno local con Pixi 0.78.0 y archivos de bloqueo. Se compiló la configuración oficial `cf2_defconfig` del firmware original en Ubuntu 26.04.1 LTS.
- Las compilaciones limpias produjeron el mismo binario de 310 064 bytes. Las métricas, hashes, versiones y problemas de las pruebas se documentan en [la referencia](docs/lite/BASELINE.md).
- `tools/build/lite-baseline cf2 --tests` reproduce la preparación, la compilación y las pruebas oficiales en la VM. La ejecución completa pasó 572 pruebas C y 23 de Python. Las salidas se conservan localmente en directorios ignorados por Git.

## Alcance funcional confirmado

- Plataforma experimental para Crazyflie 2.1, control desde Python mediante Crazyradio 2.0 y posición externa genérica adquirida en Python.
- Tres modos confirmados: velocidad lineal global con yaw, tasas corporales con colectivo y referencias individuales M1–M4.
- Diseño en [Requisitos](docs/lite/REQUIREMENTS.md), [Arquitectura](docs/lite/ARCHITECTURE.md), [Interfaces](docs/lite/INTERFACES.md), [Seguridad](docs/lite/SAFETY.md) y [Plan de implementación](docs/lite/IMPLEMENTATION_PLAN.md).
- Se revisaron las rutas originales de CRTP, estimación, PID, supervisor y motores. El diseño propone EKF, PID y supervisión existentes. Los detalles de contrato y seguridad siguen pendientes de aprobación.
- Validación documental. La compilación y las pruebas de software registradas en la referencia corresponden al firmware original.

## Infraestructura de pruebas automatizadas

- Se registraron las decisiones técnicas aprobadas en [DECISIONS.md](DECISIONS.md).
- [`test_firmware.py`](test_firmware.py) ejecuta el banco de pruebas simulado y el flujo oficial de Pixi. Genera un informe JSON con estados, tiempos y logs. Las instrucciones y resultados están en [TESTING.md](docs/lite/TESTING.md).
- Pasaron 14 pruebas simuladas, 572 pruebas oficiales C y 23 pruebas oficiales Python. El tamaño de `cf2.bin`, Flash, RAM y CCM coinciden con la referencia. La comparación binaria encontró diferencias únicamente en metadatos Git.
- Las pruebas físicas quedaron sin ejecutar. Se preparó como siguiente paso la regresión C de la escritura final del driver.

## Especificación y regresiones C de seguridad

- Se concretaron conversiones, inicialización de rumbo y compatibilidad CRTP en [INTERFACES.md](docs/lite/INTERFACES.md). Los límites operativos, la aprobación de convenciones y el protocolo versionado siguen pendientes.
- El banco C registra 19 comprobaciones aprobadas y 16 fallidas sobre el firmware original. Reprodujo salidas de PWM simuladas distintas de cero durante la parada con sobreescrituras, un armado por entrada de longitud incompleta, una parada sin efecto inmediato en `Landed` y dos fallos de borde del watchdog. Las correcciones quedan propuestas en [SAFETY.md](docs/lite/SAFETY.md).
- Pasaron 14 pruebas simuladas y las 572 pruebas oficiales C y 23 de Python. La compilación mantuvo tamaño y uso de memoria de la referencia. La ejecución completa devuelve 1 por las regresiones nuevas.

## Correcciones de seguridad e inventario de recursos

- Se corrigieron las sobreescrituras durante la parada, la prioridad de emergencia, el armado incompleto y los bordes del watchdog. Pasaron 43 regresiones C de seguridad (35 originales y ocho nuevas), 14 simuladas, 572 oficiales C y 23 oficiales Python. Los ensayos físicos siguen sin ejecutar.
- Se incorporaron los objetivos orientativos de reducción del 20 % del binario y 40 % tanto de RAM principal como de CCM. El [inventario de recursos](docs/lite/OPTIMIZATION.md) mide el firmware corregido y documenta candidatos, estimaciones y un procedimiento de medición dinámica.
- Frente a la referencia, el firmware corregido añade 160 B de binario, 160 B de Flash y 32 B de RAM principal. CCM queda en 55 640 B. Se conservó la configuración original y no se excluyeron componentes.

## Entrada de posición externa

- Se conserva el formato original de posición CRTP y se añade XYZ Lite v1 con edad declarada. Las entradas se validan en el receptor y la etapa de consumo del EKF descarta muestras expiradas. [Contrato y límites de frescura](docs/lite/INTERFACES.md)
- [`crazyflie_lite.py`](crazyflie_lite.py) ofrece publicación XYZ mediante un transporte inyectado. No incluye conexión ni actuación.
- Pasaron 679 comprobaciones de software, incluidas las 652 existentes, 7 del cliente y 20 del decoder y el EKF en C. La compilación quedó en 310 880 B de binario, 310 424 B de Flash, 102 804 B de RAM y 55 640 B de CCM. [Pruebas](docs/lite/TESTING.md) · [Recursos y perfil candidato](docs/lite/OPTIMIZATION.md)

## Preparación del modo 1 y experimentos de configuración

- Se probó el decoder de velocidad global y el PID original en C con estados sintéticos y salidas simuladas. El decoder legado invierte yaw y el original acepta valores no finitos con un tamaño de paquete válido. Queda pendiente integrar una frontera validada antes del controlador.
- Se documentaron los criterios propuestos de disponibilidad y validez del EKF, alineación de rumbo, edad de datos y pérdida de autoridad. Ningún modo nuevo ejecuta actuación en firmware.
- Pasaron 696 comprobaciones en el original y las 677 y 565 aplicables a `sin-loco` y `xyz`. El perfil `xyz` redujo frente a la referencia 11,15 % de binario, 5,59 % de RAM principal y 26,67 % de CCM. Los perfiles experimentales se reproducen con `test_firmware.py --profile`. En esa fase, el perfil por defecto era el original. [Pruebas](docs/lite/TESTING.md) · [Inventario y experimentos](docs/lite/OPTIMIZATION.md)

## Perfil mínimo Lite y especificación del modo 1

- Se compararon el perfil completo, los cuatro recortes aislados sobre `xyz` y la cadena acumulada. Se publica `--profile lite` como perfil explícito. En esa fase, el valor por defecto era `original`.
- El binario Lite mide 187 032 B. Frente a la referencia reduce 39,68 % de binario, 39,74 % de Flash, 25,21 % de RAM principal y 31,39 % de CCM. Se conservan las reservas de heap y las capacidades de pilas y colas. [Mediciones y dependencias](docs/lite/OPTIMIZATION.md)
- Pasaron las suites aplicables, incluidas las regresiones de seguridad y las pruebas de recuperación y vigencia del estimador. Las omisiones por configuración figuran en [TESTING.md](docs/lite/TESTING.md).
- Las convenciones Python y los criterios verificables de rumbo, salud del EKF, orden y frescura quedaron documentados para aprobación. No se habilitó un modo de vuelo ni se usó hardware.

## Consolidación de Lite y banco del modo 1

- `test_firmware.py` valida Lite por defecto y mantiene `--profile original` como referencia completa. Pasaron 581 y 711 comprobaciones, incluida la compilación de ambos perfiles y las 43 regresiones C de seguridad en cada uno. [Cobertura y omisiones](docs/lite/TESTING.md)
- Quedaron aprobadas las convenciones SI, el marco fijo dextrógiro con Z arriba, el rumbo conocido y el requisito de EKF válido y reciente. El banco verificó la conversión de yaw con el dispatcher C original, el rechazo de datos fuera de sesión o de vigencia en el modelo y la prioridad del supervisor en presencia de una consigna. [Interfaces](docs/lite/INTERFACES.md) · [Seguridad](docs/lite/SAFETY.md)
- Lite conserva 187 032 B de binario, 186 576 B de Flash, 76 856 B de RAM principal y 38 176 B de CCM. Se documentó la instrumentación futura de heap, pilas, colas, latencias y CPU. La fase se ejecutó en software con estados sintéticos y salidas simuladas. [Mediciones](docs/lite/OPTIMIZATION.md)

## Contrato de modo 1 ejecutable en anfitrión

- La biblioteca Python incorpora un buzón de consignas SI y conserva el flujo XYZ. El receptor C aísla validación, autorización, armado explícito y lectura de la consigna. La parada se enclava y la pérdida de enlace obliga a iniciar otra sesión. [Contrato](docs/lite/INTERFACES.md) · [Seguridad](docs/lite/SAFETY.md)
- El banco enlaza el contrato con el decoder, el PID y el supervisor originales en una prueba con entradas sintéticas y salida en memoria. El contrato queda fuera del objetivo ARM. [Arquitectura](docs/lite/ARCHITECTURE.md)
- Pasaron 619 comprobaciones en Lite y 749 en el perfil original, con las 43 regresiones C de seguridad en ambos. El binario y las reservas de memoria se mantuvieron en ambos perfiles. [Pruebas](docs/lite/TESTING.md) · [Recursos](docs/lite/OPTIMIZATION.md)

## Diagnóstico de modo 1 en ARM

- El perfil Lite incluye el contrato C compartido y una autoprueba sintética en `stabilizerTest()`. El firmware publica la copia diagnóstica del EKF y la decisión original del supervisor en una observación de solo lectura. Sin receptor CRTP nuevo, el contrato de diagnóstico está aislado del camino de control. [Arquitectura](docs/lite/ARCHITECTURE.md) · [Seguridad](docs/lite/SAFETY.md)
- La propuesta de transporte cabe en una trama CRTP de 29 bytes. La negociación, las cotas de reloj y latencia, y la validación del EKF y del rumbo quedan pendientes. [Interfaces](docs/lite/INTERFACES.md)
- El banco y la auditoría estática suman 623 comprobaciones en Lite y 753 en la referencia completa. Lite añade 1 732 B de binario y Flash, 16 B de RAM principal y 0 B de CCM. [Pruebas](docs/lite/TESTING.md) · [Recursos](docs/lite/OPTIMIZATION.md)

## Preparación del banco físico de lectura

- El target `cf2` incluye Crazyflie 2.1 con motores con escobillas y BMI088. Se verificó `cflib` 0.1.31 en Pixi. Ubuntu enumeró el Crazyradio 2.0 por USB. Inicialmente el nodo pertenecía a `root:root` y para esta cuenta solo tenía permiso de lectura.
- La suite física optativa genera JSON y usa diagnóstico CRTP de lectura. El perfil `lite-resources` prepara contadores de heap, pila y carga estimada para la imagen futura. Se completaron dos ensayos de lectura con el firmware instalado `2026.08 +4`. Llegaron 60 de 60 ecos y 100 tramas de telemetría. La reconexión confirmó el estimador complementario. Quedan pendientes las métricas de recursos en ejecución y la validación del EKF en Lite, sujetas a autorización posterior de flasheo. [Pruebas](docs/lite/TESTING.md) · [Recursos](docs/lite/OPTIMIZATION.md)

## Punto de control del 5 de diciembre de 2026

- `lite-resources` compiló y pasó 627 comprobaciones. Se verificaron el artefacto ARM y la imagen oficial de recuperación. El arranque candidato puede autoarmarse y aplicar PWM al probar los motores, por lo que sigue bloqueada la autorización de flasheo en condiciones no actuantes. [Punto de control](docs/lite/TESTING.md)

## Variante de diagnóstico lite-bench

- Se corrigió el bloqueo de la revisión anterior en una variante separada. Rechaza el armado, usa un backend sin acceso a periféricos de motores y conserva supervisor, EKF, PID, CRTP e instrumentación. Se verificaron ELF, MAP y desensamblado. [Arquitectura](docs/lite/ARCHITECTURE.md)
- El artefacto limpio mide 178 528 B. Se documentó la secuencia de flasheo y recuperación con aislamiento físico. El hardware y las mediciones dinámicas quedan pendientes de autorización expresa. [Punto de control](docs/lite/TESTING.md)

## Primera sesión física de Lite Bench

- Se programó solo `stm32-fw` y se verificó por lectura el SHA-256 aprobado. Se confirmaron autoprueba, EKF seleccionado, supervisor desarmado y permiso de motores falso.
- La primera ventana recibió 30 de 30 ecos y 50 tramas en 5 s. Se detuvo el ensayo al fallar la sonda de recursos. El Crazyflie permanece apagado, sin batería y con los motores aislados. Quedan pendientes corregir la sonda, revisar un nuevo artefacto y obtener autorización específica para programarlo. [Resultados](docs/lite/TESTING.md) · [Diagnóstico](docs/lite/OPTIMIZATION.md)

## Corrección de la sonda liteRes

- Lite usa los handles de creación del estabilizador y Kalman. Si una tarea no está disponible, se devuelve un centinela sin entrar a la consulta FreeRTOS. El candidato limpio conserva la inhibición de motores y armado. [Punto de control](docs/lite/TESTING.md)
- La imagen instalada sigue siendo la de la primera prueba. La adquisición física de heap, pilas y CPU queda pendiente de autorización expresa de la nueva imagen. [Recursos](docs/lite/OPTIMIZATION.md)

## Verificación física detenida antes de programar

- El candidato `c05441f9` y la imagen oficial superaron la comprobación de hash. El UID leído en bootloader difirió del anterior, por lo que la operación terminó sin escribir ni ejecutar diagnósticos. El equipo quedó sin batería, con motores aislados y Crazyradio desconectado. Se conservaron los registros locales. [Resultados](docs/lite/TESTING.md)

## Pendientes

- Cerrar las decisiones de contrato, interfaz y seguridad aún abiertas en el [plan](docs/lite/IMPLEMENTATION_PLAN.md), incluidos los plazos operativos y la validación futura de los demás decodificadores.
- Evaluar las exclusiones candidatas y medir dinámicamente CPU, heap, pilas y colas antes de redimensionar reservas, con autorización previa para cualquier ensayo físico.
- Aprobar el contrato de sesión, secuencia y latencia, las tolerancias de alineación y deriva de rumbo, y los umbrales de validez y recuperación del EKF antes de integrar una ruta de mando.
- Confirmar el perfil de hélices del Crazyflie 2.1 antes de planificar pruebas físicas.

## Política permanente de seguridad del hardware

- Incorporadas reglas obligatorias de identificación, alimentación, LiPo, GPIO, motores, flasheo, ESD, autorizaciones y parada, con comprobaciones previas y posteriores.
- Auditoría documental y de código completada sin intervención física. Quedan pendientes acreditar la revisión de la unidad y validar eléctricamente los estados relevantes con un procedimiento aprobado. El bloqueo del UID se conserva. [Política y auditoría](docs/lite/HARDWARE_SAFETY.md)

## Investigación de identidad STM32

- El código oficial de GET_INFO 0x10 deja el campo heredado sin rellenar con el UID. La discrepancia no prueba un cambio de unidad. Se preparó un lector de parámetros UID de aplicación y se validó con transporte simulado.
- El procedimiento sigue bloqueado hasta verificar la unidad física, obtener autorización de lectura y vincular el UID de aplicación con el objetivo. [Auditoría](docs/lite/STM32_IDENTITY.md)

## Identidad de unidad acreditada en lectura

- Confirmada PCB Rev.B1 con deck de captura pasivo. Establecida referencia local de UID de aplicación estable en tres lecturas, incluida una reconexión. El hash leído de Flash corresponde a la primera imagen Lite Bench.
- Sesión cerrada sin escritura. Equipo apagado, sin batería, motores aislados y radio desconectada. La programación del candidato corregido y las ventanas de recursos siguen pendientes de autorización expresa nueva. [Resultados](docs/lite/STM32_IDENTITY.md)

## Intento autorizado del candidato corregido

- El UID de aplicación coincidió con la referencia local. Se confirmaron autoprueba, EKF activo y supervisor desarmado en la primera imagen Lite Bench. La lectura en bootloader frío confirmó el hash anterior, la geometría y el destino STM32.
- El Crazyradio dejó una carga de búfer sin confirmar y el intento terminó antes de solicitar escritura en Flash. No se ejecutaron los ensayos de `liteRes`. Los registros JSON y la transcripción se conservan localmente.
- Equipo apagado y sin batería, motores aislados, Crazyradio desconectado y nodo con ACL ausente. Quedan pendientes revisar la comunicación de la ruta de carga y solicitar autorización nueva antes de programar o volver a intervenir físicamente. [Resultados](docs/lite/TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)

## Política permanente de programación oficial

- Se retira el cargador personalizado de los procedimientos físicos y se conservan intactos el código y los registros del intento. Se auditaron `cfloader` de `cfclient 2025.12.1` y `cflib 0.1.31`. Seis pruebas con transporte simulado comprobaron las retransmisiones de solicitudes de escritura y sus resultados.
- Se cerró la evaluación de software con siete casos de la CLI y cflib usando dobles. Se documentó la posible repetición de borrados en STM32 0x10 y el código 0 que puede devolver la CLI si falla la solicitud de reinicio.
- El procedimiento recomendado usa una única invocación autorizada de `cfloader` en frío, el ensayo previo de comunicación, la comprobación de arranque y el SHA-256 de una lectura posterior separada. Quedan pendientes las confirmaciones y autorizaciones de la futura sesión física. [Evaluación y procedimiento](docs/lite/HARDWARE_SAFETY.md#programación-y-recuperación)
