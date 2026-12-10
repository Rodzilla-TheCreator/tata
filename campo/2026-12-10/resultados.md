# 10-dic-2026 · MT 122 — los giros importantes (G8, G9, G11), la escala corregida y la vuelta del pasillo resuelta

**Equipo: EDR18N2 MT 122.** maje con el control de juego, el pedal emulado y tortuga. Marcas en la **punta de las patas**
(18 cm delante del eje de carga, 120 de ancho). Laptop de maje, COM6 = ESP con `herramientas/rig/teleop_wasd`.
Detalle de cada prueba: `campo/giros_odometria/resultados.md`. Logs: `herramientas/rig/logs/teleop_wasd_20261210-*.log`.
La alimentación del rig desde el equipo (otro frente del mismo día, desde maquinon): `alimentacion.md`.

## Resultados

| Prueba | Giro log / tiza | Eje: diferencia | Qué dice |
|---|---|---|---|
| G8 ×2 (tope corto, pivote) | −39.0 / −38.5° | 0.9 cm | el pivote sale como el modelo; las dos corridas iguales en el log |
| G9 (tope largo, pivote) | +40.1 / +39.1° | 1.9 cm | **`e` = 0.325 confirmado en el 122 por los dos topes** |
| G11 ×2 (la vuelta del pasillo) | −88.9 / −88.7° y −89.7 / −88.9° | 6.9 y 13.7 cm | **rumbo ✔ (0.2 y 0.8°), el culo pasó pegado a la cara de enfrente sin cruzarla**; la posición se corre 7–14 cm y no se repite (el log sí) |

- **La escala del giro sale ~0.98 en G3, G8 y G9 y también en el avance**: no es el entre ejes (maje: 1.688 se ve
  bien) sino la escala de la marcha. **Cargado al ESP: 6.48e-4** (era 6.61e-4). El G11 se corrió con la nueva.
- **La vuelta del pasillo (criterio de maje):** al salir de la bahía la posición no importa porque la corrige la
  línea; importaban el rumbo y el culo, y salieron. Al entrar, la vuelta repite el camino: I3/D3 a ~2 cm de I1/D1.
  **El giro queda resuelto con odometría; la posición fina, con la línea** (y la cámara de las uñas para la toma).
- En la 1.ª G11 las uñas rasparon el piso; el pasillo de tiza quedó ~3.5 cm angosto (línea chueca, a ojo).

## Medidas nuevas del 122

| Medida | Valor | Antes |
|---|---|---|
| uña: punta → cara vertical | **1.06 m** | 1.20 (RETHINK, otras uñas) → largo total ~2.77 (no 2.91) |
| punta de las patas → eje de carga | 0.18 m (09-dic) | +0.25 supuesto |

Con las uñas de 1.06, en la posición de la receta la punta queda **11 cm antes** de la cara de la bahía (no 3 pasada).
El G11 del taller se ubica **por las patas**: cara de la bahía a 0.77 m de su punta, cara de enfrente 3.00 m más atrás.

## Lo que se cambió en el código (todo en `main`)

- `teleop_wasd.ino` (cargado): **escala 6.48e-4**.
- `teleop_wasd.py`:
  - el control vuelve a maje en cuanto una prueba termina o se aborta (antes quedaba en 0 hasta apretar A);
  - **aviso rojo y corte de prueba con el PARKING puesto** (los 282 tics «no anda» del día eran el parking);
  - la gráfica del G11 con el pasillo (caras, postes de la bahía, cara del cubo), las uñas del 122 y el margen del
    chasis en todo el giro (**7.5 cm**, la receta da 8);
  - la silueta con el **culo en arco** (de `giros.html`; el culo en esquina daba −6.6 cm de margen falso);
  - el texto del G11: ubicar el equipo por las patas.

## Pendiente

- **La línea** (fase 1 de `docs/26`): cinta, las dos webcams en la columna, el detector en la i3.
- Repetir G11 con las uñas bien levantadas, si se quiere ver cuánto pesaba el roce (opcional).
- Punta de la uña → eje de carga con el pantógrafo recogido (para el dibujo de las uñas del 122).
