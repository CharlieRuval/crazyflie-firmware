# Alcance funcional de Crazyflie Lite

## Requisitos confirmados

Crazyflie Lite será una plataforma experimental de control para **Crazyflie 2.1**. Python se comunicará con el dron mediante **Crazyradio 2.0**. El firmware ofrecerá exactamente tres modos de vuelo.

| Modo | Entradas confirmadas | Comportamiento requerido |
|---|---|---|
| 1. Velocidad lineal | `vx`, `vy`, `vz` en m/s, en el marco global, y velocidad angular de yaw en rad/s | Control a bordo, con el PID en cascada original. |
| 2. Velocidad angular | Tasas de roll, pitch y yaw en rad/s, expresadas en el marco del cuerpo, y empuje colectivo desde Python | Seguimiento de las tres tasas corporales. Colectivo normalizado entre 0 y 1. |
| 3. Motores individuales | Cuatro consignas independientes `m1`, `m2`, `m3`, `m4`, cada una entre 0 y 1, como mandos de actuación | Conserva supervisión, armado, desarmado y parada de emergencia. |

**Posición externa.** Los tres modos aceptarán por una interfaz independiente una posición `x, y, z` en metros, expresada en el mismo marco global de la velocidad lineal. La adquisición y la transformación desde el marco del proveedor serán responsabilidad de Python. El firmware recibirá observaciones genéricas y será independiente de Mocap, Vicon, OptiTrack y otros proveedores concretos.

**Seguridad.** El sistema deberá tratar la pérdida del enlace, los comandos inválidos, la posición obsoleta y los cambios de modo. La autorización del supervisor debe seguir siendo un requisito para los motores. El estado desarmado y los estados de fallo son estados de seguridad.

Se ha aprobado conservar el EKF original, reutilizar CRTP con compatibilidad cuando sea viable y permitir cambios de modo exclusivamente con el dron desarmado.

## Requisitos permanentes de recursos

Reducir el binario, Flash, RAM principal, CCM y carga de CPU. Eliminar tareas, módulos y dependencias innecesarios para simplificar el firmware. Cada reducción debe conservar la estabilidad, la precisión del control y la seguridad.

Objetivos orientativos respecto a [BASELINE.md](BASELINE.md): −20 % de binario, −40 % de RAM principal y −40 % de CCM. La viabilidad queda abierta. Para Flash y CPU se requiere reducir el consumo medido, con umbrales por definir tras medir escenarios representativos. El análisis y el procedimiento de medida están en [OPTIMIZATION.md](OPTIMIZATION.md).

## Verificación prevista

- **Modo 1.** Usar consignas sintéticas y rumbos conocidos para verificar que un vector global conserva su significado y se transforma una sola vez. Comparar el seguimiento con el PID original.
- **Modo 2.** Verificar los signos de los tres ejes y que la tasa de yaw siga una consigna corporal directa. Probar el empuje colectivo y la saturación conjunta sin hardware.
- **Modo 3.** Con una salida simulada, comprobar orden M1–M4, independencia, actualización atómica, límites y resultado de la parada con un comando no nulo pendiente.
- **Posición externa.** Inyectar observaciones de distintos proveedores simulados, cambiar de modo y comprobar que la estimación sigue recibiéndolas. Inyectar duplicados, retrasos y valores inválidos.
- **Alcance.** Verificar que interfaces originales, diagnósticos y comandos heredados no habilitan un cuarto modo o una ruta alternativa de actuación.

Las convenciones propuestas están en [Interfaces](INTERFACES.md). Los requisitos de fallo y los criterios pendientes de aprobación están en [Seguridad](SAFETY.md) y [Plan de implementación](IMPLEMENTATION_PLAN.md).

## Recepción XYZ implementada

La entrada XYZ externa usa metros en el marco global fijo y es independiente del proveedor y del modo. Se conserva el formato CRTP original y se añade una variante Lite versionada que transporta la edad declarada al emitir. El receptor valida estructura y valores. El EKF descarta muestras de este servicio que excedan la edad admitida al consumirlas. El formato heredado permite aplicar ese límite desde la llegada local.

La biblioteca [crazyflie_lite.py](../../crazyflie_lite.py) requiere un transporte inyectado y no concede autoridad de actuación. La validez de posición como condición de operación seguirá siendo una decisión separada del supervisor en las fases de vuelo.
