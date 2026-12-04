"""Paper model of a noise-decided write count (NOTES.md, section 2). No simulation.

A cell needs k writes, then two consecutive FIRE reads end the lesson. After k writes its margin
to the fire threshold is x (x > 0: fires without noise). Each read adds independent Gaussian
decision noise of rms sigma. With z = x / sigma and p = Phi(z):
  P(lesson ends after k writes) = p^2      (F then F)
  P(one more write)             = 1 - p^2  (s, or F then s; after it the margin is x + D >> sigma)
Run: python3 window.py
"""
import numpy as np
from math import erf, sqrt, log2

Phi = lambda z: 0.5 * (1 + erf(z / sqrt(2)))


def hmin(z):
    q = Phi(z) ** 2
    return -log2(max(q, 1 - q))


zz = np.linspace(-3, 3, 60001)
H = np.array([hmin(z) for z in zz])
q = np.array([Phi(z) ** 2 for z in zz])
print("z where P(k) = 1/2:", round(float(zz[np.argmin(abs(q - 0.5))]), 3))
for h in (0.95, 0.9, 0.8, 0.5, 0.2):
    m = zz[H >= h]
    print(f"Hmin >= {h}: z in [{m.min():.3f}, {m.max():.3f}], width {m.max() - m.min():.3f} sigma")

print("\nCells placed at random (x uniform over one dose), sigma in writes:")
for sw in (0.007, 0.026, 0.05):
    x = np.linspace(-0.5, 0.5, 20001)
    Hs = np.array([hmin(v / sw) for v in x])
    print(f"sigma = {sw} write: mean Hmin per cell {Hs.mean():.4f}, fraction with Hmin >= 0.8 {np.mean(Hs >= 0.8):.4f}")

print("\nDifferential pair A, B (keep discordant outcomes; bit = which cell took the extra write):")
for dz in (0, 0.1, 0.3, 0.5, 1.0):
    for z in (0.0, 0.545, 1.0):
        qa, qb = Phi(z + dz / 2) ** 2, Phi(z - dz / 2) ** 2
        keep = qa * (1 - qb) + qb * (1 - qa)
        b = qa * (1 - qb) / keep
        print(f"dz = {dz}, common z = {z}: kept {keep:.3f}, P(bit = 1 | kept) {b:.3f}, Hmin {-log2(max(b, 1 - b)):.3f}")
