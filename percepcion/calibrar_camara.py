#!/usr/bin/env python3
"""
calibrar_camara.py — calibra la webcam con el tablero de ajedrez y guarda el .npz que usa
detector_aruco.py --calib.

Tablero: percepcion/marcas/tablero_9x6_22mm_carta.pdf (10 x 7 cuadros de 22 mm → 9 x 6 esquinas
interiores). Imprimir al 100 %, MEDIR un cuadro con regla y pasar lo medido en --cuadro-mm.
Pegarlo PLANO sobre cartón duro: un tablero curvo calibra mal.

Uso:
    python camara.py --listar                         # qué índice es cada cámara
    python calibrar_camara.py --camara 1 --nombre trasera --res 640x480 --solo-ver   # mirar cuál es
    python calibrar_camara.py --camara 1 --nombre trasera --res 640x480 --cuadro-mm 22.0
                                                      # → calib_trasera_640x480.npz
    python calibrar_camara.py                         # webcam 0, en vivo
    python calibrar_camara.py --camara 1 --cuadro-mm 21.9
    python calibrar_camara.py --carpeta fotos/        # con fotos ya tomadas
    python calibrar_camara.py --generar-tablero       # vuelve a hacer el PDF

En vivo: ESPACIO captura cuando el tablero sale detectado (esquinas de colores); C calibra
(con 15 o más capturas); Q sale. Variá la pose: cerca y lejos, inclinado a los cuatro lados,
en las esquinas de la imagen. Todas de frente y a la misma distancia calibran mal.

Calidad: el error RMS de reproyección debería quedar < 0.5 px. Arriba de 1 px, repetir.

30-nov-2026: --res (la calibración vale solo para esa resolución; el detector tiene que abrir igual), --nombre
(cada cámara su archivo: calib_<nombre>_<ancho>x<alto>.npz), Windows con DirectShow (camara.py), no acepta dos
capturas casi iguales, pinta en la imagen dónde ya hay esquinas capturadas (para llenar toda la imagen), y
--prueba: calibra con imágenes sintéticas de una cámara conocida y tiene que devolver su fx (con control).
"""
import argparse
import glob
import os
import sys

import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camara import abrir, parse_res   # noqa: E402

ESQ = (9, 6)            # esquinas interiores (columnas, filas)


def generar_tablero(path, cuadro_mm=22.0, dpi=300):
    """PDF carta vertical: 7 x 10 cuadros (9 x 6 esquinas interiores, rotado), con regla de 10 cm."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = int(8.5 * dpi), int(11 * dpi)
    c = cuadro_mm / 25.4 * dpi
    nx, ny = ESQ[1] + 1, ESQ[0] + 1          # vertical: 7 de ancho x 10 de alto
    tw, th = nx * c, ny * c
    x0, y0 = (W - tw) / 2, int(0.75 * dpi)
    pag = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(pag)
    for j in range(ny):
        for i in range(nx):
            if (i + j) % 2 == 0:
                d.rectangle([round(x0 + i * c), round(y0 + j * c),
                             round(x0 + (i + 1) * c) - 1, round(y0 + (j + 1) * c) - 1], fill=0)
    try:
        f = ImageFont.truetype("DejaVuSans.ttf", int(0.13 * dpi))
    except OSError:
        f = ImageFont.load_default()
    d.text((W // 2, int(0.45 * dpi)), f"Tablero de calibración · 9 x 6 esquinas · cuadro {cuadro_mm:g} mm · TaTa",
           fill=0, font=f, anchor="mm")
    reg = round(10 / 2.54 * dpi); ry = int(y0 + th + 0.45 * dpi); rx = (W - reg) // 2
    d.line([(rx, ry), (rx + reg, ry)], fill=0, width=6)
    for k in range(11):
        xx = rx + round(k * reg / 10); hh = int(0.12 * dpi) if k % 5 == 0 else int(0.06 * dpi)
        d.line([(xx, ry - hh), (xx, ry)], fill=0, width=4)
    d.text((W // 2, ry + int(0.3 * dpi)),
           "regla de 10 cm · imprimir al 100 % · medir un cuadro y pasarlo en --cuadro-mm",
           fill=0, font=f, anchor="mm")
    pag.save(path, "PDF", resolution=dpi)
    print("escrito:", path)


def puntos_objeto(cuadro_m):
    objp = np.zeros((ESQ[0] * ESQ[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:ESQ[0], 0:ESQ[1]].T.reshape(-1, 2) * cuadro_m
    return objp


def buscar(gris):
    ok, esq = cv2.findChessboardCorners(gris, ESQ, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
    if not ok:
        return None
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    # la ventana del refinado tiene que ser menor que medio cuadro: con 11 (23 px) y cuadros de ~13 px (640x480,
    # tablero lejos) el refinado se va a la esquina de al lado y el RMS sube a ~0.9 (30-nov, --prueba)
    paso = float(np.median(np.linalg.norm(np.diff(esq.reshape(ESQ[1], ESQ[0], 2), axis=1), axis=2)))
    w = int(max(3, min(11, paso * 0.4)))
    # OpenCV 5 devuelve (N, 2) en vez de (N, 1, 2); el resto del script usa la forma de OpenCV 4 (30-nov)
    return cv2.cornerSubPix(gris, esq, (w, w), (-1, -1), crit).reshape(-1, 1, 2)


def calibrar(lista_esq, tam, cuadro_m, salida, nombre="", ojo=False):
    """ojo=True: el modelo de ojo de pez de OpenCV (equidistante, 4 coeficientes) para la cámara de las uñas de ~120°.
    Se guarda con dist_coeffs de 4: así lo reconocen camara_unas.py y sim-gazebo/distorsion.py (K paso 1)."""
    objp = puntos_objeto(cuadro_m)
    if ojo:
        crit = (cv2.TERM_CRITERIA_COUNT + cv2.TERM_CRITERIA_EPS, 100, 1e-7)
        flags = cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC | cv2.fisheye.CALIB_FIX_SKEW
        K, dist = np.eye(3), np.zeros((4, 1))
        rms, K, dist, _, _ = cv2.fisheye.calibrate([objp.reshape(-1, 1, 3).astype(np.float64)] * len(lista_esq),
                                                   [e.reshape(-1, 1, 2).astype(np.float64) for e in lista_esq], tam,
                                                   K, dist, flags=flags, criteria=crit)
    else:
        rms, K, dist, _, _ = cv2.calibrateCamera([objp] * len(lista_esq), lista_esq, tam, None, None)
    if salida:
        np.savez(salida, camera_matrix=K, dist_coeffs=dist, rms=rms, image_size=np.array(tam), nombre=nombre,
                 cuadro_mm=cuadro_m * 1000, modelo="ojo" if ojo else "pinhole")
    if ojo:                                        # equidistante: el campo es ángulo, no tangente (aprox. sin dist)
        fov, fovv = np.degrees(tam[0] / K[0, 0]), np.degrees(tam[1] / K[1, 1])
    else:
        fov = 2 * np.degrees(np.arctan(tam[0] / (2 * K[0, 0])))
        fovv = 2 * np.degrees(np.arctan(tam[1] / (2 * K[1, 1])))
    print(f"\n{len(lista_esq)} vistas · RMS {rms:.3f} px  ({'bien' if rms < 0.5 else 'aceptable' if rms < 1 else 'MALO: repetir'})")
    print(f"{tam[0]}x{tam[1]} · fx {K[0,0]:.1f}  fy {K[1,1]:.1f}  cx {K[0,2]:.1f}  cy {K[1,2]:.1f}  · FOV horizontal "
          f"{fov:.1f}°, vertical {fovv:.1f}°")
    print(f"   cx, cy deberían quedar cerca del centro ({tam[0] / 2:.0f}, {tam[1] / 2:.0f}); fx ≈ fy")
    if salida:
        print(f"guardado: {salida}   →   python detector_aruco.py --calib {salida} --res {tam[0]}x{tam[1]}")
    return rms, K, dist


def sinteticas(K, tam, cuadro_m, n=20, semilla=0):
    """Imágenes del tablero vistas por una cámara conocida K (sin distorsión), en poses variadas."""
    rng = np.random.default_rng(semilla)
    ppm = 4000                                         # píxeles por metro de la textura
    nx, ny = ESQ[0] + 1, ESQ[1] + 1
    borde = 1.0 * cuadro_m
    tw, th = int((nx * cuadro_m + 2 * borde) * ppm), int((ny * cuadro_m + 2 * borde) * ppm)
    tex = np.full((th, tw), 255, np.uint8)
    for j in range(ny):
        for i in range(nx):
            if (i + j) % 2 == 0:
                x0, y0 = int((borde + i * cuadro_m) * ppm), int((borde + j * cuadro_m) * ppm)
                tex[y0:int(y0 + cuadro_m * ppm), x0:int(x0 + cuadro_m * ppm)] = 0
    # textura (px) → plano del tablero (m), con el origen en la primera esquina interior
    S = np.array([[1 / ppm, 0, -(borde + cuadro_m)], [0, 1 / ppm, -(borde + cuadro_m)], [0, 0, 1]])
    out = []
    while len(out) < n:
        rv = rng.uniform([-0.5, -0.5, -0.3], [0.5, 0.5, 0.3])
        R, _ = cv2.Rodrigues(rv)
        z = rng.uniform(0.35, 0.9)
        c = np.array([ESQ[0] - 1, ESQ[1] - 1, 0]) * cuadro_m / 2
        t = np.array([rng.uniform(-0.12, 0.12) * z, rng.uniform(-0.08, 0.08) * z, z]) - R @ c
        K2 = K.copy(); K2[:2] *= 2; K2[:2, 2] += 0.5          # se dibuja al doble y se achica (sin serrucho)
        H = K2 @ np.column_stack([R[:, 0], R[:, 1], t]) @ S
        img = cv2.warpPerspective(tex, H, (2 * tam[0], 2 * tam[1]), borderValue=128)
        img = cv2.resize(img, tam, interpolation=cv2.INTER_AREA)
        e = buscar(img)
        if e is not None:
            out.append(e)
    return out


def sinteticas_ojo(K, D, tam, cuadro_m, n=25, semilla=0, verdad=None):
    """Como sinteticas(), pero vistas por una ojo de pez conocida (K, D de cv2.fisheye): cada píxel → su rayo → el plano
    del tablero → la textura. El tablero se acerca y va a los bordes, donde la ojo de pez se dobla más."""
    rng = np.random.default_rng(semilla)
    ppm = 4000
    nx, ny = ESQ[0] + 1, ESQ[1] + 1
    borde = 1.0 * cuadro_m
    tw, th = int((nx * cuadro_m + 2 * borde) * ppm), int((ny * cuadro_m + 2 * borde) * ppm)
    tex = np.full((th, tw), 255, np.uint8)
    for j in range(ny):
        for i in range(nx):
            if (i + j) % 2 == 0:
                x0, y0 = int((borde + i * cuadro_m) * ppm), int((borde + j * cuadro_m) * ppm)
                tex[y0:int(y0 + cuadro_m * ppm), x0:int(x0 + cuadro_m * ppm)] = 0
    W2, H2 = 2 * tam[0], 2 * tam[1]
    u, v = np.meshgrid(np.arange(W2) / 2.0 - 0.25, np.arange(H2) / 2.0 - 0.25)
    ray = cv2.fisheye.undistortPoints(np.stack([u, v], -1).reshape(-1, 1, 2).astype(np.float64), K,
                                      D.reshape(4, 1)).reshape(-1, 2)
    ray = np.c_[ray, np.ones(len(ray))]
    out = []
    while len(out) < n:
        rv = rng.uniform([-0.6, -0.6, -0.3], [0.6, 0.6, 0.3])
        R, _ = cv2.Rodrigues(rv)
        z = rng.uniform(0.15, 0.45)
        c = np.array([ESQ[0] - 1, ESQ[1] - 1, 0]) * cuadro_m / 2
        t = np.array([rng.uniform(-0.8, 0.8) * z, rng.uniform(-0.55, 0.55) * z, z]) - R @ c
        nrm = R[:, 2]
        lam = (nrm @ t) / (ray @ nrm)
        P = (ray * lam[:, None] - t) @ R                   # en el marco del tablero
        tx = (P[:, 0] + borde + cuadro_m) * ppm
        ty = (P[:, 1] + borde + cuadro_m) * ppm
        malo = lam <= 0
        tx[malo], ty[malo] = -1e6, -1e6
        img = cv2.remap(tex, tx.reshape(H2, W2).astype(np.float32), ty.reshape(H2, W2).astype(np.float32),
                        cv2.INTER_LINEAR, borderValue=128)
        img = cv2.resize(img, tam, interpolation=cv2.INTER_AREA)
        e = buscar(img)
        if e is not None:
            out.append(e)
            if verdad is not None:
                pr, _ = cv2.fisheye.projectPoints(puntos_objeto(cuadro_m).reshape(-1, 1, 3).astype(np.float64),
                                                  cv2.Rodrigues(R)[0], t.reshape(3, 1), K, D.reshape(4, 1))
                verdad.append(pr.reshape(-1, 2))
    return out


def _error_campo(K, D, Kc, Dc, tam, ojo_c, paso=8):
    """Toda la imagen: cada píxel → su rayo con la cámara verdadera (ojo de pez K, D) → proyectado con la calibrada.
    Devuelve (mediana, p95, máx) en px. Es lo que le importa al detector: no las esquinas del tablero, el campo entero
    (también donde no hubo tablero)."""
    u, v = np.meshgrid(np.arange(0, tam[0], paso), np.arange(0, tam[1], paso))
    p = np.stack([u, v], -1).reshape(-1, 1, 2).astype(np.float64)
    ray = cv2.fisheye.undistortPoints(p, K, D.reshape(4, 1)).reshape(-1, 2)
    P = np.c_[ray, np.ones(len(ray))].reshape(-1, 1, 3)
    if ojo_c:
        q, _ = cv2.fisheye.projectPoints(P, np.zeros((3, 1)), np.zeros((3, 1)), Kc, Dc.reshape(4, 1))
    else:
        q, _ = cv2.projectPoints(P, np.zeros(3), np.zeros(3), Kc, Dc)
    e = np.hypot(*(q.reshape(-1, 2) - p.reshape(-1, 2)).T)
    e = np.where(np.isfinite(e), e, 1e3)
    return float(np.median(e)), float(np.percentile(e, 95)), float(e.max())


def prueba_ojo():
    """--ojo-de-pez: una ojo de pez sintética de ~120° (cámara de las uñas) se calibra con tableros sintéticos. Tiene que
    salir con su fx (±1.5 %) y el campo entero a mediana < 1.5 px, p95 < 3 px (con 60 vistas: con la cámara real,
    60 capturas con el tablero en las esquinas). CONTROL: las mismas vistas con el modelo normal
    (pinhole + 5 coeficientes) tienen que dar el campo peor (si no, la bandera sobra). 07-dic: con los tableros que se
    encuentran, el RMS de los dos modelos es igual (0.65): el polinomio imita la ojo de pez donde hubo tablero; la
    diferencia está afuera, por eso se mide el campo."""
    tam = (640, 480)
    K = np.array([[300.0, 0, 320 - 6], [0, 300.0, 240 + 4], [0, 0, 1]])
    D = np.array([-0.03, 0.01, -0.005, 0.0])
    vistas = sinteticas_ojo(K, D, tam, 0.022, n=60)      # con 25: mediana 1.7–2.0 px, p95 5–8 (07-dic); con 60: ~1 / ~2
    rms, Kc, Dc = calibrar(vistas, tam, 0.022, None, ojo=True)
    c = _error_campo(K, D, Kc, Dc, tam, True)
    bien = abs(Kc[0, 0] / 300 - 1) < 0.015 and abs(Kc[1, 1] / 300 - 1) < 0.015 and c[0] < 1.5 and c[1] < 3.0
    print(f"  ojo de pez 120°: fx real 300 → {Kc[0, 0]:.1f} / {Kc[1, 1]:.1f}, RMS {rms:.2f}, campo mediana {c[0]:.2f} / "
          f"p95 {c[1]:.2f} / máx {c[2]:.1f} px → {'bien' if bien else 'MAL'}")
    rms_p, Kp, Dp = calibrar(vistas, tam, 0.022, None)
    cp = _error_campo(K, D, Kp, Dp.ravel(), tam, False)
    peor = cp[1] > 10 * c[1]
    print(f"  CONTROL, las mismas vistas con el modelo normal: RMS {rms_p:.2f}, campo mediana {cp[0]:.2f} / p95 "
          f"{cp[1]:.2f} / máx {cp[2]:.1f} px → {'peor, como debe' if peor else 'NO empeora: la prueba no distingue'}")
    return bien and peor


def prueba():
    """Una cámara sintética con fx conocido tiene que salir con ese fx (±1 %). Control: otra cámara (fx distinto)
    tiene que dar SU fx, no el de la primera: la calibración mide la cámara, no devuelve un número fijo."""
    ok = True
    for nombre, tam, f in (("1080p a 1280x720", (1280, 720), 1000.0), ("control, otro foco", (1280, 720), 700.0),
                           ("640x480", (640, 480), 600.0)):
        K = np.array([[f, 0, tam[0] / 2 - 7], [0, f, tam[1] / 2 + 5], [0, 0, 1]])
        vistas = sinteticas(K, tam, 0.022)
        rms, Kc, _ = calibrar(vistas, tam, 0.022, None)
        bien = abs(Kc[0, 0] / f - 1) < 0.01 and abs(Kc[1, 1] / f - 1) < 0.01 and rms < 0.5
        print(f"  {nombre}: fx real {f:.0f} → calibrado {Kc[0, 0]:.1f} / {Kc[1, 1]:.1f}, RMS {rms:.2f} → "
              f"{'bien' if bien else 'MAL'}")
        ok &= bien
    if "--ojo-de-pez" in sys.argv:
        ok &= prueba_ojo()
    print("RESULTADO:", "PASA" if ok else "FALLA")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Calibra la webcam con el tablero de ajedrez (TaTa)")
    ap.add_argument("--camara", default="0")
    ap.add_argument("--cuadro-mm", type=float, default=22.0, help="lado del cuadro MEDIDO, en mm")
    ap.add_argument("--carpeta", default=None, help="calibrar con fotos (.jpg/.png) en vez de en vivo")
    ap.add_argument("--salida", default=None, help="por defecto calib_<nombre>_<ancho>x<alto>.npz")
    ap.add_argument("--nombre", default="camara", help="lateral, trasera… va en el nombre del archivo")
    ap.add_argument("--res", default="640x480", help="resolución a la que se va a USAR la cámara (ancho x alto)")
    ap.add_argument("--solo-ver", action="store_true", help="solo mostrar la imagen (para saber qué cámara es)")
    ap.add_argument("--minimo", type=int, default=15)
    ap.add_argument("--generar-tablero", action="store_true")
    ap.add_argument("--prueba", action="store_true", help="calibra imágenes sintéticas de cámaras conocidas")
    ap.add_argument("--ojo-de-pez", action="store_true",
                    help="modelo de ojo de pez (cv2.fisheye, 4 coef.): la cámara de las uñas de ~120°")
    a = ap.parse_args()
    for _f in (sys.stdout, sys.stderr):
        try:
            _f.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if a.prueba:
        sys.exit(prueba())
    if a.ojo_de_pez and a.minimo == 15:
        a.minimo = 60                       # con 25 vistas la ojo de pez queda a 2 px de mediana (prueba_ojo, 07-dic)
    cuadro_m = a.cuadro_mm / 1000.0

    if a.generar_tablero:
        os.makedirs("marcas", exist_ok=True)
        generar_tablero(os.path.join("marcas", f"tablero_9x6_{a.cuadro_mm:g}mm_carta.pdf"), a.cuadro_mm)
        return

    if a.carpeta:
        lista, tam = [], None
        for f in sorted(glob.glob(os.path.join(a.carpeta, "*.jpg")) + glob.glob(os.path.join(a.carpeta, "*.png"))):
            g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
            e = buscar(g)
            print(f"{os.path.basename(f)}: {'tablero' if e is not None else 'NO encontrado'}")
            if e is not None:
                lista.append(e); tam = g.shape[::-1]
        if len(lista) < a.minimo:
            sys.exit(f"solo {len(lista)} vistas útiles; hacen falta {a.minimo}")
        calibrar(lista, tam, cuadro_m, a.salida or f"calib_{a.nombre}_{tam[0]}x{tam[1]}.npz", a.nombre, a.ojo_de_pez)
        return

    cam, tam = abrir(a.camara, parse_res(a.res))
    if cam is None:
        sys.exit(f"no se pudo abrir la cámara {a.camara} (python camara.py --listar)")
    salida = a.salida or f"calib_{a.nombre}_{tam[0]}x{tam[1]}.npz"
    print(f"cámara {a.camara} ({a.nombre}) a {tam[0]}x{tam[1]} → {salida}")
    lista = []
    while True:
        ok, frame = cam.read()
        if not ok:
            break
        if a.solo_ver:
            cv2.putText(frame, f"camara {a.camara} · {tam[0]}x{tam[1]} · Q sale", (10, 25), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, (0, 255, 255), 2)
            cv2.imshow("ver", frame)
            if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
                break
            continue
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        e = buscar(g)
        vista = frame.copy()
        for prev in lista:                     # dónde ya hay esquinas capturadas: llenar toda la imagen
            for p in prev[::4]:
                cv2.circle(vista, (int(p[0][0]), int(p[0][1])), 3, (0, 180, 0), -1)
        if e is not None:
            cv2.drawChessboardCorners(vista, ESQ, e, True)
        cv2.putText(vista, f"capturas {len(lista)}/{a.minimo}  ESPACIO captura · C calibra · Q sale",
                    (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(vista, "verde = ya capturado: mover el tablero a donde no hay verde, cerca, lejos e inclinado",
                    (10, tam[1] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
        cv2.imshow("calibrar", vista)
        k = cv2.waitKey(1) & 0xFF
        if k == ord(" ") and e is not None:
            if lista and min(float(np.mean(np.linalg.norm(e - p, axis=2))) for p in lista) < 20:
                print("casi igual a una captura anterior: mover el tablero")
            else:
                lista.append(e); print(f"captura {len(lista)}")
        elif k in (ord("c"), ord("C")):
            if len(lista) < a.minimo:
                print(f"faltan capturas: {len(lista)}/{a.minimo}")
            else:
                calibrar(lista, g.shape[::-1], cuadro_m, salida, a.nombre, a.ojo_de_pez)
                break
        elif k in (ord("q"), ord("Q")):
            break
    cam.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
