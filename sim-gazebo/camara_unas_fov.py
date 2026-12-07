#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · camara_unas_fov.py — qué cámara hace falta en el carro, entre las uñas (encargo I paso 1, 07-dic-2026).

    python3 sim-gazebo/camara_unas_fov.py

La cámara va centrada entre las uñas (y = 0), a una altura h sobre el fondo de la uña, en el talón (el dorso de las
uñas), mirando al frente, sin inclinar. La tarima del IBC presenta su cara de 1.00 m con DOS huecos de 0.32 × 0.08
(CLAUDE.md, «Alturas de uña»). Las uñas tienen 0.13 de ancho y su borde exterior en ±0.30: sus centros en ±0.235, que es
donde tienen que quedar los huecos. **La separación de los huecos NO está medida** (se supone la de las uñas).

Lo que tiene que entrar en la imagen: los DOS huecos enteros, con el desvío lateral que corrige el desplazador (±12 cm),
±5° de rumbo y ±3 cm de alto. A tres distancias de la cámara a la cara de la tarima:
  · 1.23 m: la punta de las uñas a 3 cm del cubo, antes de APROXIMA. ES LA QUE DECIDE: ahí se mide el desvío y se
    corrige con el desplazador, la elevación y el rumbo antes de meter nada;
  · 0.60 y 0.20 m: las uñas ya van adentro (seguimiento; a 0.20 m solo falta confirmar).
Con la imagen de 640 × 480 (webcam) y de 720 × 480 (capturadora de video compuesto, la cámara analógica de maje).
"""
import math

import numpy as np

HUECO_W, HUECO_H = 0.32, 0.08
SEP = 0.235                      # centro de cada hueco (SUPUESTO = el centro de cada uña)
DESV, RUMBO, ALTO = 0.12, 5.0, 0.03
DISTS = (1.23, 0.60, 0.20)


def esquinas(d, desv, rumbo, alto, h):
    """Las 8 esquinas de los dos huecos en el marco de la cámara (x adelante, y izquierda, z arriba). La tarima a d,
    corrida desv de lado, girada rumbo (grados), alto relativo; la cámara h sobre el fondo de la uña, y el fondo del
    hueco a la altura del fondo de la uña (la uña entra a 0.022 del fondo del hueco: se ignora, es menor que ALTO)."""
    a = math.radians(rumbo)
    P = []
    for yc in (SEP, -SEP):
        for dy in (-HUECO_W / 2, HUECO_W / 2):
            for z in (0.0, HUECO_H):
                y = desv + yc + dy
                P.append((d + y * math.sin(a), y * math.cos(a), z + alto - h))
    return np.array(P)


def necesita(d, h):
    """El semiángulo horizontal y vertical que hace falta para que entren las 8 esquinas en el peor caso."""
    hh, vv = 0.0, 0.0
    for desv in (-DESV, DESV):
        for rumbo in (-RUMBO, RUMBO):
            for alto in (-ALTO, ALTO):
                P = esquinas(d, desv, rumbo, alto, h)
                hh = max(hh, np.max(np.abs(np.degrees(np.arctan2(P[:, 1], P[:, 0])))))
                vv = max(vv, np.max(np.abs(np.degrees(np.arctan2(P[:, 2], P[:, 0])))))
    return 2 * hh, 2 * vv


def px_cm(hfov, d, w=640):
    f = (w / 2) / math.tan(math.radians(hfov) / 2)
    return f / d / 100


def main():
    print('(px/cm con lente rectilínea: una ojo de pez de 120–150° da más en el centro y menos en los bordes)')
    print('\nHFOV y VFOV que hacen falta (los dos huecos enteros, ±12 cm, ±5°, ±3 cm), según h (cámara sobre la uña):')
    print('   h      ' + ''.join(f'  d {d:.2f} m: HFOV / VFOV ' for d in DISTS))
    for h in (0.05, 0.10, 0.15):
        print(f'  {h:.2f}   ' + ''.join(f'       {necesita(d, h)[0]:5.1f}° / {necesita(d, h)[1]:4.1f}°  ' for d in DISTS))
    print('\nCon cada cámara, a h 0.10 (VFOV = HFOV × 3/4 en 4:3; la analógica 720×480 suele ser 4:3 también):')
    print('  cámara                       HFOV   ' + ''.join(f'  d {d:.2f}: entra? px/cm   ' for d in DISTS))
    for nom, hf, w in (('C920 (calibrada)', 54.3, 640), ('GENERAL (calibrada)', 42.6, 640),
                       ('gran angular 90°', 90.0, 640), ('analógica 120° (720×480)', 120.0, 720),
                       ('analógica 150° (720×480)', 150.0, 720)):
        vf = math.degrees(2 * math.atan(math.tan(math.radians(hf) / 2) * 0.75))
        s = f'  {nom:27s} {hf:5.1f}°  '
        for d in DISTS:
            nh, nv = necesita(d, 0.10)
            ok = hf >= nh and vf >= nv
            s += f'      {"sí" if ok else "NO"}    {px_cm(hf, d, w):4.1f}     '
        print(s)
    print('\nLecturas:')
    nh = necesita(1.23, 0.10)[0]
    print(f'  · A 1.23 m (la que decide) alcanzan {nh:.0f}° de HFOV: la C920 (54°) entra; la GENERAL (43°) no '
          '(se le sale un hueco con el desvío entero).')
    nh6 = necesita(0.60, 0.10)[0]
    nh2 = necesita(0.20, 0.10)[0]
    print(f'  · A 0.60 m hacen falta {nh6:.0f}°, y a 0.20 m {nh2:.0f}°: solo una gran angular (≥ {math.ceil(nh2 / 10) * 10}°) ve '
          'los dos huecos hasta el final. Con una angosta, a partir de ~1 m se ve un hueco solo: alcanza para seguir, '
          'porque el desvío ya se corrigió a 1.23 m.')
    print('  · El enfoque: nítido de ~0.2 m a ~1.5 m. Una analógica de montacargas suele ser foco fijo (de 0.3 m a '
          'infinito): a 1.23 m sirve; a 0.2 m sale borrosa, y no hace falta.')
    print(f'  · px/cm a 1.23 m: C920 {px_cm(54.3, 1.23):.1f}, analógica 120° {px_cm(120, 1.23, 720):.1f}, '
          f'150° {px_cm(150, 1.23, 720):.1f}: el hueco de 8 cm de alto mide {8 * px_cm(120, 1.23, 720):.0f} px con '
          f'la de 120° y {8 * px_cm(150, 1.23, 720):.0f} px con la de 150°. A ±1 cm hace falta el borde a ~1 px: '
          'la de 150° queda justa (y desentrelazada pierde la mitad de las líneas: 240 útiles).')


if __name__ == '__main__':
    main()
