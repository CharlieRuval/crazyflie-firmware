# Plan incremental de implementación y validación

| Fase propuesta | Trabajo | Criterio de paso |
|---|---|---|
| 0. Contrato y riesgos | Aprobar convenciones, interfaces, política de fallos y alcance de la primera implementación. Revisar las dependencias de arranque, armado, supervisor y driver. | Decisiones registradas y casos de prueba trazables a [Requisitos](REQUIREMENTS.md) y [Seguridad](SAFETY.md). |
| 1. Infraestructura de software | Usar el [banco de pruebas implementado](TESTING.md) y sus dobles. Integrar más adelante el selector, la validación de sesión y la telemetría de rechazos en el firmware antes de conceder autoridad de actuación. | Fuzz de entradas y pruebas de transiciones, watchdogs y parada pasan. Una consigna de otra sesión o modo nunca llega al actuador simulado. |
| 2. Posición y velocidad global | Reutilizar la ruta CRTP de localización, adaptar la validación del flujo y usar EKF y PID en cascada. Alimentar el estimador con trayectorias sintéticas y registros reproducidos. | Posición, velocidad, rumbo y frescura se verifican bajo ruido, latencia, pérdidas y cambios de marco. La respuesta se compara con el PID original en software. |
| 3. Tasas corporales | Introducir el adaptador de tasas y la entrada de colectivo, reutilizando el PID de tasas y la mezcla. Confirmar las convenciones por eje y la reacción a saturación. | Tasas positivas y negativas verificadas, yaw corporal independiente del objetivo de rumbo y límites de colectivo respetados con todas las combinaciones probadas. |
| 4. Motores individuales | Añadir el camino de salida atómico, gobernado por el supervisor. Revisar rutas heredadas de sobrescritura, compensación e idle. | Pruebas de mapeo, independencia de canales, valores límite y precedencia de parada pasan con órdenes no nulas, jitter y cambio de modo. |
| 5. Integración y perfil Lite | Cerrar la API Python y medir memoria, CPU, cola del estimador y latencia. Evaluar exclusiones de tareas, módulos y dependencias un cambio a la vez después de medir sus funciones y dependencias. | Compilación reproducible, suites de software y pruebas de regresión pasan. Comparar Flash, RAM, CCM y binario con [BASELINE.md](BASELINE.md). Verificar que solo se publican tres modos. |
| 6. Validación física futura | Revisar riesgos y preparar pruebas de radio y banco sin hélices. Evaluar por separado cualquier vuelo posterior. | Autorización explícita de hardware y criterios de aceptación aprobados. |

## Decisiones para aprobar antes de implementar

1. **Marcos y unidades.** Confirmar el convenio dextrógiro, los signos y la semántica de yaw de cada modo, así como el punto de aplicación, la relación con compensación y los límites operativos del colectivo y los mandos de motor.
2. **Estimación.** Con EKF aprobado, definir inicialización de rumbo, marco y recalibración. Definir calidad y frecuencia mínimas de la posición, demora tolerada y condiciones de recuperación.
3. **Protocolo.** Elegir versiones, canales o tipos CRTP, esquema de sesión y secuencia, control de autoridad, versión de `cflib` y política de compatibilidad para paquetes heredados sin timestamp.
4. **Operación segura.** Definir el armado explícito y su interacción con el supervisor. Se ha aprobado limitar las transiciones al estado desarmado. Fijar por modo frecuencia de mando, límites, plazo de detección y respuesta ante pérdida. Definir en qué entornos puede usarse el modo 3 y cómo se autorizaría un ensayo físico.
5. **Recorte posterior.** Decidir compatibilidad con client oficial, Log/Param, servicios de diagnóstico, decks y evitación de colisiones tras auditar sus dependencias.

Las pruebas de software preceden a cualquier actuación real. El banco actual valida el modelo de contrato y ejecuta las suites originales. El banco C ya reproduce fallos del firmware original en [Seguridad](SAFETY.md). Las regresiones deben pasar antes de conceder autoridad de actuación al selector. La integración con los drivers y las pruebas de todos los decoders quedan para las fases correspondientes.

## Línea de trabajo de recursos

Primero inventariar las secciones, símbolos y reservas del perfil `cf2`. A continuación comparar configuraciones equivalentes cambiando un grupo de funcionalidades por vez y medir también heap, pilas, colas, CPU y latencias bajo escenarios reproducibles. Los objetivos orientativos son −20 % de binario y −40 % de RAM principal y de CCM respecto a la referencia original. Flash, CPU y complejidad también deben reducirse. Aceptar cambios solo si las pruebas demuestran conservación de estabilidad, precisión y seguridad. Medir máximos y márgenes antes de ajustar reservas. [Inventario y procedimiento](OPTIMIZATION.md)

## Hito de entrada de posición

La entrada XYZ y su base de pruebas se completaron como paso independiente de la fase 2. Próxima aceptación: decidir confirmación del EKF activo, alineación de rumbo y política de sesión y latencia antes de usar XYZ para conceder autoridad de vuelo. El control de velocidad global y los otros modos siguen pendientes. El [perfil mínimo candidato](OPTIMIZATION.md) se probará en un experimento de configuración separado, sin alterar las reservas.

## Hito de validación del modo 1

El flujo original de consigna global y PID pasó pruebas de anfitrión con estados sintéticos. Antes de integrar un comando Lite de velocidad, aprobar los criterios de disponibilidad del EKF, alineación y frescura, y validar el rechazo de paquetes inválidos antes del controlador. Los resultados de configuración de decks son experimentales. Cualquier adopción exige revisar su cobertura y demostrar estabilidad, precisión y seguridad. [Criterios del modo 1](INTERFACES.md) · [Pruebas](TESTING.md) · [Experimentos](OPTIMIZATION.md)

## Validación de exclusiones del perfil Lite

Se introduce un perfil `lite` explícito, derivado de `xyz`, y variantes que aíslan los cambios de controladores, estimadores, decks y High Level Commander. El perfil completo sigue como referencia obligatoria. Las decisiones de modo 1 presentadas para aprobación se recogen en [Interfaces](INTERFACES.md). Integrar autorización y recepción de consignas de modo 1 queda para una fase posterior.
