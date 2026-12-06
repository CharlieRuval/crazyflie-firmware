# Inventario inicial de recursos

## Objetivo y denominadores

Crazyflie Lite debe reducir el tamaño del binario, Flash, RAM principal, CCM y carga de CPU y simplificar el firmware. Los recortes deben conservar estabilidad, precisión de control y seguridad. La referencia es [BASELINE.md](BASELINE.md), con `cf2_defconfig` y la toolchain de Pixi fijada. Los objetivos del 20 % de binario y 40 % de cada región de RAM son orientativos. Su viabilidad y el objetivo cuantitativo de CPU y Flash quedan pendientes.

| Métrica | Referencia original | Firmware con correcciones | Cambio medido | Objetivo orientativo |
|---|---:|---:|---:|---:|
| `cf2.bin` | 310 064 B | 310 224 B | +160 B | ≤ 248 051 B |
| Flash | 309 608 B | 309 768 B | +160 B | Reducción por cuantificar |
| RAM principal | 102 764 B | 102 796 B | +32 B | ≤ 61 658 B |
| CCM | 55 640 B | 55 640 B | 0 B | ≤ 33 384 B |

Para llegar a los objetivos desde la referencia harían falta al menos 62 013 B de binario, 41 106 B de RAM principal y 22 256 B de CCM menos. Las correcciones de seguridad son el único cambio funcional medido. La configuración generada conserva el SHA-256 de la referencia.

## Secciones y MAP del enlazador

Se inspeccionaron el MAP, el ELF y la configuración tanto de la referencia como del build corregido. El MAP usa regiones de 1 032 192 B de Flash de aplicación a partir de `0x08004000`, 131 072 B de RAM principal desde `0x20000000` y 65 536 B de CCM desde `0x10000000`. El resumen sigue las fórmulas de [`size.py`](../../tools/make/size.py). [Script del enlazador](../../tools/make/F405/linker/sections_FLASH.ld) · [Distribución de memoria](../../tools/make/F405/linker/DEF_CLOAD.ld)

| Sección | Referencia | Corregido | Contabilidad |
|---|---:|---:|---|
| `.text` | 301 520 | 301 648 | Flash. Incluye código, constantes y tablas enlazadas. |
| `.data` | 8 088 | 8 120 | Flash para la imagen inicial y RAM principal al ejecutar. |
| `.bss` | 94 676 | 94 676 | RAM principal. Incluye reservas de heap y pilas estáticas. |
| `.ccmbss` | 55 640 | 55 640 | CCM con inicialización a cero. |
| `.ccmdata` | 0 | 0 | CCM inicializada y Flash para su imagen inicial. |
| `.isr_vector` y `.libc` | 392 + 8 | 392 + 8 | También ocupan Flash. Junto al relleno explican la diferencia de 456 B con el tamaño del binario. |
| `.nzds` y `._usrstack` | 40 + 256 | 40 + 256 | Reservas adicionales de RAM ubicadas por el enlazador, fuera del resumen oficial. |

## Atribución por módulo

Bytes medidos en los símbolos retenidos del ELF corregido. Se asignaron por región, tamaño y ruta de fuente de `nm -S -l`, contando una sola vez los intervalos solapados. Las secciones y regiones proceden del MAP y `size -A`. Kbuild enlaza buena parte del firmware como `src/built-in.o`, por lo que el MAP solo no permite repartir ese bloque entre archivos originales. Las bibliotecas, constantes sin ruta, agrupaciones e inlining limitan la atribución. Los símbolos sin ruta y el saldo sin símbolo aparecen abajo.

| Grupo de fuentes | Flash (B) | RAM (B) | CCM (B) |
|---|---:|---:|---:|
| Módulos de aplicación generales | 51 287 | 25 008 | 28 668 |
| Drivers de decks | 42 749 | 12 572 | 9 176 |
| FreeRTOS | 13 142 | 30 869 | 0 |
| HAL | 16 811 | 15 003 | 5 989 |
| Drivers de plataforma | 30 310 | 2 702 | 1 180 |
| Bibliotecas de `src/lib` | 26 713 | 612 | 0 |
| Controladores | 22 445 | 2 707 | 0 |
| Núcleo y modelos de medidas Kalman | 9 428 | 5 616 | 3 024 |
| Módulos Lighthouse | 6 758 | 2 842 | 0 |
| Estimadores | 3 796 | 665 | 3 388 |
| Resto de grupos con ruta | 33 610 | 3 254 | 4 200 |
| Símbolos sin ruta asignable | 18 590 | 648 | 0 |
| Saldo sin símbolo atribuido | 34 129 | 298 | 15 |
| **Total según `size.py`** | **309 768** | **102 796** | **55 640** |

## Variables, tareas y reservas

- **Heap.** `ucHeap` reserva 30 000 B en RAM principal. Es el mayor símbolo de esa región. Incluye espacio disponible para asignaciones dinámicas, por ejemplo pilas de tareas creadas con `xTaskCreate`; su reserva no indica la ocupación real. [`heap_4.c`](../../vendor/FreeRTOS/portable/MemMang/heap_4.c) · [Configuración del heap](../../src/config/config.h)
- **Pilas estáticas.** Se identificaron 22 buffers de pila: 13 en RAM principal por 16 200 B y 9 en CCM por 10 200 B. Destacan la pila del servicio BCCam (2 400 B en RAM), estabilizador (1 800 B en RAM), temporizadores de FreeRTOS (2 400 B en CCM) y Kalman (1 800 B en CCM). Las reservas CRTP, Syslink y sensores también figuran en el ELF. Un buffer enlazado no demuestra que la tarea se cree en todas las ejecuciones. Las pilas dinámicas no se suman otra vez al heap. [Macros de memoria estática](../../src/modules/interface/static_mem.h) · [Tareas de sistema](../../src/modules/src/static_mem.c)
- **Colas.** Los 27 buffers `osSys_*Storage` identificados ocupan 8 906 B en CCM. El servicio BCCam aporta 2 144 B de búfer RX, P2P DTR 1 180 + 590 + 590 B en tres colas, el estimador 960 B para medidas y UART Syslink 528 B para entrega de paquetes. Los bloques de control de cola y las asignaciones dinámicas se contabilizan aparte en su región correspondiente. [Cola del estimador](../../src/modules/src/estimator/estimator.c) · [Colas P2P DTR](../../src/modules/src/p2pDTR/queueing.c)
- **Variables y buffers grandes.** `tdoaEngineState` reserva 13 776 B de CCM. Los dos `gyroBiasRunning` reservan 6 188 y 3 116 B de RAM. `trajectories_memory` reserva 4 096 B y el búfer del flasher ESP 4 026 B de RAM. En CCM, `logOps` reserva 2 048 B y `USB_OTG_dev` 1 524 B. La elección de sensores en ejecución no libera sus reservas estáticas. [Estado TDoA](../../src/modules/src/tdoaEngineInstance.c) · [Commander de alto nivel](../../src/modules/src/crtp_commander_high_level.c) · [Flasher de deck ESP](../../src/modules/src/esp_deck_flasher.c) · [Log](../../src/modules/src/log.c)
- **Selección enlazada.** El perfil conserva PID, INDI, Mellinger, Brescianini y Lee, y los estimadores complementario y Kalman. Conserva drivers de sensores y decks como Loco, Lighthouse, Flow, Multi-ranger, USD y BCCam. Se verificaron Kconfig y símbolos retenidos. UKF, DShot, BigQuad, Flapper y GTGPS ya están fuera de este perfil. El MAP separa secciones descartadas por el enlazador de las secciones retenidas. [Kconfig](../../Kconfig) · [Selector de estimadores](../../src/modules/src/estimator/estimator.c) · [Selector de control](../../src/modules/src/controller/controller.c)

## Oportunidades y estimaciones

Las cifras de esta tabla son **huellas actuales medidas** de símbolos concretos. Sirven para estimar la escala de un experimento, sin representar un ahorro obtenido o garantizado. Las dependencias compartidas y los solapamientos impiden sumar las filas como una previsión.

| Candidato | Huella observada que motiva la evaluación | Validación necesaria |
|---|---|---|
| Eliminar posicionamiento específico de decks si solo se usa XYZ genérica | `tdoaEngineState` ocupa 13 776 B de CCM. Las rutas con nombre Lighthouse suman 12 236 B de Flash y 2 965 B de RAM atribuidas. | Compilar configuraciones de prueba por separado. Mantener el EKF, la cola de medidas genéricas y las dependencias de seguridad de decks. |
| Evitar compilar controladores alternativos cuando el contrato solo use PID | INDI, Mellinger, Brescianini y Lee suman cerca de 15 200 B de Flash y 1 300 B de RAM en sus fuentes identificadas. | Verificar selección de Kconfig y enlaces compartidos. Comparar precisión, frecuencia de control y regresiones. |
| Retirar servicios de decks no requeridos | Dos archivos de UART BCCam suman 6 114 B de Flash, 5 739 B de RAM y 2 528 B de CCM. El búfer del flasher ESP representa 4 026 B adicionales de RAM en un servicio diferente. | Validar interfaces compartidas, inicialización de decks y ausencia de pérdida de diagnóstico acordado. |
| Evaluar Commander de alto nivel | Su archivo aporta 4 080 B de Flash, 6 200 B de RAM y 96 B de CCM, incluida la memoria de trayectorias. | Auditar supervisión, arbitraje de prioridades y telemetría antes de deshabilitarlo. |
| Dimensionar reservas después de recortar funciones | 30 000 B de heap, 26 400 B de pilas estáticas y 8 906 B de almacenamiento de colas son reservas observadas. | Medir picos, ráfagas y márgenes por tarea o cola. La reserva completa no es una estimación de ahorro. |

## Reproducción y futuras mediciones dinámicas

1. Ejecutar `tools/build/lite-baseline cf2` con los submódulos fijados y registrar commit, configuración, toolchain y directorio de salida. Usar `arm-none-eabi-size -A cf2.elf`, `arm-none-eabi-nm -S -l --defined-only cf2.elf` y `cf2.map` de esa salida para comparar regiones y símbolos. Separar `Discarded input sections` de las secciones retenidas. Comparar una sola variante de configuración por experimento y ejecutar `test_firmware.py`.
2. En un ensayo futuro autorizado, registrar heap libre y mínimo histórico mediante `xPortGetFreeHeapSize()` y `xPortGetMinimumEverFreeHeapSize()`. Capturar margen de pila por tarea mediante `uxTaskGetStackHighWaterMark()` y convertir unidades del puerto a bytes. Instrumentar ocupación máxima, rechazos y pérdidas de colas sin aumentar de forma material la carga observada. Registrar qué tareas arrancan y cuáles permanecen inactivas.
3. Medir carga por tarea con `uxTaskGetSystemState()` y el contador de ejecución existente. [`sysload.c`](../../src/modules/src/sysload.c) ofrece un punto de partida por intervalos. Separar tiempo de interrupción, carga de la telemetría y tiempo ocioso. Usar `usecTimestamp()` o instrumentación equivalente para duración de estimación, control, supervisor y salida. Registrar percentiles, máximos, jitter y plazos perdidos. El log `stabilizer.intToOut` ya observa la latencia sensor-salida. [Estabilizador](../../src/modules/src/stabilizer.c) · [Configuración de métricas](../../src/config/config.h)
4. Repetir con igual configuración, frecuencia de comandos, carga de posición, telemetría, pérdidas y ráfagas. Someter a carga los caminos de emergencia y recuperación. Definir márgenes con medidas de peor caso y validar la estabilidad y la precisión antes de aceptar recortes. En esta fase solo se midieron recursos estáticos y compilación.

## Posición XYZ, EKF y perfil mínimo candidato

La ruta `CRTP → cola de medidas → updatePositionMeasurement() → kalmanCoreUpdateWithPosition()` opera sobre un vector XYZ en metros. Las medidas TDoA necesitan geometría de anclas y tienen una rama y un modelo separados. **TDoA y TWR no son necesarios** para la entrada XYZ genérica. [Despacho del EKF](../../src/modules/src/estimator/estimator_kalman.c) · [Medida XYZ](../../src/modules/src/kalman_core/mm_position.c) · [Modelos Loco de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/loco-positioning-system/kalman_measurement_models/)

| Grupo Kconfig | Candidato para un experimento futuro |
|---|---|
| Plataforma y estimación | Partir de `cf2_defconfig` y mantener `CONFIG_PLATFORM_CF2=y`, IMU, alimentación, supervisor, radio, CRTP, PID y `CONFIG_ESTIMATOR_KALMAN_ENABLE=y`. Evaluar seleccionar `CONFIG_ESTIMATOR_KALMAN=y` para el perfil Lite. Mantener `CONFIG_ESTIMATOR_UKF_ENABLE=n` y el comportamiento del EKF para vuelo. |
| Loco y TDoA | Probar `CONFIG_DECK_LOCO=n`. `DECK_LOCO_ALGORITHM_*` se vuelve inaplicable. El fallback `ESTIMATOR_KALMAN_TDOA_OUTLIERFILTER_FALLBACK` ya está desactivado. `tdoaEngineInstance.o` sí depende de Loco, mientras que `mm_tdoa.o` y `mm_tdoa_robust.o` se compilan en el núcleo Kalman. Desactivar un deck puede dejar sus actualizaciones genéricas enlazadas; confirmarlo en el MAP. |
| Otros posicionamientos de decks | Evaluar separadamente `CONFIG_DECK_LIGHTHOUSE=n` y, si no se requieren como respaldo o diagnóstico, `CONFIG_DECK_FLOW=n`, `CONFIG_DECK_ZRANGER=n` y `CONFIG_DECK_ZRANGER2=n`. Conservar la supervisión de decks. Revisar barómetro, sensores y protecciones de suelo antes de cualquier cambio de perfil. |

El estado TDoA mantiene **13 776 B de CCM** y el inventario atribuye **12 236 B de Flash y 2 965 B de RAM** a rutas Lighthouse. El archivo del actualizador TDoA robusto aporta **2 580 B de RAM** en el inventario original. Son huellas para priorizar experimentos, no deltas medidos de un perfil recortado y no deben sumarse como ahorro garantizado. El perfil candidato no se aplicó ni se compiló en esta fase. [Kconfig de estimadores](../../src/modules/src/Kconfig) · [Kconfig de decks](../../src/deck/drivers/src/Kconfig) · [Reglas de enlace Kalman](../../src/modules/src/kalman_core/Kbuild)

### Medición tras implementar la recepción de posición

Mismo `cf2_defconfig`, entorno Pixi y 24 trabajos. Tiempo de compilación limpia de 10,644 s. El SHA-256 de `.config` coincide con [BASELINE.md](BASELINE.md).

| Métrica | Implementación XYZ | Cambio frente al firmware con correcciones de seguridad | Cambio frente a la referencia original |
|---|---:|---:|---:|
| Binario | 310 880 B | +656 B | +816 B |
| Flash | 310 424 B | +656 B | +816 B |
| RAM principal | 102 804 B | +8 B | +40 B |
| CCM | 55 640 B | 0 B | 0 B |

El ELF atribuye el incremento de RAM a dos símbolos `ext_pos` que pasan de 20 a 24 B por el nuevo campo de timestamp. El tamaño del búfer de la cola de medidas sigue en 960 B. Los componentes, pilas y reservas conservan la configuración previa.

## Experimentos de configuración para el modo 1

Las variantes parten de `cf2_defconfig` y generan su propia `.config` y directorio de compilación. [sin-loco](../../configs/lite-experimental/sin-loco.conf) excluye el deck Loco. [xyz](../../configs/lite-experimental/xyz.conf) además excluye Lighthouse y elige EKF y PID explícitamente. El segundo delta incluye esos cambios de selección y no aísla por sí solo el coste de Lighthouse.

Los MAP/ELF confirman que al deshabilitar Loco sale `tdoaEngineState` y desaparecen sus productores de medidas de anclas. Los actualizadores de TDoA y distancia TWR siguen enlazados dentro del EKF en ambos perfiles. El servicio genérico XYZ, su actualización Kalman, el PID, el enlace CRTP y la autorización del supervisor permanecen. En `xyz` desaparece la tarea de Lighthouse. El ahorro de CCM se explica principalmente por las reservas de Loco que dejan de enlazarse. Eliminar productores Loco o Lighthouse no requiere eliminar el modelo XYZ ni su cola. [Reglas de decks](../../src/deck/drivers/src/Kbuild) · [Reglas del núcleo Kalman](../../src/modules/src/kalman_core/Kbuild) · [Despacho del EKF](../../src/modules/src/estimator/estimator_kalman.c)

Reproducción desde la raíz con Pixi, compilación limpia y suites completas:

```bash
python3 -B test_firmware.py --profile original
python3 -B test_firmware.py --profile sin-loco
python3 -B test_firmware.py --profile xyz
```

Los perfiles excluyen componentes mediante Kconfig de forma experimental. En esa fase, el perfil por defecto era el original. No se modificaron las capacidades configuradas de pilas, heap, buffers ni colas.

| Perfil `cf2` | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) | Tiempo de compilación |
|---|---:|---:|---:|---:| ---: |
| [Referencia histórica](BASELINE.md) | 310 064 | 309 608 | 102 764 | 55 640 | 10,379–13,558 s |
| Original de esta fase | 310 880 | 310 424 | 102 804 | 55 640 | 9,189 s |
| `sin-loco` | 291 296 | 290 840 | 100 452 | 40 800 | 9,476 s |
| `xyz` | 275 480 | 275 024 | 97 020 | 40 800 | 8,974 s |

Respecto al perfil original de esta fase, `sin-loco` ahorra 19 584 B de binario y Flash, 2 352 B de RAM principal y 14 840 B de CCM. `xyz` ahorra 35 400 B de binario y Flash, 5 784 B de RAM principal y 14 840 B de CCM. Son deltas de compilaciones comparables. Respecto a la referencia histórica, `xyz` reduce binario un 11,15 %, Flash un 11,17 %, RAM principal un 5,59 % y CCM un 26,67 %. Los objetivos orientativos del 20 % de binario y 40 % de cada región de RAM siguen pendientes.

Las suites aplicables de ambas variantes pasaron. Kconfig excluye de la ejecución oficial las pruebas específicas de los decks retirados. La carga dinámica de CPU y la precisión del control siguen sin medir. [Cobertura por perfil](TESTING.md)

## Consolidación del perfil Lite

`--profile lite` combina los cuatro fragmentos siguientes sobre `xyz`. Los perfiles `pid`, `ekf`, `decks` y `sin-hlc` aplican cada fragmento de forma individual sobre el mismo `xyz`. El perfil completo sigue disponible como `original` para regresión.

| Fragmento | Exclusión y dependencias revisadas |
|---|---|
| [PID](../../configs/lite-experimental/pid.conf) | `CONFIG_LITE_PID_ONLY` requiere la selección PID. Kbuild y el selector omiten INDI, Mellinger, Brescianini, Lee y el lazo de posición INDI. Se conservan identificadores heredados y el PID no se reinicia ante intentos de seleccionar una alternativa ausente. |
| [EKF](../../configs/lite-experimental/ekf.conf) | `CONFIG_LITE_EKF_ONLY` requiere Kalman seleccionado, con UKF deshabilitado. Excluye el estimador complementario y su estimador de altitud. El UKF ya estaba fuera de `xyz` y no se contabiliza como ahorro nuevo. Se conservan IDs de análisis y el EKF permanece seleccionado ante una petición de alternativa. El EKF, su tarea, entradas de IMU y la ruta de XYZ siguen activos en la configuración. |
| [Decks](../../configs/lite-experimental/decks.conf) | Deshabilita Active Marker, AI, BCCam, Buzz, Color LED, LED Ring, RPM de deck y microSD. Se conserva CRTP de radio y USB, así como CPX existente cuando su configuración es independiente de los decks. Se conservan Flow, ToF, Multi-ranger, OA, ambas pilas de sensores internos y `CONFIG_DECK_SUPERVISOR`. No se excluyeron posibles fuentes de respaldo o protecciones sin una decisión sobre su uso. |
| [High Level Commander](../../configs/lite-experimental/sin-hlc.conf) | Desactiva los comandos de trayectoria y su almacenamiento. El enlace mantiene el planificador cuando lo exige la prueba de App API. En el candidato se protegen las llamadas desde Commander, estabilizador y el estado del supervisor. Se conserva la validación del supervisor sobre las consignas de bajo nivel y el permiso final de motores. |

La prueba de enlace inicial sin High Level Commander detectó que `crtpCommanderBlock()` vive dentro de ese servicio. Su llamada quedó en la misma rama que el consumo del planificador. La comprobación `supervisorCanFly()` y la sustitución por una consigna nula permanecen fuera de esa rama. Se verifican los símbolos retenidos y los recursos con los MAP/ELF efectivamente generados. No se modificaron las capacidades de pilas, heap, colas ni buffers. La desaparición de reservas de servicios excluidos es un efecto de dejar de enlazarlos.

La inspección de ELF confirma que `controllerPid`, `estimatorKalman`, `kalmanCoreUpdateWithPosition`, `crtpInit`, `locSrvInit`, `supervisorAreMotorsAllowedToRun` y `motorsStop` permanecen en Lite. En la variante acumulada dejan de retenerse `controllerMellinger`, `estimatorComplementary`, `crtpCommanderHighLevelInit`, `trajectories_memory`, `tdoaEngineState` y `lighthouseCoreTask`. En el perfil completo se verificó que el registro e inicialización de High Level Commander siguen enlazados. El ELF mantiene **30 000 B** de heap, **960 B** en el almacenamiento de la cola de medidas y **1 800 B** en cada pila estática de Kalman y estabilizador. [Kconfig de control y estimación](../../src/modules/src/Kconfig) · [Commander de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/functional-areas/sensor-to-control/commanders_setpoints/)

### Resultados medidos

| Perfil | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) | Compilación limpia |
|---|---:|---:|---:|---:|---:|
| [Referencia histórica](BASELINE.md) | 310 064 | 309 608 | 102 764 | 55 640 | 10,379–13,558 s |
| `original` | 310 880 | 310 424 | 102 804 | 55 640 | 10,855 s |
| `xyz` | 275 480 | 275 024 | 97 020 | 40 800 | 8,431 s |
| `pid` | 257 552 | 257 096 | 95 684 | 40 800 | 8,256 s |
| `ekf` | 273 744 | 273 288 | 96 920 | 40 800 | 8,644 s |
| `decks` | 217 980 | 217 524 | 84 840 | 38 272 | 6,423 s |
| `sin-hlc` | 264 212 | 263 756 | 90 472 | 40 704 | 9,255 s |
| `pid-ekf` | 255 816 | 255 360 | 95 584 | 40 800 | 8,365 s |
| `pid-ekf-decks` | 198 316 | 197 860 | 83 404 | 38 272 | 9,152 s |
| `lite` | 187 032 | 186 576 | 76 856 | 38 176 | 5,995 s |

| Cambio medido | Ahorro de binario (B) | Ahorro de Flash (B) | Ahorro de RAM (B) | Ahorro de CCM (B) |
|---|---:|---:|---:|---:|
| `xyz` → `pid` | 17 928 | 17 928 | 1 336 | 0 |
| `xyz` → `ekf` | 1 736 | 1 736 | 100 | 0 |
| `xyz` → `decks` | 57 500 | 57 500 | 12 180 | 2 528 |
| `xyz` → `sin-hlc` | 11 268 | 11 268 | 6 548 | 96 |
| `xyz` → `pid-ekf` | 19 664 | 19 664 | 1 436 | 0 |
| `xyz` → `pid-ekf-decks` | 77 164 | 77 164 | 13 616 | 2 528 |
| `xyz` → `lite` | 88 448 | 88 448 | 20 164 | 2 624 |

Para separar el efecto incremental de los fragmentos se ejecutó también `xyz → pid → pid-ekf → pid-ekf-decks → lite`. Estos son los deltas consecutivos medidos, que pueden diferir de los deltas aislados debido al enlace y las secciones compartidas.

| Paso acumulado | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) |
|---|---:|---:|---:|---:|
| `xyz` → `pid` | 17 928 | 17 928 | 1 336 | 0 |
| `pid` → `pid-ekf` | 1 736 | 1 736 | 100 | 0 |
| `pid-ekf` → `pid-ekf-decks` | 57 500 | 57 500 | 12 180 | 2 528 |
| `pid-ekf-decks` → `lite` | 11 284 | 11 284 | 6 548 | 96 |

Frente a la referencia histórica, Lite reduce **39,68 % el binario, 39,74 % la Flash, 25,21 % la RAM principal y 31,39 % la CCM**.
Se supera el objetivo orientativo de binario. Los objetivos del 40 % para RAM principal y CCM siguen pendientes. El perfil completo conserva los tamaños de la fase anterior. La única diferencia en su configuración efectiva es que la nueva opción de High Level Commander figura activada explícitamente.

## Inventario del perfil Lite principal

En el ELF Lite, los principales consumidores restantes de RAM principal son `ucHeap` (**30 000 B**), los dos buffers de sesgo de giroscopio (**6 188 B** y **3 116 B**), `sendBuffer` del flasher de deck ESP (**4 026 B**) y la pila del estabilizador (**1 800 B**). Los estados robustos de TDoA y distancia conservan **2 580 B de RAM por archivo** y siguen enlazados dentro del EKF. En CCM destacan la pila de temporizadores de FreeRTOS (**2 400 B**), `logOps` (**2 048 B**) y la pila del EKF (**1 800 B**). Las pilas estáticas identificadas suman **12 600 B en RAM** y **10 200 B en CCM**. Los buffers de colas identificados ocupan **6 634 B de CCM**, incluidos los **960 B** de la cola de medidas.

El heap es una reserva y su tamaño no indica consumo máximo. Antes de proponer un ajuste, medir heap libre y mínimo histórico, margen de pila por tarea en bytes, ocupación máxima y pérdidas por cola y tiempo de CPU por tarea e interrupción. Tomar ventanas comparables tras arranque y convergencia, con ritmo constante y ráfagas de posición o mando, carga de telemetría y escenarios de pérdida y recuperación. Registrar la sobrecarga de la instrumentación, latencias del estabilizador y el peor caso por escenario. La fase actual no instrumenta recursos físicos ni modifica reservas.

| Perfil validado | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) | Compilación limpia |
|---|---:|---:|---:|---:|---:|
| `lite` | 187 032 | 186 576 | 76 856 | 38 176 | 7,357 s |
| `original` | 310 880 | 310 424 | 102 804 | 55 640 | 8,131 s |

El impacto de la ampliación del banco es de **0 B** en las cuatro métricas de los dos perfiles frente a la fase anterior. Se reconfirmó en el ELF Lite la presencia de PID, EKF, CRTP, recepción de posición, adquisición de sensores, supervisor y parada de motores. Sigue pendiente medir la carga de CPU en ejecución. [Resultados de las suites](TESTING.md)

## Contrato de modo 1 en anfitrión antes del enlace ARM

El nuevo receptor C y el buzón Python se ejecutan en anfitrión. La inspección del ELF ARM comprueba que los símbolos `liteMode1*` quedan fuera del firmware, que conserva PID, EKF, supervisor y parada. El inventario de RAM continúa priorizando el heap de **30 000 B**, los buffers de sesgo de giroscopio (**6 188 B** y **3 116 B**) y el buffer del flasher de deck ESP (**4 026 B**). En CCM, las reservas destacadas siguen siendo la pila de temporizadores de FreeRTOS (**2 400 B**), `logOps` (**2 048 B**) y la pila de Kalman (**1 800 B**).

Para decidir el dimensionamiento durante ejecución real, medir primero el mínimo de heap libre y el mayor uso de las pilas de estabilización, EKF, temporizadores y recepción bajo arranque, convergencia, ráfagas y recuperación de enlace. En esas ventanas registrar la ocupación y las pérdidas de la cola de medidas EKF y la carga de CPU y las latencias de recepción y estabilización, incluidas las interrupciones. Medir aparte la concurrencia y el uso de buffers de giroscopio, ESP y logging en las configuraciones que los retienen. Sin dichas medidas, se conservan las reservas existentes.

| Perfil recompilado | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) |
|---|---:|---:|---:|---:|
| `lite` | 187 032 | 186 576 | 76 856 | 38 176 |
| `original` | 310 880 | 310 424 | 102 804 | 55 640 |

El impacto medido respecto a la fase anterior es **0 B** en las cuatro métricas y en ambos perfiles. Estas cifras corresponden al firmware ARM con el contrato aún aislado. La huella futura de integrarlo y la carga de CPU durante ejecución siguen pendientes.

## Huella de la integración diagnóstica ARM

| Perfil | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) |
|---|---:|---:|---:|---:|
| `lite` anterior | 187 032 | 186 576 | 76 856 | 38 176 |
| `lite` con diagnóstico | 188 764 | 188 308 | 76 872 | 38 176 |
| `original` | 310 880 | 310 424 | 102 804 | 55 640 |
| Diferencia de Lite | **+1 732** | **+1 732** | **+16** | **0** |

En el ELF Lite, las funciones del contrato y su autoprueba ocupan **1 208 B** de código. La función que empaqueta la observación ocupa **44 B** y el acceso a la copia de Kalman, **20 B**. El MAP confirma que las entradas de texto del contrato están en el área enlazada y que la sección independiente de `liteMode1Disarm` queda descartada, con su lógica incorporada en sus llamadas. El ELF ubica en RAM las dos copias diagnósticas de 8 B y la observación de 4 B. El incremento neto de secciones es de 16 B debido a la disposición y el relleno de enlace. El aumento total de Flash incluye el código añadido a las tareas originales, los datos de la autoprueba, la entrada de log y los ajustes de enlace. Las cifras de símbolos describen el código directo y el total de secciones describe el coste real del perfil.

No cambian las reservas de heap, pilas, buffers o colas. El contrato se comparte entre ARM y anfitrión, con lo que se evita mantener dos validadores. Para trabajo posterior, medir el coste de copiar bajo mutex, publicar la observación y ejecutar el chequeo de arranque, además de los picos de pilas y CPU previstos. Frente a la referencia histórica, la reducción queda en 39,12 % de binario, 39,18 % de Flash, 25,20 % de RAM principal y 31,39 % de CCM. Se supera el objetivo orientativo del 20 % para el binario. RAM principal y CCM siguen por debajo de sus objetivos del 40 %.

## Instrumentación de recursos para el banco físico

El perfil opcional `lite-resources` incorpora [lite_resources.c](../../src/modules/src/lite_resources.c). Exporta en `liteRes` el heap libre y su mínimo histórico en bytes, el margen mínimo de pila en bytes para estabilizador y Kalman, y los contadores de tiempo total e inactivo en microsegundos. Un margen de pila igual a `UINT32_MAX` indica tarea ausente. El script solicita estas señales en un bloque independiente a 1 Hz solo cuando están presentes. La fracción no inactiva se estima entre dos observaciones por diferencias de contadores de 32 bits. Las interrupciones pueden quedar atribuidas al contexto interrumpido y la consulta tiene coste propio. El resultado orienta el diagnóstico y no es una medición aislada de CPU por tarea.

El firmware instalado reportará únicamente señales presentes en su TOC. La consola del checkout actual imprime el heap al arrancar y el módulo `sysload` permite un volcado por escritura de parámetro. El banco de lectura no usa ese disparador. Heap mínimo, pilas y carga solo se cuantificarán si el firmware instalado o la imagen opcional autorizada exponen los contadores. Conservar reservas hasta medir ventanas comparables de arranque, reposo, ráfagas y recuperación, y evaluar por separado el coste de la instrumentación.

La compilación ARM de `lite-resources` mide **189 348 B** de binario, **188 892 B** de Flash, **76 872 B** de RAM principal y **38 176 B** de CCM. El coste estático frente a Lite es **+584 B** de binario y Flash y **0 B** de RAM principal y CCM. El ELF confirma la tabla `liteRes` y los símbolos de FreeRTOS que permiten consultar el margen de pila y el contador inactivo.

El firmware instalado reportó `2026.08 +4`. Su tabla de telemetría carecía de los contadores `liteRes`, así que en el ensayo físico no se midieron heap, margen de pila ni CPU. El RTT del eco y la frecuencia de telemetría quedan como referencia de comunicación en reposo. [Resultados físicos](TESTING.md)

El 5 de diciembre se reconfirmó la huella estática de `lite-resources` con una compilación limpia. La validación dinámica permanece pendiente por autoarmado y PWM de arranque. [Punto de control](TESTING.md)

## Huella estática de lite-bench frente a lite-resources

| Perfil | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) |
|---|---:|---:|---:|---:|
| `lite-resources` | 189 348 | 188 892 | 76 872 | 38 176 |
| `lite-bench` | 178 528 | 178 072 | 76 404 | 38 176 |
| Diferencia | −10 820 | −10 820 | −468 | 0 |

No se redimensionaron heap, pilas, buffers ni colas. El descenso de secciones estáticas incluye código y estado descartados al excluir el controlador físico, la sobreescritura, el passthrough operativo y las pruebas de salud actuantes. El ELF conserva 30 000 B de heap, 1 800 B en cada pila de estabilizador y Kalman, 1 200 B en la pila de passthrough y 512 B en cada una de sus colas. Las futuras observaciones del heap, los márgenes de pila y el tiempo inactivo describirán este perfil en reposo. No incluirán el coste de transacciones PWM, mezcla con motores autorizados, compensación de batería bajo carga, sonidos de motor o pruebas de salud actuantes. No deben usarse para dimensionar reservas de perfiles operativos. [Seguridad](SAFETY.md)

## Fallo de la primera medición dinámica

No se obtuvieron valores de heap, pilas, CPU, ocupación o frecuencia de tareas. Las señales de recursos existían en el TOC y el bloque no devolvió muestras. La revisión de fuentes y desensamblado identifica un defecto concreto de la sonda. `stackFree()` pasa `STABILIZER` de 10 caracteres a `xTaskGetHandle()`, que exige longitud menor que `configMAX_TASK_NAME_LEN=10` y llama a `assertFail` si se incumple. Ese camino explica el cese de telemetría y la falta de respuesta al borrar el bloque. No se capturó en vivo la consola de aserción. Para una revisión futura, pasar los handles de las tareas ya creadas y probar su adquisición en anfitrión antes de generar otro artefacto. Los cambios de reservas y el reflasheo quedaron fuera de esta sesión. [Sonda](../../src/modules/src/lite_resources.c) · [Mediciones físicas](TESTING.md)

## Corrección de la sonda de pila

FreeRTOS guarda la etiqueta en `pcTaskName[configMAX_TASK_NAME_LEN]` y fuerza la terminación nula en el último byte. Con el límite de diez bytes, `STABILIZER` se almacena como `STABILIZE`. En el ELF anterior, `xTaskGetHandle` comprobaba que la entrada no superara nueve caracteres y llamaba a `assertFail` si se excedía. El otro nombre que consultaba la sonda era `KALMAN`, de seis caracteres. El fallo físico observado fue la ausencia de tramas de recursos y de confirmación de borrado al abrir el bloque. La rama de aserción se demostró por código y desensamblado. No se capturó en vivo la consola de aserción.

Cada módulo conserva el `TaskHandle_t` devuelto por la creación estática de su tarea permanente. `liteRes` consulta esos dos identificadores, ignora el contexto del callback y devuelve `UINT32_MAX` cuando no hay handle. FreeRTOS interpretaría un handle nulo como la tarea llamante, por lo que la comprobación ocurre antes de llamar al kernel. Ya no se habilita `xTaskGetHandle` para instrumentación. No hay un selector de identificadores ni punteros procedentes de CRTP.

Los seis valores se consultan desde el trabajador de log existente. El scheduler crea idle e inicializa el temporizador de estadísticas antes de ejecutar ese trabajador, por lo que las adquisiciones actuales de idle y reloj no se usan antes de su inicialización. La tabla enlazada inicializa explícitamente los callbacks. Las aserciones de integridad quedan activas. La búsqueda de tareas y su suspensión del scheduler desaparecen. El coste que permanece es el recorrido de la zona libre de cada pila, dependiente del margen, más los accesos a contadores. El procedimiento conserva el muestreo de recursos a 1 Hz y deja pendiente medir el coste bajo carga.

| Perfil | Binario anterior → nuevo (B) | Flash anterior → nueva (B) | RAM principal anterior → nueva (B) | CCM (B) |
|---|---:|---:|---:|---:|
| `lite-bench` | 178 528 → 178 304 | 178 072 → 177 848 | 76 404 → 76 412 | 38 176 |
| `lite-resources` | 189 348 → 189 124 | 188 892 → 188 668 | 76 872 → 76 880 | 38 176 |

En ambos perfiles instrumentados se miden **224 B menos de binario y Flash** y **8 B más de RAM principal** para los dos handles. El ELF del banco conserva 30 000 B de heap, 1 800 B en cada pila de estabilizador y Kalman, 1 200 B en la pila de passthrough y 512 B en cada una de sus colas. El coste temporal y los márgenes dinámicos no se han medido con la imagen corregida.

## Estado de las mediciones del candidato corregido

El primer intento de programar `c05441f9` se detuvo por la discrepancia del campo heredado. En el intento posterior se confirmó el UID de aplicación y se leyó el contenido anterior de Flash. Faltó una confirmación de radio al cargar el primer búfer temporal y se abortó antes de solicitar la escritura. Las ventanas de 5, 15 y 60 s quedaron sin ejecutar. No hay nuevas medidas físicas de heap, pilas, carga de CPU, ocupación de colas o buffers, tareas, frecuencias de ejecución, RTT o convergencia del EKF.

La referencia estática del candidato sigue siendo 178 304 B de binario, 177 848 B de Flash, 76 412 B de RAM principal y 38 176 B de CCM. Se conservan las reservas verificadas de 30 000 B de heap y 1 800 B para cada pila de estabilizador y Kalman. Para evaluar reducciones de reservas quedan pendientes medir el margen mínimo por tarea, el coste del recorrido de pilas y la ocupación de las colas bajo cargas representativas. [Registro del intento](TESTING.md#intento-autorizado-de-lite-bench-corregido-6-de-diciembre-de-2026)
