#!/usr/bin/env python3
"""mando.py — el control de videojuego (con su dongle USB) para teleop_wasd.py (02-dic-2026).

Lo usa teleop_wasd.py con el botón «CONECTAR CONTROL». Las reglas son las de docs/19 («Las reglas del mando»):

  LB sostenido   HOMBRE-PRESENTE de software: soltarlo = todo a 0 (no reemplaza al pedal real ni al hongo)
  RT             marcha, dosificada (curva cuadrática, zona muerta 3 %)
  LT             frenar: si pasa del 5 %, la marcha es 0 aunque RT esté apretado (frenar gana)
  B              cambiar sentido (hacia las uñas / opuesto). Solo con los dos gatillos en 0 y el equipo detenido
  stick izq. ←→  rueda: la MUEVE (no la pone), y se queda donde se deja, como A/D (zona muerta 12 %)
  Y              pito
  START          arrastre (marcha a la mitad del deslizador; arranca siempre acá) ↔ trabajo. Solo detenido
  stick der. ↑↓  uñas · stick der. ←→ desplazador · cruceta ↑↓ pantógrafo · cruceta ← puntas ↓ / → puntas ↑ (09-dic: el bit 2 las sube)
                 (la hidráulica solo con el equipo detenido y sin marcha)
  A, X, RB, BACK libres a propósito
  (07-dic) el stick derecho cuenta solo por su eje DOMINANTE (de lado con algo de diagonal no mueve las uñas) y la
  cruceta en diagonal no hace nada. Con el pedal emulado (teleop_wasd), LB sostenido es también el PEDAL.

  Arranque en cero: al conectar, o al volver de un corte, nada se mueve hasta ver los gatillos en 0, los sticks al
  centro, la cruceta suelta, y LB apretado DESDE suelto.
  Si el control se desconecta: todo a 0 y BLOQUEADO; si vuelve, arranque en cero otra vez.

Lectura: pygame con la API GameController de SDL (la base de controles conocidos: Xbox, PS4/PS5, 8BitDo, Logitech y
muchos genéricos). Si SDL no conoce el control, se lee crudo con el orden de un Xbox y se avisa: SIN VERIFICAR.

    py -m pip install pygame         (una vez)
    py mando.py --prueba             las reglas, sin control ni ESP (con sus controles)
    py mando.py --ver                abre el control y muestra lo que lee (para revisar el mapeo), sin ESP
"""
import os
import sys

ZM_STICK, ZM_GATILLO, FRENA = 0.12, 0.03, 0.05
QUIETO_MS = 0.02          # m/s: «detenido» para el sentido, el modo y la hidráulica (velocidad del 0x188)
GIRO_GPS = 20.0           # grados de rueda por segundo con el stick a fondo (lo mismo que A/D)


def _zm(v, z):
    """Zona muerta y reescala: |v| < z → 0; de z a 1 → 0 a 1."""
    if abs(v) < z:
        return 0.0
    return (abs(v) - z) / (1 - z) * (1 if v > 0 else -1)


NEUTRO = dict(lx=0.0, ly=0.0, rx=0.0, ry=0.0, lt=0.0, rt=0.0, lb=False, b=False, y=False, start=False, dx=0, dy=0,
              a=False, x=False)


class Reglas:
    """Del estado del control (dict estándar) a lo que se le manda al ESP. Sin pygame: se prueba sola."""

    def __init__(self):
        self.sentido = 1          # +1 = hacia las uñas (antes de la casilla «W = hacia las uñas»)
        self.trabajo = False      # arranca siempre en arrastre
        self.bloquear("conectado")
        self.b_ant = self.start_ant = False
        self.aviso = ""
        # 09-dic: X = interruptor MANDO ACTIVO / INACTIVO (arranca inactivo). Inactivo: ni marcha, ni hidráulica, ni
        # pito, ni sentido (B); LB sigue siendo el pedal. A = RUN de la prueba elegida (lo usa la ventana: a_flanco).
        self.activo = False
        self.x_ant = self.a_ant = False
        self.a_flanco = False

    def bloquear(self, por):
        self.bloqueado, self.vio_lb_suelto, self.por = True, False, por

    @staticmethod
    def neutro(e):
        return (e["lt"] < ZM_GATILLO and e["rt"] < ZM_GATILLO and abs(e["lx"]) < ZM_STICK and abs(e["ly"]) < ZM_STICK
                and abs(e["rx"]) < ZM_STICK and abs(e["ry"]) < ZM_STICK and e["dx"] == 0 and e["dy"] == 0)

    def paso(self, e, quieto, vmax, elev, pant, dt=0.05):
        """e: estado del control. quieto: |velocidad| < QUIETO_MS (False si no se sabe). vmax/elev/pant: los
        deslizadores (0–255). Devuelve dict(m, y, p, b, h, giro, estado): giro = grados de rueda a sumar al objetivo."""
        cero = dict(m=0, y=0, p=0, b=0, h=0, giro=0.0)
        self.aviso = ""
        b_flanco, start_flanco = e["b"] and not self.b_ant, e["start"] and not self.start_ant
        self.b_ant, self.start_ant = e["b"], e["start"]
        x_flanco = e.get("x", False) and not self.x_ant
        self.a_flanco = e.get("a", False) and not self.a_ant
        self.x_ant, self.a_ant = e.get("x", False), e.get("a", False)
        if x_flanco:
            if self.activo:
                self.activo = False
            elif e["lt"] < ZM_GATILLO and e["rt"] < ZM_GATILLO and abs(e["lx"]) < ZM_STICK and abs(e["rx"]) < ZM_STICK \
                    and abs(e["ry"]) < ZM_STICK and not e["dx"] and not e["dy"]:
                self.activo = True
            else:
                self.aviso = "MANDO: para activarlo, gatillos, sticks y cruceta sueltos"

        if self.bloqueado:                                   # regla 1: arranque en cero
            n = self.neutro(e)
            if not n:
                self.vio_lb_suelto = False
            elif not e["lb"]:
                self.vio_lb_suelto = True
            elif self.vio_lb_suelto:
                self.bloqueado = False
            if self.bloqueado:
                falta = ("soltá los gatillos, los sticks y la cruceta" if not n else
                         "soltá LB y volvé a apretarlo" if not self.vio_lb_suelto else "apretá LB")
                return dict(cero, estado="BLOQUEADO (%s): %s" % (self.por, falta))

        if not self.activo:                                  # 09-dic: X apagó el mando (LB sigue siendo el pedal)
            return dict(cero, estado="MANDO INACTIVO (X lo activa) · LB = pedal")

        gat_cero = e["lt"] < ZM_GATILLO and e["rt"] < ZM_GATILLO
        if b_flanco:                                         # regla 3: el sentido solo cambia detenido
            if gat_cero and quieto:
                self.sentido = -self.sentido
            else:
                self.aviso = "SENTIDO: solo con los gatillos en 0 y el equipo detenido"
        if start_flanco:
            if gat_cero and quieto:
                self.trabajo = not self.trabajo
            else:
                self.aviso = "MODO: solo detenido"

        h = 1 if e["y"] else 0
        modo = "TRABAJO" if self.trabajo else "ARRASTRE"
        sent = "hacia las uñas" if self.sentido > 0 else "opuesto a las uñas"
        if not e["lb"]:                                      # hombre-presente de software
            return dict(cero, h=h, estado="LB suelto: quieto · %s · %s" % (sent, modo))

        rt = _zm(e["rt"], ZM_GATILLO)
        if e["lt"] > FRENA:                                  # regla 2: frenar gana
            rt = 0.0
        tope = vmax if self.trabajo else 0.5 * vmax          # regla 6: arrastre a la mitad
        m = int(round(self.sentido * tope * rt * rt))        # regla 5: curva cuadrática
        giro = _zm(e["lx"], ZM_STICK) * GIRO_GPS * dt        # regla 4: el stick mueve la rueda, no la pone

        y = p = b = 0
        # 07-dic: el stick derecho nunca va perfecto de lado: con un poco de diagonal el eje vertical pasaba la zona
        # muerta y las uñas se movían al usar el desplazador. Cuenta solo el eje DOMINANTE. Y la cruceta en diagonal
        # (dos flechas a la vez) no hace nada: así ← nunca arrastra ↑ (pantógrafo) ni al revés.
        srx, sry = e["rx"], e["ry"]
        if abs(srx) >= abs(sry):
            sry = 0.0
        else:
            srx = 0.0
        cdx, cdy = (e["dx"], e["dy"]) if not (e["dx"] and e["dy"]) else (0, 0)
        hidr = any((abs(srx) >= ZM_STICK, abs(sry) >= ZM_STICK, cdx, cdy))
        if hidr:
            if quieto and m == 0:                            # la hidráulica solo detenido
                ry = _zm(sry, ZM_STICK)                      # stick abajo (+) = uñas ABAJO (+), como E
                y = int(round(elev * abs(ry))) * (1 if ry > 0 else -1) if ry else 0
                p = pant * cdy                               # cruceta ↑ = pantógrafo ADELANTE (+), como U
                rx = _zm(srx, ZM_STICK)
                # 07-dic: invertido a pedido de maje (stick → movía el desplazador a la izquierda en el 122)
                if rx < 0: b |= 4                            # stick ← = bit 4 (L del teclado)
                if rx > 0: b |= 8                            # stick → = bit 8 (J del teclado)
                if cdx < 0: b |= 1                           # bit 1 (W): puntas ABAJO (09-dic, en el 122)
                if cdx > 0: b |= 2                           # bit 2 (E): puntas ARRIBA
            else:
                self.aviso = "HIDRÁULICA: solo con el equipo detenido y sin marcha"
        return dict(m=m, y=y, p=p, b=b, h=h, giro=giro, estado="LISTO · %s · %s" % (sent, modo))


class Control:
    """Abre el primer control con pygame y devuelve su estado en el dict estándar. abrir() → (ok, texto)."""

    def __init__(self):
        self.pg = self.sdl = self.dev = None
        self.crudo = False
        self.nombre = ""

    def abrir(self):
        os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")   # que lea aunque el foco esté en la ventana
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        try:
            import pygame
        except ImportError:
            return False, "Falta pygame. En PowerShell:  py -m pip install pygame"
        self.pg = pygame
        pygame.display.init()                    # SDL necesita el video para el bucle de eventos; no abre ventana
        pygame.joystick.init()
        try:
            from pygame._sdl2 import controller as sdl
            sdl.init()
            self.sdl = sdl
        except Exception:
            self.sdl = None
        pygame.event.pump()
        n = pygame.joystick.get_count()
        if n == 0:
            return False, ("No encontré ningún control.\n\n¿Está el dongle enchufado y el control prendido (y en modo "
                           "PC/XInput si tiene selector)? Probá de nuevo después de unos segundos.")
        if self.sdl and self.sdl.is_controller(0):
            self.dev, self.crudo = self.sdl.Controller(0), False
            self.nombre = self.sdl.name_forindex(0) or "control"
            return True, "Control: %s (reconocido por SDL)" % self.nombre
        j = pygame.joystick.Joystick(0)
        j.init()
        self.dev, self.crudo, self.nombre = j, True, j.get_name()
        return True, ("Control: %s — SDL NO lo conoce: se lee con el orden de un Xbox, SIN VERIFICAR. Revisá cada mando "
                      "con el equipo apagado (py mando.py --ver) antes de usarlo." % self.nombre)

    def conectado(self):
        try:
            return bool(self.dev) and (self.dev.attached() if not self.crudo else self.pg.joystick.get_count() > 0)
        except Exception:
            return False

    def reabrir(self):
        """Si volvió a aparecer, lo reabre. True si quedó abierto."""
        try:
            self.pg.event.pump()
            if self.pg.joystick.get_count() == 0:
                return False
        except Exception:
            return False
        ok, _ = self.abrir()
        return ok

    def leer(self):
        """dict estándar, o None si se desconectó."""
        pg = self.pg
        try:
            pg.event.pump()
            if not self.conectado():
                return None
            d = self.dev
            if not self.crudo:
                ax = lambda a: d.get_axis(a) / 32767.0
                bt = d.get_button
                return dict(lx=ax(pg.CONTROLLER_AXIS_LEFTX), ly=ax(pg.CONTROLLER_AXIS_LEFTY),
                            rx=ax(pg.CONTROLLER_AXIS_RIGHTX), ry=ax(pg.CONTROLLER_AXIS_RIGHTY),
                            lt=max(0.0, ax(pg.CONTROLLER_AXIS_TRIGGERLEFT)),
                            rt=max(0.0, ax(pg.CONTROLLER_AXIS_TRIGGERRIGHT)),
                            lb=bool(bt(pg.CONTROLLER_BUTTON_LEFTSHOULDER)), b=bool(bt(pg.CONTROLLER_BUTTON_B)),
                            y=bool(bt(pg.CONTROLLER_BUTTON_Y)), start=bool(bt(pg.CONTROLLER_BUTTON_START)),
                            a=bool(bt(pg.CONTROLLER_BUTTON_A)), x=bool(bt(pg.CONTROLLER_BUTTON_X)),
                            dx=int(bt(pg.CONTROLLER_BUTTON_DPAD_RIGHT)) - int(bt(pg.CONTROLLER_BUTTON_DPAD_LEFT)),
                            dy=int(bt(pg.CONTROLLER_BUTTON_DPAD_UP)) - int(bt(pg.CONTROLLER_BUTTON_DPAD_DOWN)))
            # crudo, orden de Xbox en SDL: ejes 0 LX, 1 LY, 2 RX, 3 RY, 4 LT, 5 RT (gatillos de -1 a 1);
            # botones 0 A, 1 B, 2 X, 3 Y, 4 LB, 5 RB, 6 BACK, 7 START; cruceta = hat 0
            na, nb = d.get_numaxes(), d.get_numbuttons()
            ax = lambda i: d.get_axis(i) if i < na else 0.0
            bt = lambda i: bool(d.get_button(i)) if i < nb else False
            gat = lambda i, k: (ax(i) + 1) / 2 if na > 5 else (1.0 if bt(k) else 0.0)
            hx, hy = d.get_hat(0) if d.get_numhats() else (0, 0)
            return dict(lx=ax(0), ly=ax(1), rx=ax(2), ry=ax(3), lt=gat(4, 6), rt=gat(5, 7), lb=bt(4), b=bt(1),
                        y=bt(3), start=bt(7), dx=hx, dy=hy, a=bt(0), x=bt(2))
        except Exception:
            return None

    def crudo_texto(self):
        """Ejes y botones apretados, para revisar el mapeo de un control desconocido."""
        try:
            d = self.dev.as_joystick() if not self.crudo else self.dev
            ej = " ".join("%d:%+.2f" % (i, d.get_axis(i)) for i in range(d.get_numaxes()))
            bs = ",".join(str(i) for i in range(d.get_numbuttons()) if d.get_button(i))
            return "ejes %s · botones [%s] · cruceta %s" % (ej, bs, d.get_hat(0) if d.get_numhats() else "-")
        except Exception:
            return ""


# ---------------------------------------------------------------------------------------------------------- pruebas
def _prueba():
    ok = [0, 0]

    def chk(nombre, cond):
        ok[0 if cond else 1] += 1
        print("%s  %s" % ("PASA " if cond else "FALLA", nombre))

    def e(**k):
        d = dict(NEUTRO)
        d.update(k)
        return d

    V, EL, PA = 120, 80, 80
    r = Reglas()
    r.activo = True                    # las pruebas de manejo, con el mando ya activo (X)
    s = r.paso(e(rt=1.0, lb=True), True, V, EL, PA)
    chk("conectar con RT apretado y LB: bloqueado, m=0", s["m"] == 0 and r.bloqueado)
    s = r.paso(e(lb=True), True, V, EL, PA)
    chk("soltar RT pero LB sigue apretado (nunca se vio suelto): sigue bloqueado", r.bloqueado)
    r.paso(e(), True, V, EL, PA)
    r.paso(e(lb=True), True, V, EL, PA)
    chk("control: todo neutro, LB suelto y después apretado → desbloquea", not r.bloqueado)

    s = r.paso(e(lb=True, rt=1.0), False, V, EL, PA)
    chk("RT a fondo en arrastre: m = la mitad del deslizador (60)", s["m"] == 60)
    s = r.paso(e(lb=False, rt=1.0), False, V, EL, PA)
    chk("LB suelto con RT a fondo: m=0", s["m"] == 0)
    s = r.paso(e(lb=True, rt=1.0, lt=0.2), False, V, EL, PA)
    chk("frenar gana: LT 20 % con RT a fondo → m=0", s["m"] == 0)
    s = r.paso(e(lb=True, rt=0.5 * (1 - ZM_GATILLO) + ZM_GATILLO), False, V, EL, PA)
    chk("curva: RT a la mitad (pasada la zona muerta) → un cuarto (15)", s["m"] == 15)
    s = r.paso(e(lb=True, rt=0.02), False, V, EL, PA)
    chk("zona muerta: RT 2 % → m=0", s["m"] == 0)

    sent = r.sentido
    r.paso(e(lb=True, b=True), False, V, EL, PA)
    chk("B andando: el sentido NO cambia", r.sentido == sent)
    r.paso(e(lb=True), True, V, EL, PA)
    r.paso(e(lb=True, b=True), True, V, EL, PA)
    chk("control: B detenido y gatillos en 0 → cambia", r.sentido == -sent)
    r.paso(e(lb=True, b=True), True, V, EL, PA)
    chk("B mantenido no vuelve a cambiar (flanco)", r.sentido == -sent)
    r.paso(e(lb=True), True, V, EL, PA)
    s = r.paso(e(lb=True, rt=1.0), False, V, EL, PA)
    chk("con el sentido cambiado, m sale negativo", s["m"] == -60)

    s = r.paso(e(lb=True, ry=-1.0), False, V, EL, PA)
    chk("hidráulica andando: y=0", s["y"] == 0 and "HIDRÁULICA" in r.aviso)
    s = r.paso(e(lb=True, ry=-1.0), True, V, EL, PA)
    chk("control: detenido, stick der. arriba → uñas ARRIBA (y = -80)", s["y"] == -EL)
    s = r.paso(e(lb=True, dy=1, rx=1.0), True, V, EL, PA)
    chk("cruceta ↑ = pantógrafo +, stick → = bit 8 (invertido 07-dic)", s["p"] == PA and s["b"] == 8)
    s = r.paso(e(lb=True, dx=-1), True, V, EL, PA)
    chk("cruceta ← = bit 1 (puntas abajo)", s["b"] == 1 and s["p"] == 0)
    # 07-dic: el stick derecho de lado con algo de diagonal movía las uñas
    s = r.paso(e(lb=True, rx=1.0, ry=-0.35), True, V, EL, PA)
    chk("stick der. de lado con 35 % de diagonal: desplazador, las uñas NO (y = 0)", s["y"] == 0 and s["b"] == 8)
    s = r.paso(e(lb=True, rx=0.35, ry=-1.0), True, V, EL, PA)
    chk("control: stick der. arriba con 35 % de lado: uñas arriba, desplazador NO", s["y"] == -EL and s["b"] == 0)
    s = r.paso(e(lb=True, dx=-1, dy=1), True, V, EL, PA)
    chk("cruceta en diagonal (← y ↑): nada", s["p"] == 0 and s["b"] == 0)

    s = r.paso(e(lb=True, lx=1.0), False, V, EL, PA, dt=0.05)
    chk("stick izq. a fondo: la rueda se mueve 1° por cuadro de 50 ms", abs(s["giro"] - 1.0) < 1e-9)
    s = r.paso(e(lb=True, lx=0.1), False, V, EL, PA)
    chk("zona muerta del stick: 10 % → no se mueve", s["giro"] == 0)

    r.paso(e(lb=True, start=True), True, V, EL, PA)
    r.paso(e(lb=True), True, V, EL, PA)
    s = r.paso(e(lb=True, rt=1.0), False, V, EL, PA)
    chk("START detenido → trabajo: RT a fondo = el deslizador entero", abs(s["m"]) == V)

    r.bloquear("se desconectó")
    s = r.paso(e(lb=True, rt=1.0), False, V, EL, PA)
    chk("después de un corte: bloqueado otra vez", s["m"] == 0 and r.bloqueado)
    s = r.paso(e(y=True), False, V, EL, PA)
    chk("bloqueado: ni el pito", s["h"] == 0)

    # 09-dic: el interruptor X
    r = Reglas()
    r.paso(e(), True, V, EL, PA); r.paso(e(lb=True), True, V, EL, PA)          # arranque en cero cumplido
    s = r.paso(e(lb=True, rt=1.0, ry=-1.0, y=True), True, V, EL, PA)
    chk("arranca INACTIVO: RT, stick y pito no hacen nada", s["m"] == 0 and s["y"] == 0 and s["h"] == 0 and not r.activo)
    r.paso(e(lb=True, rt=1.0, x=True), True, V, EL, PA)
    chk("X con RT apretado: no activa", not r.activo)
    r.paso(e(lb=True), True, V, EL, PA); r.paso(e(lb=True, x=True), True, V, EL, PA)
    s = r.paso(e(lb=True, rt=1.0), False, V, EL, PA)
    chk("X con todo suelto: activa, y RT marcha", r.activo and s["m"] != 0)
    r.paso(e(lb=True, rt=1.0, x=True), False, V, EL, PA)
    s = r.paso(e(lb=True, rt=1.0, b=True), True, V, EL, PA)
    chk("X otra vez: inactivo, RT y B no hacen nada", not r.activo and s["m"] == 0 and r.sentido == 1)
    r.paso(e(lb=True), True, V, EL, PA)
    r.paso(e(lb=True, a=True), True, V, EL, PA)
    a1 = r.a_flanco
    r.paso(e(lb=True, a=True), True, V, EL, PA)
    chk("A: un flanco por apretada (para RUN)", a1 and not r.a_flanco)

    print("\n%d pasan, %d fallan" % tuple(ok))
    return ok[1] == 0


def _ver():
    import time
    c = Control()
    bien, txt = c.abrir()
    print(txt)
    if not bien:
        return
    r = Reglas()
    r.activo = True                    # las pruebas de manejo, con el mando ya activo (X)
    while True:
        e = c.leer()
        if e is None:
            print("se desconectó")
            return
        s = r.paso(e, True, 120, 80, 80)
        print("\r%-60s m=%4d y=%4d p=%4d b=%2d h=%d giro=%+.2f | %s      " % (
            s["estado"][:60], s["m"], s["y"], s["p"], s["b"], s["h"], s["giro"], c.crudo_texto()), end="", flush=True)
        time.sleep(0.05)


if __name__ == "__main__":
    if "--ver" in sys.argv:
        _ver()
    else:
        sys.exit(0 if _prueba() else 1)
