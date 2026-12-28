# Opciones de montaje sin fotos (27-dic-2026)

Las fotos que decidirían cada posición todavía no se pueden tomar. Por eso **el rig no depende de una sola posición**:
cada sensor tiene dos o tres lugares posibles y **todos usan la misma interfaz de montaje**. Lo que se elige en el
sitio se elige en minutos, y después se mide con flexómetro y va al archivo del equipo.

## La interfaz única: rosca de 1/4"-20 en todo

Cada caja (pod, láser, ToF, MPU) trae **una tuerca de 1/4"-20**, la rosca de trípode de cámara. Con eso cualquier
caja va en cualquiera de estos soportes:

| Soporte | Para qué | Dónde se compra |
|---|---|---|
| **Base magnética de olla** (60–80 mm, ≥ 40 kg) con perno 1/4" | sobre cualquier chapa plana | ferretería industrial / soportes de cámara |
| **Brazo articulado tipo «magic arm»** (11", un solo pomo) | apuntar en cualquier ángulo y trabar | tienda de foto |
| **Pinza «super clamp»** (agarra tubos y barras de 15–50 mm) | barrotes del respaldo, perfiles, bordes | tienda de foto |
| **Abrazadera en U** con perilla, para barra plana | respaldo, travesaños | ferretería |
| Cinta VHB + precinto | lo liviano, como respaldo de lo demás | — |

**El kit va en una sola caja: 3 bases magnéticas, 2 brazos, 2 pinzas, 2 abrazaderas.** No se taladra nada.

## Las opciones por sensor (en orden de preferencia)

### Altura de las uñas (0–7 m)

| | Opción | Sirve si… | Contra |
|---|---|---|---|
| **A1** | **Láser en el chasis, mirando ARRIBA**, a una banderita (15 × 15) con pinza en el costado del carro | hay línea libre por fuera del canal exterior del mástil | si no hay, no sirve |
| **A2** | **Encoder de hilo de 8 m**: el cuerpo con base magnética al pie del mástil, el hilo con gancho al carro | el hilo puede bajar por fuera del mástil, **aunque no sea recto** (un poco de ángulo es error de coseno, chico y calibrable) | el hilo queda expuesto |
| **A3** | **Láser en el carro mirando ABAJO**, a una placa en la pata o el chasis, en una caja con batería y ESP-NOW | el carro sobresale del mástil y debajo hay chapa | batería en el carro |
| A4 | Sin hardware: **la bomba integrada** (`0x187`) + **el interruptor de elevación libre** | siempre | ± varios cm: **solo como control cruzado** de A1/A2/A3 |

**28-dic, con las fotos del MT 113 (`campo/2026-12-28/`): ganadora A6, todo en el pod.** El mástil no deja línea
libre en ningún lado: por fuera del canal exterior están los faros, por detrás las mangueras y por dentro las cadenas
y los cilindros. A1 y A2 quedan en duda.

| | Opción | Sirve si… | Contra |
|---|---|---|---|
| **A6** | **Un láser en el POD, mirando ABAJO al piso**, pegado a la cara de la placa, por fuera del talón de la uña izquierda | la elevación se hace con el pantógrafo **adentro** (así es el ciclo: sube o baja adentro y después extiende). Ahí abajo está el piso entre las patas, siempre igual | con el pantógrafo afuera ve lo que haya abajo (piso del rack en N1, viga o IBC en N2+). El programa **solo usa la altura con la extensión adentro** (la ToF lo dice), o espera el piso en N1 |

- **La inclinación se corrige con el MPU del mismo pod:** altura = distancia × cos(ángulo) + lo que hay del láser al
  fondo de la uña. Con 4° serían 1.7 cm a 7 m; corregido, nada.
- **Con un IBC cargado:** el haz baja entre la cara de la placa y la cara de atrás del IBC, por fuera del talón de la
  uña. Hay que comprobar que entre (el talón mide unos cm).
- **Con esto el pod lleva todo:** cámara, LED, MPU, ToF y láser. **Por el mástil no sube nada nuestro**, solo el arnés
  de cámara (o la batería, D3).
- El láser: módulo de 10–40 m con salida UART y haz angosto. El piso refleja bien; la rejilla de la canaleta da un
  salto (filtrar).

**Regla en el sitio (vieja, para A1–A3):** A1 si se ve línea libre; si no, A2; A3 si hay chapa abajo del carro y A1 no entra. **A4 va
siempre**, cruzada con la que se elija.

### Extensión del pantógrafo (0–1.07 m)

| | Opción | Sirve si… | Contra |
|---|---|---|---|
| **E1** | **ToF en el pod** (respaldo), mirando ATRÁS a una banderita de ~30 cm con pinza en el carro | hay espacio por fuera de las tijeras | el cono puede ver los brazos |
| **E2** | **Encoder de hilo de 1.5 m**: el cuerpo en el carro, el hilo al respaldo | siempre: el hilo pasa por donde sea | otro hilo expuesto (corto) |
| E3 | MPU en un brazo de las tijeras (giroscopio) | siempre | relativo, deriva: **solo como control** de E1/E2 |

**Regla en el sitio:** E1 primero. Prueba de 30 s: extender y retraer mirando la lectura; si salta (ve los brazos),
se pasa a E2.

### Inclinación

| | Opción | Notas |
|---|---|---|
| **I1** | **MPU6050 dentro del pod** | el pod va en el respaldo, que se inclina con la placa |
| I2 | inclinómetro comercial con batería y Bluetooth, con base magnética en la placa | si el pod no está listo, o como segundo, para comparar |

### El pod (cámara + LED + MPU + ToF + ESP32-C3)

| | Dónde | Sirve si… |
|---|---|---|
| **P1** | **en el respaldo, con super clamp o abrazadera en U**, sobre la uña izquierda | siempre que haya respaldo (el 122 lo tiene). **Es igual en el 122 (uñas 1.06) y en RETHINK (1.20)**: no depende del largo de la uña |
| P2 | base magnética en la cara de la placa, sobre la uña izquierda | sin respaldo |
| P3 | base magnética sobre la uña | último recurso: cambia con cada uña |

La altura del pod se ajusta corriéndolo por el barrote hasta **0.20–0.25 m sobre el fondo de la uña**, con un taco de
medida. El giro de ~10° lo mide `camara_unas.py --giro`.

### Alimentación y datos del pod

| | Opción | Sirve si… |
|---|---|---|
| **D1** | **el arnés de cámara del equipo** (video + 12 V), y los datos por ESP-NOW | el equipo trae arnés |
| D2 | **cable espiral propio**, atado con velcro al mazo de mangueras que ya cruza el pantógrafo y el mástil | no hay arnés y el mazo tiene recorrido |
| D3 | **batería 18650 en el pod**, video por 5.8 GHz analógico y datos por ESP-NOW | no hay arnés ni recorrido. Batería que se cambia cada día |

## Lo que se prepara en el banco para que el sitio sea rápido

- [ ] Las cajas con su tuerca de 1/4", y el kit de soportes.
- [ ] Los dos encoders de hilo (8 m y 1.5 m), aunque se lleven de plan B: con ellos ninguna opción queda sin salida.
- [ ] Un taco de medida de 0.20–0.25 m para la altura del pod.
- [ ] La hoja del equipo: qué opción se usó en cada sensor y las medidas con flexómetro (dónde quedó cada caja respecto
      del eje de carga y del pie del mástil). Esa hoja es la que lee el programa.
- [ ] **Ensayo en el banco con un «mástil de mentira»**: un perfil vertical con una tabla que sube y baja. Las tres
      opciones de altura y las dos de extensión, instaladas y cronometradas, contra el flexómetro.
