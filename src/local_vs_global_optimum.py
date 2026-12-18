"""
Lokal Minimum Tuzağı vs. Küresel Optimum (Simulated Annealing Analojisi)
========================================================================
Bu betik, dışbükey olmayan (non-convex) bir maliyet yüzeyinde iki farklı
optimizasyon stratejisini karşılaştırır:

1. Açgözlü Gradyan İnişi (Miyopik / Anlık Konfor Arayışı):
   Yalnızca anlık maliyeti düşüren adımları kabul eder ve sığ bir lokal
   minimum çukuruna (geçici konfor alanı) sıkışır.

2. Benzetimli Tavlama (Simulated Annealing — Küresel Bakış):
   Metropolis kriteri gereği geçici olarak maliyeti artıran (ΔE > 0)
   "sarsıcı" adımları kabul ederek enerji bariyerini aşar ve çok daha
   derin olan küresel optimuma ulaşır.

Kullanım:
    python src/local_vs_global_optimum.py
    python src/local_vs_global_optimum.py --no-plot
    python src/local_vs_global_optimum.py --save local_vs_global.png
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import numpy as np


def objective(x: float | np.ndarray) -> float | np.ndarray:
    """Asimetrik çift çukurlu maliyet fonksiyonu J(x).

    - Sol tarafta (x ≈ -1.64) sığ bir lokal minimum bulunur.
    - Sağ tarafta (x ≈ +3.05) çok daha derin bir küresel minimum bulunur.
    - İkisi arasında (x ≈ +0.2) aşılması gereken bir enerji bariyeri vardır.
    """
    return 0.12 * (x - 0.5) ** 4 - 1.35 * (x - 0.3) ** 2 - 0.55 * x + 2.8


def gradient(x: float, eps: float = 1e-6) -> float:
    """Merkezi sonlu farklar ile sayısal türev dJ/dx."""
    return float((objective(x + eps) - objective(x - eps)) / (2.0 * eps))


@dataclass
class RunResult:
    name: str
    xs: List[float]
    costs: List[float]
    uphill_accepted: int
    max_barrier_cost: float

    @property
    def final_x(self) -> float:
        return self.xs[-1]

    @property
    def final_cost(self) -> float:
        return self.costs[-1]

    @property
    def best_x(self) -> float:
        idx = int(np.argmin(self.costs))
        return self.xs[idx]

    @property
    def best_cost(self) -> float:
        return float(min(self.costs))


def run_gradient_descent(x0: float, lr: float = 0.04, steps: int = 400) -> RunResult:
    """Yalnızca anlık inişe izin veren açgözlü gradyan inişi."""
    x = float(x0)
    xs = [x]
    costs = [float(objective(x))]

    for _ in range(steps):
        x = x - lr * gradient(x)
        x = float(np.clip(x, -4.0, 4.5))
        xs.append(x)
        costs.append(float(objective(x)))

    return RunResult(
        name="Gradyan İnişi (Miyopik)",
        xs=xs,
        costs=costs,
        uphill_accepted=0,
        max_barrier_cost=max(costs),
    )


def run_simulated_annealing(
    x0: float,
    steps: int = 600,
    t_start: float = 2.8,
    t_end: float = 0.01,
    step_scale: float = 0.65,
    seed: int = 42,
) -> RunResult:
    """Geçici maliyet artışlarına (ΔE > 0) izin veren benzetimli tavlama."""
    rng = np.random.default_rng(seed)
    x = float(x0)
    cost = float(objective(x))

    xs = [x]
    costs = [cost]
    uphill_accepted = 0

    for i in range(steps):
        # Üstel soğuma takvimi
        ratio = i / max(1, steps - 1)
        temp = t_start * ((t_end / t_start) ** ratio)

        candidate = float(np.clip(x + rng.normal(0.0, step_scale), -4.0, 4.5))
        candidate_cost = float(objective(candidate))
        delta_e = candidate_cost - cost

        if delta_e <= 0.0 or rng.random() < math.exp(-delta_e / temp):
            if delta_e > 0.0:
                uphill_accepted += 1
            x = candidate
            cost = candidate_cost

        xs.append(x)
        costs.append(cost)

    return RunResult(
        name="Benzetimli Tavlama (Küresel)",
        xs=xs,
        costs=costs,
        uphill_accepted=uphill_accepted,
        max_barrier_cost=max(costs),
    )


def find_true_extrema() -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """Sığ lokal minimum ve derin küresel minimumu yüksek çözünürlükle bulur."""
    grid = np.linspace(-4.0, 4.5, 20000)
    vals = objective(grid)
    global_idx = int(np.argmin(vals))

    left_mask = grid < 0.0
    left_grid = grid[left_mask]
    left_vals = vals[left_mask]
    local_idx = int(np.argmin(left_vals))

    return (
        (float(left_grid[local_idx]), float(left_vals[local_idx])),
        (float(grid[global_idx]), float(vals[global_idx])),
    )


def print_summary(
    x0: float,
    gd: RunResult,
    sa: RunResult,
    local_min: Tuple[float, float],
    global_min: Tuple[float, float],
) -> None:
    print("=" * 72)
    print("LEYSE Fİ'L-İMKÂN — LOKAL MİNİMUM vs. KÜRESEL OPTİMUM SİMÜLASYONU")
    print("=" * 72)
    print(f"Başlangıç noktası          : x0 = {x0:+.3f}, J(x0) = {objective(x0):+.3f}")
    print(
        f"Referans Lokal Minimum     : x  = {local_min[0]:+.3f}, "
        f"J(x)  = {local_min[1]:+.3f} (Sığ konfor çukuru)"
    )
    print(
        f"Referans Küresel Optimum   : x  = {global_min[0]:+.3f}, "
        f"J(x)  = {global_min[1]:+.3f} (Derin hikmet/hedef)"
    )
    print("-" * 72)
    for res in (gd, sa):
        print(f"[{res.name}]")
        print(f"  Bitiş konumu             : x  = {res.final_x:+.3f}")
        print(f"  Bitiş maliyeti J(x)      : {res.final_cost:+.3f}")
        print(f"  Ulaşılan en iyi maliyet  : {res.best_cost:+.3f} (x = {res.best_x:+.3f})")
        print(f"  Kabul edilen ΔE > 0 adım : {res.uphill_accepted} (geçici kayıp / sarsıntı)")
        print(f"  Aşılan en yüksek maliyet : {res.max_barrier_cost:+.3f}")
    print("-" * 72)
    improvement = gd.best_cost - sa.best_cost
    print(f"Küresel kazanç farkı       : {improvement:+.3f} (daha düşük maliyet daha iyidir)")
    print(
        "Yorum: Benzetimli tavlama, geçici maliyet artışlarını (ΔE > 0) kabul\n"
        "ederek aradaki enerji bariyerini aşmış ve sığ lokal tuzaktan kurtulmuştur."
    )
    print("=" * 72)


def plot_results(
    gd: RunResult,
    sa: RunResult,
    local_min: Tuple[float, float],
    global_min: Tuple[float, float],
    save_path: str | None,
) -> None:
    import matplotlib

    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt

    grid = np.linspace(-3.8, 4.3, 800)
    vals = objective(grid)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    # Sol grafik: Maliyet yüzeyi ve son konumlar
    ax1.plot(grid, vals, color="#1f2937", linewidth=2.2, label="Maliyet Yüzeyi J(x)")
    ax1.scatter(
        [local_min[0]], [local_min[1]], color="#d97706", s=90, zorder=5, label="Lokal Minimum"
    )
    ax1.scatter(
        [global_min[0]], [global_min[1]], color="#059669", s=110, zorder=5, label="Küresel Optimum"
    )
    ax1.scatter(
        [gd.final_x], [gd.final_cost], color="#dc2626", marker="x", s=120, linewidths=2.5,
        zorder=6, label="Gradyan İnişi Bitiş",
    )
    ax1.scatter(
        [sa.best_x], [sa.best_cost], color="#2563eb", marker="*", s=160,
        zorder=6, label="Simulated Annealing En İyi",
    )
    ax1.set_title("Lokal Minimum Tuzağı ve Küresel Optimum")
    ax1.set_xlabel("Durum (x)")
    ax1.set_ylabel("Maliyet J(x)")
    ax1.grid(alpha=0.3)
    ax1.legend(fontsize=8.5)

    # Sağ grafik: Zaman içinde maliyet değişimi
    ax2.plot(gd.costs, color="#dc2626", linewidth=2.0, label="Gradyan İnişi (Miyopik)")
    ax2.plot(sa.costs, color="#2563eb", linewidth=1.3, alpha=0.85, label="Simulated Annealing")
    ax2.axhline(global_min[1], color="#059669", linestyle="--", linewidth=1.2, label="Küresel Optimum")
    ax2.set_title("Adımlara Göre Maliyet Evrimi")
    ax2.set_xlabel("Adım (t)")
    ax2.set_ylabel("Maliyet J(x_t)")
    ax2.grid(alpha=0.3)
    ax2.legend(fontsize=8.5)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lokal minimum vs. küresel optimum simülasyonu (Simulated Annealing)."
    )
    parser.add_argument("--x0", type=float, default=-2.8, help="Başlangıç noktası (varsayılan: -2.8)")
    parser.add_argument("--steps", type=int, default=600, help="SA adım sayısı (varsayılan: 600)")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu (varsayılan: 42)")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Grafiği PNG olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    local_min, global_min = find_true_extrema()
    gd = run_gradient_descent(x0=args.x0, steps=args.steps)
    sa = run_simulated_annealing(x0=args.x0, steps=args.steps, seed=args.seed)

    print_summary(args.x0, gd, sa, local_min, global_min)

    if args.save or not args.no_plot:
        plot_results(gd, sa, local_min, global_min, args.save)


if __name__ == "__main__":
    main()
