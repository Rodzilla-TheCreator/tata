# ─────────────────────────────────────────────────────────────────────────────
# ¿Dónde se puede montar la cámara de la línea sin comerse el margen del giro? (06-dic-2026)
#
#   python3 analisis/camara_linea.py             → la tabla del encargo, el mapa de margen (camara_linea.png) y
#                                                  camara_linea.json
#
# La receta del pasillo de giro_opciones.py: retroceder 7 cm y girar 90° con el centro de giro en y_c ±0.13 (rueda a
# −96.6° / +74.9°), en los 16 casos (La, Lb, Ra, Rb × adentro / descarga × vacío / cargado). Por caso se queda con el
# signo de y_c que deja más margen sin acercar las uñas al cubo (como sin_acercar()). El margen de la receta es el
# peor de los 16. A la silueta se le agrega un bulto (frente=False: chasis), y como el bulto no cambia el margen de las
# uñas ni el del resto del chasis, se mide aparte: margen = min(base, bulto).
#
# La cámara se modela como su soporte, una caja de 6 × 6 cm centrada en (x_c, y_c) del marco del equipo (x desde el eje
# de carga hacia las uñas, culo en x −1.929; y a la izquierda). Una cámara de un lado, o dos (±y_c).
# Además, el margen del bulto en el turno por carril de sim-gazebo (recto, cambios de carril, giros, la regla de
# nucleo.Margen), que es la otra geometría (pasillo B del DXF).
# ─────────────────────────────────────────────────────────────────────────────
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bahias as B                    # noqa: E402
import giro_opciones as G             # noqa: E402
import planificador_rutas as P        # noqa: E402

YC_RECETA, D_RECETA = 0.13, 0.07
CULO = -1.929
SOPORTE = 0.06


def caja(x0, x1, y0, y1, paso=0.01):
    """Puntos del borde de un rectángulo, cada ~1 cm."""
    nx, ny = max(2, int(round(abs(x1 - x0) / paso)) + 1), max(2, int(round(abs(y1 - y0) / paso)) + 1)
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)
    return np.unique(np.round(np.vstack([np.c_[xs, np.full(nx, y0)], np.c_[xs, np.full(nx, y1)],
                                         np.c_[np.full(ny, x0), ys], np.c_[np.full(ny, x1), ys]]), 5), axis=0)


def soporte(xc, yc, lado=SOPORTE):
    return caja(xc - lado / 2, xc + lado / 2, yc - lado / 2, yc + lado / 2)


class Receta:
    """Las poses de la receta en los 16 casos, y el margen base de cada (caso, signo de y_c)."""

    def __init__(self):
        self.items = []                 # (nombre, caso, yc, X(poses), base_mc, base_mp, cubo, poses)
        with P.con_geo(G.WB, G.E):
            for d, r in G.CASOS:
                for cargado in (False, True):
                    caso = G.Caso(d, r, cargado)
                    for yc in (-YC_RECETA, YC_RECETA):
                        if not G.delta_para(yc):
                            continue
                        mc, mp, mq, _ = caso.evaluar(yc, D_RECETA)
                        poses = np.array(caso.poses_fijo(yc, D_RECETA))
                        nombre = f"{d} {'adentro' if r == 0 else 'descarga'} {'cargado' if cargado else 'vacío'}"
                        self.items.append(dict(nombre=nombre, caso=caso, yc=yc, mc=mc, mp=mp, mq=mq, poses=poses))

    def margen_bulto(self, it, pts):
        if pts is None or len(pts) == 0:
            return 9.0
        P_ = it['poses']
        c, s = np.cos(P_[:, 2])[:, None], np.sin(P_[:, 2])[:, None]
        X = P_[:, 0:1] + pts[:, 0] * c - pts[:, 1] * s
        Y = P_[:, 1:2] + pts[:, 0] * s + pts[:, 1] * c
        luz = B.en_luz(X)
        sup = np.where(luz, B.HALF + G.REC, B.HALF)
        inf = np.where(luz, -(B.HALF + G.REC), -B.HALF)
        return float(np.minimum(sup - Y, Y - inf).min())

    def margen(self, pts=None, detalle=False):
        """El margen de la receta (peor de los 16 casos) con el bulto pts agregado al chasis."""
        por_caso = {}
        for it in self.items:
            if it['mq'] < B.GAP_OBJ - 1e-4:            # este signo acerca las uñas al cubo: no vale
                continue
            m = min(it['mc'], it['mp'], self.margen_bulto(it, pts))
            if it['nombre'] not in por_caso or m > por_caso[it['nombre']][0]:
                por_caso[it['nombre']] = (m, it['yc'])
        peor = min(v[0] for v in por_caso.values())
        return (peor, por_caso) if detalle else peor


# ── el turno por carril (sim-gazebo) ──
def turno():
    sys.path.insert(0, os.path.join(AQUI, '..', 'sim-gazebo'))
    import nucleo as N
    import turno_carril as T
    D = N.cargar()
    D2, _, _ = T.plan_turno(D)
    return D, D2


def margen_turno(D, D2, pts, etapas=None):
    """El margen de los puntos pts (marco del equipo) en todas las filas del turno por carril, con la regla de
    nucleo.Margen. Devuelve el mínimo por grupo de etapas."""
    G_ = D['geo']
    HALF, rec = G_['PASILLO'] / 2, 0.06
    bah = np.array(G_['bahias'])
    S = D2['S']
    Q = np.array([[r[1], r[2], r[3]] for r in S])
    et = np.array([r[7] for r in S])
    c, s = np.cos(Q[:, 2])[:, None], np.sin(Q[:, 2])[:, None]
    X = Q[:, 0:1] + pts[:, 0] * c - pts[:, 1] * s
    Y = Q[:, 1:2] + pts[:, 0] * s + pts[:, 1] * c
    luz = ((X[..., None] >= bah[:, 0]) & (X[..., None] <= bah[:, 1])).any(axis=-1)
    sup = np.where(luz, HALF + rec, HALF)
    inf = np.where(luz, -(HALF + rec), -HALF)
    for z in (G_.get('zona_descarga'), G_.get('zona_carga')):
        if z:
            dentro = (X >= z['x0']) & (X <= z['x1'])
            if z['lado'] == 'R':
                inf = np.where(dentro, -(HALF + G_['FONDO_RACK'] + rec), inf)
            else:
                sup = np.where(dentro, HALF + G_['FONDO_RACK'] + rec, sup)
    h = np.minimum(sup - Y, Y - inf).min(axis=1)
    out = {}
    grupos = dict(recto=('TRANSITO', 'RECTA', 'APROXIMA', 'RETROCEDE'), cambio=('CAMBIO',),
                  giro=('GIRO', 'DESGIRA', 'VUELTA', 'RUEDA'))
    for g, ets in grupos.items():
        m = np.isin(et, ets)
        out[g] = float(h[m].min()) if m.any() else float('nan')
    out['todo'] = float(h.min())
    return out


def main():
    R = Receta()
    base, por_caso = R.margen(detalle=True)
    print(f"la receta (retroceder {100 * D_RECETA:.0f} cm, y_c ±{YC_RECETA}), sin nada: margen {100 * base:.1f} cm "
          f"(peor de {len(por_caso)} casos)")
    filas = [('sin nada (la base)', None)]
    for b in (0.03, 0.05, 0.10, 0.15):
        filas.append((f'culo, centro, +{100 * b:.0f} cm', caja(CULO - b, CULO, -SOPORTE / 2, SOPORTE / 2)))
    for b in (0.05, 0.10):
        for y in (0.2, 0.35, 0.5):
            filas.append((f'esquina del culo y ±{y}, +{100 * b:.0f} cm',
                          np.vstack([caja(CULO - b, CULO, y - 0.03, y + 0.03), caja(CULO - b, CULO, -y - 0.03, -y + 0.03)])))
    for x in (-0.3, -1.0, -1.75):
        for y in (0.60, 0.75):
            filas.append((f'costado x {x}, y ±{y:.2f} (soporte 6 cm)', np.vstack([soporte(x, y), soporte(x, -y)])))
    for y in (0.60, 0.70):
        filas.append((f'costado x −1.85, y ±{y:.2f} (soporte 6 cm)', np.vstack([soporte(-1.85, y), soporte(-1.85, -y)])))
    tabla = []
    print('\n| Dónde va el bulto | Margen de la receta |\n|---|---|')
    for nom, pts in filas:
        m = R.margen(pts)
        tabla.append(dict(donde=nom, margen=round(m, 4)))
        print(f"| {nom} | {100 * m:.1f} cm |")

    # el mapa: una cámara (soporte 6×6) por lado, o las dos
    XS = np.round(np.arange(-1.85, -0.199, 0.05), 3)
    YS = np.round(np.arange(0.55, 0.8001, 0.025), 3)
    mapa = {k: np.zeros((len(YS), len(XS))) for k in ('izquierda', 'derecha', 'las dos')}
    for i, y in enumerate(YS):
        for j, x in enumerate(XS):
            a, b = soporte(x, y), soporte(x, -y)
            mapa['izquierda'][i, j] = R.margen(a)
            mapa['derecha'][i, j] = R.margen(b)
            mapa['las dos'][i, j] = R.margen(np.vstack([a, b]))
    libre = mapa['las dos'] >= base - 0.001
    print(f"\nlas dos cámaras sin costo (margen = {100 * base:.1f} cm): ", end='')
    for i, y in enumerate(YS):
        xs = XS[libre[i]]
        print(f"\n  |y_c| {y:.3f}: x_c de {xs.min():+.2f} a {xs.max():+.2f}" if len(xs) else f"\n  |y_c| {y:.3f}: ninguno", end='')
    print()

    # el turno por carril: recto, cambio de carril, giros
    D, D2 = turno()
    print('\nel soporte en el turno por carril (sim-gazebo, pasillo B del DXF), margen mínimo por etapa:')
    print('| soporte (las dos) | recto | cambio de carril | giros | todo |\n|---|---|---|---|---|')
    turno_t = []
    base_t = margen_turno(D, D2, np.array(D['equipo']['piezas']['vacio'][0]))
    print(f"| (el chasis, sin soporte) | {100 * base_t['recto']:.1f} | {100 * base_t['cambio']:.1f} | "
          f"{100 * base_t['giro']:.1f} | {100 * base_t['todo']:.1f} |")
    for x in (-0.3, -0.6, -1.0, -1.4, -1.75):
        for y in (0.60, 0.68, 0.75):
            m = margen_turno(D, D2, np.vstack([soporte(x, y), soporte(x, -y)]))
            turno_t.append(dict(x=x, y=y, **{k: round(v, 4) for k, v in m.items()}))
            print(f"| x {x}, y ±{y:.2f} | {100 * m['recto']:.1f} | {100 * m['cambio']:.1f} | {100 * m['giro']:.1f} | "
                  f"{100 * m['todo']:.1f} |")

    with open(os.path.join(AQUI, 'camara_linea.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(base=base, por_caso={k: [round(v[0], 4), v[1]] for k, v in por_caso.items()}, tabla=tabla,
                       XS=XS.tolist(), YS=YS.tolist(), mapa={k: np.round(v, 4).tolist() for k, v in mapa.items()},
                       turno=turno_t, turno_base=base_t), f, ensure_ascii=False, indent=1)
    figura(XS, YS, mapa, base)


def figura(XS, YS, mapa, base):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
    for a, (k, M) in zip(ax, mapa.items()):
        im = a.pcolormesh(XS, YS, 100 * M, vmin=-4, vmax=100 * base, cmap='RdYlGn', shading='nearest')
        a.contour(XS, YS, 100 * M, levels=[0.0, 100 * base - 0.1], colors=['r', 'k'], linewidths=1)
        a.set_title(f'cámara {k}')
        a.set_xlabel('x_c (m, desde el eje de carga; culo en −1.93)')
        a.axhline(0.6575, color='gray', ls=':', lw=1)
    ax[0].set_ylabel('|y_c| (m) · punteado: patas 0.6575')
    fig.colorbar(im, ax=ax, label='margen de la receta (cm)')
    fig.suptitle(f'Soporte de 6 × 6 cm: margen de la receta del pasillo (base {100 * base:.1f} cm; negro = sin costo, '
                 f'rojo = 0)')
    fig.savefig(os.path.join(AQUI, 'camara_linea.png'), dpi=110, bbox_inches='tight')
    print('camara_linea.png, camara_linea.json')


if __name__ == '__main__':
    main()
