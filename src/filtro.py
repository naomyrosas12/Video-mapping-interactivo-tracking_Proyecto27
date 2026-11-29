"""Filtro One-Euro: quita el temblor (jitter) del cursor en reposo sin meter retraso cuando la mano se mueve rápido."""
import math

import numpy as np


class UnEuro:
    def __init__(self, min_cutoff=1.2, beta=0.012, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.reset()

    def reset(self):
        self.x_prev = None      # última medición cruda
        self.x_hat = None       # último valor filtrado
        self.dx_hat = None      # velocidad filtrada

    @staticmethod
    def _alfa(cutoff, dt):
        return 1.0 / (1.0 + (1.0 / (2 * math.pi * cutoff)) / dt)

    def __call__(self, x, dt):
        x = np.asarray(x, np.float64)
        if self.x_hat is None:
            self.x_prev, self.x_hat, self.dx_hat = x.copy(), x.copy(), np.zeros_like(x)
            return self.x_hat.copy()
        dt = max(dt, 1e-3)
        dx = (x - self.x_prev) / dt
        a_d = self._alfa(self.d_cutoff, dt)
        self.dx_hat = a_d * dx + (1 - a_d) * self.dx_hat
        cutoff = self.min_cutoff + self.beta * np.abs(self.dx_hat)
        a = self._alfa(cutoff, dt)
        self.x_hat = a * x + (1 - a) * self.x_hat
        self.x_prev = x
        return self.x_hat.copy()
