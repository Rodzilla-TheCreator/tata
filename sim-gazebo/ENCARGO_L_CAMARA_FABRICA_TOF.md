# Encargo L para el Claude Code de SUPERSPEED · La cámara de fábrica y la ToF (17-dic-2026)

Sin EDR funcional hasta nuevo aviso (`docs/26`). La meta nueva es **ir a RETHINK a grabar, sin mandar nada al equipo**,
con el rig de `herramientas/rig_unas/LEEME.md`. Lo de la sim es dejar listo cómo se va a leer lo que se grabe allá.

## 1 · La cámara de las uñas, como las de fábrica (asumida)

`percepcion/camara_unas_fabrica.md` trae lo que se encontró. Lo que hay que suponer:
- **HFOV 50°**, la mitad del ángulo que la Orlaco y la Toyota;
- **PAL entrelazado**, 720 × 576, con un sensor de ~640 × 480 (CMOS de 1/4");
- **el lente inclinado 10° dentro de la carcasa**, hacia la otra uña;
- 12 V;
- **montada a 0.20–0.25 sobre el fondo de la uña** (K paso 3).

Qué hacer:
1. Esa cámara en `unas_mundo.py` / `unas_gz.py`, con el entrelazado simulado: los dos campos tomados con 20 ms de
   diferencia, con la marcha y el pantógrafo moviéndose.
2. `barrido_unas.py` y la tabla de I, con las tres bases (galva, negra, mixta), comparadas contra la C920.
3. `--desentrelazar` (un solo campo) contra el cuadro entero: ¿cuál mide mejor en movimiento?
4. **Control:** con la inclinación de 10° puesta en el mundo pero no en el detector, el lateral tiene que salir mal. Si
   sale bien, el detector no está usando el montaje.

## 2 · La ToF de la extensión

Montaje (`herramientas/rig_unas/LEEME.md`): VL53L1X en el **costado del carro**, por fuera de las tijeras, mirando a una
banderita pegada al costado de la placa de las uñas. ROI de 4 × 4 (~15°), 25 Hz.

1. **El modelo del sensor:** ruido σ ~5 mm a 1 m (supuesto, lo mide el banco), 25 Hz, 40 ms de retraso. Medidas
   inválidas (estado ≠ 0) el 2 % del tiempo.
2. **¿El cono ve las tijeras?** Con la geometría del pantógrafo, en todo el recorrido (0 → 1.067), decí qué ve el cono
   de 15° desde ese montaje, y si en algún punto entra un brazo. Si entra, decí dónde correr la ToF o la banderita.
3. **El ciclo (`ciclo.py`) con la ToF en vez del bus**, y con el **catálogo de ocupación** (sin LiDAR, maje: las
   bahías ocupadas se anotan a mano):
   - con el catálogo bien: ¿deja en N1 sin empujar nada?
   - con una bahía mal catalogada (dice vacía y está ocupada): qué pasa. Tiene que parar sin empujar, por la ToF (el
     pantógrafo no avanza lo que se le pidió) o por la cámara.
4. **La altura a 7 m:** el mástil flexa y la uña cae más adelante y más abajo de lo que dice la geometría. Con un modelo
   simple de flexión (supuesto: 2 cm por metro de altura con 1 t, la mitad vacío), decí cuánto se equivoca la extensión
   medida en el carro respecto de dónde está la punta, en N1, N3 y N5. Es para saber si N2+ necesita algo más.

## 3 · Lo que se va a grabar en RETHINK, como banco

Un lector para lo que traiga maje: el video crudo (`.avi`) + la ToF (`.csv`) + el bus si hay, sincronizados por la
palmada. Que `camara_unas.py --video` y la ToF salgan en un solo CSV por toma. Probalo con un video sintético de Gazebo
grabado con el mismo formato.

Resultados en `resultados_superspeed.md` (L); commit + push a `main` al cerrar cada paso.

## 4 · Agregado (17-dic, maje): el pantógrafo a los extremos, con «ya paró»

El pantógrafo solo se usa todo afuera o todo adentro (N1). En vez de la ToF: **un giroscopio en un brazo de las tijeras**
(σ supuesto 0.05 °/s; sesgo que se calibra en reposo, residuo de 0.02 °/s). La lógica:
- extender o retraer hasta que la velocidad angular baje de un umbral durante 0.2 s;
- comparar el ángulo integrado y el tiempo contra lo esperado: si paró antes, es TRABADO;
- si no para pasado un tiempo máximo, es FALLA.

Qué hacer:
1. El ciclo con esto en vez de la ToF, con la hidráulica a ×0.7, ×1.0 y ×1.3.
2. ~~El catálogo mal (la bahía ocupada)~~ **Fuera de la meta (maje, 17-dic): el catálogo manda; detectar un cubo donde
   creemos que no hay queda para después. No correr este punto.** Era: El catálogo mal (la bahía ocupada), con el pantógrafo frenado a 0.25, 0.5 y 0.75: ¿desde qué freno lo detecta? La ToF
   lo detectaba a ≤ 0.5.
3. Controles:
   - el giroscopio muerto tiene que dar FALLA, no «llegó»;
   - un golpe al equipo con el pantógrafo quieto no tiene que leerse como movimiento.
4. Si el brazo se abre en **vertical** (maje lo confirma con una foto), además: el ángulo absoluto con el acelerómetro
   del brazo, sin deriva.

## 5 · Agregado (19-dic, maje): una luz en el pod de las uñas

maje quiere ponerle un LED a la carcasa de la cámara, alimentado en paralelo con ella (12 V). Para qué: ver siempre
igual, también en la segunda posición de una bahía oscura, y **ver adentro de la base del IBC con las uñas ya
metidas**, para seguir corrigiendo durante la entrada.

Qué hacer:
1. **La luz en el mundo**, un `spot` en el pod, para cada una de estas:
   - blanca difusa, ~300 lm, cono de 60°, al lado del lente (2 cm);
   - lo mismo arriba del lente (5 cm);
   - **control:** apagada.
2. `barrido_unas.py` con las tres bases y fondos oscuros: la bahía de atrás llena y en sombra, y la galva contra luz.
   - **El riesgo es el brillo en la base galvanizada.** Contá los cuadros con zonas saturadas y si el detector inventa o
     pierde huecos por eso.
   - ¿Mejora la mixta (la débil)?
3. **Adentro de la base**, con las uñas metidas 0.2, 0.6 y 1.0 m: ¿se ven los costados del hueco y la punta de la uña?
   ¿Alcanza para medir el lateral de la uña dentro del hueco (±1 cm) mientras entra? Si sí, un `detectar_dentro()`
   con sus controles:
   - uña centrada da 0;
   - uña corrida 2 cm da 2;
   - sin IBC da None.
4. Decí qué posición y qué cono de luz recomendás, y si conviene que se apague cuando no se está tomando (para no
   encandilar a nadie en el pasillo).

Resultados en `resultados_superspeed.md` (L §5).

## 6 · Agregado (23-dic, maje): se mide la altura y la extensión, nada a tope

Ver `herramientas/rig_unas/LEEME.md`, DECISIÓN v2.

1. **Altura:** un láser en el carro mirando hacia abajo, a una placa en el chasis. Ruido σ 2 mm (supuesto), 10–20 Hz.
   Cruzado con la bomba integrada (`0x187`) y el interruptor de elevación libre (`0x23BB`); si no coinciden, para.
2. **Extensión:** la ToF de la placa, mirando a una banderita en el carro, cortando a la extensión pedida (no a tope).
3. **Dejar** con «bajar hasta apoyar»: el último tramo despacio, hasta que el láser deja de bajar.
4. **El ciclo** con esto, a ×0.7, ×1.0 y ×1.3, en N1 y en N2 (con la flexión supuesta).
5. **Controles:**
   - el láser muerto → para;
   - el láser y la bomba en desacuerdo por 5 cm → para;
   - la ToF muerta → no extiende.
6. **(23-dic, v3) El láser de la altura va en el chasis, mirando hacia arriba**, a una banderita lateral del carro. En el
   mundo: ¿hay línea libre del chasis al carro, por fuera del perfil del mástil, de 0 a 7 m? ¿Qué tamaño de banderita
   aguanta la flexión supuesta del mástil con carga en N5? Reportá dónde ponerlo (x, y respecto del eje de carga).
