"""
Nedensellik Ağları (DAG) ve Karşı-Olgusal Müdahale Simülasyonu
==============================================================
Bu betik, yönlü çevrimsiz bir nedensellik grafında (Directed Acyclic Graph)
t1 anında "engel / gecikme" gibi algılanan lokal bir kırılmanın (ΔU_lokal < 0),
ilerleyen adımlardaki zincirleme felaketleri engelleyerek toplam uzun vadeli
faydayı (ΔU_küresel > 0) nasıl koruduğunu karşı-olgusal (counterfactual) olarak
modeller.

Örnek Senaryo (Bakara 2/216 Analojisi):
  - Düğüm A (t0): Başlangıç planı / yola çıkış
  - Düğüm B (t1): Beklenmedik gecikme / engel (lokal maliyet: -18)
  - Düğüm C (t2): Gecikme nedeniyle kaçırılan gizli tehlike / darboğaz (+65 koruma)
  - Düğüm D (t3): Bekleme sürecinde kurulan alternatif bağlantı (+28 fırsat)
  - Düğüm E (t4): Kısa vadeli moral/ritim kaybı (-10)
  - Düğüm F (t5): Uzun vadeli nihai sonuç (küresel fayda)

Kullanım:
    python src/causal_dag_intervention.py
    python src/causal_dag_intervention.py --no-plot
    python src/causal_dag_intervention.py --trials 2000 --save assets/charts/causal_dag.png
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import numpy as np


@dataclass
class DagSummary:
    trials: int
    local_diff_mean: float
    global_no_delay_mean: float
    global_with_delay_mean: float
    global_diff_mean: float
    net_beneficial_rate: float
    no_delay_scores: np.ndarray
    with_delay_scores: np.ndarray
    node_means_with_delay: Dict[str, float]
    node_means_no_delay: Dict[str, float]


def simulate_counterfactuals(trials: int = 2000, seed: int = 42) -> DagSummary:
    """Aynı dışsal stokastik gürültü altında iki karşı-olgusal dünyayı koşar."""
    rng = np.random.default_rng(seed)

    # Ortak dışsal dünya faktörleri (aynı rastgelelik tohumu ile adil karşılaştırma)
    latent_hazard = rng.binomial(1, 0.72, size=trials).astype(float)  # Gizli riskin varlığı
    hazard_severity = rng.normal(72.0, 14.0, size=trials)
    alt_opportunity = rng.binomial(1, 0.65, size=trials).astype(float)
    alt_value = rng.normal(34.0, 9.0, size=trials)
    delay_friction = rng.normal(-18.0, 4.0, size=trials)
    morale_dip = rng.normal(-9.0, 3.0, size=trials)
    baseline_noise = rng.normal(40.0, 8.0, size=trials)

    # Dünya 1: Müdahale / Gecikme YOK (Plan tıkır tıkır işledi sanılır)
    a_0 = baseline_noise
    b_0 = np.zeros(trials)
    c_0 = -latent_hazard * hazard_severity  # Gizli tehlikeye doğrudan maruz kalma
    d_0 = np.zeros(trials)                  # Alternatif fırsatla hiç karşılaşılmaz
    e_0 = np.zeros(trials)
    f_0 = a_0 + b_0 + c_0 + d_0 + e_0

    # Dünya 2: t1 Anında Beklenmedik Gecikme / Engel VAR
    a_1 = baseline_noise
    b_1 = delay_friction                    # Lokal maliyet (anlık şer algısı)
    # Gecikme, gizli tehlikenin %85 oranında savuşturulmasını sağlar
    c_1 = -latent_hazard * hazard_severity * 0.15
    d_1 = alt_opportunity * alt_value       # Alternatif güzergâh/fırsat kazancı
    e_1 = morale_dip                        # Geçici yorgunluk / yeniden planlama maliyeti
    f_1 = a_1 + b_1 + c_1 + d_1 + e_1

    diff_global = f_1 - f_0
    return DagSummary(
        trials=trials,
        local_diff_mean=float(np.mean(b_1 - b_0)),
        global_no_delay_mean=float(np.mean(f_0)),
        global_with_delay_mean=float(np.mean(f_1)),
        global_diff_mean=float(np.mean(diff_global)),
        net_beneficial_rate=float(np.mean(diff_global > 0.0) * 100.0),
        no_delay_scores=f_0,
        with_delay_scores=f_1,
        node_means_no_delay={
            "A": float(np.mean(a_0)),
            "B": float(np.mean(b_0)),
            "C": float(np.mean(c_0)),
            "D": float(np.mean(d_0)),
            "E": float(np.mean(e_0)),
            "F": float(np.mean(f_0)),
        },
        node_means_with_delay={
            "A": float(np.mean(a_1)),
            "B": float(np.mean(b_1)),
            "C": float(np.mean(c_1)),
            "D": float(np.mean(d_1)),
            "E": float(np.mean(e_1)),
            "F": float(np.mean(f_1)),
        },
    )


def print_summary(s: DagSummary) -> None:
    print("=" * 78)
    print("LEYSE Fİ'L-İMKÂN — NEDENSELLİK AĞI (DAG) VE KARŞI-OLGUSAL SİMÜLASYON")
    print("=" * 78)
    print(f"Karşı-olgusal deneme sayısı         : {s.trials}")
    print(f"Lokal etki (t1 gecikme maliyeti)    : {s.local_diff_mean:+.2f} (ilk bakışta kayıp)")
    print("-" * 78)
    print(f"Gecikmesiz dünya ort. nihai sonuç   : {s.global_no_delay_mean:+.2f}")
    print(f"Gecikmeli dünya ort. nihai sonuç    : {s.global_with_delay_mean:+.2f}")
    print(f"Net küresel fark (ΔU_küresel)       : {s.global_diff_mean:+.2f}")
    print(f"Gecikmenin hayırlı çıktığı oran     : %{s.net_beneficial_rate:.1f}")
    print("-" * 78)
    print(
        "Yorum: t1 anında yalnızca B düğümüne bakan dar gözlemci net bir kayıp görür.\n"
        "Ancak tüm DAG üzerinden karşı-olgusal toplam alındığında, bu engelin gizli\n"
        "riski (C) savuşturup yeni fırsat (D) açtığı ve net faydayı artırdığı görülür."
    )
    print("=" * 78)


def plot_results(s: DagSummary, save_path: str | None) -> None:
    import matplotlib

    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # Sol panel: Nedensellik Grafı (DAG) diyagramı
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 6)
    ax1.axis("off")
    ax1.set_title("Nedensellik Grafı: Lokal Engel vs. Küresel Etki (Δ)", fontweight="bold", pad=10)

    nodes = {
        "A": (1.1, 3.0, "A (t0)\nBaşlangıç", "#1e3a8a", "#eff6ff"),
        "B": (3.4, 3.0, f"B (t1)\nGecikme\nΔ={s.node_means_with_delay['B']:+.1f}", "#b45309", "#fef3c7"),
        "C": (6.2, 4.7, f"C (t2)\nRiskten Korunma\nΔ={s.node_means_with_delay['C'] - s.node_means_no_delay['C']:+.1f}", "#047857", "#d1fae5"),
        "D": (6.2, 3.0, f"D (t3)\nYeni Fırsat\nΔ={s.node_means_with_delay['D']:+.1f}", "#047857", "#d1fae5"),
        "E": (6.2, 1.3, f"E (t4)\nRitim Kaybı\nΔ={s.node_means_with_delay['E']:+.1f}", "#b91c1c", "#fee2e2"),
        "F": (8.9, 3.0, f"F (t5)\nNihai Sonuç\nΔ={s.global_diff_mean:+.1f}", "#065f46", "#a7f3d0"),
    }

    edges = [
        ("A", "B", "#475569"),
        ("B", "C", "#059669"),
        ("B", "D", "#059669"),
        ("B", "E", "#dc2626"),
        ("C", "F", "#059669"),
        ("D", "F", "#059669"),
        ("E", "F", "#dc2626"),
    ]

    for src, dst, color in edges:
        x1, y1 = nodes[src][0], nodes[src][1]
        x2, y2 = nodes[dst][0], nodes[dst][1]
        arrow = FancyArrowPatch(
            (x1 + 0.85, y1),
            (x2 - 0.85, y2),
            arrowstyle="-|>,head_length=6,head_width=3.5",
            linewidth=1.8,
            color=color,
            connectionstyle="arc3,rad=0.0",
            zorder=2,
        )
        ax1.add_patch(arrow)

    for _, (cx, cy, text, edge_col, face_col) in nodes.items():
        box = FancyBboxPatch(
            (cx - 0.9, cy - 0.58),
            1.8,
            1.16,
            boxstyle="round,pad=0.08,rounding_size=0.18",
            linewidth=1.8,
            edgecolor=edge_col,
            facecolor=face_col,
            zorder=3,
        )
        ax1.add_patch(box)
        ax1.text(cx, cy, text, ha="center", va="center", fontsize=8.3, fontweight="semibold", color="#0f172a", zorder=4)

    # Sağ panel: Karşı-olgusal nihai fayda dağılımları
    ax2.hist(
        s.no_delay_scores,
        bins=36,
        alpha=0.55,
        color="#dc2626",
        label=f"Gecikmesiz (Ort: {s.global_no_delay_mean:+.1f})",
    )
    ax2.hist(
        s.with_delay_scores,
        bins=36,
        alpha=0.60,
        color="#059669",
        label=f"Gecikmeli (Ort: {s.global_with_delay_mean:+.1f})",
    )
    ax2.axvline(s.global_no_delay_mean, color="#991b1b", linestyle="--", linewidth=1.6)
    ax2.axvline(s.global_with_delay_mean, color="#065f46", linestyle="--", linewidth=1.6)
    ax2.set_title("Nihai Fayda Dağılımı (Karşı-Olgusal)", fontweight="bold", pad=10)
    ax2.set_xlabel("Toplam Uzun Vadeli Fayda (F)")
    ax2.set_ylabel("Frekans")
    ax2.grid(alpha=0.25)
    ax2.legend(fontsize=8.2)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="DAG nedensellik ağı ve karşı-olgusal müdahale simülasyonu."
    )
    parser.add_argument("--trials", type=int, default=2000, help="Deneme sayısı (varsayılan: 2000)")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu (varsayılan: 42)")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Grafiği PNG olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = simulate_counterfactuals(trials=args.trials, seed=args.seed)
    print_summary(summary)
    if args.save or not args.no_plot:
        plot_results(summary, args.save)


if __name__ == "__main__":
    main()
