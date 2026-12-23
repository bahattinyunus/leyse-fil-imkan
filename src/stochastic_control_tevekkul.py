"""
Stokastik Optimal Kontrol: Esbaba Tevessül (u_t) vs. Kontrol Dışı Alan (w_t)
=============================================================================
Bu betik, ayrık zamanlı gürültülü bir durum-uzay sisteminde dört farklı
karar politikasını karşılaştırır:

    x_{t+1} = a * x_t + b * u_t + w_t     (w_t ~ N(0, sigma_w^2): kontrol dışı şok)
    y_t     = x_t + v_t                   (v_t ~ N(0, sigma_v^2): gözlem gürültüsü)

Dört Politika:
  1. Pasif Kadercilik (u_t = 0):
     Esbaba tevessül ihmal edilir; durum sapması (state cost) hızla büyür.
  2. Aşırı Kontrolcülük / Panik (Yüksek kazançlı ham geri bildirim):
     Gürültülü gözleme (y_t) aşırı tepki verir; kontrol enerjisi ve salınım
     maliyeti (tükenmişlik / kaygı) patlar.
  3. Esbaba Tevessül + Tevekkül (Kalman Filtresi + Ayrık LQR):
     Kalman filtresi gözlem gürültüsünü (v_t) süzerek gerçek durumu kestirir
     (x_hat_t); LQR optimal kazancı (u_t = -K * x_hat_t) ise ölçülü ve disiplinli
     bir çaba uygular.
  4. Küllî Gözlemci (Oracle — Teorik Alt Sınır):
     Gerçek durumu (x_t) gürültüsüz bilir ve optimal LQR kontrolünü uygular.

Kullanım:
    python src/stochastic_control_tevekkul.py
    python src/stochastic_control_tevekkul.py --no-plot
    python src/stochastic_control_tevekkul.py --trials 1000 --save assets/charts/stochastic_control.png
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


@dataclass
class ControlConfig:
    horizon: int = 40
    a: float = 1.03              # Hafif kararsız dinamik (ihmal edilirse sorun büyür)
    b: float = 0.85              # Kontrol girdisi etkinliği (esbaba tevessül)
    q_state: float = 2.0         # Durum sapma maliyeti ağırlığı
    r_control: float = 1.2       # Çaba / kontrol / stres maliyeti ağırlığı
    sigma_w: float = 0.90        # Süreç gürültüsü (kontrol dışı harici şoklar w_t)
    sigma_v: float = 1.35        # Gözlem gürültüsü (algı bulanıklığı v_t)
    x0: float = 2.5              # Başlangıç sapması
    overcontrol_gain: float = 1.35  # Ham gözleme aşırı tepki kazancı


POLICY_LABELS: Dict[str, str] = {
    "passive": "1. Pasif Kadercilik (u=0)",
    "overcontrol": "2. Aşırı Kontrol (Panik)",
    "tevekkul_lqr": "3. Tevessül+Tevekkül (Kalman-LQR)",
    "oracle": "4. Küllî Gözlemci (Oracle)",
}


def compute_lqr_gain(a: float, b: float, q: float, r: float, tol: float = 1e-10, max_iter: int = 500) -> float:
    """Skaler ayrık zamanlı cebirsel Riccati denklemi (DARE) ile optimal LQR kazancı K."""
    p = q
    for _ in range(max_iter):
        denom = r + (b * b) * p
        p_next = q + (a * a) * p - ((a * b * p) ** 2) / denom
        if abs(p_next - p) < tol:
            p = p_next
            break
        p = p_next
    k = (a * b * p) / (r + (b * b) * p)
    return float(k)


def compute_kalman_gain(a: float, sigma_w: float, sigma_v: float, tol: float = 1e-10, max_iter: int = 500) -> float:
    """Kararlı durum (steady-state) skaler Kalman kazancı L."""
    q_cov = sigma_w ** 2
    r_cov = sigma_v ** 2
    p = q_cov
    for _ in range(max_iter):
        p_pred = (a * a) * p + q_cov
        gain = p_pred / (p_pred + r_cov)
        p_next = (1.0 - gain) * p_pred
        if abs(p_next - p) < tol:
            p = p_next
            break
        p = p_next
    p_pred = (a * a) * p + q_cov
    return float(p_pred / (p_pred + r_cov))


@dataclass
class PolicyStats:
    name: str
    mean_total_cost: float
    std_total_cost: float
    mean_state_cost: float
    mean_control_cost: float
    mean_abs_state_end: float


@dataclass
class ControlSummary:
    cfg: ControlConfig
    trials: int
    lqr_gain: float
    kalman_gain: float
    stats: Dict[str, PolicyStats]
    sample_trajectories: Dict[str, Dict[str, List[float]]]


def simulate_control_policies(
    cfg: ControlConfig | None = None,
    trials: int = 800,
    seed: int = 42,
) -> ControlSummary:
    """Aynı dışsal şok dizisi (w_t, v_t) altında 4 politikayı Monte Carlo olarak kıyaslar."""
    if cfg is None:
        cfg = ControlConfig()

    rng = np.random.default_rng(seed)
    k_lqr = compute_lqr_gain(cfg.a, cfg.b, cfg.q_state, cfg.r_control)
    l_kalman = compute_kalman_gain(cfg.a, cfg.sigma_w, cfg.sigma_v)

    w_all = rng.normal(0.0, cfg.sigma_w, size=(trials, cfg.horizon))
    v_all = rng.normal(0.0, cfg.sigma_v, size=(trials, cfg.horizon))

    policies = ("passive", "overcontrol", "tevekkul_lqr", "oracle")
    state_costs: Dict[str, np.ndarray] = {p: np.zeros(trials) for p in policies}
    ctrl_costs: Dict[str, np.ndarray] = {p: np.zeros(trials) for p in policies}
    end_abs_x: Dict[str, np.ndarray] = {p: np.zeros(trials) for p in policies}
    sample_trajectories: Dict[str, Dict[str, List[float]]] = {}

    for p in policies:
        xs = np.full(trials, cfg.x0, dtype=float)
        x_hat = np.zeros(trials, dtype=float)
        traj_x = [float(xs[0])]
        traj_u: List[float] = []

        for t in range(cfg.horizon):
            y = xs + v_all[:, t]
            if p == "passive":
                u = np.zeros(trials)
            elif p == "overcontrol":
                u = -cfg.overcontrol_gain * y
                u = np.clip(u, -8.0, 8.0)
            elif p == "tevekkul_lqr":
                # Güncelleme adımı (measurement update)
                x_hat = x_hat + l_kalman * (y - x_hat)
                u = -k_lqr * x_hat
                # Öngörü adımı (prediction step)
                x_hat = cfg.a * x_hat + cfg.b * u
            else:  # oracle
                u = -k_lqr * xs

            state_costs[p] += cfg.q_state * (xs ** 2)
            ctrl_costs[p] += cfg.r_control * (u ** 2)

            xs = cfg.a * xs + cfg.b * u + w_all[:, t]
            xs = np.clip(xs, -25.0, 25.0)
            traj_x.append(float(xs[0]))
            traj_u.append(float(u[0]))

        end_abs_x[p] = np.abs(xs)
        sample_trajectories[p] = {"x": traj_x, "u": traj_u}

    stats: Dict[str, PolicyStats] = {}
    for p in policies:
        tot = state_costs[p] + ctrl_costs[p]
        stats[p] = PolicyStats(
            name=POLICY_LABELS[p],
            mean_total_cost=float(np.mean(tot)),
            std_total_cost=float(np.std(tot)),
            mean_state_cost=float(np.mean(state_costs[p])),
            mean_control_cost=float(np.mean(ctrl_costs[p])),
            mean_abs_state_end=float(np.mean(end_abs_x[p])),
        )

    return ControlSummary(
        cfg=cfg,
        trials=trials,
        lqr_gain=k_lqr,
        kalman_gain=l_kalman,
        stats=stats,
        sample_trajectories=sample_trajectories,
    )


def print_summary(summary: ControlSummary) -> None:
    print("=" * 82)
    print("LEYSE Fİ'L-İMKÂN — STOKASTİK OPTİMAL KONTROL (KALMAN-LQR: u_t vs. w_t)")
    print("=" * 82)
    print(f"Monte Carlo deneme sayısı : {summary.trials} (ufuk T={summary.cfg.horizon})")
    print(f"Optimal LQR kazancı (K)   : {summary.lqr_gain:.4f} | Kalman kazancı (L): {summary.kalman_gain:.4f}")
    print(f"Gürültü parametreleri     : σ_w={summary.cfg.sigma_w:.2f} (dış şok), σ_v={summary.cfg.sigma_v:.2f} (gözlem)")
    print("-" * 82)
    print(f"{'Politika':<35} | {'Top. Mal.':>10} | {'Durum Mal.':>10} | {'Çaba Mal.':>10} | {'|x_T|':>7}")
    print("-" * 82)
    for key in ("passive", "overcontrol", "tevekkul_lqr", "oracle"):
        s = summary.stats[key]
        print(
            f"{s.name:<35} | {s.mean_total_cost:>10.1f} | {s.mean_state_cost:>10.1f} | "
            f"{s.mean_control_cost:>10.1f} | {s.mean_abs_state_end:>7.2f}"
        )
    print("-" * 82)
    lqr_cost = summary.stats["tevekkul_lqr"].mean_total_cost
    pas_cost = summary.stats["passive"].mean_total_cost
    ovr_cost = summary.stats["overcontrol"].mean_total_cost
    print(
        f"Yorum: Kalman-LQR (tevessül + tevekkül), pasif kaderciliğe göre "
        f"%{(1 - lqr_cost / pas_cost) * 100:.1f},\n"
        f"aşırı kontrolcülüğe göre %{(1 - lqr_cost / ovr_cost) * 100:.1f} daha düşük toplam maliyet üretir."
    )
    print("=" * 82)


def export_csv(summary: ControlSummary, path: str | Path) -> None:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "policy_key", "policy_name", "trials", "horizon", "sigma_w", "sigma_v",
        "lqr_gain", "kalman_gain", "mean_total_cost", "std_total_cost",
        "mean_state_cost", "mean_control_cost", "mean_abs_state_end",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for key, s in summary.stats.items():
            writer.writerow(
                {
                    "policy_key": key,
                    "policy_name": s.name,
                    "trials": summary.trials,
                    "horizon": summary.cfg.horizon,
                    "sigma_w": summary.cfg.sigma_w,
                    "sigma_v": summary.cfg.sigma_v,
                    "lqr_gain": round(summary.lqr_gain, 6),
                    "kalman_gain": round(summary.kalman_gain, 6),
                    "mean_total_cost": round(s.mean_total_cost, 3),
                    "std_total_cost": round(s.std_total_cost, 3),
                    "mean_state_cost": round(s.mean_state_cost, 3),
                    "mean_control_cost": round(s.mean_control_cost, 3),
                    "mean_abs_state_end": round(s.mean_abs_state_end, 3),
                }
            )


def plot_results(summary: ControlSummary, save_path: str | None) -> None:
    import matplotlib

    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt

    colors = {
        "passive": "#b45309",
        "overcontrol": "#dc2626",
        "tevekkul_lqr": "#059669",
        "oracle": "#1e3a8a",
    }
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.2, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # Sol panel: Örnek durum yörüngeleri x_t
    t_axis = np.arange(summary.cfg.horizon + 1)
    for key in ("passive", "overcontrol", "tevekkul_lqr", "oracle"):
        style = "--" if key == "oracle" else "-"
        lw = 2.2 if key == "tevekkul_lqr" else 1.5
        alpha = 0.95 if key in ("tevekkul_lqr", "oracle") else 0.78
        ax1.plot(
            t_axis,
            summary.sample_trajectories[key]["x"],
            linestyle=style,
            linewidth=lw,
            alpha=alpha,
            color=colors[key],
            label=POLICY_LABELS[key],
        )
    ax1.axhline(0.0, color="#64748b", linestyle=":", linewidth=1.1)
    ax1.set_title("Örnek Durum Yörüngesi x_t (Aynı Dış Şok Dizisi)", fontweight="bold", pad=10)
    ax1.set_xlabel("Zaman Adımı (t)")
    ax1.set_ylabel("Sistem Sapması (x_t)")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8.2, loc="best")

    # Sağ panel: Yığılmış ortalama maliyet kırılımı (Durum + Çaba)
    keys = ["passive", "overcontrol", "tevekkul_lqr", "oracle"]
    short_labels = ["Pasif\nKadercilik", "Aşırı\nKontrol", "Tevekkül\n(Kalman-LQR)", "Oracle\n(Tam Bilgi)"]
    state_vals = [summary.stats[k].mean_state_cost for k in keys]
    ctrl_vals = [summary.stats[k].mean_control_cost for k in keys]
    x_pos = np.arange(len(keys))

    max_tot = max(sv + cv for sv, cv in zip(state_vals, ctrl_vals))
    ax2.bar(x_pos, state_vals, color="#334155", width=0.58, label="Durum Sapma Maliyeti (Q x²)")
    ax2.bar(x_pos, ctrl_vals, bottom=state_vals, color="#d97706", width=0.58, label="Çaba / Tükenmişlik Maliyeti (R u²)")
    for i, (sv, cv) in enumerate(zip(state_vals, ctrl_vals)):
        tot = sv + cv
        ax2.text(i, tot + max_tot * 0.025, f"{tot:.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax2.set_ylim(0.0, max_tot * 1.15)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(short_labels, fontsize=8.8)
    ax2.set_ylabel("Ortalama Toplam Maliyet")
    ax2.set_title("Politikalara Göre Maliyet Kırılımı (Monte Carlo)", fontweight="bold", pad=12)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8.2, loc="upper right")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stokastik optimal kontrol (Kalman-LQR) simülasyonu.")
    parser.add_argument("--trials", type=int, default=800, help="Monte Carlo deneme sayısı")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Grafiği PNG olarak kaydet")
    parser.add_argument("--export-csv", type=str, default=None, help="Sonuç özetini CSV olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = simulate_control_policies(trials=args.trials, seed=args.seed)
    print_summary(summary)
    if args.export_csv:
        export_csv(summary, args.export_csv)
    if args.save or not args.no_plot:
        plot_results(summary, args.save)


if __name__ == "__main__":
    main()
