# sim-gazebo en superspeed · resultados

Lo corre el Claude Code local de superspeed (`ENCARGO_LINEA_L2.md`), solo, sin maje. Lo más nuevo arriba de cada paso.

## Paso 0 · Gazebo instalado y las tres pruebas (06-dic-2026) — cierra la tarea A

superspeed: Ubuntu 22.04, RTX 4070 Laptop (8 GB), driver 595.84. `instalar.sh` terminó bien: **Gazebo Harmonic 8.15.0**,
`gz-transport13`, OpenCV 4.10.0 (contrib, `--user`). Sin pantalla (por la sesión de Claude Code, no por ssh): un aviso
`libEGL warning: egl: failed to create dri2 screen` que no impide renderizar.

| Prueba | LEEME (30-nov, contenedor, render por software) | superspeed (06-dic) | ¿Reproduce? |
|---|---|---|---|
| `nucleo.py --prueba`, odometría + ArUco | uñas máx 0.6 cm, 0 de 24 fuera, rumbo máx 2.15° | **uñas máx 0.6 / mediana 0.1 cm, 0 de 24, rumbo 2.15°, cree vs real 2.0 cm** | sí, idéntico (es determinista) |
| `nucleo.py --prueba`, solo ArUco | máx 10.6 cm, 13 de 24 fuera | **10.6 cm, 13 de 24** | sí |
| `nucleo.py --prueba`, solo odometría | 46 cm / 26, 24 de 24, cree vs real 274 | **45.6 / 25.5, 24 de 24, 274.2** | sí |
| `nucleo.py --prueba`, a ciegas | 616 / 325, 24 de 24 | **615.9 / 324.9, 24 de 24** | sí |
| `correr.py --prueba-vision` | mediana 1.8 cm, máx 2.5 | **16 lecturas, mediana 1.6 cm, máx 2.4; rumbo mediana 0.3°** | sí (otro render, otros px) |
| `correr.py --sin-gui --modo ambos --hasta 90` | cree vs real 0.7 cm, uñas 0.1, rumbo 2.2°; un roce de 1.2 cm | **cree vs real 0.5 cm, uñas 0.3 cm (punta 0.3), rumbo 1.6°; margen mínimo −3.1 cm**; ArUco aceptados 75 lateral + 346 trasera; 115 s simulados en 114 s reales | sí, salvo el roce |

**El roce sale de 3.1 cm, no de 1.2.** Está dentro de lo que el LEEME ya dice que pasa aun con las dos llaves («roces de
hasta ~4.5 cm al salir de la zona de descarga»): es el mismo defecto conocido, no una base que no reproduce. Esta corrida
no es determinista (el ArUco sale de imágenes renderizadas y del reloj de Gazebo), así que se sigue.

Falta lo que solo puede hacer maje: abrirlo con `lanzar.sh` en el escritorio de superspeed y mirarlo.
