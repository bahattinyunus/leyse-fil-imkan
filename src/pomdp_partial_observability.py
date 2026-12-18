"""
Kısmi Gözlemlenebilirlik (POMDP) ve Bayesyen İnanç Güncellemesi
===============================================================
Bu betik, cüz'î aklın (sınırlı ve gürültülü gözlem O_t) ile küllî ilmin
(gerçek gizli durum S) arasındaki farkı modeller.

Senaryo:
  Sistemin iki gizli durumundan biri geçerlidir:
    - S = 1 (Hikmetli Yol): Başlangıçta geçici zorluklar/olumsuz gözlemler
      üretebilir, ancak uzun vadede yüksek net fayda (+100) sağlar.
    - S = 0 (Gerçek Risk): Uzun vadede zararlıdır (-80); erken ayrılmak
      kaybı sınırlar (-10).

  Üç farklı karar verici karşılaştırılır:
    1. Miyopik Ajan (Düşük γ / Panik): Üst üste gelen ilk 2 olumsuz gözlemde
       (kısa vadeli kriz) yolu terk eder.
    2. Bayesyen Ajan (Hüsnüzan & Tevekkül): Dengeli bir önsel güvenle (prior)
       başlar, her adımda Bayes kuralıyla inanç dağılımını b_t(S=1) günceller;
       yalnızca sonsal olasılık güvenilir bir eşik altına düşerse yön değiştirir.
    3. Küllî Gözlemci (Oracle / Tam Bilgi): Gerçek gizli durumu S doğrudan bilir.

Kullanım:
    python src/pomdp_partial_observability.py
    python src/pomdp_partial_observability.py --no-plot
    python src/pomdp_partial_observability.py --trials 1000 --save pomdp_belief.png
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import List

import numpy as np


@dataclass
class SimulationConfig:
    horizon: int = 20
    p_hikmetli: float = 0.70          # Gerçek dünyada hikmetli yol olasılığı
    p_pos_given_hikmetli_early: float = 0.35  # İlk evrede geçici zorluk (gürültü) yüksek
    p_pos_given_hikmetli_late: float = 0.80   # İlerleyen evrede hikmet belirginleşir
    p_pos_given_risk: float = 0.25            # Gerçek riskte olumlu sinyal düşüktür
    early_phase_end: int = 6
    prior_husnuzan: float = 0.75              # Bayesyen ajanın önsel güveni
    exit_threshold: float = 0.18              # Yön değiştirme inanç eşiği
    reward_hikmetli_stay: float = 100.0
    reward_risk_stay: float = -80.0
    reward_early_exit: float = -10.0


def observation_likelihood(obs: int, state: int, t: int, cfg: SimulationConfig) -> float:
    """O(o_t | s, t): Belirli gizli durumda gözlem (1: olumlu, 0: olumsuz) olasılığı."""
    if state == 1:
        p_pos = (
            cfg.p_pos_given_hikmetli_early
            if t < cfg.early_phase_end
            else cfg.p_pos_given_hikmetli_late
        )
    else:
        p_pos = cfg.p_pos_given_risk
    return p_pos if obs == 1 else (1.0 - p_pos)


def bayes_update(belief: float, obs: int, t: int, cfg: SimulationConfig) -> float:
    """b_t(S=1) değerini Bayes kuralıyla günceller."""
    like_1 = observation_likelihood(obs, 1, t, cfg)
    like_0 = observation_likelihood(obs, 0, t, cfg)
    num = like_1 * belief
    den = num + like_0 * (1.0 - belief)
    return num / den if den > 0 else belief


def run_single_episode(
    cfg: SimulationConfig, rng: np.random.Generator, force_state: int | None = None
) -> dict:
    """Tek bir zaman ufku (episode) simüle eder."""
    state = int(force_state) if force_state is not None else int(rng.random() < cfg.p_hikmetli)

    observations: List[int] = []
    for t in range(cfg.horizon):
        p_pos = observation_likelihood(1, state, t, cfg)
        observations.append(int(rng.random() < p_pos))

    # 1. Miyopik ajan: Üst üste 2 olumsuz gözlemde terk eder
    myopic_exited = False
    consec_neg = 0
    for obs in observations:
        if obs == 0:
            consec_neg += 1
            if consec_neg >= 2:
                myopic_exited = True
                break
        else:
            consec_neg = 0

    # 2. Bayesyen ajan (Hüsnüzan): İnanç eşik altına düşerse terk eder
    belief = cfg.prior_husnuzan
    belief_trace = [belief]
    bayes_exited = False
    for t, obs in enumerate(observations):
        belief = bayes_update(belief, obs, t, cfg)
        belief_trace.append(belief)
        if not bayes_exited and belief < cfg.exit_threshold:
            bayes_exited = True

    def calc_reward(exited: bool) -> float:
        if exited:
            return cfg.reward_early_exit
        return cfg.reward_hikmetli_stay if state == 1 else cfg.reward_risk_stay

    oracle_reward = cfg.reward_hikmetli_stay if state == 1 else cfg.reward_early_exit

    return {
        "state": state,
        "observations": observations,
        "belief_trace": belief_trace,
        "myopic_reward": calc_reward(myopic_exited),
        "bayes_reward": calc_reward(bayes_exited),
        "oracle_reward": oracle_reward,
        "myopic_premature_exit": (state == 1 and myopic_exited),
        "bayes_premature_exit": (state == 1 and bayes_exited),
    }


def run_monte_carlo(cfg: SimulationConfig, trials: int, seed: int) -> None:
    rng = np.random.default_rng(seed)
    results = [run_single_episode(cfg, rng) for _ in range(trials)]

    hikmetli_count = sum(r["state"] == 1 for r in results)
    myopic_avg = float(np.mean([r["myopic_reward"] for r in results]))
    bayes_avg = float(np.mean([r["bayes_reward"] for r in results]))
    oracle_avg = float(np.mean([r["oracle_reward"] for r in results]))

    myopic_prem = sum(r["myopic_premature_exit"] for r in results) / max(1, hikmetli_count) * 100.0
    bayes_prem = sum(r["bayes_premature_exit"] for r in results) / max(1, hikmetli_count) * 100.0

    print("=" * 74)
    print("LEYSE Fİ'L-İMKÂN — POMDP (KISMİ GÖZLEMLENEBİLİRLİK) SİMÜLASYONU")
    print("=" * 74)
    print(f"Deneme sayısı (Monte Carlo) : {trials}")
    print(f"Zaman ufku (T)              : {cfg.horizon} adım")
    print(f"Erken zorluk evresi         : ilk {cfg.early_phase_end} adım (yüksek gürültü)")
    print(f"Hikmetli yol oranı (P(S=1)) : %{cfg.p_hikmetli * 100:.0f}")
    print("-" * 74)
    print(f"{'Ajan Stratejisi':<32} | {'Ort. Ödül':>10} | {'Erken Terk (S=1)':>16}")
    print("-" * 74)
    print(f"{'1. Miyopik (Panik / Anlık)':<32} | {myopic_avg:>+10.2f} | {myopic_prem:>15.1f}%")
    print(f"{'2. Bayesyen (Hüsnüzan & Sabır)':<32} | {bayes_avg:>+10.2f} | {bayes_prem:>15.1f}%")
    print(f"{'3. Küllî Gözlemci (Oracle)':<32} | {oracle_avg:>+10.2f} | {0.0:>15.1f}%")
    print("-" * 74)
    print(
        "Yorum: Erken evredeki gürültülü ve olumsuz gözlemler miyopik ajanı\n"
        "sıklıkla hikmetli yoldan erken koparmaktadır. Bayesyen inanç güncellemesi\n"
        "ise önsel güveni (hüsnüzan) koruyarak tam bilgiye (oracle) çok daha\n"
        "yakın bir uzun vadeli performans elde eder."
    )
    print("=" * 74)


def plot_sample_traces(cfg: SimulationConfig, seed: int, save_path: str | None) -> None:
    import matplotlib

    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt

    rng = np.random.default_rng(seed + 7)
    ep_good = run_single_episode(cfg, rng, force_state=1)
    ep_bad = run_single_episode(cfg, rng, force_state=0)

    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(ep_good["belief_trace"], color="#059669", linewidth=2.3, label="Gerçek Durum: Hikmetli Yol (S=1)")
    ax.plot(ep_bad["belief_trace"], color="#dc2626", linewidth=2.3, label="Gerçek Durum: Gerçek Risk (S=0)")
    ax.axhline(cfg.exit_threshold, color="#6b7280", linestyle="--", linewidth=1.2, label="Yön Değiştirme Eşiği")
    ax.axvspan(0, cfg.early_phase_end, color="#fef3c7", alpha=0.5, label="Erken Zorluk / Gürültü Evresi")
    ax.set_title("Kısmi Gözlemlenebilirlikte Bayesyen İnanç Güncellemesi b_t(S=1)")
    ax.set_xlabel("Zaman Adımı (t)")
    ax.set_ylabel("Sonsal İnanç Olasılığı b_t(S=1)")
    ax.set_ylim(-0.02, 1.05)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, loc="center right")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="POMDP kısmi gözlemlenebilirlik ve hüsnüzan simülasyonu."
    )
    parser.add_argument("--trials", type=int, default=1000, help="Monte Carlo deneme sayısı")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Örnek inanç grafiğini PNG olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = SimulationConfig()
    run_monte_carlo(cfg, trials=args.trials, seed=args.seed)

    if args.save or not args.no_plot:
        plot_sample_traces(cfg, seed=args.seed, save_path=args.save)


if __name__ == "__main__":
    main()
