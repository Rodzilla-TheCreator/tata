# Encargo J para el Claude Code de SUPERSPEED · El software de campo del line follower, con Gazebo como banco (07-dic-2026)

**Va después de la H.** Absorbe sus pasos 3–5 (el render con piso sucio, la cinta del banco, el detector en vivo). Las
mismas reglas: solo, de a pasos chicos, commit + push a `main` por paso, todo en `sim-gazebo/resultados_superspeed.md`.

## Qué cambia respecto de los encargos anteriores

Lo que maje pidió (07-dic): una simulación **aplicable de un solo al equipo** el día que tenga las dos cámaras puestas, las
líneas a los costados y el rig. O sea: **no otra simulación, sino el programa que va a correr en la i3**, con Gazebo como
banco de pruebas. El mismo código, con tres fuentes intercambiables:

| Pieza | En Gazebo | En el equipo | En repetición |
|---|---|---|---|
| Cámaras de línea (2) | tópicos de Gazebo | dos webcams USB (MJPG, `percepcion/camara.py`) | video grabado |
| Odometría | la planta de `nucleo.py` | las líneas T del ESP (`0x188`, `0x184`), como en `herramientas/rig/recta_auto.py` | log grabado |
| Mando | la planta | **el mismo protocolo serie de `teleop_wasd.ino`** que ya usa `recta_auto.py` | — |

Lo que no cambia de un lado al otro: el detector, el EKF, la FSM, el supervisor PERDIDO y el seguidor. **Sin una línea de
`if sim`** en esas piezas.

## 1 · Los dos sitios, como archivos de configuración

`sitios/taller.json` y `sitios/rethink.json`, cada uno con:
- las líneas (posición, ancho, color);
- las marcas longitudinales;
- la bahía de prueba;
- los extrínsecos de cada cámara.

En el código no va ningún número de sitio.

- **RETHINK:** la franja amarilla existente al pie de cada cara de rack (H) y los protectores naranja de los postes cada
  2.47 m. **La posición de la franja no está medida**: queda como parámetro, con el rango de H.
- **Taller (Las Palmas, sin pintar):** las mismas líneas hechas con **cinta**, en la geometría de RETHINK (3.00 m entre
  caras, la franja a la misma distancia de una cara virtual), con **cajas de cartón naranja** donde irían los postes, cada
  2.47 m. Así el taller ensaya **lo mismo** que se va a encontrar en RETHINK. Hacé que `campo/aula/aula.py` dibuje el plano
  de tiza y cinta para maje, con medidas. Dos variantes de cinta:
  - **amarilla de demarcación**, la recomendada;
  - **negra**, la que maje tiene hoy (detector oscuro-sobre-claro, de H paso 4).

## 2 · Los mundos de Gazebo, sucios

- **RETHINK:** franja amarilla **mal pintada**:
  - bordes irregulares, ancho variable;
  - tramos gastados del 30–70 %;
  - un tramo de 1 m borrado del todo;
  - manchas de aceite al pie del rack;
  - juntas de losa (una a lo largo, otras transversales);
  - la rejilla que cruza;
  - IBC de N1 que tapan la franja en algunas bahías;
  - el parche verde de la foto.
  
  Usá `campo/rethink/IMG_0209_pasillo.jpg` como referencia de cómo se ve.
- **Taller:** cinta nueva sobre piso de taller (manchas, polvo), cajas naranja, sin rack.
- Las dos cámaras en la columna fija (G paso 7: x −0.45, ±0.68), **oblicuas** si la franja queda lejos (H paso 1), con los
  intrínsecos **reales** de nuestras webcams (`percepcion/calib_c920_640x480.npz`, `calib_trasera_640x480.npz`) y su
  distorsión.

## 3 · La calibración en el sitio (el gameplan para llegar a RETHINK)

`calibrar_sitio.py`: una rutina corta en el sitio, con maje en el pedal, que deja el archivo del sitio listo. Estima:
1. **la escala de la marcha** (el `0x188`) y **la recta de la rueda** (el `0x184`): ya se hace con `recta_auto.py` y tiza;
   integralo;
2. **el corrimiento `e` de la motriz** con un giro en el lugar (la receta, G11);
3. **los extrínsecos de cada cámara contra la línea**: altura, inclinación y posición respecto del eje de carga. Salen de
   pasar en recta sobre la línea a 2–3 desvíos conocidos (tiza) y de ver una marca de posición conocida.

En Gazebo, montá las cámaras **mal a propósito** (2 cm corridas, 3° inclinadas, la altura 1 cm distinta) y la escala y `e`
corridos. La rutina tiene que recuperarlos y dejar el turno de nuevo dentro de ±4.5 cm.
- **Control:** sin la rutina, con los valores corridos, el turno se sale.
- **Segundo control:** la rutina corrida con una marca mal medida (5 cm) tiene que avisar que no cierra, no tragársela.

Escribí el procedimiento de campo, paso a paso como `campo/giros_odometria/LEEME.md`, para el taller y para RETHINK.

## 4 · Lo que se puede probar sin cubos

**Recorrido y giro, sin inserción.** La prueba de aceptación del taller:
1. arrancar en el carril;
2. seguir la cinta 7–10 m;
3. pasar dos cajas naranja contándolas;
4. parar frente a la bahía marcada;
5. girar 90° con la receta;
6. terminar con el eje de carga en una cruz de tiza.

Medir con tiza: lateral, a lo largo y rumbo. En Gazebo: 30 corridas con ruido, y las tolerancias que hay que pedirle al
fierro. **La toma queda para la cámara de las uñas (encargo I).**

## 5 · ¿Le alcanza a la i3? (y maquinon/superspeed para RETHINK)

maje (07-dic): las pruebas del taller se corren con **la i3**; a RETHINK van **maquinon y superspeed**. Medí las dos cosas.


i3 de 13.ª generación (4 núcleos, 8 hilos), 16 GB. En superspeed, limitá el proceso a 4 núcleos (`taskset -c 0-3`) y medí
con las dos cámaras a 640×480 en MJPG a 15 y a 30 fps:
- CPU;
- latencia de cuadro → comando;
- cuadros perdidos;
- la frecuencia real de la línea de mando al ESP (tiene que sostener los 50 ms del watchdog **con margen**).

Si no alcanza, bajá en este orden: los fps, la región de interés (solo la franja de la imagen donde cae la línea), la
resolución. Anotá también el USB: **dos webcams en YUYV en el mismo controlador pueden no entrar**; MJPG sí.

## 6 · Grabar y repetir

`--grabar` en el equipo guarda los cuadros de las dos cámaras (o solo la región de interés), las líneas T y los
comandos, con tiempos. `--repetir <carpeta>` lo pasa por el mismo programa en superspeed y tiene que dar **bit a bit** lo
mismo que dio en el equipo. Así, cada prueba de campo se vuelve un caso de prueba.

## Reglas que no cambian

- **maje en el pedal real; nadie a menos de 2.5 m.**
- El watchdog lo cuenta el ESP; si el programa se cae, el ESP pone todo en cero a los 200 ms.
- El supervisor PERDIDO para el equipo y el rearme es manual.
- Antes de mover el equipo en modo automático: correr el programa con el equipo **quieto** (solo cámaras y odometría) y
  confirmar que ve la línea y que la pose no se mueve.
