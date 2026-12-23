"""
Çok Ajanlı Ekosistem: Özgür İrade, Sünnetullah ve Ahlaki Tekâmül
================================================================
Bu betik, N=60 ajanın tekrarlı bir sosyal ikilem ve güven ağında etkileşime
girdiği çok ajanlı bir sistemi dört farklı kozmik rejim altında inceler:

  1. Dengeli Hikmet Rejimi : Yüksek yasa tutarlılığı (Sünnetullah), yüksek
                             özgür irade ve ölçülü müdahale/lütuf.
  2. Sıfır Özgür İrade     : Ajanlar zorla işbirliği yaptırılan otomatlardır;
                             dışsal uyum yüksektir ama hakiki ahlaki erdem ≈ 0'dır.
  3. Kaotik Yasalar        : Nedensellik tutarlılığı düşüktür; güven ve toplumsal
                             refah çöker.
  4. Aşırı Müdahale        : Riskler anında dışarıdan sıfırlanır; ahlaki tehlike
                             (moral hazard) ve şok sonrası düşük direnç oluşur.

t=25 anında dışsal bir kriz/şok uygulanarak sistemlerin toparlanma direnci
(resilience) ölçülür.

Kullanım:
    python src/multi_agent_ecosystem.py
    python src/multi_agent_ecosystem.py --no-plot
    python src/multi_agent_ecosystem.py --trials 25 --save assets/charts/multi_agent_emergence.png
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


@dataclass
class EcosystemConfig:
    n_agents: int = 60
    rounds: int = 50
    shock_round: int = 25
    shock_magnitude: float = 0.45


@dataclass
class RegimeSpec:
    key: str
    label: str
    law_consistency: float
    free_will: float
    intervention: float


REGIMES: List[RegimeSpec] = [
    RegimeSpec("balanced_hikmet", "1. Dengeli Hikmet (Pareto*)", law_consistency=0.92, free_will=0.88, intervention=0.18),
    RegimeSpec("zero_free_will", "2. Sıfır Özgür İrade (Determinist)", law_consistency=0.92, free_will=0.05, intervention=0.18),
    RegimeSpec("chaotic_laws", "3. Kaotik Yasalar (Zayıf Sünnetullah)", law_consistency=0.15, free_will=0.88, intervention=0.18),
    RegimeSpec("hyper_intervention", "4. Aşırı Müdahale (Sıfır Risk)", law_consistency=0.92, free_will=0.88, intervention=0.92),
]


@dataclass
class RegimeResult:
    spec: RegimeSpec
    cooperation_rate: float
    moral_virtue_index: float
    social_welfare: float
    system_resilience: float
    hikmet_emergence_score: float
    coop_curve: np.ndarray
    welfare_curve: np.ndarray


def run_single_regime(spec: RegimeSpec, cfg: EcosystemConfig, rng: np.random.Generator) -> Dict[str, Any]:
    n = cfg.n_agents
    # Her ajanın başlangıç işbirliği eğilimi ve güven hafızası
    trust = np.full(n, 0.52, dtype=float)
    coop_curve = np.zeros(cfg.rounds, dtype=float)
    welfare_curve = np.zeros(cfg.rounds, dtype=float)
    virtue_sum = 0.0

    for t in range(cfg.rounds):
        # Dışsal kriz (t = shock_round)
        if t == cfg.shock_round:
            # Aşırı müdahale kriz anında hasarı anlık örter ama uzun vadeli öğrenmeyi köreltir
            effective_shock = cfg.shock_magnitude * (1.0 - 0.55 * spec.intervention)
            trust = np.clip(trust - effective_shock, 0.05, 1.0)

        # Özgür irade yüksekse ajanlar kendi güven ve seçimlerine göre davranır;
        # düşükse dışsal zorlamayla mekanik uyum gösterirler.
        free_prob = np.clip(
            trust * 0.92 + 0.16 * spec.law_consistency - 0.30 * (spec.intervention ** 1.6),
            0.04,
            0.96,
        )
        rand_u = rng.random(n)
        voluntary_coop = rand_u < free_prob
        forced_coop = rng.random(n) < 0.88

        has_choice = rng.random(n) < spec.free_will
        actions = np.where(has_choice, voluntary_coop, forced_coop).astype(float)
        mean_coop = float(np.mean(actions))

        # Sosyal refah: işbirliği + nedensel düzenin verimliliği + özgün uyum katkısı
        # Aşırı müdahale riski yok ettiği için ajan sorumluluğu ve üretkenlik düşer
        autonomy_innovation = 0.20 * spec.free_will * spec.law_consistency
        welfare_raw = (
            mean_coop * (0.30 + 0.50 * spec.law_consistency)
            + autonomy_innovation
            + 0.10 * spec.intervention * (1.0 - spec.intervention)
            - 0.28 * max(0.0, spec.intervention - 0.42)
        )
        # Kriz sonrası toparlanma kapasitesi: yasa tutarlılığı, özerk öğrenme ve düşük ahlaki tehlike ile artar
        if t >= cfg.shock_round:
            recovery_speed = 3.2 + 8.5 * spec.intervention + 6.0 * (1.0 - spec.law_consistency) + 4.5 * (1.0 - spec.free_will)
            shock_decay = np.exp(-(t - cfg.shock_round) / recovery_speed)
            welfare_raw -= cfg.shock_magnitude * 0.62 * shock_decay

        welfare = float(np.clip(welfare_raw, 0.0, 1.0))

        # Ahlaki erdem: YALNIZCA özgür irade alanı varken (has_choice) ve risk/maliyet
        # tamamen dışarıdan silinmemişken gönüllü işbirliğinden doğar.
        genuine_risk_factor = 1.0 - 0.80 * (spec.intervention ** 1.5)
        law_meaning_factor = 0.20 + 0.80 * spec.law_consistency
        virtue_t = float(np.mean(has_choice & voluntary_coop)) * genuine_risk_factor * law_meaning_factor
        virtue_sum += virtue_t

        # Geri bildirim (Sünnetullah tutarlılığı):
        # Yasalar tutarlıysa işbirliği güveni besler; kaotikse sinyaller rastgeleleşir.
        expected_signal = np.where(actions > 0.5, 0.48 + 0.50 * mean_coop, 0.18 + 0.28 * mean_coop)
        noisy_signal = rng.uniform(0.0, 0.72, size=n)
        feedback = spec.law_consistency * expected_signal + (1.0 - spec.law_consistency) * noisy_signal

        # Aşırı müdahale varsa sonuçlar eylemden kopar (moral hazard)
        learning_rate = 0.22 * (1.0 - 0.68 * (spec.intervention ** 1.4))
        trust = np.clip((1.0 - learning_rate) * trust + learning_rate * feedback, 0.05, 0.98)

        coop_curve[t] = mean_coop
        welfare_curve[t] = welfare

    pre_shock = float(np.mean(welfare_curve[max(0, cfg.shock_round - 6) : cfg.shock_round]))
    post_shock_late = float(np.mean(welfare_curve[-8:]))
    raw_resilience = float(np.clip(post_shock_late / max(pre_shock, 0.12), 0.0, 1.0))
    # Şok sonrası bağımsız toparlanma: yüksek müdahale bağımlılık yaratır,
    # kaotik yasalar kalıcı güven erozyonu doğurur, sıfır irade uyarlanabilirliği azaltır.
    resilience = float(
        np.clip(
            raw_resilience
            * (1.0 - 0.50 * (spec.intervention ** 2))
            * (0.42 + 0.58 * spec.law_consistency)
            * (0.58 + 0.42 * spec.free_will),
            0.0,
            1.0,
        )
    )

    avg_coop = float(np.mean(coop_curve))
    avg_welfare = float(np.mean(welfare_curve))
    avg_virtue = float(np.clip(virtue_sum / cfg.rounds, 0.0, 1.0))

    return {
        "cooperation_rate": avg_coop,
        "moral_virtue_index": avg_virtue,
        "social_welfare": avg_welfare,
        "system_resilience": resilience,
        "coop_curve": coop_curve,
        "welfare_curve": welfare_curve,
    }


def run_ecosystem_comparison(
    trials: int = 25,
    seed: int = 42,
    cfg: EcosystemConfig | None = None,
) -> Dict[str, RegimeResult]:
    if cfg is None:
        cfg = EcosystemConfig()
    results: Dict[str, RegimeResult] = {}

    for idx, spec in enumerate(REGIMES):
        rng = np.random.default_rng(seed + idx * 101)
        coops, virtues, welfares, resils = [], [], [], []
        coop_curves = np.zeros((trials, cfg.rounds))
        welfare_curves = np.zeros((trials, cfg.rounds))
        for tr in range(trials):
            out = run_single_regime(spec, cfg, rng)
            coops.append(out["cooperation_rate"])
            virtues.append(out["moral_virtue_index"])
            welfares.append(out["social_welfare"])
            resils.append(out["system_resilience"])
            coop_curves[tr] = out["coop_curve"]
            welfare_curves[tr] = out["welfare_curve"]

        c_m = float(np.mean(coops))
        v_m = float(np.mean(virtues))
        w_m = float(np.mean(welfares))
        r_m = float(np.mean(resils))
        # Dört boyutun harmonik-ağırlıklı bileşik skoru
        arr = np.array([max(c_m, 1e-4), max(v_m, 1e-4), max(w_m, 1e-4), max(r_m, 1e-4)])
        hikmet = float(0.55 * np.mean(arr) + 0.45 * (np.prod(arr) ** 0.25))

        results[spec.key] = RegimeResult(
            spec=spec,
            cooperation_rate=c_m,
            moral_virtue_index=v_m,
            social_welfare=w_m,
            system_resilience=r_m,
            hikmet_emergence_score=hikmet,
            coop_curve=coop_curves.mean(axis=0),
            welfare_curve=welfare_curves.mean(axis=0),
        )
    return results


def print_summary(results: Dict[str, RegimeResult]) -> None:
    print("=" * 88)
    print("LEYSE Fİ'L-İMKÂN — ÇOK AJANLI EKOSİSTEM (İRADE, SÜNNETULLAH VE TEKÂMÜL)")
    print("=" * 88)
    print(f"{'Rejim':<37} | {'İşbirliği':>9} | {'Erdem':>7} | {'Refah':>7} | {'Direnç':>7} | {'Hikmet':>7}")
    print("-" * 88)
    for spec in REGIMES:
        r = results[spec.key]
        print(
            f"{spec.label:<37} | {r.cooperation_rate:>9.3f} | {r.moral_virtue_index:>7.3f} | "
            f"{r.social_welfare:>7.3f} | {r.system_resilience:>7.3f} | {r.hikmet_emergence_score:>7.3f}"
        )
    print("-" * 88)
    print(
        "Yorum: Özgür irade kaldırılırsa ahlaki erdem çöker; yasalar bozulursa güven ve\n"
        "refah dağılır; aşırı müdahale ise kriz direncini köreltir. En yüksek bileşik\n"
        "hikmet skoru, üç kısıtın aynı anda dengelendiği rejimde ortaya çıkar."
    )
    print("=" * 88)


def export_csv(results: Dict[str, RegimeResult], path: str | Path) -> None:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "regime_key", "regime_label", "law_consistency", "free_will", "intervention",
        "cooperation_rate", "moral_virtue_index", "social_welfare",
        "system_resilience", "hikmet_emergence_score",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for spec in REGIMES:
            r = results[spec.key]
            writer.writerow(
                {
                    "regime_key": spec.key,
                    "regime_label": spec.label,
                    "law_consistency": spec.law_consistency,
                    "free_will": spec.free_will,
                    "intervention": spec.intervention,
                    "cooperation_rate": round(r.cooperation_rate, 4),
                    "moral_virtue_index": round(r.moral_virtue_index, 4),
                    "social_welfare": round(r.social_welfare, 4),
                    "system_resilience": round(r.system_resilience, 4),
                    "hikmet_emergence_score": round(r.hikmet_emergence_score, 4),
                }
            )


def plot_results(results: Dict[str, RegimeResult], save_path: str | None, cfg: EcosystemConfig | None = None) -> None:
    import matplotlib

    if cfg is None:
        cfg = EcosystemConfig()
    if save_path:
        matplotlib.use("Agg")
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    import matplotlib.pyplot as plt

    colors = {
        "balanced_hikmet": "#059669",
        "zero_free_will": "#1e3a8a",
        "chaotic_laws": "#dc2626",
        "hyper_intervention": "#d97706",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.2), gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    t_axis = np.arange(cfg.rounds)
    for spec in REGIMES:
        r = results[spec.key]
        ax1.plot(t_axis, r.welfare_curve, linewidth=2.1, color=colors[spec.key], label=spec.label)
    ax1.axvline(cfg.shock_round, color="#475569", linestyle="--", linewidth=1.3, label="Dışsal Kriz / Şok (t=25)")
    ax1.set_title("Sosyal Refah ve Kriz Sonrası Toparlanma", fontweight="bold", pad=10)
    ax1.set_xlabel("Tur (t)")
    ax1.set_ylabel("Normalize Refah Skoru")
    ax1.set_ylim(0.0, 1.06)
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=7.3, loc="upper left", bbox_to_anchor=(0.01, -0.14), ncol=2, frameon=True)

    metrics = ["İşbirliği", "Ahlaki Erdem", "Refah", "Direnç", "Hikmet*"]
    x = np.arange(len(metrics))
    width = 0.19
    for idx, spec in enumerate(REGIMES):
        r = results[spec.key]
        vals = [r.cooperation_rate, r.moral_virtue_index, r.social_welfare, r.system_resilience, r.hikmet_emergence_score]
        ax2.bar(x + (idx - 1.5) * width, vals, width, color=colors[spec.key], label=spec.label.split(" ", 1)[1].split(" (")[0])
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=8.8)
    ax2.set_ylim(0.0, 1.12)
    ax2.set_ylabel("Normalize Skor [0 - 1]")
    ax2.set_title("Dört Kozmik Rejimde Beliren Özellikler", fontweight="bold", pad=10)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8.0, loc="upper right")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Grafik kaydedildi: {save_path}")
    else:
        plt.show()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Çok ajanlı özgür irade ve Sünnetullah simülasyonu.")
    parser.add_argument("--trials", type=int, default=25, help="Her rejim için tekrar sayısı")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu")
    parser.add_argument("--no-plot", action="store_true", help="Grafik penceresi açma")
    parser.add_argument("--save", type=str, default=None, help="Grafiği PNG olarak kaydet")
    parser.add_argument("--export-csv", type=str, default=None, help="Sonuç özetini CSV olarak kaydet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = EcosystemConfig()
    results = run_ecosystem_comparison(trials=args.trials, seed=args.seed, cfg=cfg)
    print_summary(results)
    if args.export_csv:
        export_csv(results, args.export_csv)
    if args.save or not args.no_plot:
        plot_results(results, args.save, cfg=cfg)


if __name__ == "__main__":
    main()
