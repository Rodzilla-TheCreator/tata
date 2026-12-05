#!/usr/bin/env python3
"""Presupuesto de error de la odometria sola (02-dic-2026): 5 m recto + la receta del pasillo (S 7 cm, rueda -96.6,
S hasta giro -90), cortando por lo que CREE la odometria. Monte Carlo sobre la recta del 0x184, la escala y e.
    python3 campo/giros_odometria/presupuesto_error.py
"""
import numpy as np, math
WB=1.688; E0=0.325
def run(tramos, b, k, e, wb=WB):
    # tramos: (delta_cmd_deg, sen, criterio, valor) ; criterio 's' distancia creida, 'giro' giro creido
    x=y=th=0.0
    for d,sen,crit,val in tramos:
        dc=math.radians(d); dt=math.radians(d+b)
        s_b=0; g_b=0; ds=0.002*sen
        while True:
            # creido (nominal)
            g_b += -(ds/WB)*math.sin(dc); s_b += abs(ds)
            if (crit=='s' and s_b>=val) or (crit=='giro' and abs(g_b)>=abs(math.radians(val))): break
            # real
            dsr=ds*k
            dth=-(dsr/wb)*math.sin(dt); dse=dsr*(math.cos(dt)-(e/wb)*math.sin(dt)); tm=th+dth/2
            x+=dse*math.cos(tm); y+=dse*math.sin(tm); th+=dth
    return x,y,th
def nominal(tramos): return run(tramos,0,1,E0)
if __name__ == "__main__":
    ruta=[(0,1,'s',5.0),(0,-1,'s',0.07),(-96.6,-1,'giro',90)]
    xn,yn,thn=nominal(ruta)
    rng=np.random.default_rng(1)
    for nombre,sb,sk,se in [('calibrado (recta ±0.3°, escala ±1 %, e ±2 cm)',0.3,0.01,0.02),('sin medir e ni escala en giro (±0.3°, ±3 %, ±5 cm)',0.3,0.03,0.05)]:
        errs=[]
        for _ in range(400):
            b=rng.normal(0,sb); k=1+rng.normal(0,sk); e=E0+rng.normal(0,se)
            x,y,th=run(ruta,b,k,e)
            # punta de uñas a 0.981 adelante del eje
            px=x+0.981*math.cos(th); py=y+0.981*math.sin(th); pxn=xn+0.981*math.cos(thn); pyn=yn+0.981*math.sin(thn)
            errs.append((math.hypot(x-xn,y-yn)*100, abs(math.degrees(th-thn)), math.hypot(px-pxn,py-pyn)*100))
        a=np.array(errs); print(nombre); print('  eje p50/p95 %.1f/%.1f cm · rumbo p50/p95 %.2f/%.2f° · punta uñas p50/p95 %.1f/%.1f cm'%(*np.percentile(a[:,0],[50,95]),*np.percentile(a[:,1],[50,95]),*np.percentile(a[:,2],[50,95])))
    print('una fuente a la vez (+1 sigma calibrado):')
    for n,b,k,e in [('recta +0.3°',0.3,1,E0),('escala +1 %',0,1.01,E0),('e +2 cm',0,1,E0+0.02),('recta +0.3° solo la recta de 5 m',None,None,None)]:
        if b is None: continue
        x,y,th=run(ruta,b,k,e); print('  %-14s eje %.1f cm, rumbo %.2f°'%(n,math.hypot(x-xn,y-yn)*100,math.degrees(th-thn)))
    x,y,th=run([(0,1,'s',5.0)],0.3,1,E0); print('  recta 5 m sola con +0.3°: lado %.1f cm, rumbo %.2f°'%(y*100,math.degrees(th)))
