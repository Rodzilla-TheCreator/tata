# Instalar en minutos (19-dic-2026)

**La regla de maje:** «quiero probar» → «¿cuánto te va a tardar?» → «ya lo instalé, probemos». **Que el rig se vea
limpio, se ponga rápido y se quite sin dejar rastro es parte del producto: le da credibilidad.** Todo lo que va en el
equipo se pone y se quita como el resto del rig. Nada se taladra, nada se corta, nada se pega que no salga.

## Cómo se trabaja con cada sitio

| | Banco / taller | RETHINK (el día de la instalación) |
|---|---|---|
| Cámara de las uñas | **la nuestra**, por el arnés | la nuestra, instalada en minutos |
| Calibración de cámaras | en el banco, con calma | **fotos del tablero y de la franja → superspeed → recalibra mientras maje habla con el cliente** |
| La franja | la cinta del Pasillo 0 (conocida) | **maje la mide con flexómetro (tres puntos por lado) → superspeed arma `sitios/rethink.json` mientras tanto** |
| El catálogo de ocupación | a mano | a mano, con el encargado del almacén |

**Si no hay internet en RETHINK:** la i3 calibra sola, con `calibrar_sitio.py`, que ya corre ahí (10 % de un núcleo).
superspeed queda para la revisión en Gazebo después. La instalación no puede depender de la red.

## Los módulos, cada uno con su tiempo

Meta: **todo el rig en ≤ 30 min** con el equipo apagado, y **≤ 15 min para sacarlo**. Cada módulo: imanes, velcro o
abrazadera rápida, **un conector con llave y con etiqueta**, y nada suelto.

| Módulo | Cómo se pone | Meta |
|---|---|---|
| Caja del rig (ESP, CAN aislado, relés, DC-DC) | imanes bajo la consola, un solo mazo de salida | 2 min |
| DB9 (CAN) | se enchufa | 1 min |
| Timón (emulador) | conector en Y con el interruptor original / TaTa | 3 min |
| Pedal (emulador) | conector en su lugar | 3 min |
| Alimentación | terminal de ojo en la toma B, con su fusible; **o batería propia** si el cliente no quiere que se toque nada | 5 min |
| Las dos cámaras de la franja | soportes magnéticos en la columna fija, ya con la altura y el ángulo fijos | 3 min |
| **El pod de las uñas** (cámara + MPU6050, y la ToF si queda) | una sola carcasa con imanes sobre la uña izquierda; el cable **atado con velcro al mazo que ya cruza el pantógrafo**, en los mismos puntos | 5 min |
| Laptop / control | atril con imán, un USB | 1 min |
| Calibración en sitio | ver arriba | 10 min |

**El pod de las uñas** es la pieza que más se ve, y la que tiene que dar mejor impresión:
- **una luz (19-dic, maje):** LED blanco difuso en la carcasa, en paralelo con la cámara a 12 V. Da la misma imagen
  siempre y deja ver adentro de la base con las uñas metidas. El cuidado es el brillo sobre la galva: va de costado o
  arriba del lente, no en línea con él. La posición la elige superspeed (L §5);
- una carcasa, un cable y un conector;
- el lente con su giro de ~10° ya fijo en la carcasa, y el MPU pegado adentro, con el cero ajustado en el banco;
- la altura sobre el fondo de la uña la da la carcasa (0.20–0.25 m), no se ajusta en el sitio;
- ~~la versión sin cable para la placa: el MPU con su batería y ESP-NOW. Se elige en el banco según cuánto tarde y cómo
  se vea cada una.~~ **19-dic, decidido: el MPU va inalámbrico, pero sin batería.** Al pod ya llegan los 12 V de la
  cámara. Un ESP32-C3 chico adentro, con un buck de 12 a 5 V, lee el MPU y manda por **ESP-NOW** al ESP del rig:
  - no hacen falta hilos de datos ni carga de batería;
  - el cable del pod sigue siendo el de la cámara (coaxial + 2 de alimentación);
  - **si se cae el enlace**, el programa lo toma como «inclinómetro muerto» y para antes de NIVELA. No sigue a tiempo,
    que es lo que rozaba en la sim.
  - El inclinómetro comercial con batería y Bluetooth (tipo BWT901CL) sirve **para el banco ya mismo**, mientras se arma
    el pod.

## Lo que hay que preparar (banco)

- [ ] Una lista de instalación impresa, con fotos, y **cronometrarla** en el banco y en el taller. Si un módulo pasa de su
  meta, se rediseña el montaje, no se apura a la gente.
- [ ] Conectores con llave y etiquetas en todo; un solo color de mazo.
- [ ] El pod de las uñas en impresión 3D o en lámina, con los imanes.
- [ ] **[SS] Encargo M:** la calibración remota.
  - Entra: una carpeta con las fotos del tablero, las fotos de la franja con el equipo quieto y un `medidas.txt` con
    los números del flexómetro.
  - Sale: `sitios/rethink.json` + los `.npz` + un PASA / NO CIERRA.
  - Cómo se mueve: la i3 sube la carpeta (git o carpeta compartida); superspeed la toma, procesa y sube el resultado; la
    i3 lo baja.
  - **Medir la ida y vuelta: tiene que ser menos que una charla, unos 10 min.** Probarlo con datos de Gazebo y con
    fotos de banco.
