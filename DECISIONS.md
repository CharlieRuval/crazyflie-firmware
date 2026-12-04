# Decisiones de Crazyflie Lite

## 2026-12-04 — Rama de desarrollo

El desarrollo se realiza en `lite`, creada desde `master`. Mantener `master` como referencia permite comparar los cambios de Lite con el punto de partida del fork.

## 2026-12-04 — Referencia y validación del firmware

Se establecerá una referencia del comportamiento original antes de cambiar el firmware para poder detectar regresiones. El script `test_firmware.py` centralizará las pruebas automatizadas. Se distinguirán las comprobaciones de software de las que requieran el Crazyflie físico para que cada resultado indique qué se ha validado.

## Preparación reproducible del entorno

Para la primera compilación local se propone reutilizar el lock original de Pixi. Para repetir la compilación y ambas suites con el entorno de CI se propone fijar la imagen oficial por digest. La ruta nativa con Python 3.14 queda como alternativa sujeta a validar las extensiones SWIG y las dependencias de pruebas. La plataforma `cf2` sirve de ejemplo hasta confirmar la plataforma de referencia.

## Entorno adoptado para la referencia cf2

Se conserva el lock de Bitcraze para compilar y se añade un entorno bloqueado para Ruby, SWIG y las dependencias Python de las pruebas oficiales. Ambas instalaciones quedan dentro del repositorio. La referencia usa `cf2_defconfig`, el destino oficial de la familia confirmada, y registra el perfil de hélices que trae por defecto. Los ajustes para la compilación de anfitrión se aplican solo al invocar los targets de pruebas.
