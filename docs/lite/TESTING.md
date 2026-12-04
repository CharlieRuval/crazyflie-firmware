# Banco de pruebas de Crazyflie Lite

Desde la raíz del repositorio, con los submódulos recursivos inicializados:

```bash
python3 test_firmware.py
python3 test_firmware.py --suite simulated
python3 test_firmware.py --suite official --timeout 600 --json .cache/crazyflie-lite/informe.json
```

La ejecución por defecto incluye las suites simuladas, la compilación oficial `cf2` y las pruebas originales C y Python. La simulación usa la biblioteca estándar de Python. La fase oficial reutiliza [el script de referencia](../../tools/build/lite-baseline), Pixi y ambos archivos de bloqueo ya existentes. Puede necesitar red si los paquetes aún no están disponibles en la caché. Los targets oficiales necesitan que la ruta `build` esté libre mientras se ejecutan.

El informe muestra cada etapa como aprobada, fallida o no ejecutada. El JSON incluye estado por etapa, conteos observados, métricas de compilación, tiempo de ejecución, diagnósticos de timeout y rutas de los logs. De forma predeterminada, informe y logs se guardan bajo `.cache/crazyflie-lite/test-run.*`. El código de salida es 0 al aprobar todas las etapas seleccionadas, 1 cuando alguna falla, vence su tiempo o queda incompleta, 2 ante argumentos inválidos o fallo al escribir el informe y 130 en caso de interrupción de usuario. El tiempo máximo se aplica por subproceso, con hasta tres segundos para el cierre tras una señal de terminación.

## Qué comprueba cada capa

| Capa | Evidencia |
|---|---|
| Modelo de contrato Python | [`tests_lite/simulation.py`](../../tests_lite/simulation.py) inyecta reloj manual, transporte en memoria y salida falsa con historial. [`tests_lite/test_contract.py`](../../tests_lite/test_contract.py) comprueba rangos, valores especiales, mensajes defectuosos, transiciones, vencimientos, reconexión y prioridad de parada. |
| Firmware original | Se compila el perfil `cf2` y se ejecutan los targets oficiales `unit` y `test_python`. Se registran Flash, RAM, CCM, tamaño de binario, tiempos y hashes para comparar con [la referencia](BASELINE.md). |
| Actuación integrada y física | El estado de hardware es siempre `not_run` en este runner. La regresión de `motorPowerSet` queda descrita con un oráculo para la última escritura del driver en [Seguridad](SAFETY.md). |

El modelo acepta mensajes lógicos serializados como JSON. El formato real de CRTP queda pendiente. Los plazos de 100 ms para comandos y 250 ms para posición, así como los límites auxiliares de velocidad lineal, tasa y posición, son únicamente parámetros del banco. Los modos de velocidad y tasas no calculan actuación en el modelo. El modo de motores escribe exclusivamente en memoria para poder observar precedencia y cortocircuitos de seguridad. Las pruebas no ejecutan el supervisor C de Lite, ni predicen dinámica, estabilidad o distancias de seguridad.

Para ampliar la cobertura de software, añade casos bajo `tests_lite/` con `unittest` y dobles sin hardware. Una fase física futura deberá usar un punto de entrada explícito y separado, con autorización previa. La ejecución actual no autodetecta radios ni importa `cflib`.

## Resultado de esta fase

La ejecución completa sobre el firmware de `8edf6ff4` aprobó 14 pruebas simuladas, 572 pruebas oficiales C y 23 pruebas oficiales Python. Las pruebas físicas quedaron sin ejecutar. También se verificaron el informe y el estado de salida 1 al forzar un timeout, y el estado 2 al introducir un plazo inválido.

| Métrica `cf2` | Referencia original | Esta fase |
|---|---:|---:|
| Binario | 310 064 bytes | 310 064 bytes |
| Flash | 309 608 bytes | 309 608 bytes |
| RAM principal | 102 764 bytes | 102 764 bytes |
| CCM | 55 640 bytes | 55 640 bytes |
| Compilación limpia con 24 trabajos | 10,379–13,558 s | 9,459 s |

El SHA-256 de `.config` coincide con la referencia. El SHA-256 de `cf2.bin` es `b768b04077055f108facc8e4e2abe6ae93814bab9f6c7266be466778411f6a6f`. La comparación byte a byte detectó 16 diferencias, todas localizadas en la cadena y los campos numéricos de revisión Git. Los avisos ya documentados de compilación de los bindings (Make, conversiones de puntero) y de NumPy se repitieron. La falta de etiquetas Git produjo el aviso habitual de versión `NA`.
