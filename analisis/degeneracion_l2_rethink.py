#!/usr/bin/env python3
"""¿Puede el LiDAR 3D (Unitree L2) localizar en el pasillo B de RETHINK sin ArUco? (06-dic-2026)

Versión de analisis/analisis_degeneracion.py (que era la Nave Este: 5.54 m, bahías de 1.20) con la geometría de
RETHINK: pasillo de 3.00 m, postes de 0.12 cada 2.47 m, 7 + hueco de 2.66 + 6 bahías (~35 m), 3.05 m al fondo
(sim/, bahias.geometria('dxf')). En PLANTA (2D): los postes son verticales y se ven a cualquier altura de corte.

Matriz de información del emparejado punto-a-plano (ICP) de UN escaneo: dice cuánto restringe la pose cada
dirección. «σ largo» = a lo largo del pasillo, el eje que degenera. Ruido de rango 2 cm (L2: «2 cm»).
Alcance del L2: 30 m con 90 % de reflectividad, 15 m con 10 % (cajas oscuras, cartón).

Cara de lo que hay en cada bahía: con IBC, 6 cm detrás de la cara del poste (retranqueo); vacía, el fondo del rack
a 1.10 m. LIMITACIÓN: la información es local (desplazamientos chicos). La repetición cada 2.47 m crea ALIAS que
esto no ve: la odometría tiene que llegar con < ~1.2 m de error para no caer en la bahía de al lado (sobra).

    python3 analisis/degeneracion_l2_rethink.py
"""
import numpy as np

ANCHO, POSTE, PASO, FONDO_RACK, RETR = 3.00, 0.12, 2.47, 1.10, 0.06
N1, HUECO, N2, FONDO = 7, 2.66, 6, 3.05
SIGMA = 0.02
PERFIL, IBC = 0.08, 1.00     # profundidad del perfil del poste que se ve de costado · ancho del IBC
CARAS_IBC = True             # los costados de la jaula del IBC (malla: el LiDAR ve una parte)


def postes_x():
    xs = [k * PASO for k in range(N1 + 1)]
    x2 = N1 * PASO + POSTE + HUECO
    xs += [x2 + k * PASO for k in range(N2 + 1)]
    return xs


def geometria(ocupacion, rng, entrada_abierta=True, pared_entrada=8.0):
    """Segmentos en planta. ocupacion: fracción de bahías con IBC (cara a RETR); el resto vacías (fondo a 1.10)."""
    S = []
    xs = postes_x()
    largo = xs[-1] + POSTE
    for lado in (+1, -1):
        yP = lado * ANCHO / 2
        for i, x0 in enumerate(xs):
            S.append((x0, yP, x0 + POSTE, yP))                               # cara del poste
            S.append((x0, yP, x0, yP + lado * PERFIL))                       # costado del poste: solo el perfil
            S.append((x0 + POSTE, yP, x0 + POSTE, yP + lado * PERFIL))       # (el bastidor es abierto)
            if i + 1 < len(xs) and xs[i + 1] - (x0 + POSTE) < PASO:          # una bahía (no el hueco): 2 IBC
                luz = xs[i + 1] - (x0 + POSTE)
                hol = (luz - 2 * IBC) / 3
                for j in range(2):
                    a0 = x0 + POSTE + hol + j * (IBC + hol)
                    if rng.random() < ocupacion:
                        S.append((a0, yP + lado * RETR, a0 + IBC, yP + lado * RETR))            # cara del IBC
                        if CARAS_IBC:
                            S.append((a0, yP + lado * RETR, a0, yP + lado * (RETR + 1.2)))      # costados (jaula)
                            S.append((a0 + IBC, yP + lado * RETR, a0 + IBC, yP + lado * (RETR + 1.2)))
                    else:
                        S.append((a0, yP + lado * FONDO_RACK, a0 + IBC, yP + lado * FONDO_RACK))
        # el hueco de 2.66 entre las dos tandas: se ve el fondo
        xh = xs[N1] + POSTE
        S.append((xh, yP + lado * FONDO_RACK, xh + HUECO, yP + lado * FONDO_RACK))
    S.append((largo + FONDO, -ANCHO / 2 - FONDO_RACK, largo + FONDO, ANCHO / 2 + FONDO_RACK))   # pared del fondo
    if not entrada_abierta:
        S.append((-pared_entrada, -ANCHO / 2 - FONDO_RACK, -pared_entrada, ANCHO / 2 + FONDO_RACK))
    return np.array(S, float), largo


def escanear(O, S, rango, nb=1440):
    th = np.linspace(0, 2 * np.pi, nb, endpoint=False)
    D = np.stack([np.cos(th), np.sin(th)], 1)
    A, B = S[:, :2], S[:, 2:]
    V2, V1, V3 = B - A, O[None, :] - A, np.stack([-D[:, 1], D[:, 0]], 1)
    den = V2 @ V3.T
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (V2[:, 0:1] * V1[:, 1:2] - V2[:, 1:2] * V1[:, 0:1]) / den
        u = (V1 @ V3.T) / den
    ok = (np.abs(den) > 1e-9) & (t > 0.05) & (t < rango) & (u >= 0) & (u <= 1)
    t = np.where(ok, t, np.inf)
    idx = np.argmin(t, 0)
    tm = t[idx, np.arange(nb)]
    v = np.isfinite(tm)
    P = O[None, :] + D[v] * tm[v, None]
    seg = S[idx[v]]
    d = seg[:, 2:] - seg[:, :2]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    Nn = np.stack([-d[:, 1], d[:, 0]], 1)
    Nn *= np.sign(np.einsum("ij,ij->i", Nn, O[None, :] - P))[:, None]
    return P, Nn


def sigmas(O, S, rango):
    P, Nn = escanear(O, S, rango)
    p = P - O[None, :]
    J = np.stack([Nn[:, 0], Nn[:, 1], Nn[:, 1] * p[:, 0] - Nn[:, 0] * p[:, 1]], 1)
    H = J.T @ J / SIGMA ** 2
    C = np.linalg.inv(H + np.eye(3) * 1e-9)
    return np.sqrt(np.diag(C))


def caso(nombre, ocupacion, rango, rng, **kw):
    S, largo = geometria(ocupacion, rng, **kw)
    r = np.array([sigmas(np.array([x, 0.0]), S, rango) for x in np.linspace(0.5, largo - 0.5, 41)])
    print("  %-52s σ largo media %5.2f · máx %5.2f cm · σ ancho %4.2f cm · rumbo máx %.2f°" % (
        nombre, 100 * r[:, 0].mean(), 100 * r[:, 0].max(), 100 * r[:, 1].mean(), np.degrees(r[:, 2].max())))
    return r


if __name__ == "__main__":
    rng = np.random.default_rng(3)
    print("Pasillo B de RETHINK (~%.1f m), un solo escaneo del L2, ruido 2 cm:\n" % (postes_x()[-1] + POSTE))
    for rango in (30.0, 15.0):
        print(" alcance %.0f m %s" % (rango, "(90 % reflectividad)" if rango > 20 else "(10 %: cartón, oscuro)"))
        caso("todas las bahías con IBC (casi liso: 6 cm)", 1.0, rango, rng)
        caso("70 % ocupadas", 0.7, rango, rng)
        caso("30 % ocupadas", 0.3, rango, rng)
        caso("todas vacías (fondo a 1.10)", 0.0, rango, rng)
        caso("todas con IBC + pared también en la entrada (8 m)", 1.0, rango, rng, entrada_abierta=False)
        print()
    CARAS_IBC = False
    print(" peor caso: los costados de las jaulas NO se ven (malla), todas con IBC")
    for rango in (30.0, 15.0):
        caso("alcance %.0f m" % rango, 1.0, rango, rng)
        caso("alcance %.0f m, con pared en la entrada" % rango, 1.0, rango, rng, entrada_abierta=False)
