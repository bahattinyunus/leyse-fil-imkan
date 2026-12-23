"""
Leyse fi'l-İmkân Veri, Simülasyon Tarama ve Bibliyometrik Analiz Motoru
========================================================================
Bu modül:
  1. 6 simülasyon için büyük ölçekli parametre tarama veri setlerini
     `data/simulations/` altına CSV olarak dışa aktarır.
  2. Gerçek API verileri (Crossref, arXiv, Open Library, Wikidata, AlQuran)
     ve küratörlü bilgi grafı üzerinden 4 yeni analitik grafik üretir:
       - assets/charts/bibliometric_trends.png
       - assets/charts/intellectual_timeline.png
       - assets/charts/pomdp_sensitivity_heatmap.png
       - assets/charts/knowledge_graph_map.png
  3. `data/processed/analytics_summary.json` ve etkileşimli web gezgini için
     `web/data_bundle.js` paketini otomatik üretir.

Kullanım:
    python src/dataset_analytics.py --all
    python src/dataset_analytics.py --sweeps-only
    python src/dataset_analytics.py --analytics-only
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import (  # noqa: E402
    causal_dag_intervention,
    data_pipeline,
    local_vs_global_optimum,
    multi_agent_ecosystem,
    pareto_multi_objective,
    pomdp_partial_observability,
    stochastic_control_tevekkul,
)


def _read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_csv(path: Path, rows: List[Dict[str, Any]], fieldnames: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# 1. Büyük Ölçekli Simülasyon Veri Seti Dışa Aktarımı (data/simulations/)
# ---------------------------------------------------------------------------
def export_simulation_datasets(out_dir: Path, seed: int = 42) -> Dict[str, int]:
    sim_dir = out_dir / "simulations"
    sim_dir.mkdir(parents=True, exist_ok=True)
    counts: Dict[str, int] = {}

    # 1) Simulated Annealing parametre taraması (108 koşu)
    local_min, global_min = local_vs_global_optimum.find_true_extrema()
    gd_ref = local_vs_global_optimum.run_gradient_descent(x0=-2.8, steps=600)
    sa_rows: List[Dict[str, Any]] = []
    for t_start in (1.0, 2.0, 3.0, 4.5):
        for step_scale in (0.35, 0.65, 1.0):
            for s_idx in range(9):
                run_seed = seed + s_idx * 17
                res = local_vs_global_optimum.run_simulated_annealing(
                    x0=-2.8, steps=600, t_start=t_start, step_scale=step_scale, seed=run_seed
                )
                reached_global = int(res.best_cost <= global_min[1] + 0.5)
                sa_rows.append(
                    {
                        "t_start": t_start,
                        "step_scale": step_scale,
                        "seed": run_seed,
                        "sa_best_cost": round(res.best_cost, 4),
                        "sa_final_x": round(res.final_x, 4),
                        "sa_uphill_accepted": res.uphill_accepted,
                        "gd_best_cost": round(gd_ref.best_cost, 4),
                        "improvement_over_gd": round(gd_ref.best_cost - res.best_cost, 4),
                        "reached_global": reached_global,
                        "local_min_cost": round(local_min[1], 4),
                        "global_min_cost": round(global_min[1], 4),
                    }
                )
    _write_csv(
        sim_dir / "sa_parameter_sweep.csv",
        sa_rows,
        list(sa_rows[0].keys()),
    )
    counts["sa_parameter_sweep"] = len(sa_rows)

    # 2) POMDP duyarlılık ızgarası (11 x 11 = 121 hücre x 300 Monte Carlo)
    priors = np.linspace(0.25, 0.95, 11)
    thresholds = np.linspace(0.05, 0.55, 11)
    pomdp_rows: List[Dict[str, Any]] = []
    for p_idx, prior in enumerate(priors):
        for th_idx, thresh in enumerate(thresholds):
            cfg = pomdp_partial_observability.SimulationConfig(
                prior_husnuzan=float(prior),
                exit_threshold=float(thresh),
            )
            rng = np.random.default_rng(seed + p_idx * 31 + th_idx)
            episodes = [pomdp_partial_observability.run_single_episode(cfg, rng) for _ in range(300)]
            hik_n = max(1, sum(e["state"] == 1 for e in episodes))
            bayes_avg = float(np.mean([e["bayes_reward"] for e in episodes]))
            myopic_avg = float(np.mean([e["myopic_reward"] for e in episodes]))
            oracle_avg = float(np.mean([e["oracle_reward"] for e in episodes]))
            prem_rate = sum(e["bayes_premature_exit"] for e in episodes) / hik_n * 100.0
            pomdp_rows.append(
                {
                    "prior_husnuzan": round(float(prior), 4),
                    "exit_threshold": round(float(thresh), 4),
                    "bayes_avg_reward": round(bayes_avg, 3),
                    "myopic_avg_reward": round(myopic_avg, 3),
                    "oracle_avg_reward": round(oracle_avg, 3),
                    "gain_over_myopic": round(bayes_avg - myopic_avg, 3),
                    "premature_exit_pct": round(prem_rate, 2),
                }
            )
    _write_csv(sim_dir / "pomdp_sensitivity_grid.csv", pomdp_rows, list(pomdp_rows[0].keys()))
    counts["pomdp_sensitivity_grid"] = len(pomdp_rows)

    # 3) Pareto 5.000 mümkün dünya veri seti
    ev = pareto_multi_objective.run_simulation(samples=5000, seed=seed)
    weights = np.array([0.25, 0.25, 0.25, 0.25])
    weighted_sum = ev.objectives @ weights
    harmony_bonus = np.prod(np.maximum(ev.objectives, 1e-6), axis=1) ** 0.25
    hikmet_score = 0.55 * weighted_sum + 0.45 * harmony_bonus
    pareto_rows: List[Dict[str, Any]] = []
    for i in range(len(ev.params)):
        pareto_rows.append(
            {
                "world_id": i + 1,
                "law_rigidity": round(float(ev.params[i, 0]), 4),
                "agency_freedom": round(float(ev.params[i, 1]), 4),
                "intervention": round(float(ev.params[i, 2]), 4),
                "f1_causality": round(float(ev.objectives[i, 0]), 4),
                "f2_free_will": round(float(ev.objectives[i, 1]), 4),
                "f3_moral_growth": round(float(ev.objectives[i, 2]), 4),
                "f4_cosmic_balance": round(float(ev.objectives[i, 3]), 4),
                "comfort_myopic": round(float(ev.comfort[i]), 4),
                "hikmet_score": round(float(hikmet_score[i]), 4),
                "is_pareto": int(bool(ev.pareto_mask[i])),
            }
        )
    _write_csv(sim_dir / "pareto_worlds_dataset.csv", pareto_rows, list(pareto_rows[0].keys()))
    counts["pareto_worlds_dataset"] = len(pareto_rows)

    # 4) DAG karşı-olgusal deneme veri seti (3.000 deneme)
    rng = np.random.default_rng(seed)
    trials = 3000
    latent_hazard = rng.binomial(1, 0.72, size=trials).astype(float)
    hazard_severity = rng.normal(72.0, 14.0, size=trials)
    alt_opportunity = rng.binomial(1, 0.65, size=trials).astype(float)
    alt_value = rng.normal(34.0, 9.0, size=trials)
    delay_friction = rng.normal(-18.0, 4.0, size=trials)
    morale_dip = rng.normal(-9.0, 3.0, size=trials)
    baseline_noise = rng.normal(40.0, 8.0, size=trials)

    f0 = baseline_noise - latent_hazard * hazard_severity
    c1 = -latent_hazard * hazard_severity * 0.15
    d1 = alt_opportunity * alt_value
    f1 = baseline_noise + delay_friction + c1 + d1 + morale_dip
    dag_rows: List[Dict[str, Any]] = []
    for i in range(trials):
        dag_rows.append(
            {
                "trial_id": i + 1,
                "latent_hazard": int(latent_hazard[i]),
                "a_baseline": round(float(baseline_noise[i]), 3),
                "b_delay_cost": round(float(delay_friction[i]), 3),
                "c_hazard_no_delay": round(float(-latent_hazard[i] * hazard_severity[i]), 3),
                "c_hazard_with_delay": round(float(c1[i]), 3),
                "d_alt_opportunity": round(float(d1[i]), 3),
                "e_morale_dip": round(float(morale_dip[i]), 3),
                "f_no_delay": round(float(f0[i]), 3),
                "f_with_delay": round(float(f1[i]), 3),
                "net_global_gain": round(float(f1[i] - f0[i]), 3),
                "delay_beneficial": int(f1[i] > f0[i]),
            }
        )
    _write_csv(sim_dir / "causal_dag_counterfactuals.csv", dag_rows, list(dag_rows[0].keys()))
    counts["causal_dag_counterfactuals"] = len(dag_rows)

    # 5) Stokastik kontrol (farklı gözlem gürültü seviyeleri x 4 politika)
    ctrl_rows: List[Dict[str, Any]] = []
    for sigma_v in (0.4, 0.9, 1.35, 2.0, 2.8):
        cfg_c = stochastic_control_tevekkul.ControlConfig(sigma_v=sigma_v)
        sm = stochastic_control_tevekkul.simulate_control_policies(cfg=cfg_c, trials=500, seed=seed)
        for p_key, st in sm.stats.items():
            ctrl_rows.append(
                {
                    "sigma_w": cfg_c.sigma_w,
                    "sigma_v": sigma_v,
                    "policy_key": p_key,
                    "policy_name": st.name,
                    "lqr_gain": round(sm.lqr_gain, 5),
                    "kalman_gain": round(sm.kalman_gain, 5),
                    "mean_total_cost": round(st.mean_total_cost, 3),
                    "std_total_cost": round(st.std_total_cost, 3),
                    "mean_state_cost": round(st.mean_state_cost, 3),
                    "mean_control_cost": round(st.mean_control_cost, 3),
                    "mean_abs_state_end": round(st.mean_abs_state_end, 3),
                }
            )
    _write_csv(sim_dir / "stochastic_control_metrics.csv", ctrl_rows, list(ctrl_rows[0].keys()))
    counts["stochastic_control_metrics"] = len(ctrl_rows)

    # 6) Çok ajanlı ekosistem rejimleri + parametre taraması
    mas_rows: List[Dict[str, Any]] = []
    mas_base = multi_agent_ecosystem.run_ecosystem_comparison(trials=25, seed=seed)
    for key, r in mas_base.items():
        mas_rows.append(
            {
                "sweep_type": "canonical_regime",
                "regime_key": key,
                "law_consistency": r.spec.law_consistency,
                "free_will": r.spec.free_will,
                "intervention": r.spec.intervention,
                "cooperation_rate": round(r.cooperation_rate, 4),
                "moral_virtue_index": round(r.moral_virtue_index, 4),
                "social_welfare": round(r.social_welfare, 4),
                "system_resilience": round(r.system_resilience, 4),
                "hikmet_emergence_score": round(r.hikmet_emergence_score, 4),
            }
        )
    # Ek ızgara taraması (law x free_will x intervention)
    eco_cfg = multi_agent_ecosystem.EcosystemConfig(n_agents=45, rounds=40, shock_round=20)
    idx_counter = 0
    for law in (0.2, 0.55, 0.9):
        for fw in (0.15, 0.55, 0.9):
            for interv in (0.08, 0.22, 0.55, 0.9):
                spec = multi_agent_ecosystem.RegimeSpec(
                    f"grid_{idx_counter}", f"L={law},F={fw},I={interv}", law, fw, interv
                )
                r_local = np.random.default_rng(seed + 500 + idx_counter)
                outs = [multi_agent_ecosystem.run_single_regime(spec, eco_cfg, r_local) for _ in range(8)]
                c_m = float(np.mean([o["cooperation_rate"] for o in outs]))
                v_m = float(np.mean([o["moral_virtue_index"] for o in outs]))
                w_m = float(np.mean([o["social_welfare"] for o in outs]))
                rs_m = float(np.mean([o["system_resilience"] for o in outs]))
                arr = np.array([max(c_m, 1e-4), max(v_m, 1e-4), max(w_m, 1e-4), max(rs_m, 1e-4)])
                hk = float(0.55 * np.mean(arr) + 0.45 * (np.prod(arr) ** 0.25))
                mas_rows.append(
                    {
                        "sweep_type": "param_grid",
                        "regime_key": spec.key,
                        "law_consistency": law,
                        "free_will": fw,
                        "intervention": interv,
                        "cooperation_rate": round(c_m, 4),
                        "moral_virtue_index": round(v_m, 4),
                        "social_welfare": round(w_m, 4),
                        "system_resilience": round(rs_m, 4),
                        "hikmet_emergence_score": round(hk, 4),
                    }
                )
                idx_counter += 1
    _write_csv(sim_dir / "multi_agent_grid_metrics.csv", mas_rows, list(mas_rows[0].keys()))
    counts["multi_agent_grid_metrics"] = len(mas_rows)

    print(f"Simülasyon veri setleri dışa aktarıldı ({sim_dir}): {counts}")
    return counts


# ---------------------------------------------------------------------------
# 2. Analitik Grafikler (assets/charts/)
# ---------------------------------------------------------------------------
def plot_bibliometric_trends(
    scholarly: List[Dict[str, str]],
    arxiv: List[Dict[str, str]],
    save_path: Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.4), gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # Sol: Yıllara göre yayın sayıları (1990-2026)
    hum_years: Counter[int] = Counter()
    sys_years: Counter[int] = Counter()
    for row in scholarly:
        y_str = row.get("year", "")
        if not y_str.isdigit():
            continue
        y = int(y_str)
        if 1990 <= y <= 2026:
            if row.get("domain") == "humanities":
                hum_years[y] += 1
            else:
                sys_years[y] += 1
    for row in arxiv:
        y_str = row.get("year", "")
        if y_str.isdigit():
            y = int(y_str)
            if 1990 <= y <= 2026:
                sys_years[y] += 1

    years = list(range(1995, 2027))
    hum_vals = [hum_years[y] for y in years]
    sys_vals = [sys_years[y] for y in years]
    ax1.bar(years, sys_vals, color="#1e3a8a", alpha=0.82, label="Sistem Mühendisliği & AI (Crossref + arXiv)")
    ax1.bar(years, hum_vals, bottom=sys_vals, color="#d97706", alpha=0.88, label="Kelam, Tasavvuf & Felsefe (Crossref)")
    ax1.set_title("Yıllara Göre İndekslenmiş Yayın Dağılımı (1995–2026)", fontweight="bold", pad=10)
    ax1.set_xlabel("Yayın Yılı")
    ax1.set_ylabel("Eser Sayısı")
    ax1.grid(axis="y", alpha=0.25)
    ax1.legend(fontsize=8.2, loc="upper left")

    # Sağ: Tematik alana göre eser sayısı ve toplam atıf
    topic_labels = {
        "al_ghazali_theodicy": "Gazâlî & Teodise",
        "leibniz_theodicy": "Leibniz & Mümkün Dünyalar",
        "islamic_kalam": "İslam Kelamı",
        "sufism_metaphysics": "Tasavvuf & İbnü'l-Arabî",
        "pomdp_belief": "POMDP & İnanç Durumu",
        "pareto_moo": "Pareto Çok Amaçlı Opt.",
        "simulated_annealing": "Benzetimli Tavlama (SA)",
        "causal_dag": "Nedensellik Ağı (DAG)",
    }
    topic_counts: Counter[str] = Counter()
    topic_cites: defaultdict[str, int] = defaultdict(int)
    for row in scholarly:
        tp = row.get("topic", "other")
        topic_counts[tp] += 1
        try:
            topic_cites[tp] += int(row.get("citation_count") or 0)
        except ValueError:
            pass

    ordered_topics = sorted(topic_counts.keys(), key=lambda k: topic_cites[k])
    labels_y = [topic_labels.get(t, t) for t in ordered_topics]
    cites_x = [topic_cites[t] for t in ordered_topics]
    bar_cols = ["#d97706" if t in ("al_ghazali_theodicy", "leibniz_theodicy", "islamic_kalam", "sufism_metaphysics") else "#059669" for t in ordered_topics]

    bars = ax2.barh(labels_y, cites_x, color=bar_cols, alpha=0.88)
    for bar, tp in zip(bars, ordered_topics):
        w = bar.get_width()
        ax2.text(w + max(cites_x, default=1) * 0.015, bar.get_y() + bar.get_height() / 2,
                 f"{w:,} atıf (n={topic_counts[tp]})", va="center", fontsize=7.8, color="#0f172a")
    ax2.set_title("Tematik Alanlara Göre Crossref Toplam Atıf", fontweight="bold", pad=10)
    ax2.set_xlabel("Toplam Atıf Sayısı")
    ax2.set_xlim(0, max(cites_x, default=1) * 1.32)
    ax2.grid(axis="x", alpha=0.25)

    plt.tight_layout()
    plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Grafik kaydedildi: {save_path}")


def plot_intellectual_timeline(
    timeline_data: Dict[str, Any],
    thinkers: List[Dict[str, str]],
    save_path: Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.0, 8.2), gridspec_kw={"height_ratios": [1.25, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # Üst panel: 800+ yıllık Leyse fi'l-İmkân tartışma kronolojisi
    milestones = sorted(timeline_data.get("milestones", []), key=lambda m: int(m["year"]))
    stance_colors = {
        "kurucu": "#b45309",
        "savunu": "#059669",
        "itiraz": "#dc2626",
        "sentez": "#1e3a8a",
        "tasavvuf": "#7c3aed",
        "felsefi_paralel": "#0284c7",
        "elestiri": "#be123c",
        "modern_analiz": "#334155",
    }
    stance_labels = {
        "kurucu": "Kurucu Metin",
        "savunu": "Savunu Risalesi",
        "itiraz": "Kelamî İtiraz",
        "sentez": "Sentez / Şerh",
        "tasavvuf": "Tasavvuf / İrfan",
        "felsefi_paralel": "Felsefi Paralel",
        "elestiri": "Eleştiri (Candide)",
        "modern_analiz": "Modern Akademi",
    }

    # Çakışmayı önlemek için yıl ekseninde sıkıştırılmış sıra indeksi + gerçek yıl etiketi
    xs = np.arange(len(milestones))
    for i, ms in enumerate(milestones):
        col = stance_colors.get(ms["stance"], "#475569")
        side = 1 if i % 2 == 0 else -1
        stem_h = (0.8 + (i % 3) * 0.42) * side
        ax1.plot([i, i], [0, stem_h], color=col, linewidth=1.4, alpha=0.8)
        ax1.scatter([i], [0], color=col, s=62, zorder=5, edgecolors="#ffffff", linewidth=1.0)
        va = "bottom" if side > 0 else "top"
        ax1.text(
            i, stem_h + (0.06 * side),
            f"{ms['year']}\n{ms['scholar']}",
            ha="center", va=va, fontsize=6.7, fontweight="semibold", color="#0f172a",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#f8fafc", edgecolor=col, linewidth=0.7, alpha=0.95),
        )
    ax1.axhline(0, color="#334155", linewidth=1.6)
    ax1.set_ylim(-2.35, 2.35)
    ax1.set_xlim(-0.8, len(milestones) - 0.2)
    ax1.axis("off")
    ax1.set_title("Leyse fi'l-İmkân Tartışması Tarihsel Kronolojisi (524–1984)", fontweight="bold", fontsize=11.5, pad=8)
    handles = [Patch(facecolor=c, label=stance_labels[k]) for k, c in stance_colors.items()]
    ax1.legend(handles=handles, ncol=4, fontsize=7.6, loc="lower center", bbox_to_anchor=(0.5, -0.06), frameon=False)

    # Alt panel: Wikidata'dan çekilen düşünürlerin yaşam aralıkları (MÖ/MS)
    trad_colors = {
        "islam_kelami": "#059669",
        "tasavvuf_irfan": "#7c3aed",
        "bati_felsefesi": "#1e3a8a",
        "sistem_muhendisligi": "#d97706",
    }
    trad_labels = {
        "islam_kelami": "İslam Kelamı",
        "tasavvuf_irfan": "Tasavvuf ve İrfan",
        "bati_felsefesi": "Batı Felsefesi",
        "sistem_muhendisligi": "Sistem Mühendisliği & AI",
    }
    valid_thinkers = []
    for t in thinkers:
        by = t.get("birth_year", "")
        dy = t.get("death_year", "")
        try:
            b_int = int(by) if by != "" else None
            d_int = int(dy) if dy != "" else (2026 if b_int and b_int > 1920 else None)
            if b_int is not None and d_int is not None and d_int >= b_int:
                valid_thinkers.append((b_int, d_int, t["name"], t["tradition"]))
        except ValueError:
            pass
    valid_thinkers.sort(key=lambda x: x[0])

    # Okunabilirlik için 400 yılından sonrasını göster, öncekileri not et
    modern_list = [vt for vt in valid_thinkers if vt[0] >= 400]
    y_pos = np.arange(len(modern_list))
    for i, (b, d, name, trad) in enumerate(modern_list):
        col = trad_colors.get(trad, "#475569")
        width = max(d - b, 18)
        ax2.barh(i, width, left=b, height=0.68, color=col, alpha=0.85)
        ax2.text(d + 14, i, f"{name} ({b}–{d if d < 2026 else '…'})", va="center", fontsize=6.6, color="#0f172a")
    ax2.set_yticks([])
    ax2.set_xlim(420, 2340)
    ax2.set_xlabel("Yıl (MS) — Kaynak: Wikidata (P569 / P570)")
    ax2.set_title("Korpus Düşünürlerinin Tarihsel Yaşam Aralıkları (MS 480–Günümüz)", fontweight="bold", fontsize=11, pad=8)
    ax2.grid(axis="x", alpha=0.25)
    t_handles = [Patch(facecolor=c, label=trad_labels[k]) for k, c in trad_colors.items()]
    ax2.legend(handles=t_handles, ncol=4, fontsize=8.0, loc="lower right")

    plt.tight_layout(h_pad=2.0)
    plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Grafik kaydedildi: {save_path}")


def plot_pomdp_heatmap(pomdp_rows: List[Dict[str, str]], save_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    save_path.parent.mkdir(parents=True, exist_ok=True)
    priors = sorted({float(r["prior_husnuzan"]) for r in pomdp_rows})
    thresholds = sorted({float(r["exit_threshold"]) for r in pomdp_rows})
    reward_mat = np.zeros((len(priors), len(thresholds)))
    prem_mat = np.zeros((len(priors), len(thresholds)))

    p_idx = {p: i for i, p in enumerate(priors)}
    t_idx = {t: j for j, t in enumerate(thresholds)}
    for r in pomdp_rows:
        i = p_idx[float(r["prior_husnuzan"])]
        j = t_idx[float(r["exit_threshold"])]
        reward_mat[i, j] = float(r["bayes_avg_reward"])
        prem_mat[i, j] = float(r["premature_exit_pct"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2))
    fig.patch.set_facecolor("#ffffff")

    im1 = ax1.imshow(reward_mat, origin="lower", aspect="auto", cmap="viridis")
    ax1.set_xticks(range(len(thresholds)))
    ax1.set_xticklabels([f"{t:.2f}" for t in thresholds], fontsize=7.5, rotation=45)
    ax1.set_yticks(range(len(priors)))
    ax1.set_yticklabels([f"{p:.2f}" for p in priors], fontsize=7.8)
    ax1.set_xlabel("Yön Değiştirme Eşiği (exit_threshold)")
    ax1.set_ylabel("Önsel Güven (prior_husnuzan)")
    ax1.set_title("POMDP Ortalama Ödül Isı Haritası (36.300 Bölüm)", fontweight="bold", pad=10)
    cb1 = fig.colorbar(im1, ax=ax1, pad=0.02)
    cb1.set_label("Ortalama Ödül")

    # Optimum bölgeyi işaretle
    best_i, best_j = np.unravel_index(np.argmax(reward_mat), reward_mat.shape)
    ax1.scatter([best_j], [best_i], marker="*", s=260, color="#fbbf24", edgecolors="#111827", linewidth=1.2, zorder=6)

    im2 = ax2.imshow(prem_mat, origin="lower", aspect="auto", cmap="magma_r")
    ax2.set_xticks(range(len(thresholds)))
    ax2.set_xticklabels([f"{t:.2f}" for t in thresholds], fontsize=7.5, rotation=45)
    ax2.set_yticks(range(len(priors)))
    ax2.set_yticklabels([f"{p:.2f}" for p in priors], fontsize=7.8)
    ax2.set_xlabel("Yön Değiştirme Eşiği (exit_threshold)")
    ax2.set_ylabel("Önsel Güven (prior_husnuzan)")
    ax2.set_title("Hikmetli Yoldan Erken Terk Oranı (%)", fontweight="bold", pad=10)
    cb2 = fig.colorbar(im2, ax=ax2, pad=0.02)
    cb2.set_label("Erken Terk (%)")

    plt.tight_layout()
    plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Grafik kaydedildi: {save_path}")


def plot_knowledge_graph(kg: Dict[str, Any], save_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    save_path.parent.mkdir(parents=True, exist_ok=True)
    nodes = kg.get("nodes", [])
    edges = kg.get("edges", [])

    layers: defaultdict[int, List[Dict[str, Any]]] = defaultdict(list)
    for nd in nodes:
        layers[int(nd["layer"])].append(nd)

    layer_titles = {
        0: "Kur'an\nTemaları",
        1: "Düşünürler\n(Kelam/İrfan/Batı)",
        2: "Klasik & Felsefi\nKavramlar",
        3: "Sistem Bilimi\nModelleri",
        4: "Python\nSimülasyonları",
    }
    cat_colors = {
        "quran_theme": ("#b45309", "#fef3c7"),
        "thinker": ("#1e3a8a", "#dbeafe"),
        "classical_concept": ("#047857", "#d1fae5"),
        "philosophy_concept": ("#0284c7", "#e0f2fe"),
        "systems_model": ("#7c3aed", "#ede9fe"),
        "simulation_module": ("#334155", "#e2e8f0"),
    }

    fig, ax = plt.subplots(figsize=(15.0, 9.2))
    fig.patch.set_facecolor("#ffffff")
    ax.axis("off")

    pos: Dict[str, tuple[float, float]] = {}
    x_positions = [0.08, 0.29, 0.51, 0.72, 0.92]
    for lyr in range(5):
        items = layers[lyr]
        n = max(1, len(items))
        ys = np.linspace(0.88, 0.08, n)
        for nd, y in zip(items, ys):
            pos[nd["id"]] = (x_positions[lyr], float(y))
        ax.text(x_positions[lyr], 0.96, layer_titles[lyr], ha="center", va="center",
                fontsize=9.8, fontweight="bold", color="#0f172a")

    rel_colors = {
        "grounded_in": "#b45309",
        "formulizes": "#1e3a8a",
        "defends": "#059669",
        "critiques": "#dc2626",
        "synthesizes": "#0284c7",
        "parallels": "#64748b",
        "analogizes_to": "#7c3aed",
        "simulated_by": "#334155",
    }
    for ed in edges:
        s, t = ed["source"], ed["target"]
        if s not in pos or t not in pos:
            continue
        x1, y1 = pos[s]
        x2, y2 = pos[t]
        col = rel_colors.get(ed["relation"], "#94a3b8")
        ax.plot([x1, x2], [y1, y2], color=col, alpha=0.35, linewidth=1.15, zorder=1)

    for nd in nodes:
        x, y = pos[nd["id"]]
        ec, fc = cat_colors.get(nd["category"], ("#334155", "#f1f5f9"))
        w = 0.145 if nd["layer"] in (0, 2, 3) else (0.13 if nd["layer"] == 1 else 0.145)
        h = 0.044 if nd["layer"] == 1 else 0.056
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2), w, h,
            boxstyle="round,pad=0.004,rounding_size=0.008",
            linewidth=1.1, edgecolor=ec, facecolor=fc, zorder=3,
        )
        ax.add_patch(box)
        ax.text(x, y, nd["label"], ha="center", va="center",
                fontsize=5.9 if nd["layer"] == 1 else 6.6,
                fontweight="semibold", color="#0f172a", zorder=4)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.01, 1.0)
    ax.set_title(
        f"Leyse fi'l-İmkân Kavramsal Bilgi Grafı ({len(nodes)} Düğüm, {len(edges)} İlişki)",
        fontweight="bold", fontsize=13, pad=12,
    )
    plt.tight_layout()
    plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Grafik kaydedildi: {save_path}")


# ---------------------------------------------------------------------------
# 3. Özet İstatistik JSON ve Web Veri Paketi (web/data_bundle.js)
# ---------------------------------------------------------------------------
def build_summary_and_web_bundle(data_dir: Path, web_dir: Path) -> Dict[str, Any]:
    quran = _read_csv(data_dir / "processed" / "quran_verses.csv")
    thinkers = _read_csv(data_dir / "processed" / "thinkers_corpus.csv")
    scholarly = _read_csv(data_dir / "processed" / "scholarly_works.csv")
    arxiv = _read_csv(data_dir / "processed" / "arxiv_papers.csv")
    books = _read_csv(data_dir / "processed" / "classic_books.csv")
    timeline = _read_json(data_dir / "curated" / "kalam_debate_timeline.json")
    kg = _read_json(data_dir / "curated" / "concept_knowledge_graph.json")
    pomdp_grid = _read_csv(data_dir / "simulations" / "pomdp_sensitivity_grid.csv")
    ctrl_metrics = _read_csv(data_dir / "simulations" / "stochastic_control_metrics.csv")
    mas_metrics = _read_csv(data_dir / "simulations" / "multi_agent_grid_metrics.csv")
    sa_sweep = _read_csv(data_dir / "simulations" / "sa_parameter_sweep.csv")
    pareto_ds = _read_csv(data_dir / "simulations" / "pareto_worlds_dataset.csv")
    dag_ds = _read_csv(data_dir / "simulations" / "causal_dag_counterfactuals.csv")

    quran_themes = dict(Counter(r["theme"] for r in quran))
    thinker_traditions = dict(Counter(r["tradition"] for r in thinkers))
    scholarly_topics = dict(Counter(r["topic"] for r in scholarly))
    arxiv_topics = dict(Counter(r["topic"] for r in arxiv))
    total_citations = sum(int(r.get("citation_count") or 0) for r in scholarly)

    top_cited = sorted(scholarly, key=lambda r: -int(r.get("citation_count") or 0))[:15]
    top_arxiv = sorted(arxiv, key=lambda r: r.get("published_date", ""), reverse=True)[:10]

    # Simülasyon KPI'ları
    sa_success_rate = (
        round(sum(int(r["reached_global"]) for r in sa_sweep) / max(1, len(sa_sweep)) * 100.0, 1)
        if sa_sweep else 0.0
    )
    pareto_count = sum(int(r["is_pareto"]) for r in pareto_ds)
    dag_beneficial_pct = (
        round(sum(int(r["delay_beneficial"]) for r in dag_ds) / max(1, len(dag_ds)) * 100.0, 1)
        if dag_ds else 0.0
    )
    best_pomdp = max(pomdp_grid, key=lambda r: float(r["bayes_avg_reward"])) if pomdp_grid else {}
    ctrl_mid = [r for r in ctrl_metrics if r.get("sigma_v") == "1.35"]
    mas_canonical = [r for r in mas_metrics if r.get("sweep_type") == "canonical_regime"]

    summary: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "quran_verses": len(quran),
            "thinkers": len(thinkers),
            "thinkers_with_wikidata": sum(bool(r.get("wikidata_id")) for r in thinkers),
            "scholarly_crossref": len(scholarly),
            "arxiv_papers": len(arxiv),
            "classic_books": len(books),
            "kalam_milestones": len(timeline.get("milestones", [])),
            "knowledge_graph_nodes": len(kg.get("nodes", [])),
            "knowledge_graph_edges": len(kg.get("edges", [])),
            "total_citations": total_citations,
            "simulation_records": len(sa_sweep) + len(pomdp_grid) + len(pareto_ds) + len(dag_ds) + len(ctrl_metrics) + len(mas_metrics),
        },
        "distributions": {
            "quran_themes": quran_themes,
            "thinker_traditions": thinker_traditions,
            "scholarly_topics": scholarly_topics,
            "arxiv_topics": arxiv_topics,
        },
        "simulation_highlights": {
            "sa_global_reach_pct": sa_success_rate,
            "sa_sweep_runs": len(sa_sweep),
            "pomdp_grid_cells": len(pomdp_grid),
            "pomdp_best_cell": best_pomdp,
            "pareto_total_worlds": len(pareto_ds),
            "pareto_optimal_worlds": pareto_count,
            "dag_trials": len(dag_ds),
            "dag_beneficial_pct": dag_beneficial_pct,
            "stochastic_control_sigma135": ctrl_mid,
            "multi_agent_regimes": mas_canonical,
        },
        "top_cited_crossref": top_cited,
        "recent_arxiv": top_arxiv,
    }
    _write_json(data_dir / "processed" / "analytics_summary.json", summary)

    # Etkileşimli statik web gezgini için tek dosya JS veri paketi (file:// uyumlu)
    web_dir.mkdir(parents=True, exist_ok=True)
    bundle_payload = {
        "summary": summary,
        "quran": quran,
        "thinkers": thinkers,
        "timeline": timeline.get("milestones", []),
        "scholarly": scholarly,
        "arxiv": arxiv,
        "books": books,
        "kg_counts": {
            "nodes": len(kg.get("nodes", [])),
            "edges": len(kg.get("edges", [])),
        },
    }
    js_path = web_dir / "data_bundle.js"
    with js_path.open("w", encoding="utf-8") as f:
        f.write("// Otomatik üretildi: src/dataset_analytics.py — elle düzenlemeyiniz.\n")
        f.write("window.LEYSE_DATA = ")
        json.dump(bundle_payload, f, ensure_ascii=False)
        f.write(";\n")
    print(f"Web veri paketi kaydedildi: {js_path} ({js_path.stat().st_size / 1024:.1f} KB)")
    return summary


def generate_all_analytics(data_dir: Path, charts_dir: Path, web_dir: Path) -> Dict[str, Any]:
    scholarly = _read_csv(data_dir / "processed" / "scholarly_works.csv")
    arxiv = _read_csv(data_dir / "processed" / "arxiv_papers.csv")
    thinkers = _read_csv(data_dir / "processed" / "thinkers_corpus.csv")
    timeline = _read_json(data_dir / "curated" / "kalam_debate_timeline.json")
    kg = _read_json(data_dir / "curated" / "concept_knowledge_graph.json")
    pomdp_rows = _read_csv(data_dir / "simulations" / "pomdp_sensitivity_grid.csv")

    if scholarly or arxiv:
        plot_bibliometric_trends(scholarly, arxiv, charts_dir / "bibliometric_trends.png")
    if timeline and thinkers:
        plot_intellectual_timeline(timeline, thinkers, charts_dir / "intellectual_timeline.png")
    if pomdp_rows:
        plot_pomdp_heatmap(pomdp_rows, charts_dir / "pomdp_sensitivity_heatmap.png")
    if kg:
        plot_knowledge_graph(kg, charts_dir / "knowledge_graph_map.png")

    summary = build_summary_and_web_bundle(data_dir, web_dir)
    data_pipeline.write_manifest(data_dir)
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Leyse fi'l-İmkân veri ve bibliyometri analitik motoru.")
    parser.add_argument("--all", action="store_true", help="Simülasyon taramaları + grafikler + web paketi + manifest")
    parser.add_argument("--sweeps-only", action="store_true", help="Yalnızca data/simulations/ CSV taramalarını üret")
    parser.add_argument("--analytics-only", action="store_true", help="Yalnızca analitik grafikleri ve web paketini üret")
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data_dir = REPO_ROOT / "data"
    charts_dir = REPO_ROOT / "assets" / "charts"
    web_dir = REPO_ROOT / "web"

    run_sweeps = args.all or args.sweeps_only or (not args.sweeps_only and not args.analytics_only)
    run_analytics = args.all or args.analytics_only or (not args.sweeps_only and not args.analytics_only)

    if run_sweeps:
        export_simulation_datasets(data_dir, seed=args.seed)
    if run_analytics:
        generate_all_analytics(data_dir, charts_dir, web_dir)


if __name__ == "__main__":
    main()
