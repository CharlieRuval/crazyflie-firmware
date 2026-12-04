# Referencia del firmware original

## Plataforma y procedencia

- Familia confirmada por el usuario: Crazyflie 2.0, 2.1 o 2.1+. Las tres variantes comparten `cf2_defconfig`; el destino genera `cf2.bin`.
- Fuente del firmware: `654832287780a9cd572f4585e126c83653ca4017` (`master`). El firmware se compila desde `lite`, cuyo código original coincide con el de esa revisión. El generador oficial incorpora la revisión Git del checkout al binario.
- Entorno anfitrión: Ubuntu 26.04.1 LTS, Linux x86-64, Python de sistema 3.14.4. El lock de Bitcraze selecciona Python 3.13.12 para la compilación.

## Reproducción

Con los submódulos recursivos inicializados en las revisiones registradas, ejecuta desde la raíz:

```bash
tools/build/lite-baseline cf2 --tests
```

El script usa Pixi 0.78.0 y verifica el SHA-256 de la descarga oficial durante la primera preparación. Instala el entorno con `pixi install --locked` y crea una salida de compilación independiente por ejecución bajo `.cache/crazyflie-lite/`. Guarda ahí las versiones, los commits de submódulos, la configuración, los logs y los hashes. Con `--tests` usa el lock independiente de `tools/build/lite-test-env/` y ejecuta los targets oficiales `unit` y `test_python`. Los runners esperan la ruta `build/`. El script requiere que esté libre, crea un enlace temporal a la compilación recién generada y lo retira al terminar. Para compilar sin pruebas, omite `--tests`.

Pixi conserva las versiones del lock del firmware original y evita depender del compilador y Python del sistema. La ruta nativa requiere instalar paquetes de Ubuntu y validar nuevas versiones. Docker reproduce más de cerca el entorno de CI, pero añade un motor y una imagen que esta VM no tiene. Nix también requeriría instalar un gestor y su configuración oficial se describe como experimental. El lock de Pixi incluye el cliente de Crazyflie y mantiene sus dependencias como parte del entorno oficial.

## Métricas de compilación

Compilaciones desde cero con 24 trabajos. Checkout medido `fecaa1f75dd838728e9ebb8960c6a5c2b139cf6c`, con los 13 submódulos inicializados en las revisiones registradas. El binario y la configuración tuvieron el mismo SHA-256 en tres ejecuciones.

| Métrica | Valor |
|---|---:|
| Tamaño de `cf2.bin` | 310 064 bytes |
| Flash | 309 608 / 1 032 192 bytes (30 %) |
| RAM principal | 102 764 / 131 072 bytes (78 %) |
| CCM, RAM adicional | 55 640 / 65 536 bytes (85 %) |
| Tiempo real de compilación | 13,558 s, 11,132 s y 10,379 s |
| Parámetros y variables de log comprobados en ELF | 336 y 573 |

- Configuración oficial `cf2_defconfig` con `CONFIG_PLATFORM_CF2=y` y la selección por defecto `CONFIG_CRAZYFLIE_21_PLUS=y` para el perfil de hélices. Esta medición de software no confirma el perfil físico del dron.
- SHA-256 de `.config` `4f44c14672569e7c841f0b94f70781e519d2fba81cd46878de7ac98b3778dd3b`.
- SHA-256 de `cf2.bin` `7678f56dcd53b9cf25a92baee7fc6f140de036f91ee6116b1ee9e4115f789bdc`.
- Herramientas utilizadas: Pixi 0.78.0, GNU Make 4.4.1, GCC nativo 14.3.0, xPack GCC ARM 13.3.1 (20240614), GNU Binutils ARM 2.42.0.20240614 y Python 3.13.12.
- El intento inicial con `O=` generó `autoconf.h`, pero el Makefile buscó la cabecera en el directorio por defecto. Se resolvió pasando `KBUILD_OUTPUT` explícitamente. Las compilaciones finales no emitieron advertencias del compilador. El checkout carece de etiquetas Git y el generador de versión informó `NA` como etiqueta. Es un diagnóstico no bloqueante.

## Pruebas de software

- El entorno de pruebas usó Ruby 4.0.9, Rake 13.3.1, SWIG 4.5.1, Python 3.13.12, NumPy 2.4.3, PyYAML 6.0.3, pytest 9.2.0 y setuptools 84.2.1.
- El primer `make unit` pasó en 45 de 46 archivos. `test_pptraj.c` no pudo compilar debido a la declaración de `bzero` bajo C11 estricto. Para usar la declaración de libc con GCC 14, el script añade `-D_DEFAULT_SOURCE` solo al target de pruebas C.
- El primer `make test_python` intentó enlazar una extensión x86-64 con flags de Cortex-M4. El script pasa explícitamente los flags de enlace nativos del entorno al target Python.
- Ejecución completa de `tools/build/lite-baseline cf2 --tests` con salida 0: **572 pruebas C en 46 archivos** y **23 pruebas Python** aprobadas.
- Advertencias de las pruebas Python: dos mensajes de Make por redefinición del target, siete conversiones de puntero a entero al compilar para x86-64 y una advertencia de depreciación de NumPy sobre el argumento `copy` de `__array__`.
- La validación no incluyó pruebas físicas ni flasheo.

## Fuentes

- [Compilación y configuraciones de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/building-and-flashing/build/)
- [Entorno Pixi de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/building-and-flashing/pixi/)
- [Pruebas unitarias de Bitcraze](https://www.bitcraze.io/documentation/repository/crazyflie-firmware/master/development/unit_testing/)
- [Publicación oficial de Pixi 0.78.0](https://github.com/prefix-dev/pixi/releases/tag/v0.78.0)
