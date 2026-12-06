"""Prueba de update_lineal (06-dic): la línea en el piso como medición del EKF, con sus controles.

    python3 percepcion/prueba_ekf_linea.py

El equipo hace 20 m por una línea recta (y = 0.349, θ = 0), con la odometría sesgada como en sim-gazebo/nucleo.py
(0x184 corrido 0.6°, 0x188 ×1.015). La línea da a 10 Hz el desvío lateral (σ 3 mm) y el rumbo (σ 1°), y cada 1.2 m
un borde de corte da la x (σ 1 cm). 30 semillas.

1. Con la línea: el error al final cabe en 3σ de lo que dice el filtro (que sepa cuánto no sabe) y es chico
   (lateral < 1 cm, x < 3 cm).
   Control 1: sin línea, el mismo recorrido se va > 10 cm (si no, la prueba no distingue nada).
   Control 2: con el signo del desvío al revés (z = 2·y_línea − y), el filtro tiene que fallar (rechaza o se va).
2. El filtro estima la escala y el sesgo mientras sigue la línea: s → 1/1.015 ± 0.5 % (s = v_real / v_medida), b → 0.6° ± 0.3°.
3. (06-dic, noche) La cámara AL COSTADO (ENCARGO_CAMARA_LINEA.md): lee el piso en (x_c, y_p) = (−1.0, +0.68) del marco
   del equipo, la línea está en y = 0.349 + 0.68, y el equipo zigzaguea ±5 cm (rumbo hasta ~4°) para que el brazo de
   palanca pese. Medición linealizada (update_no_lineal): h = y + x_c·sin θ + y_p·cos θ; el borde da
   x + x_c·cos θ − y_p·sin θ. Tiene que dar lo mismo que el punto 1.
   Control 3: el brazo de palanca mal puesto (x_c con el signo al revés en el filtro): tiene que fallar (se va > 2 cm
   o rechaza).
"""
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from ekf import EKF                                # noqa: E402
from odometria import avanzar_rueda                # noqa: E402

Y_L, DT, V = 0.349, 0.02, 0.8
SESGO, ESCALA = math.radians(0.6), 1.015


def corrida(sem, linea=True, signo=1, largo=20.0):
    rng = np.random.default_rng(sem)
    q = (0.0, Y_L, 0.0)
    ekf = EKF(np.array(q), np.diag([0.02, 0.02, math.radians(1.0)]) ** 2, rueda=True)
    x_borde, k = 1.2, 0
    while q[0] < largo:
        # lazo simple sobre lo que CREE (como el seguidor): vuelve a la línea
        e_lat, e_th = ekf.x[1] - Y_L, ekf.x[2]
        d_cmd = max(-0.3, min(0.3, 1.0 * (e_th + 1.5 * e_lat)))
        d_real = d_cmd - SESGO                               # el 0x184 lee d_cmd, la rueda está en d_cmd − sesgo
        q_ant = q
        q = avanzar_rueda(q, V, d_real, DT)
        ekf.predict(V * ESCALA * (1 + 0.01 * rng.standard_normal()), d_cmd + math.radians(0.2) * rng.standard_normal(), DT)
        k += 1
        if linea and k % 5 == 0:
            z = np.array([Y_L + signo * (q[1] - Y_L) + 0.003 * rng.standard_normal(),
                          q[2] + math.radians(1.0) * rng.standard_normal()])
            ekf.update_lineal(z, [[0, 1, 0, 0, 0], [0, 0, 1, 0, 0]], np.diag([0.003, math.radians(1.0)]) ** 2, angulo=(1,))
        if linea and q_ant[0] < x_borde <= q[0]:
            z = x_borde + (q[0] - x_borde) + 0.01 * rng.standard_normal()
            ekf.update_lineal([z], [[1, 0, 0, 0, 0]], [[0.01 ** 2]])
            x_borde += 1.2
    err = np.array(q) - ekf.pose
    return err, ekf.P_pose, ekf.x[3], ekf.x[4], getattr(ekf, 'lineal_rechazadas', 0)


XC, YP = -1.0, 0.68


def corrida_costado(sem, xc_filtro=XC, largo=20.0):
    rng = np.random.default_rng(sem)
    q = (0.0, Y_L, 0.0)
    y_linea = Y_L + YP
    ekf = EKF(np.array(q), np.diag([0.02, 0.02, math.radians(1.0)]) ** 2, rueda=True)
    x_borde, k = 1.2, 0
    pt = lambda q, xc: (q[0] + xc * math.cos(q[2]) - YP * math.sin(q[2]), q[1] + xc * math.sin(q[2]) + YP * math.cos(q[2]))
    while q[0] < largo:
        y_ref = Y_L + 0.05 * math.sin(2 * math.pi * ekf.x[0] / 4.0)        # zigzag de ±5 cm cada 4 m
        e_lat, e_th = ekf.x[1] - y_ref, ekf.x[2] - 0.05 * 2 * math.pi / 4.0 * math.cos(2 * math.pi * ekf.x[0] / 4.0)
        d_cmd = max(-0.3, min(0.3, 1.0 * (e_th + 1.5 * e_lat)))
        q_ant = q
        q = avanzar_rueda(q, V, d_cmd - SESGO, DT)
        ekf.predict(V * ESCALA * (1 + 0.01 * rng.standard_normal()), d_cmd + math.radians(0.2) * rng.standard_normal(), DT)
        k += 1
        x, y, th = ekf.x[0], ekf.x[1], ekf.x[2]
        c, s_ = math.cos(th), math.sin(th)
        if k % 5 == 0:
            py = pt(q, XC)[1]                                   # lo que ve la cámara de verdad
            z = np.array([y_linea + (py - y_linea) + 0.003 * rng.standard_normal(),
                          q[2] + math.radians(1.0) * rng.standard_normal()])
            h = np.array([y + xc_filtro * s_ + YP * c, th])
            H = [[0, 1, xc_filtro * c - YP * s_, 0, 0], [0, 0, 1, 0, 0]]
            ekf.update_no_lineal(z, h, H, np.diag([0.003, math.radians(1.0)]) ** 2, angulo=(1,))
        pa, pb = pt(q_ant, XC)[0], pt(q, XC)[0]
        if pa < x_borde <= pb:
            z = x_borde + (pb - x_borde) + 0.01 * rng.standard_normal()
            ekf.update_no_lineal([z], [x + xc_filtro * c - YP * s_], [[1, 0, -xc_filtro * s_ - YP * c, 0, 0]],
                                 [[0.01 ** 2]])
            x_borde += 1.2
    err = np.array(q) - ekf.pose
    return err, ekf.P_pose, getattr(ekf, 'lineal_rechazadas', 0)


def main():
    ok = True
    E, NEES, B, S, Ec1, Ec2, R2 = [], [], [], [], [], [], []
    for sem in range(30):
        e, P, b, s, _ = corrida(sem)
        E.append(e); NEES.append(float(e[:2] @ np.linalg.solve(P[:2, :2], e[:2]))); B.append(b); S.append(s)
        Ec1.append(corrida(sem, linea=False)[0])
        e2, _, _, _, r2 = corrida(sem, signo=-1)
        Ec2.append(e2); R2.append(r2)
    E, Ec1, Ec2 = np.array(E), np.array(Ec1), np.array(Ec2)
    lat, lon = np.abs(E[:, 1]).max() * 100, np.abs(E[:, 0]).max() * 100
    dentro = np.mean(np.array(NEES) < 11.83)          # χ² 2 gl, 99.73 % (3σ)
    print(f"1. con línea: lateral máx {lat:.2f} cm, x máx {lon:.2f} cm, rumbo máx {math.degrees(np.abs(E[:, 2]).max()):.2f}° · "
          f"dentro de 3σ: {100 * dentro:.0f} %")
    ok &= lat < 1.0 and lon < 3.0 and dentro >= 0.9
    c1 = np.hypot(Ec1[:, 0], Ec1[:, 1]).min() * 100
    print(f"   control 1, sin línea: el MENOR error de las 30 es {c1:.1f} cm (tiene que ser > 10)")
    ok &= c1 > 10
    c2 = np.abs(Ec2[:, 1]).max() * 100
    print(f"   control 2, signo al revés: lateral máx {c2:.1f} cm, rechazadas por corrida (mediana) {np.median(R2):.0f} "
          f"(tiene que irse > 2 cm o rechazar)")
    ok &= c2 > 2 or np.median(R2) > 20
    bm, sm = math.degrees(np.mean(B)), np.mean(S)
    print(f"2. sesgo estimado {bm:.2f}° (real 0.60), escala {sm:.4f} (real 1/1.015 = {1 / ESCALA:.4f}: s = v_real / v_medida)")
    ok &= abs(bm - 0.6) < 0.3 and abs(sm - 1 / ESCALA) < 0.005
    E3, N3, E3c, R3c = [], [], [], []
    for sem in range(30):
        e, P, _ = corrida_costado(sem)
        E3.append(e); N3.append(float(e[:2] @ np.linalg.solve(P[:2, :2], e[:2])))
        e, _, r = corrida_costado(sem, xc_filtro=-XC)
        E3c.append(e); R3c.append(r)
    E3, E3c = np.array(E3), np.array(E3c)
    lat3, lon3 = np.abs(E3[:, 1]).max() * 100, np.abs(E3[:, 0]).max() * 100
    d3 = np.mean(np.array(N3) < 11.83)
    print(f"3. cámara al costado (x_c {XC}, y_p {YP}), zigzag ±5 cm: lateral máx {lat3:.2f} cm, x máx {lon3:.2f} cm, "
          f"rumbo máx {math.degrees(np.abs(E3[:, 2]).max()):.2f}° · dentro de 3σ: {100 * d3:.0f} %")
    ok &= lat3 < 1.0 and lon3 < 3.0 and d3 >= 0.9
    c3 = np.hypot(E3c[:, 0], E3c[:, 1]).max() * 100
    print(f"   control 3, brazo de palanca al revés (x_c {-XC} en el filtro): error máx {c3:.1f} cm, rechazadas por corrida "
          f"(mediana) {np.median(R3c):.0f} (tiene que irse > 2 cm o rechazar)")
    ok &= c3 > 2 or np.median(R3c) > 20
    print('PASA' if ok else 'FALLA')
    return ok


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
