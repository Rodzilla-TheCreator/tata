# El rig de las uñas: cámara + ToF → la laptop (17-dic-2026)

Para ir a **RETHINK con lo que hay**: se monta en un equipo del cliente sin tocar nada (`docs/25`, nivel «escuchar»), el
operador trabaja normal, y nosotros **grabamos**: el video de la cámara de las uñas, la extensión del pantógrafo (ToF)
y, si se puede, el bus en LISTEN_ONLY. Todo se analiza después en superspeed. **No se manda nada al equipo. No se toma
energía del equipo**: todo va con batería propia.

## Qué lleva

| Pieza | Cuál | Para qué |
|---|---|---|
| Cámara de las uñas | analógica PAL a 12 V, **~50° horizontal** (como la Jungheinrich 50434861 o la Orlaco CFMC, `percepcion/camara_unas_fabrica.md`). Si es genérica: lente de **3.6–4 mm en 1/3"** (~60°). **No una de reversa de 120°+** | ver los huecos y la viga |
| Capturadora | USB de video compuesto (RCA amarillo) **que aparezca como webcam (UVC)**, sin driver: así la abren OpenCV y ffmpeg igual que la C920 | video a la laptop |
| 12 V para la cámara | power bank USB-C PD + **disparador PD a 12 V** (cable «PD trigger 12V»), o un pack de 3 celdas 18650 con su BMS | no tocar la batería del cliente |
| ToF | **VL53L1X** (Pololu o clon con regulador), en el **carro** (ver abajo) | la extensión del pantógrafo |
| ESP32 | uno suelto, con `tof_unas/tof_unas.ino` | lee la ToF y la manda por USB |
| Montaje | imanes de neodimio con gancho, abrazaderas plásticas y cinta VHB. **Sin taladro, sin quitar nada** | reversible |
| Cables | coaxial RCA con alimentación (el de maje, o uno de cámara de reversa de 10 m), USB de 5 m activo para el ESP | |

```
cámara (12 V) ──coax video──► capturadora USB ──► laptop (ffmpeg graba)
     ▲
     └── 12 V ◄── disparador PD ◄── power bank
ToF VL53L1X ──I2C── ESP32 ──USB 5 m──► laptop (tof_leer.py graba)
```

## Dónde va la ToF (y por qué no en el mástil)

**En el EDR el pantógrafo va montado en el carro, y el carro sube por el mástil.** Una ToF en el mástil fijo mirando hacia
adelante mide bien al piso, pero a 7 m el pantógrafo está 7 m más arriba y no lo ve. Lo que no cambia con la altura es la
distancia **carro → placa de las uñas**: eso es la extensión. Por eso la ToF va **en el carro, y sube con él**:

- **En el costado del carro, por fuera de las tijeras**, mirando hacia adelante, paralela a la marcha.
- **El blanco es una banderita** (una L de lámina de unos 6 × 6 cm, blanca mate) **pegada al costado de la placa de las
  uñas**, en línea con la ToF. Va con imán o VHB.
- **¿Por qué al costado?** El cono de la VL53L1X es de ~27°; con el ROI reducido, ~15°. A 1.2 m el cono ya mide unos
  30 cm, y si apunta por el medio ve los brazos de las tijeras, que se mueven, no la placa. Al costado, por fuera de las
  tijeras, solo ve la banderita.
- **Rango:** retraído quedan unos cm a la banderita, y extendido se suman los 1.067 m. La VL53L1X en modo largo llega a
  ~4 m bajo techo: sobra.
- **A 7 m cambia otra cosa:** el mástil flexa y la carga cuelga más adelante. La extensión medida sobre el carro sigue
  siendo la misma medida, pero la punta de la uña ya no está donde la geometría dice. Eso lo corrige la cámara de las
  uñas para tomar. Para dejar arriba (N2+) habrá que medirlo; la meta es N1.
- **Plan B, si la luz o los brazos dan lata:** un encoder de hilo (string pot) de 1.5 m entre el carro y la placa. Es más
  exacto y no es óptico, pero hay que fijar el hilo a la placa.

**Para la primera visita, solo N1 y N2.** El coaxial y el USB tienen que seguir al carro con holgura; a 7 m habría que
pasarlos por la cadena de mangueras, y en un equipo del cliente eso no se hace. Si hace falta más alto, la versión
siguiente pone el ESP en el carro con su propia batería y manda por WiFi.

## Qué se graba en RETHINK

1. **La franja y los protectores** con las dos webcams en la columna (eso ya está en `campo/linea/LEEME.md`, RETHINK),
   y la franja **medida con flexómetro primero**.
2. **La cámara de las uñas**, cruda, sin procesar:
   ```
   ffmpeg -list_devices true -f dshow -i dummy
   ffmpeg -f dshow -video_size 720x576 -i video="<nombre de la capturadora>" -c:v mjpeg -q:v 3 unas_<n>.avi
   ```
3. **La ToF:** `py herramientas\rig_unas\tof_leer.py COM7 tof_<n>.csv`. Lleva la hora de la laptop en cada línea, para
   juntarla con el video.
4. **Una palmada frente a la cámara al empezar** (o tapar el lente 1 s): es la marca para sincronizar todo.
5. Por cada toma y cada dejada: nivel, tipo de base (galva / negra / mixta), y si la bahía de al lado estaba ocupada.
   A mano, en `campo/rethink/<fecha>/tomas.md`.
6. **El control de la ToF, antes de todo:** con el equipo apagado, la banderita a 0.30 y a 1.00 m con flexómetro. Tiene
   que leer eso a ±1 cm. Si no, no se graba.

Después, en superspeed: `py percepcion/camara_unas.py --video unas_<n>.avi --calib <la de la cámara> --desentrelazar
--csv ...`.

## Antes de ir (en el banco)

- [ ] La capturadora abre como webcam en la i3 (`camara_unas.py --vivo --cam N --res 720x576 --desentrelazar`).
- [ ] La cámara calibrada con el tablero de 22 mm (`calibrar_camara.py --nombre unas`). **El lente puede venir inclinado
      10°** (como la 50434861): la calibración no lo ve, se mide aparte con el montaje.
- [ ] La ToF contra el flexómetro a 0.10 / 0.30 / 0.60 / 1.00 / 1.20 m, con la luz del taller y con linterna encima.
- [ ] Una hora con todo prendido de la power bank: ¿cuánto dura?
- [ ] El IBC Schütz en el banco, a 1.2 / 0.6 / 0.2 m (fase 3 de `docs/26`): que el detector lo vea con esta cámara.
