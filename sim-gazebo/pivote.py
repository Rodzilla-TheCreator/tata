#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · pivote.py — encargo K §7 (11-dic-2026): el error real del pivote (G11 del MT 122, 10-dic) en la planta.

    python3 sim-gazebo/pivote.py              # todas las tablas (30 turnos por caso = 240 llegadas)
    python3 sim-gazebo/pivote.py --rapido     # 6 turnos por caso

El turno por carril de RETHINK (layout F: franja + protectores) con la cámara de las uñas (I paso 4), y en la planta
el error de pivote que la odometría no ve (nucleo.PIVOTE_*). Para cada llegada a la bahía: lo que queda después del
giro (antes de APROXIMA), quién lo corrige, si alcanza el desplazador (±12 cm), y la punta contra la cara del cubo
ANTES de que mida la cámara de las uñas. Y la salida: en cuántos metros la franja se come lo que dejó el giro de vuelta.
"""
import math
import os
import sys
from multiprocessing import Pool

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import nucleo as N                                            # noqa: E402
import turno_carril as TC                                     # noqa: E402

UNAS = dict(s_lat=0.001, s_rumbo=0.2, p_ve=0.85)              # la C920 sobre la uña (I paso 4)
BASE = dict(odo=True, linea=True, prot=True, lay='F', unas=UNAS, escala=1.02)
HUECO_HOLG = (0.32 - 0.13) / 2                                 # ±9.5 cm: la uña (13) en la entrada (32), supuesto


def casos():
    E, R, S = N.PIVOTE_ENCARGO, N.PIVOTE_RMS, N.PIVOTE_SESGO
    return [
        ('antes: sin pivote, escala 1.015', dict(BASE, piv={}, escala=1.015)),
        ('sin pivote, escala 1.02 (la del 122)', dict(BASE, piv={})),
        ('pivote σ 6/5 cm 0.5° (encargo)', dict(BASE, piv=E)),
        ('pivote RMS de las G11 (8/7.4 cm 0.6°)', dict(BASE, piv=R)),
        ('pivote con SESGO de las G11 (+7.8/−6.5 cm)', dict(BASE, piv=S)),
        ('RMS + la marca tras el giro', dict(BASE, piv=R, marca=True, marca_ventana=0.25)),
        ('SESGO + la marca tras el giro', dict(BASE, piv=S, marca=True, marca_ventana=0.25)),
        ('RMS + uñas MIDE al terminar el giro', dict(BASE, piv=R, unas_antes=True)),
        ('SESGO + uñas MIDE al terminar el giro', dict(BASE, piv=S, unas_antes=True)),
        ('encargo + uñas MIDE al terminar el giro', dict(BASE, piv=E, unas_antes=True)),
        ('sin pivote + uñas MIDE al terminar el giro', dict(BASE, piv={}, unas_antes=True)),
        ('RMS, SIN cámara de las uñas', dict(BASE, piv=R, unas=None)),
        ('CONTROL RMS, el filtro NO infla P', dict(BASE, piv=R, infla=False)),
        ('CONTROL RMS, la marca corrida 5 cm', dict(BASE, piv=R, marca=True, marca_ventana=0.25, marca_dx=0.05)),
    ]


def _uno(a):
    n, kw = a
    return n, TC.correr_turno(**kw)


def resumen(n, rs):
    G = [g for r in rs for g in r['pos_giro']]
    real = np.array([g['real'] for g in G]).reshape(-1, 2) * 100
    cree = np.array([g['cree'] for g in G]).reshape(-1, 2) * 100
    ext = np.array([g['lat_ext'] for g in G]) * 100
    rb = np.array([g['rumbo_ext'] for g in G])
    pc = np.array([g['punta_cara'] for g in G]) * 100
    toma = np.array([g['toma'] for g in G], bool)
    L = np.array(sum((r['lleg'] for r in rs), [])).reshape(-1, 4)
    toque = toma & (pc > 0) & (np.abs(ext) > 100 * HUECO_HOLG)
    S = [a for r in rs for a in r['salidas'] if 'fin' in a]
    lat = np.array([a['lat'] if a['lat'] is not None else np.inf for a in S])
    tot = np.array([a['tot'] if a['tot'] is not None else np.inf for a in S])
    e0 = np.array([math.hypot(*a['e0']) for a in S]) * 100
    ch = {}
    for r in rs:
        for et, m in r['choques_et'].items():
            ch[et] = min(ch.get(et, 9), m)
    cx = np.array([g['cree_ext'] for g in G]).reshape(-1, 2) * 100
    GM = [(e, m) for r in rs for e, m in r['giros_m']]
    gm = {et: np.array([m for e, m in GM if e == et]) * 100 for et in N.GIROS}
    pv = np.array([p for r in rs for p in r['pivotes']]).reshape(-1, 3)
    f = dict(nombre=n, turnos=len(rs), completos=sum(r['fin'] for r in rs), n=len(G),
             giro_real_p95=np.percentile(np.hypot(real[:, 0], real[:, 1]), 95) if len(G) else np.nan,
             giro_lat_max=np.abs(real[:, 0]).max(), giro_prof_max=np.abs(real[:, 1]).max(),
             cree_lat_p95=np.percentile(np.abs(cree[:, 0]), 95), cree_prof_p95=np.percentile(np.abs(cree[:, 1]), 95),
             ext_lat_p95=np.percentile(np.abs(ext), 95), ext_lat_max=np.abs(ext).max(),
             desp_no=int((np.abs(ext) > 100 * N.DESPLAZADOR).sum()), rumbo_1=int((np.abs(rb) > 1.0).sum()),
             rumbo_max=np.abs(rb).max(), punta_pasa=int((toma & (pc > 0)).sum()), n_toma=int(toma.sum()),
             punta_max=pc[toma].max(), toques=int(toque.sum()),
             llegadas=len(L), unas_max=100 * L[:, 0].max() if len(L) else np.nan,
             fuera=int((L[:, 0] > N.REQ_LAT).sum()) if len(L) else 0,
             no_visto=sum(r['no_visto'] for r in rs), corrige_rumbo=sum(r['corrige_rumbo'] for r in rs),
             margen=100 * min(r['m_min'] for r in rs), choques=ch,
             sal_n=len(S), sal_e0_p95=np.percentile(e0, 95) if len(S) else np.nan,
             sal_lat_p95=np.percentile(lat, 95) if len(S) else np.nan, sal_lat_max=lat.max() if len(S) else np.nan,
             sal_tot_p95=np.percentile(tot, 95) if len(S) else np.nan, sal_tot_max=tot.max() if len(S) else np.nan,
             sal_nunca=int(np.isinf(tot).sum()),
             piv_rms=np.sqrt((pv ** 2).mean(axis=0)) * [100, 100, 180 / math.pi] if len(pv) else None,
             cree_ext_p95=np.percentile(np.hypot(cx[:, 0], cx[:, 1]), 95), gm=gm,
             sal_lat_med=np.median(lat) if len(S) else np.nan, sal_tot_med=np.median(tot) if len(S) else np.nan,
             marcas=np.mean([r['marcas'] for r in rs]), marcas_rech=sum(r['marcas_rech'] for r in rs))
    return f


def imprimir(f):
    print(f"── {f['nombre']} · turnos {f['completos']}/{f['turnos']} · {f['n']} llegadas a bahía"
          + (f" · pivotes sorteados RMS x {f['piv_rms'][0]:.1f} y {f['piv_rms'][1]:.1f} cm, θ {f['piv_rms'][2]:.2f}°"
             if f['piv_rms'] is not None else ''))
    print(f"   después del giro (real − plan): p95 {f['giro_real_p95']:.1f} cm, lat máx {f['giro_lat_max']:.1f}, "
          f"prof máx {f['giro_prof_max']:.1f} · cree − real p95: lat {f['cree_lat_p95']:.1f}, prof {f['cree_prof_p95']:.1f}"
          f" · al extender, cree − real p95 {f['cree_ext_p95']:.1f}")
    print('   margen por giro: ' + ' · '.join(f"{et} {len(v)}: mín {v.min():.1f} cm, p5 {np.percentile(v, 5):.1f}, "
                                            f"< 0 en {int((v < 0).sum())}" for et, v in f['gm'].items() if len(v)))
    print(f"   antes de la cámara de uñas: lat p95 {f['ext_lat_p95']:.1f} / máx {f['ext_lat_max']:.1f} cm · "
          f"desplazador NO alcanza {f['desp_no']} · rumbo > 1° {f['rumbo_1']} (máx {f['rumbo_max']:.2f}°) · "
          f"la punta pasa la cara del cubo {f['punta_pasa']}/{f['n_toma']} tomas (máx {f['punta_max']:+.1f} cm) · "
          f"de esas, fuera de la entrada (toque) {f['toques']}")
    print(f"   al extender: uñas máx {f['unas_max']:.1f} cm, fuera de ±4.5 {f['fuera']}/{f['llegadas']} · "
          f"HUECO_NO_VISTO {f['no_visto']} · corrigió rumbo {f['corrige_rumbo']} · margen mín {f['margen']:.1f} cm"
          + (' · CHOCA en ' + ', '.join(f'{k} ({100 * v:.1f} cm)' for k, v in f['choques'].items()) if f['choques'] else '')
          + (f" · marcas/turno {f['marcas']:.0f} (rech {f['marcas_rech']})" if f['marcas'] else ''))
    print(f"   la salida ({f['sal_n']}): cree − real al terminar el giro p95 {f['sal_e0_p95']:.1f} cm · de lado < 1 cm a "
          f"p95 {f['sal_lat_p95']:.1f} m (máx {f['sal_lat_max']:.1f}) · todo < 2 cm a p95 {f['sal_tot_p95']:.1f} m (máx "
          f"{f['sal_tot_max']:.1f}) · nunca en 12 m: {f['sal_nunca']} · medianas: de lado {f['sal_lat_med']:.1f} m, todo "
          f"{f['sal_tot_med']:.1f} m", flush=True)


def main():
    n_sem = 6 if '--rapido' in sys.argv else 30
    C = casos()
    trab = [(n, dict(kw, semilla=s)) for n, kw in C for s in range(n_sem)]
    with Pool(max(1, os.cpu_count() - 2)) as pool:
        res = pool.map(_uno, trab, chunksize=1)
    out = []
    for n, _ in C:
        f = resumen(n, [r for nn, r in res if nn == n])
        imprimir(f)
        out.append(f)
    return out


if __name__ == '__main__':
    main()
