# El simulador completo (Almacen_RETHINK_3D.html). Se corre desde la raíz: python3 sim-web/build.py
# (11-dic-2026: rutas desde la raíz, como build_actual.py, y utf-8 explícito; antes abría 'tpl.html' relativo y sin
#  encoding: no corría desde la raíz y en Windows reventaba con los acentos)
import base64, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _three import RAIZ, three

def r(p):
    return io.open(os.path.join(RAIZ, p), encoding='utf-8').read()

tpl, data, bot = r('sim-web/tpl.html'), r('datos/almacen3d.json'), r('sim-web/botoni_module.html')
b = base64.b64encode(open(os.path.join(RAIZ, 'sim-web', 'floor_tex.jpg'), 'rb').read()).decode()
out = (tpl.replace('__THREE__', three())
          .replace('__DATA__', data)
          .replace('__TEX__', 'data:image/jpeg;base64,' + b)
          .replace('__BOTONI__', bot))
io.open(os.path.join(RAIZ, 'sim-web', 'dist', 'Almacen_RETHINK_3D.html'), 'w', encoding='utf-8', newline='\n').write(out)
print('bytes', len(out))
