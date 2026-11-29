"""Escena: sistema solar en órbita (mapa con zoom), planetas que se pueden sostener y cambiar de órbita, detalle de objetos,
presentación, aviso de privacidad, pruebas de validación/quietud y transiciones."""
import math
from collections import deque

import cv2
import numpy as np

import privacidad as PV
from config import *
from datos import CONSTELACIONES, CUERPOS, ESTRELLAS, LISTAS, NOMBRE_CAT, ORBITAS, THETA0
from esfera import Esfera, anillos, estrella_sprite, glow_sprite, superponer
from filtro import UnEuro
from presentacion import Presentacion
from texto import Texto
from texturas import generar

AA = cv2.LINE_AA
CATS = ("planeta", "estrella", "constelacion")
ACENTO = (255, 215, 130)      # BGR: azul claro
BLANCO = (255, 255, 255)
GRIS = (170, 170, 180)
CX_DET, CY_DET = 330, 345     # centro del objeto en la vista de detalle
BTN = (470, 624, 810, 696)    # botón REGRESAR (x1, y1, x2, y2)
BTN_AVISO = (410, 602, 870, 684)


def suave(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def zoom_img(img, cx, cy, s):
    M = np.array([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)


def txt_periodo(dias):
    return f"≈ {dias / 365.25:.1f} años terrestres" if dias >= 730 else f"≈ {dias} días terrestres"


def omega(dias):
    """Velocidad angular simulada (rad/s): el periodo crece con la raíz del periodo real para que todo se vea."""
    return 2 * math.pi / (25.0 * math.sqrt(dias / 88.0)) * VEL_ORBITA


class Swipe:
    """Detecta un deslizamiento horizontal rápido con la mano abierta."""

    def __init__(self):
        self.h, self.t, self.espera = deque(), 0.0, 0.0

    def reset(self):
        self.h.clear()

    def paso(self, x, y, dt, activo):
        self.espera = max(0.0, self.espera - dt)
        if not activo:
            self.h.clear()
            return 0
        self.t += dt
        self.h.append((self.t, x, y))
        while self.h and self.t - self.h[0][0] > SWIPE_VENTANA:
            self.h.popleft()
        if self.espera > 0 or len(self.h) < 4:
            return 0
        t0, x0, y0 = self.h[0]
        t1, x1, y1 = self.h[-1]
        dx, dy = x1 - x0, y1 - y0
        if abs(dx) >= SWIPE_DX and abs(dy) < 0.6 * abs(dx) and abs(dx) / max(t1 - t0, 1e-3) >= SWIPE_VEL:
            self.h.clear()
            self.espera = SWIPE_ESPERA
            return 1 if dx > 0 else -1
        return 0


class Escena:
    def __init__(self, aviso=True, ancho_cm=None, cb=None, latencia=False, inicio="sistema"):
        self.txt = Texto()
        self.pres = Presentacion(self.txt)
        self.t = 0.0
        rng = np.random.default_rng(7)
        # ---------- fondo ----------
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        bg1 = np.array([26, 12, 8], np.float32) * (1 - yy) + np.array([8, 4, 3], np.float32) * yy
        self.bg1 = np.broadcast_to(bg1, (H, W, 3)).astype(np.uint8).copy()
        bg2 = np.array([46, 18, 22], np.float32) * (1 - yy) + np.array([20, 8, 14], np.float32) * yy
        pequeno = np.zeros((36, 64, 3), np.float32)
        for _ in range(9):
            cv2.circle(pequeno, (int(rng.integers(0, 64)), int(rng.integers(0, 36))), int(rng.integers(4, 11)),
                       [(70, 25, 40), (60, 40, 20), (45, 20, 55)][int(rng.integers(0, 3))], -1)
        neb = cv2.resize(cv2.GaussianBlur(pequeno, (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC)
        self.bg2 = np.clip(np.broadcast_to(bg2, (H, W, 3)) + neb * 0.55, 0, 255).astype(np.uint8)
        self.capas = []
        for n, f, br, sz in ((170, 0.04, 120, 1), (110, 0.10, 175, 1), (55, 0.22, 235, 2)):
            self.capas.append((rng.integers(0, W, n), rng.integers(0, H, n), br * np.ones(n, np.float32), rng.random(n) * 6.28, f, sz))
        # ---------- cuerpos ----------
        self.tex = {c["id"]: generar(c["id"]) for c in CUERPOS}
        self.esf_sis, self.esf_det, self.rings = {}, {}, {}
        for c in CUERPOS:
            kw = dict(atm=c["atm"], propia=c.get("propia", False), sentido=c["sentido"])
            self.esf_sis[c["id"]] = Esfera(self.tex[c["id"]], c["radio"], **kw)
            self.esf_det[c["id"]] = Esfera(self.tex[c["id"]], c["det"], **kw)
            if c.get("anillos"):
                self.rings[(c["id"], "s")] = anillos(c["radio"])
                self.rings[(c["id"], "d")] = anillos(c["det"])
        self.glow_sol_s = glow_sprite(CUERPOS[0]["radio"] * 2.3, (30, 140, 255), 0.85, 2.4)
        self.glow_sol_d = glow_sprite(CUERPOS[0]["det"] * 2.1, (30, 140, 255), 0.85, 2.4)
        self.est_sprites = {}
        for e in ESTRELLAS:
            self.est_sprites[(e["id"], "s")] = estrella_sprite(e["radio"] * 3.2, e["color"])
            self.est_sprites[(e["id"], "d")] = estrella_sprite(e["det"] * 1.9, e["color"])
        self.pt_sprites = {}
        # ---------- órbitas: estado de cada planeta (CUERPOS[1..9]) ----------
        self.pl = []
        for i in range(9):
            st = dict(orb=i, orb0=i, r=ORBITAS[i]["r"], th=THETA0[i], anim=None, held=False, pos=(0.0, 0.0))
            self.pl.append(st)
            CUERPOS[i + 1]["x"], CUERPOS[i + 1]["y"] = st["r"] * math.cos(st["th"]), st["r"] * math.sin(st["th"])
        self.sostenido, self.anillo_cercano, self.orb_on = None, None, True
        self.vista, self.zoom, self.zoom_obj, self.auto_cam = "general", ZOOM_GENERAL, ZOOM_GENERAL, None
        self.btn_t = [0.0, 0.0, 0.0]
        # ---------- estado ----------
        self.cam = np.array(CAM_INICIO, np.float64)
        self.vel = np.zeros(2)
        self.inicio = inicio
        self.estado, self.trans, self.sel = ("aviso" if aviso else inicio), None, None
        self.pres_i = 0
        self.cb = cb or (lambda *a, **k: None)
        self.ancho_cm, self.modo_latencia = ancho_cm, latencia
        self.calibrado, self.cal_txt = False, "ESPEJO (sin calibrar)"
        self.filtro, self.suavizar = UnEuro(SUAV_MIN_CUTOFF, SUAV_BETA), True
        self.raw, self.prev_raw, self.mov = (0.0, 0.0), None, False
        self.aviso_t, self.modal, self.msg, self.hud_on = 0.0, None, ("", 0.0), False
        self.info, self.aviso_visto = {}, aviso
        self.stats = dict(aperturas=0, deslizamientos=0, planetas_movidos=0, acomodos=0)
        self.rng = np.random.default_rng()
        self.hx = self.hy = 0.0
        self.vis, self.cerrada, self.sin_mano, self._tuvo = False, False, 99.0, False
        self.drag, self.drag_last = False, (0.0, 0.0)
        self.hover, self.hover_t, self.hover_gracia = None, 0.0, 0.0
        self.back_t = 0.0
        self.swipe = Swipe()

    # ------------------------------------------------------------ utilidades del mapa
    def _s(self, x, y):
        return (x - self.cam[0]) * self.zoom + W / 2, (y - self.cam[1]) * self.zoom + H / 2

    def _w(self, sx, sy):
        return (sx - W / 2) / self.zoom + self.cam[0], (sy - H / 2) / self.zoom + self.cam[1]

    def _ec(self, c):
        """Escala de dibujo de un planeta: nunca baja de ~9 px de radio, para que se vea en la vista general."""
        return max(self.zoom, 9.0 / c["radio"])

    def _ecielo(self):
        return max(self.zoom, 0.38)

    def _obj(self, key):
        return LISTAS[key[0]][key[1]]

    def _hit(self, cat, o):
        if cat == "planeta":
            return max(o["radio"] * self._ec(o) * (1.5 if o.get("anillos") else 1.0) + 28, 40)
        zs = self._ecielo()
        return max(46, 64 * zs) if cat == "estrella" else max(60, o["esc"] * zs)

    def _clamp(self):
        vw, vh = W / self.zoom, H / self.zoom
        lo = np.array([MUNDO[0] + vw / 2, MUNDO[1] + vh / 2])
        hi = np.array([MUNDO[2] - vw / 2, MUNDO[3] - vh / 2])
        for k in range(2):
            if lo[k] > hi[k]:
                lo[k] = hi[k] = (MUNDO[k] + MUNDO[k + 2]) / 2
        n = np.clip(self.cam, lo, hi)
        self.vel[n != self.cam] = 0
        self.cam = n

    def _bajo_cursor(self):
        best, bd = None, 1e9
        for cat in CATS:
            for i, o in enumerate(LISTAS[cat]):
                sx, sy = self._s(o["x"], o["y"])
                d = math.hypot(self.hx - sx, self.hy - sy)
                h = self._hit(cat, o)
                if d < h and d / h < bd:
                    best, bd = (cat, i), d / h
        return best

    def _rect_btn(self, i):
        return 24, 150 + i * 62, 244, 200 + i * 62

    def _boton_bajo(self):
        if not self.vis:
            return None
        for i in range(3):
            x1, y1, x2, y2 = self._rect_btn(i)
            if x1 - 6 <= self.hx <= x2 + 6 and y1 - 6 <= self.hy <= y2 + 6:
                return i
        return None

    # ------------------------------------------------------------ acciones del mapa
    def alternar_vista(self):
        if self.estado != "sistema" or self.trans:
            return
        if self.vista == "general":
            c = CUERPOS[3]                                   # acerca la vista a la Tierra
            self.vista, self.zoom_obj, self.auto_cam = "cerca", 1.0, (c["x"], c["y"])
            self.aviso_msg("Vista cercana: arrastra con el puño para recorrer el sistema")
        else:
            self.vista, self.zoom_obj, self.auto_cam = "general", ZOOM_GENERAL, (0.0, 0.0)
            self.aviso_msg("Vista general: se ve todo el sistema")

    def alternar_orbitas(self):
        self.orb_on = not self.orb_on
        self.aviso_msg("Órbitas " + ("en movimiento" if self.orb_on else "en pausa"))

    def acomodar(self):
        """Devuelve cada planeta a su órbita original (con animación)."""
        if self.estado != "sistema" or self.trans:
            return
        hubo = False
        for st in self.pl:
            if st["held"]:
                st["th"], st["r"] = math.atan2(st["pos"][1], st["pos"][0]), math.hypot(*st["pos"])
                st["held"] = False
            r1 = ORBITAS[st["orb0"]]["r"]
            if st["orb"] != st["orb0"] or abs(st["r"] - r1) > 1 or st["anim"]:
                st["orb"], st["anim"] = st["orb0"], dict(t=0.0, dur=1.3, r0=st["r"], r1=r1)
                hubo = True
        self.sostenido = self.anillo_cercano = None
        if hubo:
            self.stats["acomodos"] += 1
        self.aviso_msg("Sistema acomodado: cada planeta vuelve a su órbita" if hubo else "El sistema ya está acomodado")

    def _sostener(self, i):
        st, c = self.pl[i], CUERPOS[i + 1]
        st["held"], st["anim"], st["pos"] = True, None, (c["x"], c["y"])
        self.sostenido, self.anillo_cercano = i, st["orb"]

    def _mover_sostenido(self, wx, wy):
        self.pl[self.sostenido]["pos"] = (wx, wy)
        d = math.hypot(wx, wy)
        self.anillo_cercano = min(range(len(ORBITAS)), key=lambda k: abs(ORBITAS[k]["r"] - d))

    def _soltar(self):
        i = self.sostenido
        st, c = self.pl[i], CUERPOS[i + 1]
        x, y = st["pos"]
        d = math.hypot(x, y)
        k = min(range(len(ORBITAS)), key=lambda j: abs(ORBITAS[j]["r"] - d))
        previo = st["orb"]
        st.update(held=False, orb=k, th=math.atan2(y, x), r=d, anim=dict(t=0.0, dur=0.8, r0=d, r1=ORBITAS[k]["r"]))
        self.sostenido = self.anillo_cercano = None
        o = ORBITAS[k]
        if k == st["orb0"]:
            self.aviso_msg(f"{c['nombre']} volvió a su órbita", 4)
        else:
            self.aviso_msg(f"{c['nombre']} ahora está en la órbita de {o['nombre']}: su año duraría {txt_periodo(o['dias'])}", 6)
        if k != previo:
            self.stats["planetas_movidos"] += 1

    def _anim_mapa(self, dt):
        """Zoom, cámara automática y órbitas (se actualizan aunque el usuario no haga nada)."""
        self.zoom += (self.zoom_obj - self.zoom) * min(1.0, 4.0 * dt)
        if self.auto_cam is not None:
            self.cam += (np.array(self.auto_cam) - self.cam) * min(1.0, 4.0 * dt)
        hov = self.hover[1] if (self.hover and self.hover[0] == "planeta") else None
        for i, st in enumerate(self.pl):
            c = CUERPOS[i + 1]
            if st["held"]:
                c["x"], c["y"] = st["pos"]
                continue
            a = st["anim"]
            if a:
                a["t"] += dt
                st["r"] = a["r0"] + (a["r1"] - a["r0"]) * suave(a["t"] / a["dur"])
                if a["t"] >= a["dur"]:
                    st["r"], st["anim"] = a["r1"], None
            if self.orb_on and hov != i + 1:                 # el planeta bajo tu mano se detiene para poder elegirlo
                st["th"] += omega(ORBITAS[st["orb"]]["dias"]) * dt
            c["x"], c["y"] = st["r"] * math.cos(st["th"]), st["r"] * math.sin(st["th"])

    # ------------------------------------------------------------ lógica
    def paso(self, mano, dt, info=None):
        dt = min(max(dt, 1e-3), 0.1)
        self.t += dt
        self.info = info or {}
        self._mano(mano, dt)
        if self.estado == "sistema" or (self.trans and self.trans["tipo"] in ("in", "out", "pres_in", "pres_out")):
            self._anim_mapa(dt)
        if self.trans:
            self._avanzar(dt)
        elif self.estado == "aviso":
            self._logica_aviso(dt, mano)
        elif self.modal:
            self._logica_modal(dt)
        elif self.estado == "sistema":
            self._logica_sistema(dt)
        elif self.estado == "detalle":
            self._logica_detalle(dt, mano)
        else:
            self._logica_pres(dt, mano)
        if self.trans:
            img = self._frame_trans()
        elif self.estado == "aviso":
            img = self._frame_aviso()
        elif self.estado == "sistema":
            img = self._frame_sistema()
            if self.modal:
                self._dibujar_modal(img)
        elif self.estado == "detalle":
            img = self._frame_detalle(self.sel)
        else:
            img = self._frame_pres(self.pres_i)
        self._indicadores(img)
        self._cursor(img)
        return img

    def _mano(self, m, dt):
        self.vis = bool(m.presente)
        if self.vis:
            if self.sin_mano > 0.4 or not self._tuvo:
                self.filtro.reset()
                self.prev_raw = None
            f = self.filtro(np.array([m.x, m.y]), dt)
            self.hx, self.hy = (float(f[0]), float(f[1])) if self.suavizar else (m.x, m.y)
            self.raw = (m.x, m.y)
            self.mov = self.prev_raw is not None and math.hypot(m.x - self.prev_raw[0], m.y - self.prev_raw[1]) > 8
            self.prev_raw = self.raw
            self.sin_mano, self._tuvo = 0.0, True
        else:
            self.sin_mano += dt
            self.mov = False
        self.cerrada = bool(m.cerrada) and self.vis

    def _logica_sistema(self, dt):
        b = None if (self.cerrada or self.sostenido is not None) else self._boton_bajo()
        for i in range(3):                                  # botones del mapa: mano abierta encima 1.2 s
            self.btn_t[i] = self.btn_t[i] + dt if b == i else max(0.0, self.btn_t[i] - 2 * dt)
        if b is not None and self.btn_t[b] >= BOTON_SIS_S:
            self.btn_t[b] = 0.0
            (self.alternar_vista, self.acomodar, self.abrir_presentacion)[b]()
            return
        if self.cerrada:
            if not self.drag:                               # el puño se acaba de cerrar
                self.drag, self.drag_last, self.vel[:], self.auto_cam = True, (self.hx, self.hy), 0, None
                obj = self._bajo_cursor() if self._boton_bajo() is None else None
                if obj and obj[0] == "planeta" and obj[1] != 0:   # puño sobre un planeta: lo sostienes (el Sol no se mueve)
                    self._sostener(obj[1] - 1)
            if self.sostenido is not None:
                self._mover_sostenido(*self._w(self.hx, self.hy))
            else:                                           # puño en el vacío: arrastras el mapa
                d = np.array([self.hx - self.drag_last[0], self.hy - self.drag_last[1]])
                self.cam -= d * PAN_GAIN / self.zoom
                self.vel = 0.6 * self.vel + 0.4 * (-d * PAN_GAIN / self.zoom / dt)
            self.drag_last = (self.hx, self.hy)
            self.hover, self.hover_t = None, 0.0
        else:
            if self.drag:
                self.drag = False
                if self.sostenido is not None:
                    self._soltar()
            self.cam += self.vel * dt                       # inercia al soltar
            self.vel *= math.exp(-INERCIA * dt)
            if np.linalg.norm(self.vel) < 6 / max(self.zoom, 0.1):
                self.vel[:] = 0
            obj = self._bajo_cursor() if (self.vis and b is None) else None
            if obj is not None and obj == self.hover:
                self.hover_t += dt
                self.hover_gracia = 0.0
            elif obj is None and self.hover is not None and self.hover_gracia < 0.35:
                self.hover_gracia += dt
            else:
                self.hover, self.hover_t, self.hover_gracia = obj, 0.0, 0.0
            if self.hover and self.hover_t >= DWELL_S:
                self._abrir(self.hover)
        self._clamp()

    def _abrir(self, key):
        self.sel = key
        self.stats["aperturas"] += 1
        self.trans = dict(tipo="in", u=0.0, dur=0.8)
        self.hover, self.hover_t, self.back_t = None, 0.0, 0.0
        self.swipe.reset()
        self.swipe.espera = 1.2

    def _cerrar(self):
        o = self._obj(self.sel)
        if self.vista == "cerca":
            self.cam, self.auto_cam = np.array([o["x"], o["y"]], np.float64), None   # el mapa queda centrado en lo que viste
        self.vel[:] = 0
        self._clamp()
        self.trans = dict(tipo="out", u=0.0, dur=0.6)

    def _boton_regresar(self, dt):
        x1, y1, x2, y2 = BTN
        sobre = self.vis and x1 <= self.hx <= x2 and y1 - 10 <= self.hy <= y2 + 10
        self.back_t = self.back_t + dt if sobre else max(0.0, self.back_t - 2 * dt)
        return self.back_t >= BOTON_DWELL_S

    def _delta_swipe(self, dt, m):
        ev = self.swipe.paso(self.hx, self.hy, dt, self.vis and not self.cerrada)
        delta = 0
        if ev:
            delta = ev if SWIPE_INVERTIR else -ev          # izquierda (-1) = siguiente (+1)
            self.stats["deslizamientos"] += 1
        if m.siguiente:
            delta = 1
        if m.anterior:
            delta = -1
        return delta

    def _logica_detalle(self, dt, m):
        delta = self._delta_swipe(dt, m)
        if delta:
            cat, i = self.sel
            self.trans = dict(tipo="cambio", u=0.0, dur=0.5, de=self.sel, a=(cat, (i + delta) % len(LISTAS[cat])), dir=delta)
            self.back_t = 0.0
            return
        if self._boton_regresar(dt) or m.regresar:
            self._cerrar()

    # ------------------------------------------------------------ presentación
    def abrir_presentacion(self):
        if self.estado != "sistema" or self.trans:
            return
        self.pres_i, self.back_t = 0, 0.0
        self.trans = dict(tipo="pres_in", u=0.0, dur=0.6)
        self.swipe.reset()
        self.swipe.espera = 1.0

    def _logica_pres(self, dt, m):
        delta = self._delta_swipe(dt, m)
        if delta:
            ni = self.pres_i + delta
            if 0 <= ni < Presentacion.N:
                self.trans = dict(tipo="pres_cambio", u=0.0, dur=0.5, de=self.pres_i, a=ni, dir=delta)
                self.back_t = 0.0
            else:
                self.aviso_msg("Última diapositiva" if delta > 0 else "Primera diapositiva", 2)
            return
        if self._boton_regresar(dt) or m.regresar:
            self.trans = dict(tipo="pres_out", u=0.0, dur=0.6)

    def _avanzar(self, dt):
        tr = self.trans
        tr["u"] += dt / tr["dur"]
        if tr["u"] >= 1.0:
            t = tr["tipo"]
            if t == "in":
                self.estado = "detalle"
            elif t == "out":
                self.estado, self.sel = "sistema", None
            elif t == "cambio":
                self.sel = tr["a"]
            elif t == "pres_in":
                self.estado = "presentacion"
            elif t == "pres_out":
                self.estado = "sistema"
            elif t == "pres_cambio":
                self.pres_i = tr["a"]
            self.trans = None
            self.swipe.reset()
            self.swipe.espera = 0.8            # evita un deslizamiento accidental justo al llegar

    # ------------------------------------------------------------ aviso de privacidad, validación y quietud
    def _logica_aviso(self, dt, m):
        x1, y1, x2, y2 = BTN_AVISO
        sobre = self.vis and not self.cerrada and x1 <= self.hx <= x2 and y1 - 10 <= self.hy <= y2 + 10
        self.aviso_t = self.aviso_t + dt if sobre else max(0.0, self.aviso_t - 2 * dt)
        if self.aviso_t >= DWELL_S or m.aceptar:
            self.estado = self.inicio
            self.cb("aviso", dict(aceptado=True))

    def aviso_msg(self, texto, seg=3.0):
        self.msg = (texto, self.t + seg)

    def alternar_suavizado(self):
        self.suavizar = not self.suavizar
        self.aviso_msg("Suavizado " + ("ACTIVADO" if self.suavizar else "DESACTIVADO"))

    def iniciar_validacion(self):
        if self.estado != "sistema" or self.trans:
            return
        if not self.calibrado:
            self.aviso_msg("Primero calibra (tecla c o h): sin calibración no hay error que medir")
            return
        x, y = self.rng.uniform(0.18, 0.82) * W, self.rng.uniform(0.22, 0.78) * H
        self.modal = dict(tipo="validacion", x=x, y=y, t=0.0, pts=[], fin=None, res=None)

    def iniciar_quieto(self):
        if self.estado != "sistema" or self.trans:
            return
        self.modal = dict(tipo="quieto", t=0.0, raw=[], dts=[], res=None, fin=None)

    def cancelar_modal(self):
        self.modal = None

    def _logica_modal(self, dt):
        mo = self.modal
        if mo["res"] is not None:
            mo["fin"] -= dt
            if mo["fin"] <= 0:
                self.modal = None
            return
        cm = (lambda px: px * self.ancho_cm / W) if self.ancho_cm else (lambda px: None)
        if mo["tipo"] == "validacion":
            if self.vis and math.hypot(self.hx - mo["x"], self.hy - mo["y"]) < 110:
                mo["t"] += dt
                mo["pts"].append((self.hx, self.hy))
            else:
                mo["t"], mo["pts"] = 0.0, []
            if mo["t"] >= VALIDACION_S:
                p = np.mean(np.array(mo["pts"]), axis=0)
                err = float(math.hypot(p[0] - mo["x"], p[1] - mo["y"]))
                mo["res"], mo["fin"] = (err, cm(err)), 5.0
                self.cb("validacion", dict(x_objetivo=round(mo["x"]), y_objetivo=round(mo["y"]), err_px=round(err, 1),
                                           err_cm=None if cm(err) is None else round(cm(err), 2)))
        else:
            if self.vis:
                mo["t"] += dt
                mo["raw"].append(self.raw)
                mo["dts"].append(dt)
            else:
                mo["t"], mo["raw"], mo["dts"] = 0.0, [], []
            if mo["t"] >= QUIETO_S:
                arr = np.array(mo["raw"])
                rms = lambda a: float(np.sqrt(((a - a.mean(axis=0)) ** 2).sum(axis=1).mean()))  # noqa: E731
                f = UnEuro(SUAV_MIN_CUTOFF, SUAV_BETA)
                filt = np.array([f(p, d) for p, d in zip(arr, mo["dts"])])
                jr, jf = rms(arr), rms(filt)
                mo["res"], mo["fin"] = (jr, jf), 8.0
                self.cb("quieto", dict(jitter_crudo_px=round(jr, 2), jitter_suave_px=round(jf, 2),
                                       jitter_crudo_cm=None if cm(jr) is None else round(cm(jr), 2),
                                       jitter_suave_cm=None if cm(jf) is None else round(cm(jf), 2), muestras=len(arr)))

    def _dibujar_modal(self, img):
        mo = self.modal
        img[:] = (img * 0.35).astype(np.uint8)
        if mo["tipo"] == "validacion":
            x, y = int(mo["x"]), int(mo["y"])
            cv2.circle(img, (x, y), 38, BLANCO, -1, AA)
            cv2.circle(img, (x, y), 9, (0, 200, 0), -1, AA)
            if mo["t"] > 0:
                cv2.ellipse(img, (x, y), (58, 58), 0, -90, -90 + 360 * min(mo["t"] / VALIDACION_S, 1), (0, 255, 255), 7, AA)
            self.txt.poner(img, "VALIDACIÓN EN VIVO", W // 2, 70, 34, BLANCO, True, "c")
            self.txt.poner(img, "Pon el centro de tu palma sobre el punto verde y quédate quieto", W // 2, 118, 22, GRIS, False, "c")
            if mo["res"]:
                err, cmv = mo["res"]
                t = f"Error: {err:.1f} px" + (f"  =  {cmv:.2f} cm" if cmv is not None else "  (pasa --ancho-cm para verlo en cm)")
                self.txt.poner(img, t, W // 2, H - 150, 40, (140, 255, 170), True, "c")
        else:
            self.txt.poner(img, "PRUEBA DE QUIETUD (jitter)", W // 2, 150, 34, BLANCO, True, "c")
            if mo["res"]:
                jr, jf = mo["res"]
                u = (lambda v: f"{v:.2f} px" + (f"  =  {v * self.ancho_cm / W:.2f} cm" if self.ancho_cm else ""))
                self.txt.poner(img, "Temblor del cursor con la mano quieta (desviación RMS)", W // 2, 250, 22, GRIS, False, "c")
                self.txt.poner(img, "Sin filtro:  " + u(jr), W // 2, 320, 36, (150, 190, 255), True, "c")
                self.txt.poner(img, "Con filtro One-Euro:  " + u(jf), W // 2, 380, 36, (140, 255, 170), True, "c")
            else:
                self.txt.poner(img, "Pon la mano abierta frente a la cámara y NO la muevas", W // 2, 230, 24, GRIS, False, "c")
                p = min(mo["t"] / QUIETO_S, 1.0)
                cv2.rectangle(img, (W // 2 - 300, 340), (W // 2 + 300, 372), (120, 120, 130), 2, AA)
                cv2.rectangle(img, (W // 2 - 300, 340), (W // 2 - 300 + int(600 * p), 372), ACENTO, -1)
                self.txt.poner(img, f"{max(QUIETO_S - mo['t'], 0):.1f} s", W // 2, 392, 28, BLANCO, True, "c")

    def _frame_aviso(self):
        img = self._fondo(self.t * 4, 0, self.t, 0.0)
        img[:] = (img * 0.85).astype(np.uint8)
        self.txt.poner(img, PV.AVISO_TITULO, W // 2, 34, 50, BLANCO, True, "c")
        self.txt.poner(img, PV.AVISO_SUBTITULO, W // 2, 96, 22, ACENTO, False, "c")
        y = 150
        for tit, cuerpo in PV.AVISO_PUNTOS:
            self.txt.poner(img, tit, 90, y, 21, ACENTO, True)
            for ln in self.txt.lineas(cuerpo, 21, 840):
                self.txt.poner(img, ln, 330, y, 21, (230, 230, 236))
                y += 28
            y += 14
        x1, y1, x2, y2 = BTN_AVISO
        p = min(self.aviso_t / DWELL_S, 1.0)
        roi = img[y1:y2, x1:x2]
        roi[:] = (roi * 0.45 + np.array((60, 40, 25), np.float32) * 0.55).astype(np.uint8)
        if p > 0:
            ancho = int((x2 - x1) * p)
            roi[:, :ancho] = (roi[:, :ancho] * 0.4 + np.array(ACENTO, np.float32) * 0.6).astype(np.uint8)
        cv2.rectangle(img, (x1, y1), (x2, y2), ACENTO if p > 0 else (150, 140, 130), 2, AA)
        self.txt.poner(img, PV.AVISO_BOTON, (x1 + x2) // 2, y1 + 12, 30, BLANCO, True, "c")
        self.txt.poner(img, PV.AVISO_AYUDA, (x1 + x2) // 2, y1 + 54, 16, (215, 215, 225), False, "c", 0.9)
        self.txt.poner(img, PV.AVISO_PIE, W // 2, H - 28, 15, (170, 170, 180), False, "c", 0.85)
        return img

    def _indicadores(self, img):
        """Cámara activa / grabando (privacidad), estado de la calibración, métricas (tecla m) y marcador de latencia."""
        if self.info.get("grabando"):
            self.txt.poner(img, PV.INDICADOR_REC, W - 20, 14, 22, (70, 70, 255), True, "d")
        else:
            self.txt.poner(img, PV.INDICADOR, W - 20, 14, 15, (200, 200, 210), False, "d", 0.7)
        self.txt.poner(img, "Mapeo: " + self.cal_txt, W - 20, 38, 15, (200, 200, 210), False, "d", 0.7)
        if self.hud_on:
            lin = [f"FPS {self.info.get('fps', 0):.0f}", f"Latencia (software) {self.info.get('lat', 0):.0f} ms",
                   f"Mano: {'detectada' if self.vis else 'no detectada'}", f"Suavizado: {'ON' if self.suavizar else 'OFF'}"]
            for i, t in enumerate(lin):
                self.txt.poner(img, t, W - 20, 64 + 24 * i, 18, (150, 255, 200), True, "d", 0.9)
        if self.modo_latencia:
            cv2.rectangle(img, (14, 14), (134, 134), (255, 255, 255) if self.mov else (40, 40, 40), -1)
            self.txt.poner(img, "MOVIMIENTO", 74, 142, 14, (210, 210, 220), False, "c", 0.8)
        if self.t < self.msg[1]:
            self.txt.poner(img, self.msg[0], W // 2, 70 if self.modal else 56, 24, BLANCO, True, "c")

    # ------------------------------------------------------------ dibujo: fondo
    def _fondo(self, camx, camy, t, nebu):
        img = cv2.addWeighted(self.bg1, 1 - nebu, self.bg2, nebu, 0) if nebu > 0.01 else self.bg1.copy()
        col = np.array([255, 240, 228], np.float32)
        for bx, by, br, ph, f, sz in self.capas:
            x = (bx - int(camx * f)) % W
            y = (by - int(camy * f)) % H
            v = (br * (0.72 + 0.28 * np.sin(t * 1.6 + ph)) / 255.0)[:, None]
            c = (col * v).astype(np.uint8)
            img[y, x] = np.maximum(img[y, x], c)
            if sz > 1:
                x1, y1 = (x + 1) % W, (y + 1) % H
                img[y, x1] = np.maximum(img[y, x1], (c * 0.6).astype(np.uint8))
                img[y1, x] = np.maximum(img[y1, x], (c * 0.6).astype(np.uint8))
        return img

    def _orbitas(self, img):
        sx0, sy0 = self._s(0, 0)
        phi = math.degrees(math.atan2(H / 2 - sy0, W / 2 - sx0))
        for k, o in enumerate(ORBITAS):
            R = o["r"] * self.zoom
            act = self.sostenido is not None and k == self.anillo_cercano
            col, gr = (ACENTO, 3) if act else ((74, 66, 56), 1)
            if R < 820:
                a0, a1 = 0, 360
            else:
                span = math.degrees(math.asin(min(1.0, 820 / R))) + 2
                a0, a1 = phi - span, phi + span
            cv2.ellipse(img, (int(sx0), int(sy0)), (int(R), int(R)), 0, a0, a1, col, gr, AA)

    # ------------------------------------------------------------ dibujo: cuerpos
    def _cuerpo(self, img, c, cx, cy, det=False, alpha=1.0, esc=1.0):
        cid, k = c["id"], ("d" if det else "s")
        ang = self.t * c["rot"] * (1.8 if det else 1.0)
        esf = (self.esf_det if det else self.esf_sis)[cid]
        if cid == "sol":
            pulso = 0.86 + 0.14 * math.sin(self.t * 1.7)
            superponer(img, self.glow_sol_d if det else self.glow_sol_s, cx, cy, esc, alpha * pulso)
        if c.get("anillos"):
            atras, frente = self.rings[(cid, k)]
            superponer(img, atras, cx, cy, esc, alpha)
            superponer(img, esf.render(ang), cx, cy, esc, alpha)
            superponer(img, frente, cx, cy, esc, alpha)
        else:
            superponer(img, esf.render(ang), cx, cy, esc, alpha)

    def _estrella(self, img, e, cx, cy, det=False, esc=1.0):
        spr = self.est_sprites[(e["id"], "d" if det else "s")]
        pulso = 1 + 0.05 * math.sin(self.t * 2.3 + e["x"] * 0.01)
        superponer(img, spr, cx, cy, pulso * esc, 1.0)

    def _punto(self, color, r):
        k = (color, r)
        if k not in self.pt_sprites:
            self.pt_sprites[k] = estrella_sprite(r * 4.2, color)
        return self.pt_sprites[k]

    def _constelacion(self, img, k, cx, cy, S, det=False, pt=1.0):
        pts = [(cx + p[0] * S, cy + p[1] * S) for p in k["pts"]]
        ocupado = []
        col = (232, 196, 140) if det else (200, 168, 120)
        for a, b in k["lineas"]:
            cv2.line(img, (int(pts[a][0]), int(pts[a][1])), (int(pts[b][0]), int(pts[b][1])), col, 2 if det else 1, AA)
        for i, (x, y) in enumerate(pts):
            mag = k["pts"][i][2]
            base = (9 if det else 6) - 2 * (mag - 1)
            r = max(3, int(base * pt + (1.2 if det else 0.6) * math.sin(self.t * 2.0 + i)))
            superponer(img, self._punto((255, 238, 220), int(r)), x, y, 1.0, 1.0)
            nom = k["pts"][i][3]
            if det and nom:
                wl, hl = self.txt.ancho(nom, 16), 20
                for ox, oy in ((12, -4), (-12 - wl, -4), (-wl / 2, -30), (-wl / 2, 14), (12, 16), (-12 - wl, 16)):
                    r = (x + ox, y + oy, x + ox + wl, y + oy + hl)
                    if not any(r[0] < b[2] and r[2] > b[0] and r[1] < b[3] and r[3] > b[1] for b in ocupado):
                        break
                ocupado.append(r)
                self.txt.poner(img, nom, r[0], r[1], 16, (215, 205, 195), alpha=0.92)

    # ------------------------------------------------------------ dibujo: mapa
    def _frame_sistema(self):
        d = math.hypot(self.cam[0], self.cam[1])
        img = self._fondo(self.cam[0], self.cam[1], self.t, float(np.clip((d - 2600) / 1800, 0, 1)))
        self._orbitas(img)
        zs, hov = self._ecielo(), self.hover
        chico = self.zoom < 0.6
        for i, e in enumerate(ESTRELLAS):
            sx, sy = self._s(e["x"], e["y"])
            if -150 < sx < W + 150 and -150 < sy < H + 150:
                self._estrella(img, e, sx, sy, False, zs)
                es = hov == ("estrella", i)
                self.txt.poner(img, e["nombre"], sx, sy + int(e["radio"] * 1.8 * zs) + 12, 18 if chico else (24 if es else 20),
                               ACENTO if es else (215, 215, 225), es, "c")
        for i, k in enumerate(CONSTELACIONES):
            sx, sy = self._s(k["x"], k["y"])
            S = k["esc"] * zs
            if -S - 80 < sx < W + S + 80 and -S - 80 < sy < H + S + 80:
                self._constelacion(img, k, sx, sy, S, False, max(zs, 0.6))
                es = hov == ("constelacion", i)
                self.txt.poner(img, k["nombre"], sx, sy + S + 12, 18 if chico else (24 if es else 20),
                               ACENTO if es else (215, 215, 225), es, "c")
        orden = sorted(range(len(CUERPOS)), key=lambda j: j == (self.sostenido + 1 if self.sostenido is not None else -1))
        for i in orden:
            c = CUERPOS[i]
            sx, sy = self._s(c["x"], c["y"])
            esc = self._ec(c)
            m = c["radio"] * esc * (2.4 if c.get("anillos") else 1.0) + 60
            if sx + m < 0 or sx - m > W or sy + m < 0 or sy - m > H:
                continue
            self._cuerpo(img, c, sx, sy, False, 1.0, esc)
            es = hov == ("planeta", i)
            self.txt.poner(img, c["nombre"], sx, sy + c["radio"] * esc + 10, 17 if chico else (26 if es else 22),
                           ACENTO if es else (225, 225, 230), es, "c")
        if self.sostenido is not None:                      # planeta sostenido: órbita de destino y su año
            c, k = CUERPOS[self.sostenido + 1], self.anillo_cercano
            sx, sy = self._s(c["x"], c["y"])
            re = c["radio"] * self._ec(c)
            cv2.circle(img, (int(sx), int(sy)), int(re + 14), ACENTO, 2, AA)
            o = ORBITAS[k]
            roi = img[66:126, W // 2 - 300:W // 2 + 300]            # panel fijo con la órbita de destino y su año
            roi[:] = (roi * 0.35 + np.array((60, 40, 25), np.float32) * 0.65).astype(np.uint8)
            cv2.rectangle(img, (W // 2 - 300, 66), (W // 2 + 300, 126), ACENTO, 2, AA)
            self.txt.poner(img, f"{c['nombre']} en la órbita de {o['nombre']}", W // 2, 73, 22, BLANCO, True, "c")
            self.txt.poner(img, f"Su año duraría {txt_periodo(o['dias'])}  ·  abre el puño para soltarlo", W // 2, 101, 17, (150, 255, 200), False, "c")
        if hov:
            o = self._obj(hov)
            sx, sy = self._s(o["x"], o["y"])
            R = int(self._hit(hov[0], o) - (12 if hov[0] == "planeta" else 0))
            cv2.circle(img, (int(sx), int(sy)), R, (110, 100, 80), 1, AA)
            p = min(self.hover_t / DWELL_S, 1.0)
            if p > 0.01:
                cv2.ellipse(img, (int(sx), int(sy)), (R, R), 0, -90, -90 + 360 * p, ACENTO, 5, AA)
        self._botones(img)
        self._minimapa(img)
        self.txt.poner(img, "SISTEMA SOLAR" if d < 3000 else "ESTRELLAS Y CONSTELACIONES", W // 2, 18, 20, (200, 195, 190), True, "c", 0.65)
        if not self.orb_on:
            self.txt.poner(img, "ÓRBITAS EN PAUSA", W // 2, 46, 16, (150, 190, 255), True, "c", 0.85)
        self.txt.poner(img, "Puño en el vacío: arrastrar el mapa  ·  Puño sobre un planeta: sostenerlo y llevarlo a otra órbita", 24, H - 46, 15, (200, 200, 210), alpha=0.75)
        self.txt.poner(img, "Mano abierta sobre un objeto 3 s: ver información  ·  Botones: mano abierta 1 s", 24, H - 26, 15, (200, 200, 210), alpha=0.75)
        if self.sin_mano > 2.0:
            a = 0.55 + 0.45 * math.sin(self.t * 3)
            self.txt.poner(img, "Levanta la mano frente a la cámara", W // 2, H // 2 + 250, 26, BLANCO, True, "c", a)
        return img

    def _botones(self, img):
        etiquetas = ("VISTA CERCANA" if self.vista == "general" else "VISTA GENERAL", "ACOMODAR SISTEMA", "PRESENTACIÓN")
        for i, et in enumerate(etiquetas):
            x1, y1, x2, y2 = self._rect_btn(i)
            p = min(self.btn_t[i] / BOTON_SIS_S, 1.0)
            roi = img[y1:y2, x1:x2]
            roi[:] = (roi * 0.45 + np.array((60, 40, 25), np.float32) * 0.55).astype(np.uint8)
            if p > 0:
                a = int((x2 - x1) * p)
                roi[:, :a] = (roi[:, :a] * 0.4 + np.array(ACENTO, np.float32) * 0.6).astype(np.uint8)
            cv2.rectangle(img, (x1, y1), (x2, y2), ACENTO if p > 0 else (150, 140, 130), 2, AA)
            self.txt.poner(img, et, (x1 + x2) // 2, y1 + 14, 19, BLANCO, True, "c")

    def _minimapa(self, img):
        mw, mh = 216, 133
        x0, y0 = W - mw - 24, H - mh - 24
        roi = img[y0:y0 + mh, x0:x0 + mw]
        roi[:] = (roi * 0.35).astype(np.uint8)
        cv2.rectangle(img, (x0, y0), (x0 + mw, y0 + mh), (120, 120, 130), 1)

        def m(x, y):
            return int(x0 + (x - MUNDO[0]) / (MUNDO[2] - MUNDO[0]) * mw), int(y0 + (y - MUNDO[1]) / (MUNDO[3] - MUNDO[1]) * mh)
        cv2.circle(img, m(0, 0), int(ORBITAS[-1]["r"] / (MUNDO[2] - MUNDO[0]) * mw), (90, 90, 100), 1, AA)
        for c in CUERPOS:
            cv2.circle(img, m(c["x"], c["y"]), 4 if c["id"] == "sol" else 2, c["color"], -1, AA)
        for e in ESTRELLAS:
            cv2.circle(img, m(e["x"], e["y"]), 2, (255, 255, 255), -1, AA)
        for k in CONSTELACIONES:
            cv2.drawMarker(img, m(k["x"], k["y"]), (230, 190, 130), cv2.MARKER_CROSS, 7, 1)
        a, b = m(self.cam[0] - W / 2 / self.zoom, self.cam[1] - H / 2 / self.zoom), m(self.cam[0] + W / 2 / self.zoom, self.cam[1] + H / 2 / self.zoom)
        cv2.rectangle(img, (max(a[0], x0), max(a[1], y0)), (min(b[0], x0 + mw), min(b[1], y0 + mh)), (255, 255, 255), 1)

    # ------------------------------------------------------------ dibujo: detalle y presentación
    def _frame_detalle(self, key, dx=0, t_extra=0.0):
        img = self._fondo(self.t * 6, 0, self.t, 0.5 if key[0] != "planeta" else 0.0)
        cat, i = key
        o = LISTAS[cat][i]
        cx = CX_DET + dx
        if cat == "planeta":
            self._cuerpo(img, o, cx, CY_DET, True)
        elif cat == "estrella":
            self._estrella(img, o, cx, CY_DET, True)
        else:
            self._constelacion(img, o, cx, CY_DET, o["det"], True)
        self._panel(img, o, dx)
        self._ui_detalle(img, cat, i)
        return img

    def _panel(self, img, o, dx):
        x0, ancho = 690 + dx, 540
        tn = 52 if len(o["nombre"]) <= 12 else 42
        y = 40
        self.txt.poner(img, o["nombre"], x0, y, tn, BLANCO, True)
        y += tn + 18
        for ln in self.txt.lineas(o["tipo"], 22, ancho):
            self.txt.poner(img, ln, x0, y, 22, ACENTO)
            y += 30
        y += 6
        cv2.line(img, (int(x0), y), (int(x0 + ancho), y), (95, 92, 100), 1, AA)
        y += 16
        tope = 592
        for s in (1.3, 1.2, 1.1, 1.0, 0.93, 0.86, 0.8, 0.74, 0.68):
            tl, tv, td = int(18 * s), int(21 * s), int(20 * s)
            filas, tot = [], 0
            for lab, val in o["stats"]:
                l1 = self.txt.lineas(lab, tl, 168)
                l2 = self.txt.lineas(val, tv, ancho - 182)
                h = max(len(l1) * int(tl * 1.3), len(l2) * int(tv * 1.3)) + int(10 * s)
                filas.append((l1, l2, h))
                tot += h
            ld = self.txt.lineas(o["dato"], td, ancho)
            tot += 36 + len(ld) * int(td * 1.38) + 10
            if y + tot <= tope:
                break
        for l1, l2, h in filas:
            for j, ln in enumerate(l1):
                self.txt.poner(img, ln, x0, y + j * int(tl * 1.3), tl, GRIS)
            for j, ln in enumerate(l2):
                self.txt.poner(img, ln, x0 + 182, y + j * int(tv * 1.3), tv, BLANCO)
            y += h
        y += 12
        self.txt.poner(img, "¿Sabías que…?", x0, y, int(20 * s), ACENTO, True)
        y += 34
        for ln in ld:
            self.txt.poner(img, ln, x0, y, td, (225, 225, 232))
            y += int(td * 1.38)

    def _dibujar_boton_regresar(self, img):
        x1, y1, x2, y2 = BTN
        p = min(self.back_t / BOTON_DWELL_S, 1.0)
        roi = img[y1:y2, x1:x2]
        roi[:] = (roi * 0.45 + np.array((60, 40, 25), np.float32) * 0.55).astype(np.uint8)
        if p > 0:
            ancho = int((x2 - x1) * p)
            roi[:, :ancho] = (roi[:, :ancho] * 0.4 + np.array(ACENTO, np.float32) * 0.6).astype(np.uint8)
        cv2.rectangle(img, (x1, y1), (x2, y2), ACENTO if p > 0 else (150, 140, 130), 2, AA)
        self.txt.poner(img, "◀  REGRESAR", (x1 + x2) // 2, y1 + 8, 28, BLANCO, True, "c")
        self.txt.poner(img, "mantén la mano aquí", (x1 + x2) // 2, y1 + 46, 15, (215, 215, 225), False, "c", 0.85)

    def _puntos_pagina(self, img, n, i, cx=CX_DET):
        for j in range(n):
            cv2.circle(img, (cx - int((n - 1) * 11) + j * 22, 36), 8 if j == i else 4, ACENTO if j == i else (110, 110, 120), -1, AA)

    def _ui_detalle(self, img, cat, i):
        n = len(LISTAS[cat])
        self.txt.poner(img, NOMBRE_CAT[cat], 40, 28, 20, (200, 195, 190), True)
        self.txt.poner(img, f"{i + 1} / {n}", 40, 56, 18, GRIS)
        self._puntos_pagina(img, n, i)
        self.txt.poner(img, "←  desliza la mano  →", CX_DET, 596, 18, (190, 190, 200), False, "c", 0.85)
        self._dibujar_boton_regresar(img)

    def _frame_pres(self, i, dx=0):
        img = self._fondo(self.t * 4, 0, self.t, 0.35)
        self.pres.dibujar(img, i, dx, dict(fps=self.info.get("fps", 0), lat=self.info.get("lat", 0), cal=self.cal_txt), self.t)
        self.txt.poner(img, "PRESENTACIÓN", 40, 18, 18, (200, 195, 190), True)
        self.txt.poner(img, f"{i + 1} / {Presentacion.N}", 40, 44, 16, GRIS)
        self._puntos_pagina(img, Presentacion.N, i, W // 2 + 40)
        self.txt.poner(img, "←  desliza la mano  →", W // 2, 596, 18, (190, 190, 200), False, "c", 0.85)
        self._dibujar_boton_regresar(img)
        return img

    # ------------------------------------------------------------ transiciones
    def _frame_trans(self):
        tr = self.trans
        u = suave(tr["u"])
        t = tr["tipo"]
        if t in ("in", "out"):
            o = self._obj(self.sel)
            sx, sy = self._s(o["x"], o["y"])
        if t == "in":
            a = zoom_img(self._frame_sistema(), sx, sy, 1 + 1.4 * u)
            return cv2.addWeighted(a, 1 - u, self._frame_detalle(self.sel), u, 0)
        if t == "out":
            a = zoom_img(self._frame_detalle(self.sel), CX_DET, CY_DET, 1 + 0.6 * u)
            b = zoom_img(self._frame_sistema(), sx, sy, 1.5 - 0.5 * u)
            return cv2.addWeighted(a, 1 - u, b, u, 0)
        if t == "pres_in":
            return cv2.addWeighted(self._frame_sistema(), 1 - u, self._frame_pres(0), u, 0)
        if t == "pres_out":
            return cv2.addWeighted(self._frame_pres(self.pres_i), 1 - u, self._frame_sistema(), u, 0)
        d = tr["dir"]
        if t == "pres_cambio":
            return cv2.addWeighted(self._frame_pres(tr["de"], -d * 460 * u), 1 - u, self._frame_pres(tr["a"], d * 460 * (1 - u)), u, 0)
        a = self._frame_detalle(tr["de"], dx=-d * 460 * u)
        b = self._frame_detalle(tr["a"], dx=d * 460 * (1 - u))
        return cv2.addWeighted(a, 1 - u, b, u, 0)

    # ------------------------------------------------------------ cursor
    def _cursor(self, img):
        if not self.vis:
            return
        x, y = int(self.hx), int(self.hy)
        if self.cerrada:
            cv2.circle(img, (x, y), 20, (0, 215, 255), -1, AA)
            cv2.circle(img, (x, y), 27, BLANCO, 2, AA)
        else:
            cv2.circle(img, (x, y), 26, BLANCO, 2, AA)
            cv2.circle(img, (x, y), 5, BLANCO, -1, AA)
