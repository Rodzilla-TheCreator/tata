# El ensayo general del taller: el line follower, fases 1 → 2 de `docs/26` (preparado el 07-dic-2026)

**Para maje, con la i3 y el Claude de campo.** Es la secuencia de `docs/26` (fase 1 banco, fase 2 equipo) en el orden en
que se hace, con el comando exacto, qué tiene que verse, qué cuenta como fallo y qué se anota. El detalle de la
calibración y de la prueba de aceptación está en `campo/linea/LEEME.md`; esto es el guion del día. Se anota en
**`campo/linea/resultados.md`** (crearlo si no existe), con la fecha y el número de equipo.

**Reglas que no cambian:**
- maje en el **pedal real** cada vez que el equipo puede moverse, y nadie a menos de 2.5 m;
- el ESP con `herramientas/rig/teleop_wasd.ino` cargado;
- si algo no es lo que dice este papel, **se para y se anota**: no se sigue «a ver si sale».

En la i3, una vez:

```
cd C:\...\tata
git pull origin main
py -m pip install pyserial opencv-python numpy scipy
```

---

## Fase 1 · En el banco (sin el equipo)

### 1.1 · El ancho de la cinta (5 minutos, antes de pegar nada)

Con el calibre o el flexómetro, en **tres puntos** de cada rollo: el ancho de la cinta amarilla Wadfow.

| Qué se espera | Fallo | Qué se anota |
|---|---|---|
| **5.0 cm** (± 0.1) | fuera de 4.8–5.2 | los 3 anchos por rollo |

El programa usa 5.0 cm para el chequeo del ancho (`W_CINTA`, `--cinta-taller`). Si mide otra cosa, se anota el valor y
se cambia en `sitios/taller.json` **antes** de seguir: con 1 cm de error ya rechaza cuadros buenos.

### 1.2 · Una webcam mirando la cinta (la prueba de la regla)

La C920 en un soporte a **h 0.40** sobre el piso, mirando hacia abajo a **46°**, con la cinta pegada en el piso a ~0.4 m
de la vertical de la cámara y una regla perpendicular a la cinta.

```
py sim-gazebo\camara_franja.py --vivo --cam 0 --cinta amarilla --cinta-taller --foco 30 --h 0.40 --alfa 46 --yc 0 --y-esperado 0.40 --csv campo\linea\banco_amarilla.csv
```

**Lo que tiene que verse:**
- una línea verde sobre el borde interior de la cinta;
- arriba, `desvio … borde … rumbo … ancho 5.0 cm`.

Se corre la cinta (o la cámara) **0, ±2, ±4, ±6 cm** contra la regla. En cada posición se esperan 3 s y se anota el
`desvio`.

| Acepta | Fallo |
|---|---|
| el desvío medido = el de la regla ± 5 mm, en las 7 posiciones | más de 5 mm en alguna, o el ancho fuera de 4.5–5.5 cm |
| **cero** «franja» sobre una junta del piso, una mancha, y la sombra de una persona, **sin cinta** (30 s cada una) | una sola detección falsa |

Lo mismo con la **cinta negra**: `--cinta negra`, y su CSV aparte (`banco_negra.csv`).

La sim dice que esto sale. Con imagen sucia (sombra, movimiento, brillo, ±1 de exposición, luz de sodio o fluorescente,
ruido, JPEG), la franja de RETHINK sale **37/42 con todo junto, 0 falsas** y la cinta del taller **50/50** (K paso 2,
11-dic). Si en el banco no sale, el problema es de la cámara real (foco, exposición), no del detector: **se anota y se
trae el CSV**.

**Exposición: que no queme.** Con +1 paso (el piso blanco) los protectores / cajas naranja se van al amarillo y **se
pierden** (taller: 0 de 5). No dan falsos, pero el programa se queda sin lo longitudinal. Si la imagen del piso sale casi
blanca en el `--vivo`, bajar la exposición de la webcam (fija, no automática) hasta que el piso quede gris.

**Se anota:** las 7 desviaciones (amarilla y negra), las detecciones falsas y la luz del taller (tubo, sol, foco).

### 1.3 · La i3 con las dos webcams y el ESP (la prueba de carga, 10 min)

Las dos C920 por USB (en puertos distintos de la i3, no en el mismo hub), y el ESP en COM6.

```
py sim-gazebo\campo_linea.py --i3 --camaras 0 1
```

**Lo que tiene que verse:** primero `un núcleo: … ms por cuadro` (la sim dio ~10 % de un núcleo), y después
`2 cámaras: … vueltas/s · leer + detectar mediana … ms`.

| Acepta | Fallo |
|---|---|
| **≥ 15 cps por cámara, sostenidos 10 min** | baja de 15 en algún momento |
| la línea L al ESP cada 50 ms, sin huecos > 100 ms | un hueco de más de 200 ms: el watchdog del ESP para |

Para los 10 min: correr el comando y dejarlo. Si da menos de 15 cps, probar en este orden:
- cerrar el navegador y el antivirus;
- otra resolución de MJPG;
- cada cámara en su propio puerto USB 3.

**Se anota:** cps de cada cámara, la mediana de la latencia, el hueco máximo y el % de CPU del administrador de tareas.

### 1.4 · Los soportes

Dos soportes en la **columna fija**, entre la ventana de la batería y el mástil (x −0.45 del eje de carga), a la altura
que dio 1.2. Los agujeros que ya tiene la columna, a ~35–37 cm, dan h ≈ 0.40. **Atornillados o con abrazadera: no se
perfora el equipo.**

**Se anota**, de cada cámara, con flexómetro:
- **h**: piso → centro del lente;
- **y**: eje del equipo → lente;
- **x**: eje de carga → lente.

Y una foto de cada lado.

---

## Fase 2 · En el equipo (Pasillo 0)

### 2.1 · El piso

`py campo\aula\aula.py --linea` y abrir `campo/aula/plano_linea.svg`. Cinta, cajas naranja y las dos cruces, como dice
`LEEME.md` §0. **Medir dónde quedó cada cosa de verdad** y escribirlo en `sim-gazebo/sitios/taller.json`, con cada caja a
± 1 cm de lo que dice el archivo.

**Fallo:** una caja que no se puede dejar a ± 1 cm. Se mueve la caja, no el archivo.

### 2.2 · Equipo quieto: ¿ve la línea?

Equipo con la llave, CAN OPERACIONAL (como lo deja `recta_auto.py`), **sin pedal**, con el medio del eje de carga en la
cruz de SALIDA.

```
py sim-gazebo\camara_franja.py --vivo --cam 0 --lado izq --cinta amarilla --cinta-taller --foco 30 --h <h medida> --yc <y medida>
py sim-gazebo\camara_franja.py --vivo --cam 1 --lado der --cinta amarilla --cinta-taller --foco 30 --h <h medida> --yc <y medida>
```

| Acepta | Fallo |
|---|---|
| las dos ven su cinta, ancho 5.0 ± 0.5 cm, y el borde no salta más de 2 mm en 30 s | una no ve, o el borde salta |

### 2.3 · La calibración del sitio

`LEEME.md` §1–§3, en orden:
- **§1, la recta:** en el MT 122 no se repite (escala 6.61e-4 en el ESP, recta −1.3°);
- **§2, el giro de la receta:** sale `e`;
- **§3, las cámaras:** 9 poses frente a la caja 1 y 9 frente a la caja 2, por cámara.

**La recta y `e`** salen de la tiza con las herramientas del rig (en el MT 122 la recta ya está: −1.3°):

```
py herramientas\rig\odometria_log.py herramientas\rig\logs\teleop_wasd_<fecha>.log --marca <n> --tiza I1D1 I2D2 I1I2 D1D2 I1D2 D1I2 --centro -1.3
```

**Las cámaras**, con el programa del sitio. No usa el ESP: el teleop queda abierto en otra ventana para mover el
equipo.

```
py sim-gazebo\calibrar_sitio.py --camaras --sitio taller --cams 0 1 --recta -1.3 --e <e>
```

1. Antes: una raya de tiza **perpendicular al pasillo en el centro de la caja 1 y otra en la caja 2**.
2. El programa pide `h` e `y` de cada cámara, del flexómetro, en cm.
3. En cada una de las 18 poses por cámara, dice dónde poner el medio del eje de carga. maje lo pone con el teleop,
   marca con tiza y mide dos números, **al milímetro** (en cm con un decimal):
   - `a`: de la raya de la caja a la marca, a lo largo del pasillo;
   - `b`: de la marca al borde interior de la cinta.

   Redondeando al medio centímetro, el residuo de la sim queda en 4.9 mm: pegado al corte de 5 mm.
4. Todo queda en `campo/linea/calib_camaras_<fecha>/`. Para guardar en el sitio cuando cierra:
   `py sim-gazebo\calibrar_sitio.py --desde <esa carpeta> --guardar --recta -1.3 --e <e>`. El sitio anterior queda al
   lado, como `.antes_<fecha>`.

En la sim, este mismo camino (`--prueba-carpeta`) da α a 0.05–0.09° y x a 1 mm. Una caja anotada 2 cm corrida da
**NO CIERRA**. Con cinta negra no ve las cajas naranja: sale α pero no x (avisa).

| Acepta | Fallo |
|---|---|
| el giro de la raya = 90 ± 1° | otro valor: la odometría del giro está mal y **se para acá** |
| las dos cajas dan la misma x de cámara, ± 2 cm, y guarda | **NO CIERRA**: una caja mal medida o movida, se vuelve a 2.1 |

**Se anota:** `e`, α de cada cámara y la x de cada caja. Después, commit de `sitios/taller.json`.

### 2.4 · La inercia de la marcha (`TAU_V`), 10 minutos

La sim supone **0.30 s** (`sim-gazebo/nucleo.py`). De eso depende cuánto antes frena el programa al llegar a la x del
giro. Antes de la primera corrida con el programa, se mide.

En **tortuga**, rueda recta (el botón RECTA del teleop), **4 m libres adelante**, maje en el pedal:

```
py herramientas\rig\teleop_wasd.py COM6
```

**W apretada 3 s y soltar; quieto 3 s.** Cinco veces. Después, con el log que quedó:

```
py herramientas\rig\tau_marcha.py herramientas\rig\logs\teleop_wasd_<fecha>.log
```

**Lo que tiene que verse:** un renglón por escalón, y al final dos resúmenes:
- `SUBE: 5 escalones · τ mediana … · L … · TAU_V para la sim ≈ …`;
- `BAJA: …`. La bajada es el frenado por regeneración: otra cosa, también se anota.

| Acepta | Fallo |
|---|---|
| ≥ 4 escalones válidos en la subida, con las τ dentro de ± 30 % de la mediana | menos de 4 válidos, o τ dispersas: repetir con 3 s más quieto entre escalones |
| — | «τ < 0.15 s: el log no la resuelve»: se anota así; **no es un fallo del equipo** |

**Se anota:** τ, L y `TAU_V ≈ τ + L` de la subida y la bajada, y la ganancia en mm/s por unidad de m. Con eso, en
superspeed, se cambia el `TAU_V` de la sim y se vuelve a correr el turno.

El script se prueba a sí mismo (`--prueba`):
- un log sintético con τ 0.3 / L 0.1 da 0.31 / 0.12;
- el control con τ 0.8 da 0.83;
- escalones de m sin respuesta del equipo dan «ningún escalón válido», no una τ inventada.

### 2.5 · Seguir la cinta, 7–10 m, los dos sentidos

La primera corrida del programa con el equipo. Tortuga, maje en el pedal.

```
py sim-gazebo\campo_linea.py --equipo COM6 --sitio taller --camaras 0 1 --grabar campo\linea\<fecha>_sigue1
```

Enter = PARAR en cualquier momento; el pedal siempre manda.

| Acepta | Fallo |
|---|---|
| a ± 3 cm de la línea todo el trayecto (tiza cada 2 m contra la cinta), en los dos sentidos | más de 3 cm, o PERDIDO sin causa a la vista |

### 2.6 · La prueba de aceptación del recorrido

`LEEME.md` §4, **10 corridas**: sigue → cuenta las cajas → frena frente a la bahía → gira 90° → el eje de carga en la cruz.

```
py sim-gazebo\campo_linea.py --equipo COM6 --sitio taller --camaras 0 1 --grabar campo\linea\<fecha>_<n>
```

| Acepta | Fallo |
|---|---|
| **10/10 a ± 4.5 cm de lado (x) y ± 1° de rumbo**, con tiza en la cruz de LLEGADA | una corrida fuera; un PERDIDO cuya causa no se ve |

La sim, calibrada: 30/30, x máx 0.9 cm, rumbo 0.20°.

**Se anota:** x, y y rumbo de cada corrida, el tiempo, y cada PERDIDO con lo que se veía. Cada carpeta grabada se sube y en
superspeed se corre `py sim-gazebo\campo_linea.py --repetir campo\linea\<fecha>_<n>`: tiene que dar **BIT A BIT**.

---

## Lo que no entra en este ensayo

**La toma y la dejada (fases 3–4)** necesitan la cámara de las uñas y su capturadora. En la sim, el ciclo A → B → A
ya existe (`sim-gazebo/ciclo.py`), con y sin la lectura de altura y pantógrafo del bus. En el equipo va después de que
pase 2.6.
