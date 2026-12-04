# Decisiones de Crazyflie Lite

## 2026-12-04 — Rama de desarrollo

El desarrollo se realiza en `lite`, creada desde `master`. Mantener `master` como referencia permite comparar los cambios de Lite con el punto de partida del fork.

## 2026-12-04 — Referencia y validación del firmware

Se establecerá una referencia del comportamiento original antes de cambiar el firmware para poder detectar regresiones. El script `test_firmware.py` centralizará las pruebas automatizadas. Se distinguirán las comprobaciones de software de las que requieran el Crazyflie físico para que cada resultado indique qué se ha validado.
