# three.min.js para los builds de sim-web: node_modules si está; si no, el que trae inyectado un dist ya construido
# (la misma revisión que usa el resto, como dice CLAUDE.md). (11-dic-2026)
import io, os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def three():
    nm = os.path.join(RAIZ, 'node_modules', 'three', 'build', 'three.min.js')
    if os.path.exists(nm):
        return io.open(nm, encoding='utf-8').read()
    d = io.open(os.path.join(RAIZ, 'sim-web', 'dist', 'Almacen_RETHINK_3D.html'), encoding='utf-8').read()
    marca = '<div class="panel" id="tip"></div>\n\n<script>'
    a = d.index(marca) + len(marca)
    t = d[a:d.index('</script>', a)]
    assert t.lstrip().startswith('/**') and 'Three.js Authors' in t[:200], 'no encontré three.js en el dist'
    return t
