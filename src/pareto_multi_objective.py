"""
Çok Amaçlı Pareto Optimalitesi (Mümkün Dünyalar Uzayı Simülasyonu)
==================================================================
Bu betik, İmam Gazâlî'nin "Leyse fi'l-imkân ebda' mimmâ kân" ilkesini ve
Leibniz'in "mümkün dünyaların en iyisi" kavramını çok amaçlı optimizasyon
(Multi-Objective Optimization — MOO) perspektifiyle modeller.

İnsan zihni genellikle evreni tek bir amacı (anlık konfor / risksizlik)
maksimize eden bir sistem sanır. Oysa tutarlı bir kozmos, birbiriyle
gerilimli dört temel boyutu aynı anda dengeler:

    - f1: Nedensellik ve Yasa Kararlılığı (Sünnetullah)
    - f2: Özgür İrade Alanı (İhtiyar)
    - f3: Ahlaki Tekâmül ve İmtihan Derinliği (Erdem)
    - f4: Küllî Adalet, Merhamet ve Denge (Hikmet)

Kullanım:
    python src/pareto_multi_objective.py
    python src/pareto_multi_objective.py --no-plot
    python src/pareto_multi_objective.py --samples 4000 --save assets/charts/pareto_frontier.png
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np


OBJECTIVE_NAMES = (
    "Nedensellik (f1)",
    "Özgür İrade (f2)",
    "Ahlaki Tekâmül (f3)",
    "Küllî Denge (f4)",
)


@dataclass
class WorldEvaluation:
    """Örneklenen mümkün dünyalar ve bunların 4 boyutlu amaç skorları."""

    params: np.ndarray          # (N, 3): [yasa_katılığı, irade_serbestliği, müdahale_sıklığı]
    objectives: np.ndarray      # (N, 4): [f1, f2, f3, f4] ∈ [0, 1]
    comfort: np.ndarray         # (N,): Anlık konfor / risksizlik skoru ∈ [0, 1]
    pareto_mask: np.ndarray     # (N,): True ise Pareto optimal
    balanced_idx: int           # Ağırlıklı hikmet fonksiyonunu maksimize eden dünya
    comfort_idx: int            # Yalnızca anlık konforu maksimize eden miyopik dünya
    determinism_idx: int        # Yalnızca katı determinizmi maksimize eden dünya


def evaluate_possible_worlds(
    params: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    """Parametre vektörlerinden 4 amaç skorunu ve anlık konforu hesaplar.

    Parametreler (her biri [0, 1]):
      - law_rigidity (p0): Fiziksel yasaların sabitlik ve öngörülebilirlik düzeyi.
      - agency_freedom (p1): Faillerin kendi kararlarını verebilme genişliği.
      - intervention (p2): Risk/acı oluşmadan önce anlık harici müdahale sıklığı.

    Gerçekçi ödünleşimler (trade-offs):
      - Çok yüksek anlık müdahale (p2) anlık konforu artırır, fakat yasa
        öngörülebilirliğini (f1) ve ahlaki imtihan/sorumluluk derinliğini (f3) zayıflatır.
      - Özgür irade (p1) olmadan gerçek ahlaki erdem (f3) üretilemez; ancak aşırı
        kısıtsız irade, yasa ve denge olmadan kaosa yol açar.
    """
    law = params[:, 0]
    freedom = params[:, 1]
    intervention = params[:, 2]

    # f1: Nedensellik kararlılığı (yasaların keyfi askıya alınmaması gerekir)
    f1 = np.clip(0.88 * law + 0.12 * (1.0 - intervention) - 0.55 * (intervention ** 1.6), 0.0, 1.0)

    # f2: Özgür irade alanı (sürekli müdahale fiili seçimi anlamsızlaştırır)
    f2 = np.clip(freedom * (1.0 - 0.72 * (intervention ** 1.4)), 0.0, 1.0)

    # f3: Ahlaki tekâmül (hem özgür irade hem de tutarlı sonuçlar/risk gerektirir)
    effective_freedom = freedom * (1.0 - 0.65 * intervention)
    consequence_clarity = law * (1.0 - 0.55 * intervention)
    challenge_balance = 1.0 - np.abs((1.0 - intervention) - 0.72) * 0.65
    f3 = np.clip(
        1.15 * np.sqrt(np.maximum(effective_freedom * consequence_clarity, 0.0)) * challenge_balance,
        0.0,
        1.0,
    )

    # f4: Küllî adalet ve merhamet dengesi (ölçülü lütuf + adil nedensellik + aşırı kaos olmaması)
    mercy_peak = np.exp(-((intervention - 0.24) ** 2) / (2.0 * 0.22 ** 2))
    order_term = 0.5 * law + 0.5 * (1.0 - 0.45 * np.maximum(freedom - law, 0.0))
    f4 = np.clip(0.48 * mercy_peak + 0.34 * order_term + 0.18 * (1.0 - 0.6 * (freedom ** 2) * (1.0 - intervention)), 0.0, 1.0)

    # Anlık konfor (miyopik tekil amaç): Yüksek müdahale + düşük özgür risk
    comfort = np.clip(0.62 * intervention + 0.25 * (1.0 - freedom) + 0.13 * (1.0 - np.abs(law - 0.5)), 0.0, 1.0)

    objectives = np.column_stack([f1, f2, f3, f4])
    return objectives, comfort


def compute_pareto_mask(objectives: np.ndarray) -> np.ndarray:
    """Maksimizasyon problemi için baskılanmayan (Pareto optimal) noktaları bulur.

    Bir nokta i, hiçbir başka nokta j tarafından tüm boyutlarda >= ve en az bir
    boyutta > olacak şekilde geçilmiyorsa Pareto optimaldir.
    """
    n = objectives.shape[0]
    is_efficient = np.ones(n, dtype=bool)
    for i in range(n):
        if not is_efficient[i]:
            continue
        # i'den her boyutta küçük veya eşit olanları (kendisi hariç) ele
        dominated = np.all(objectives[is_efficient] <= objectives[i], axis=1) & np.any(
            objectives[is_efficient] < objectives[i], axis=1
        )
        # Eğer i'yi kesin olarak baskılayan bir nokta varsa i'yi ele
        dominators = np.all(objectives[is_efficient] >= objectives[i], axis=1) & np.any(
            objectives[is_efficient] > objectives[i], axis=1
        )
        active_indices = np.flatnonzero(is_efficient)
        if np.any(dominators):
            is_efficient[i] = False
        else:
            is_efficient[active_indices[dominated]] = False
            is_efficient[i] = True
    return is_efficient


def run_simulation(samples: int = 3500, seed: int = 42) -> WorldEvaluation:
    """Mümkün dünyalar uzayını örnekler ve Pareto sınırını hesaplar."""
    rng = np.random.default_rng(seed)
    params = rng.uniform(0.0, 1.0, size=(samples, 3))
    objectives, comfort = evaluate_possible_worlds(params)
    pareto_mask = compute_pareto_mask(objectives)

    # Dengeli hikmet ağırlık vektörü (tüm boyutlarda yüksek ahenk + geometrik ceza)
    weights = np.array([0.25, 0.25, 0.25, 0.25])
    weighted_sum = objectives @ weights
    harmony_bonus = np.prod(np.maximum(objectives, 1e-6), axis=1) ** 0.25
    hikmet_score = 0.55 * weighted_sum + 0.45 * harmony_bonus

    balanced_idx = int(np.argmax(hikmet_score))
    comfort_idx = int(np.argmax(comfort))
    determinism_idx = int(np.argmax(objectives[:, 0] - 0.5 * objectives[:, 1]))

    return WorldEvaluation(
        params=params,
        objectives=objectives,
        comfort=comfort,
        pareto_mask=pareto_mask,
        balanced_idx=balanced_idx,
        comfort_idx=comfort_idx,
        determinism_idx=determinism_idx,
    )


def print_summary(ev: WorldEvaluation) -> None:
    total = len(ev.params)
    n_pareto = int(np.sum(ev.pareto_mask))
    print("=" * 80)
    print("LEYSE Fİ'L-İMKÂN — ÇOK AMAÇLI PARETO OPTİMALİTESİ SİMÜLASYONU")
    print("=" * 80)
    print(f"Örneklenen mümkün dünya sayısı : {total}")
    print(f"Pareto sınırındaki dünyalar    : {n_pareto} (%{n_pareto / total * 100:.1f})")
    print("-" * 80)
    header = f"{'Senaryo':<28} | {'f1 Yasa':>7} | {'f2 İrade':>8} | {'f3 Erdem':>8} | {'f4 Denge':>8} | {'Ort.':>6}"
    print(header)
    print("-" * 80)

    rows = [
        ("1. Dengeli Hikmet (Pareto*)", ev.balanced_idx),
        ("2. Sadece Anlık Konfor", ev.comfort_idx),
        ("3. Katı Determinizm", ev.determinism_idx),
    ]
    for label, idx in rows:
        vals = ev.objectives[idx]
        print(
            f"{label:<28} | {vals[0]:>7.3f} | {vals[1]:>8.3f} | "
            f"{vals[2]:>8.3f} | {vals[3]:>8.3f} | {float(np.mean(vals)):>6.3f}"
        )
    print("-" * 80)
    p_bal = ev.params[ev.balanced_idx]
    print(
        f"Dengeli Dünya Parametreleri    : yasa={p_bal[0]:.2f}, "
        f"irade={p_bal[1]:.2f}, müdahale={p_bal[2]:.2f} "
        f"(Pareto optimal: {'Evet' if ev.pareto_mask[ev.balanced_idx] else 'Hayır'})"
    )
    print(
        "Yorum: Yalnızca anlık konforu maksimize eden dünya, özgür irade ve ahlaki\n"
        "tekâmülü (f2, f3) çökertir. Mevcut hikmet düzeni ise tüm boyutların aynı\n"
        "anda korunduğu baskılanamaz Pareto sınırında yer alır."
    )
    print("=" * 80)


def plot_results(ev: WorldEvaluation, save_path: str | None) -> None:
    import matplotlib

    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt

    plt.rcParams.update({"axes.edgecolor": "#cbd5e1", "axes.linewidth": 0.9})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2))
    fig.patch.set_facecolor("#ffffff")

    # Sol grafik: f3 (Ahlaki Tekâmül) vs Anlık Konfor — 2B ödünleşim projeksiyonu
    dominated = ~ev.pareto_mask
    ax1.scatter(
        ev.comfort[dominated],
        ev.objectives[dominated, 2],
        c="#cbd5e1",
        s=10,
        alpha=0.55,
        label="Baskılanan Dünyalar",
    )
    sc = ax1.scatter(
        ev.comfort[ev.pareto_mask],
        ev.objectives[ev.pareto_mask, 2],
        c=ev.objectives[ev.pareto_mask].mean(axis=1),
        cmap="viridis",
        s=22,
        alpha=0.85,
        label="Pareto Sınırı (4B)",
    )
    ax1.scatter(
        [ev.comfort[ev.balanced_idx]],
        [ev.objectives[ev.balanced_idx, 2]],
        color="#d97706",
        edgecolors="#111827",
        marker="*",
        s=260,
        zorder=7,
        label="Dengeli Hikmet (Pareto*)",
    )
    ax1.scatter(
        [ev.comfort[ev.comfort_idx]],
        [ev.objectives[ev.comfort_idx, 2]],
        color="#dc2626",
        marker="X",
        s=130,
        zorder=7,
        label="Sadece Anlık Konfor",
    )
    cbar = fig.colorbar(sc, ax=ax1, pad=0.02)
    cbar.set_label("Ortalama Hikmet Skoru", fontsize=8.5)
    ax1.set_title("Anlık Konfor vs. Ahlaki Tekâmül Ödünleşimi", fontweight="bold", pad=10)
    ax1.set_xlabel("Anlık Konfor / Risksizlik (Miyopik Amaç)")
    ax1.set_ylabel("Ahlaki Tekâmül ve İmtihan Derinliği (f3)")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8, loc="lower left")

    # Sağ grafik: 3 farklı dünyanın 4 amaç ekseninde karşılaştırması
    x = np.arange(len(OBJECTIVE_NAMES))
    width = 0.25
    ax2.bar(
        x - width,
        ev.objectives[ev.balanced_idx],
        width,
        color="#059669",
        label="Dengeli Hikmet (Pareto*)",
    )
    ax2.bar(
        x,
        ev.objectives[ev.comfort_idx],
        width,
        color="#dc2626",
        label="Sadece Anlık Konfor",
    )
    ax2.bar(
        x + width,
        ev.objectives[ev.determinism_idx],
        width,
        color="#3b82f6",
        label="Katı Determinizm",
    )
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Nedensellik\n(f1)", "Özgür İrade\n(f2)", "Tekâmül\n(f3)", "Küllî Denge\n(f4)"])
    ax2.set_ylim(0.0, 1.12)
    ax2.set_ylabel("Normalize Skor [0 - 1]")
    ax2.set_title("Dört Amaç Ekseninde Dünya Karşılaştırması", fontweight="bold", pad=10)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8, loc="upper right")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Çok amaçlı Pareto optimalitesi (mümkün dünyalar) simülasyonu."
    )
    parser.add_argument("--samples", type=int, default=3500, help="Örneklenen dünya sayısı (varsayılan: 3500)")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu (varsayılan: 42)")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Grafiği PNG olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ev = run_simulation(samples=args.samples, seed=args.seed)
    print_summary(ev)
    if args.save or not args.no_plot:
        plot_results(ev, args.save)


if __name__ == "__main__":
    main()
