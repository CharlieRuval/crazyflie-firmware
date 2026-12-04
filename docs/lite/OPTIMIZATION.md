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

Los perfiles excluyen componentes mediante Kconfig de forma experimental. El perfil por defecto sigue siendo el original. No se modificaron las capacidades configuradas de pilas, heap, buffers ni colas.

| Perfil `cf2` | Binario (B) | Flash (B) | RAM principal (B) | CCM (B) | Tiempo de compilación |
|---|---:|---:|---:|---:| ---: |
| [Referencia histórica](BASELINE.md) | 310 064 | 309 608 | 102 764 | 55 640 | 10,379–13,558 s |
| Original de esta fase | 310 880 | 310 424 | 102 804 | 55 640 | 9,189 s |
| `sin-loco` | 291 296 | 290 840 | 100 452 | 40 800 | 9,476 s |
| `xyz` | 275 480 | 275 024 | 97 020 | 40 800 | 8,974 s |

Respecto al perfil original de esta fase, `sin-loco` ahorra 19 584 B de binario y Flash, 2 352 B de RAM principal y 14 840 B de CCM. `xyz` ahorra 35 400 B de binario y Flash, 5 784 B de RAM principal y 14 840 B de CCM. Son deltas de compilaciones comparables. Respecto a la referencia histórica, `xyz` reduce binario un 11,15 %, Flash un 11,17 %, RAM principal un 5,59 % y CCM un 26,67 %. Los objetivos orientativos del 20 % de binario y 40 % de cada región de RAM siguen pendientes.

Las suites aplicables de ambas variantes pasaron. Kconfig excluye de la ejecución oficial las pruebas específicas de los decks retirados. La carga dinámica de CPU y la precisión del control siguen sin medir. [Cobertura por perfil](TESTING.md)
