#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · aula.py — El Aula (Pasillo 0) en el taller: el pasillo de 3.00 m con tiza, los ArUco a la
altura de las cámaras, uno en cada poste (cada 2.47 m, como RETHINK) de los dos lados, y una bahía para girar
(30-nov-2026; el primer día decía «cada 1 m»: era un número por decir, se cambió a los postes de RETHINK).

    python campo/aula/aula.py                    # 10 m: 3 bahías (7.41 m) + 1.30 en cada punta, a 1.00 m de alto
    python campo/aula/aula.py --largo 12 --h 1.00
    python campo/aula/aula.py --marcas           # además genera los PDF carta para imprimir

Escribe en campo/aula/:
    mapa_aula.json / mapa_aula.csv   las marcas: id, x, y, z, θ (la dirección hacia donde mira la cara)
                                     en el marco del pasillo, el que usa percepcion/ekf.py
    plano_aula.svg                   vista de arriba, con cotas, para marcar la tiza
    marcas/*.pdf                     con --marcas: una hoja carta por marca, a tamaño real

Y comprueba lo que ven las cámaras del montaje A2 (percepcion/visibilidad.py: lateral izquierda a media capota y
trasera en diagonal, las dos a 1.00 m) recorriendo el pasillo, con una marca en cada poste y en uno de cada dos.

MARCO DEL PASILLO: x a lo largo, desde la línea de arranque (x = 0, donde está la primera marca); y a la izquierda
mirando hacia +x; z hacia arriba. Las caras del rack (las líneas de tiza) en y = ±1.50.
IDs: lado izquierdo (y = +1.5) = número de poste (0, 1, 2…); lado derecho (y = −1.5) = 20 + número de poste. DICT_4X4_50.
"""
import argparse
import csv
import json
import math
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))

PASILLO = 3.00
L_MARCA = 0.15
# cámaras: el montaje A2 de percepcion/visibilidad.py, con el XPIV de la batería de 539 (1.928, 23-nov)
XPIV = 1.928
X_CAPO, Y_CAPO = -0.75, 1.065 / 2
W_IMG, H_IMG = 640, 480
# intrínsecos por cámara, a 640x480. Hasta el 30-nov las dos usaban los de la C920; la trasera es otra webcam
# («GENERAL WEBCAM» 1080p), calibrada en maquinon el 30-nov: FOV 42.6°, no 54.3° (percepcion/LEEME.md)
INTRINSECOS = {
    'lateral': (623.4, 623.5, 349.1, 252.4),           # Logitech C920, superspeed, 03-nov
    'trasera diag.': (820.7, 824.9, 355.9, 220.3),     # GENERAL WEBCAM, maquinon, 30-nov (calib_trasera_640x480.npz)
}
FX, FY, CX, CY = INTRINSECOS['lateral']
PX_MIN, ANG_MAX = 20.0, math.radians(60)                               # SUPUESTOS de visibilidad.py
# la bahía de giro
BAHIA, POSTE, PROF_CUBO = 2.35, 0.12, 1.20


def camaras(h):
    """(nombre, cx adelante, cy izquierda, h, yaw) respecto del eje de carga."""
    return [('lateral', X_CAPO, Y_CAPO, h, math.radians(90)),
            ('trasera diag.', -XPIV, 0.0, h, math.radians(-135))]


PASO_POSTE = BAHIA + POSTE          # 2.47 m entre centros de poste, como en RETHINK (analisis/bahias.py)


def marcas(largo, paso, h, bahia=None):
    """Una marca en la cara de cada poste, de los dos lados, como en RETHINK: postes cada `paso` (2.47 m), el
    primero en x = 0. IDs: izquierdo = número de poste (0, 1, 2…), derecho = 20 + número de poste. En las bahías
    (entre postes) no va nada: por ahí entran las uñas. `bahia` no cambia las marcas (queda por compatibilidad)."""
    out = []
    n = int(math.floor(largo / paso + 1e-9))
    for k in range(n + 1):
        x = round(k * paso, 3)
        out.append(dict(id=k, x=x, y=+PASILLO / 2, z=h, theta=-math.pi / 2, lado='izquierdo'))
        out.append(dict(id=20 + k, x=x, y=-PASILLO / 2, z=h, theta=+math.pi / 2, lado='derecho'))
    return sorted(out, key=lambda m: (m['y'] < 0, m['x']))


def ve(cam, pose, m):
    """¿La cámara ve la marca entera, con PX_MIN y ANG_MAX? Devuelve el lado en px o None."""
    nom, cx, cy, ch, cyaw = cam
    FX, FY, CX, CY = INTRINSECOS.get(nom, INTRINSECOS['lateral'])
    x, y, th = pose
    px = x + cx * math.cos(th) - cy * math.sin(th)
    py = y + cx * math.sin(th) + cy * math.cos(th)
    psi = th + cyaw
    f = (math.cos(psi), math.sin(psi), 0.0)                 # eje óptico
    r = (math.sin(psi), -math.cos(psi), 0.0)                # derecha de la imagen
    d = (0.0, 0.0, -1.0)                                    # abajo de la imagen
    nx, ny = math.cos(m['theta']), math.sin(m['theta'])     # normal de la cara
    # incidencia: la cámara tiene que estar del lado de la cara
    vx, vy, vz = px - m['x'], py - m['y'], ch - m['z']
    dist = math.sqrt(vx * vx + vy * vy + vz * vz)
    cosi = (vx * nx + vy * ny) / dist
    if cosi <= math.cos(ANG_MAX):
        return None
    tx, ty = -ny, nx                                        # a lo largo de la cara, horizontal
    us = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        qx = m['x'] + a * L_MARCA / 2 * tx - px
        qy = m['y'] + a * L_MARCA / 2 * ty - py
        qz = m['z'] + b * L_MARCA / 2 - ch
        zc = qx * f[0] + qy * f[1]
        if zc <= 0.05:
            return None
        u = FX * (qx * r[0] + qy * r[1]) / zc + CX
        v = FY * (qz * d[2]) / zc + CY
        if not (2 <= u <= W_IMG - 2 and 2 <= v <= H_IMG - 2):
            return None
        us.append((u, v))
    lado = max(math.dist(us[0], us[1]), math.dist(us[1], us[2]))
    return lado if lado >= PX_MIN else None


def cobertura(ms, largo, h, y0=0.0, sentido=+1):
    """Recorre el pasillo con el eje de carga en y0, rumbo +x o −x: % de posiciones donde cada cámara ve
    al menos una marca, y el hueco más largo sin ninguna (m)."""
    cams = camaras(h)
    th = 0.0 if sentido > 0 else math.pi
    res = {c[0]: [] for c in cams}
    res['alguna'] = []
    xs = [i * 0.05 for i in range(int((largo + 0.001) / 0.05) + 1)]
    for x in xs:
        alguna = False
        for c in cams:
            v = any(ve(c, (x, y0, th), m) for m in ms)
            res[c[0]].append(v)
            alguna |= v
        res['alguna'].append(alguna)
    out = {}
    for k, v in res.items():
        hueco = mejor = 0
        for b in v:
            hueco = 0 if b else hueco + 1
            mejor = max(mejor, hueco)
        out[k] = (100 * sum(v) / len(v), mejor * 0.05)
    return out


def svg(ms, largo, bahia_x, h, ruta, punta=1.30):
    """Vista de arriba, 1 m = 60 px."""
    x0, x1 = -punta, largo + punta
    S, MX, MY = max(60, min(110, 1100 / (x1 - x0))), 90, 60
    W = int((x1 - x0) * S + 2 * MX)
    Y0, Y1 = -1.5 - PROF_CUBO - 0.4, 1.5 + PROF_CUBO + 0.4
    Hh = int((Y1 - Y0) * S + 2 * MY) + 40
    X = lambda x: MX + (x - x0) * S
    Y = lambda y: MY + (Y1 - y) * S
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" font-family="sans-serif" font-size="12">',
         f'<rect width="{W}" height="{Hh}" fill="#f4f1ea"/>',
         f'<text x="{MX}" y="24" font-size="16" font-weight="bold">El Aula · Pasillo 0 · vista de arriba · '
         f'ArUco 15 cm, centro a {h:.2f} m · uno por poste, cada {PASO_POSTE:.2f} m</text>']
    # zona libre detrás de las líneas en la bahía de giro (el culo entra en la luz de enfrente)
    bx0 = bahia_x * PASO_POSTE + POSTE / 2           # bahia_x = número de hueco entre postes (0 = el primero)
    bx1 = bx0 + BAHIA
    for sgn, txt in ((+1, 'bahía de giro: piso LIBRE 1.30 m detrás de la línea'),
                     (-1, 'luz de enfrente: piso LIBRE (el culo entra al girar)')):
        ya, yb = sgn * 1.5, sgn * (1.5 + 1.30)
        o.append(f'<rect x="{X(bx0)}" y="{min(Y(ya), Y(yb))}" width="{BAHIA * S}" height="{1.30 * S}" '
                 f'fill="#dbeedd" stroke="#4a8" stroke-dasharray="5 4"/>')
        o.append(f'<text x="{X(bx0) + 6}" y="{(Y(ya) + Y(yb)) / 2 + 4}" fill="#275">{txt}</text>')
    # postes (uno por marca)
    for m in ms:
        sgn = 1 if m['y'] > 0 else -1
        o.append(f'<rect x="{X(m["x"] - POSTE / 2)}" y="{Y(sgn * 1.5) - (POSTE * S if sgn > 0 else 0)}" '
                 f'width="{POSTE * S}" height="{POSTE * S}" fill="#8a5a2b"/>')
    # líneas de tiza
    for y in (+1.5, -1.5):
        o.append(f'<line x1="{X(x0)}" y1="{Y(y)}" x2="{X(x1)}" y2="{Y(y)}" stroke="#222" stroke-width="3"/>')
    o.append(f'<line x1="{X(x0)}" y1="{Y(0)}" x2="{X(x1)}" y2="{Y(0)}" stroke="#c9a400" stroke-width="1.5" '
             f'stroke-dasharray="10 6"/>')
    o.append(f'<text x="{X(x0) + 4}" y="{Y(0) - 6}" fill="#8a7000">eje del pasillo (tiza opcional)</text>')
    # marcas
    for m in ms:
        xx, yy = X(m['x']), Y(m['y'])
        dy = -8 if m['y'] > 0 else 2
        o.append(f'<rect x="{xx - L_MARCA * S / 2}" y="{yy + dy}" width="{L_MARCA * S}" height="6" fill="#000"/>')
        o.append(f'<text x="{xx}" y="{yy + (-14 if m["y"] > 0 else 24)}" text-anchor="middle" font-weight="bold">'
                 f'{m["id"]}</text>')
    # cotas
    o.append(f'<line x1="{X(x1) + 20}" y1="{Y(1.5)}" x2="{X(x1) + 20}" y2="{Y(-1.5)}" stroke="#c00"/>')
    o.append(f'<text x="{X(x1) + 26}" y="{Y(0) + 4}" fill="#c00">3.00 m</text>')
    o.append(f'<text x="{X(0)}" y="{Y(-1.5) + 44}" text-anchor="middle" fill="#c00">x = 0</text>')
    o.append(f'<text x="{X(largo)}" y="{Y(-1.5) + 44}" text-anchor="middle" fill="#c00">x = {largo:g} m</text>')
    o.append(f'<text x="{X(bx0)}" y="{Y(1.5 + PROF_CUBO + 0.4) + 14}" fill="#555">bahía x = {bx0:g}–{bx1:g} m '
             f'(2.35 de luz entre postes de 12 cm, cada {PASO_POSTE:.2f} m)</text>')
    o.append(f'<text x="{X(x0) + 4}" y="{Y(1.5) - 44}" fill="#333">lado IZQUIERDO (mirando hacia +x): '
             f'ID = número de poste</text>')
    o.append(f'<text x="{X(x0) + 4}" y="{Y(-1.5) + 60}" fill="#333">lado DERECHO: ID = 20 + número de poste</text>')
    o.append(f'<text x="{X(x0) + 4}" y="{Hh - 10}" fill="#555">largo total {largo + 2 * punta:.2f} m: {punta:.2f} m antes de '
             f'x = 0 y después de x = {largo:g}. El equipo (2.91 m) arranca y termina adentro del pasillo</text>')
    o.append('</svg>')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(o))


def svg_linea(ruta, sitio='taller'):
    """El plano de cinta, cajas y cruces del line follower en el taller (encargo J paso 1), desde sim-gazebo/sitios/: lo
    que maje pega y pinta en el piso, con medidas. Mismo marco que el sitio: y = 0 el medio del pasillo, x = 0 la primera
    caja, +x hacia el fondo."""
    sys.path.insert(0, os.path.join(AQUI, '..', '..', 'sim-gazebo'))
    import campo_linea as CL
    S = CL.cargar_sitio(sitio)
    lg = S['longitudinales']
    cajas = CL.postes_x(S)
    xs_slot = CL.bahia_taller(S)
    P = CL.Programa(S, (CL.X0, CL.YCAR, 0.0), 'L', xs_slot)
    fx, fy, _ = P.fin_esperado
    x0, x1 = cajas[0] - 1.30 - 0.06, cajas[-1] + 1.30
    Sc, MX, MY = 110, 70, 70
    Y1, Y0 = 2.2, -2.2
    W = int((x1 - x0) * Sc + 2 * MX)
    Hh = int((Y1 - Y0) * Sc + 2 * MY) + 60
    X = lambda x: MX + (x - x0) * Sc
    Y = lambda y: MY + (Y1 - y) * Sc
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" font-family="sans-serif" font-size="13">',
         f'<rect width="{W}" height="{Hh}" fill="#f4f1ea"/>',
         f'<text x="{MX}" y="28" font-size="17" font-weight="bold">Taller · el line follower · vista de arriba · '
         f'cinta {S["lineas"][0]["tipo"]}, cajas naranja de {100 * lg["largo"]:.0f} cm donde irían los postes</text>']
    for l in S['lineas']:
        yi = l['y_interior']
        ye = yi + (l['ancho'] if yi > 0 else -l['ancho'])
        col = '#e8b400' if l['color'] == 'amarilla' else '#111'
        o.append(f'<rect x="{X(x0)}" y="{Y(max(yi, ye))}" width="{(x1 - x0) * Sc}" height="{abs(ye - yi) * Sc}" fill="{col}"/>')
        o.append(f'<text x="{X(x1) + 4}" y="{Y(yi) + 4}" fill="#000">borde interior |y| = {abs(yi):.2f}</text>')
    for sgn in (1, -1):                    # la cara de rack virtual (tiza)
        o.append(f'<line x1="{X(x0)}" y1="{Y(sgn * lg["cara_y"])}" x2="{X(x1)}" y2="{Y(sgn * lg["cara_y"])}" '
                 f'stroke="#555" stroke-dasharray="8 5"/>')
        for k, xc in enumerate(cajas):
            ya, yb = sgn * lg['cara_y'], sgn * (lg['cara_y'] + lg['largo'])
            o.append(f'<rect x="{X(xc - lg["largo"] / 2)}" y="{Y(max(ya, yb))}" width="{lg["largo"] * Sc}" '
                     f'height="{lg["largo"] * Sc}" fill="#f07a10" stroke="#a04000"/>')
            if sgn > 0:
                o.append(f'<text x="{X(xc)}" y="{Y(yb) - 6}" text-anchor="middle">caja {k} · x {xc:.2f}</text>')
    o.append(f'<text x="{X(x0) + 4}" y="{Y(lg["cara_y"]) - 4}" fill="#555">cara de rack virtual (tiza), '
             f'|y| = {lg["cara_y"]:.2f}: la cara de cada caja va sobre esta línea</text>')
    o.append(f'<line x1="{X(x0)}" y1="{Y(0)}" x2="{X(x1)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="3 5"/>')
    o.append(f'<line x1="{X(x0)}" y1="{Y(CL.YCAR)}" x2="{X(x1)}" y2="{Y(CL.YCAR)}" stroke="#36c" stroke-dasharray="10 6"/>')
    o.append(f'<text x="{X(x0) + 4}" y="{Y(CL.YCAR) - 5}" fill="#36c">carril L: el medio del eje de carga en y = '
             f'+{CL.YCAR:.3f} (no se pinta)</text>')
    # la bahía de prueba
    bx0, bx1 = cajas[1] + lg['largo'] / 2, cajas[2] - lg['largo'] / 2
    o.append(f'<rect x="{X(bx0)}" y="{Y(lg["cara_y"] + 1.2)}" width="{(bx1 - bx0) * Sc}" height="{1.2 * Sc}" '
             f'fill="#dbeedd" stroke="#4a8" stroke-dasharray="5 4"/>')
    o.append(f'<text x="{X(bx0) + 6}" y="{Y(lg["cara_y"] + 0.6)}" fill="#275">bahía de prueba (piso libre 1.20 m)</text>')

    def cruz(x, y, txt, col):
        o.append(f'<path d="M{X(x) - 12},{Y(y)} h24 M{X(x)},{Y(y) - 12} v24" stroke="{col}" stroke-width="3"/>')
        o.append(f'<text x="{X(x) + 10}" y="{Y(y) + 22}" fill="{col}" font-weight="bold">{txt}</text>')
    cruz(CL.X0, CL.YCAR, f'SALIDA: x {CL.X0:+.2f}, y +{CL.YCAR:.3f}', '#c00')
    cruz(fx, fy, f'LLEGADA: x {fx:.3f}, y {fy:+.3f}', '#c00')
    o.append(f'<text x="{X(fx) + 10}" y="{Y(fy) + 38}" fill="#c00">(el medio del eje de carga, de cara al rack)</text>')
    o.append(f'<line x1="{X(x1) - 30}" y1="{Y(1.5)}" x2="{X(x1) - 30}" y2="{Y(-1.5)}" stroke="#c00"/>')
    o.append(f'<text x="{X(x1) - 26}" y="{Y(0) + 4}" fill="#c00">3.00 m entre caras</text>')
    notas = [f'Cinta: de x = {x0:.2f} a {x1:.2f} ({x1 - x0:.2f} m por lado). El borde que vale es el INTERIOR '
             f'(el del lado del pasillo), a {abs(S["lineas"][0]["y_interior"]):.2f} m del medio. Ninguna rueda la pisa.',
             f'Cajas: {len(cajas)} por lado, centro cada {S["postes"]["paso"]:.2f} m; la x es la del medio de la caja. '
             'Medir dónde quedó cada una y anotarlo en sitios/taller.json.',
             'Cruces de tiza: SALIDA donde se pone el medio del eje de carga (equipo derecho, uñas hacia +x); LLEGADA, '
             'donde tendría que terminar.']
    for k, n in enumerate(notas):
        o.append(f'<text x="{MX}" y="{Hh - 60 + 18 * k}" fill="#333">{n}</text>')
    o.append('</svg>')
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(o))
    return dict(cajas=cajas, salida=(CL.X0, CL.YCAR), llegada=(fx, fy), cinta=(x0, x1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--largo', type=float, default=3 * PASO_POSTE, help='de la primera a la última marca, m (3 bahías)')
    ap.add_argument('--punta', type=float, default=1.30, help='piso de sobra antes de la primera y después de la última, m')
    ap.add_argument('--paso', type=float, default=PASO_POSTE, help='entre postes (marcas), m')
    ap.add_argument('--h', type=float, default=1.00, help='altura del centro de las marcas = la de las cámaras, m')
    ap.add_argument('--bahia', type=int, default=1, help='cuál bahía (hueco entre postes) es la de giro, desde 0')
    ap.add_argument('--marcas', action='store_true', help='generar los PDF carta para imprimir')
    ap.add_argument('--linea', action='store_true', help='el plano de cinta y cajas del line follower (sim-gazebo/sitios/taller.json)')
    a = ap.parse_args()
    for _f in (sys.stdout, sys.stderr):
        try:
            _f.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass

    if a.linea:
        r = svg_linea(os.path.join(AQUI, 'plano_linea.svg'))
        print('plano_linea.svg ·', ', '.join(f'{k} {v}' for k, v in r.items()))
        return
    ms = marcas(a.largo, a.paso, a.h, a.bahia)
    with open(os.path.join(AQUI, 'mapa_aula.json'), 'w', encoding='utf-8') as fh:
        json.dump(dict(marco='x a lo largo desde la primera marca, y a la izquierda mirando hacia +x, z arriba; '
                             'theta = hacia donde mira la cara (la normal), como percepcion/ekf.py',
                       pasillo=PASILLO, lado_marca=L_MARCA, diccionario='4x4_50', altura=a.h,
                       nota='NOMINAL. Después de montarlas, medir cada una y corregir x/z aquí',
                       marcas=[dict(m, theta=round(m['theta'], 6)) for m in ms]), fh, ensure_ascii=False, indent=1)
    with open(os.path.join(AQUI, 'mapa_aula.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['id', 'lado', 'x_m', 'y_m', 'z_m', 'theta_deg', 'x_medido', 'z_medido', 'nota'])
        for m in ms:
            w.writerow([m['id'], m['lado'], f"{m['x']:.2f}", f"{m['y']:+.2f}", f"{m['z']:.2f}",
                        f"{math.degrees(m['theta']):+.0f}", '', '', ''])
    svg(ms, a.largo, a.bahia, a.h, os.path.join(AQUI, 'plano_aula.svg'), a.punta)
    print(f"{len(ms)} marcas ({len(ms) // 2} por lado), una por poste, x = 0…{ms[len(ms) // 2 - 1]['x']:g} m cada "
          f"{a.paso:g} m, centro a {a.h:.2f} m")

    # lo que ven las cámaras A2 recorriendo el pasillo
    print("\nCobertura del montaje A2 (lateral izq. a media capota + trasera en diagonal, a la misma altura que las "
          "marcas), eje de carga recorriendo x = 0…largo:")
    print(f"{'marcas cada':>12} {'equipo en y':>12} {'rumbo':>6} │ {'lateral':>17} │ {'trasera diag.':>17} │ {'alguna':>17}")
    for paso in (PASO_POSTE, 2 * PASO_POSTE):
        ms2 = marcas(a.largo, paso, a.h, a.bahia) if paso != a.paso else ms
        for y0 in (0.0, +0.20, -0.20):
            for sen in (+1, -1):
                c = cobertura(ms2, a.largo, a.h, y0, sen)
                f = lambda k: f"{c[k][0]:5.0f} % (hueco {c[k][1]:.2f})"
                print(f"{paso:>10.2f} m {y0:>+11.2f} {'+x' if sen > 0 else '−x':>6} │ {f('lateral'):>17} │ "
                      f"{f('trasera diag.'):>17} │ {f('alguna'):>17}")
    print("  (hueco = el tramo más largo, en m, en el que esa cámara no ve ninguna marca entera)")

    if a.marcas:
        out = os.path.join(AQUI, 'marcas')
        ids = ','.join(str(m['id']) for m in ms)
        subprocess.run([sys.executable, os.path.join(AQUI, '..', '..', 'percepcion', 'generar_aruco.py'),
                        '--ids', ids, '--lado-cm', f'{L_MARCA * 100:g}', '--carta', '--out', out], check=True)


if __name__ == '__main__':
    main()
