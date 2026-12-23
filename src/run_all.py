"""
Tüm Simülasyonları Tek Komutla Çalıştırıcı
==========================================
Depodaki altı sistem mühendisliği simülasyonunu sırayla çalıştırır ve
tüm grafikleri belirtilen çıktı klasörüne (varsayılan: assets/charts/) kaydeder.
İsteğe bağlı olarak büyük ölçekli simülasyon veri setlerini (`--export-data`)
ve bibliyometrik/bilgi-grafı analiz grafiklerini (`--analytics`) de üretir.

Kullanım:
    python src/run_all.py
    python src/run_all.py --export-data --analytics
    python src/run_all.py --out assets/charts --seed 42
    python src/run_all.py --no-plot
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Hem `python src/run_all.py` hem de `python -m src.run_all` kullanımını destekle
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import (  # noqa: E402
    causal_dag_intervention,
    local_vs_global_optimum,
    multi_agent_ecosystem,
    pareto_multi_objective,
    pomdp_partial_observability,
    stochastic_control_tevekkul,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tüm Leyse fi'l-İmkân simülasyonlarını çalıştırır.")
    parser.add_argument(
        "--out",
        type=str,
        default=str(REPO_ROOT / "assets" / "charts"),
        help="Grafiklerin kaydedileceği klasör (varsayılan: assets/charts)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Rastgelelik tohumu (varsayılan: 42)")
    parser.add_argument("--no-plot", action="store_true", help="Grafik üretmeden yalnızca özet yazdır")
    parser.add_argument(
        "--export-data",
        action="store_true",
        help="Büyük ölçekli simülasyon CSV veri setlerini data/simulations/ altına kaydet",
    )
    parser.add_argument(
        "--analytics",
        action="store_true",
        help="Bibliyometrik grafikleri, web/data_bundle.js ve data/manifest.json dosyalarını güncelle",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out)
    if not args.no_plot:
        out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Lokal Minimum vs. Küresel Optimum
    local_min, global_min = local_vs_global_optimum.find_true_extrema()
    gd = local_vs_global_optimum.run_gradient_descent(x0=-2.8, steps=600)
    sa = local_vs_global_optimum.run_simulated_annealing(x0=-2.8, steps=600, seed=args.seed)
    local_vs_global_optimum.print_summary(-2.8, gd, sa, local_min, global_min)
    if not args.no_plot:
        local_vs_global_optimum.plot_results(
            gd, sa, local_min, global_min, str(out_dir / "local_vs_global.png")
        )
    print()

    # 2. POMDP ve Bayesyen İnanç Güncellemesi
    cfg = pomdp_partial_observability.SimulationConfig()
    pomdp_partial_observability.run_monte_carlo(cfg, trials=1000, seed=args.seed)
    if not args.no_plot:
        pomdp_partial_observability.plot_sample_traces(
            cfg, seed=args.seed, save_path=str(out_dir / "pomdp_belief.png")
        )
    print()

    # 3. Çok Amaçlı Pareto Optimalitesi
    ev = pareto_multi_objective.run_simulation(samples=3500, seed=args.seed)
    pareto_multi_objective.print_summary(ev)
    if not args.no_plot:
        pareto_multi_objective.plot_results(ev, str(out_dir / "pareto_frontier.png"))
    print()

    # 4. Nedensellik Ağı (DAG) ve Karşı-Olgusal Müdahale
    dag = causal_dag_intervention.simulate_counterfactuals(trials=2000, seed=args.seed)
    causal_dag_intervention.print_summary(dag)
    if not args.no_plot:
        causal_dag_intervention.plot_results(dag, str(out_dir / "causal_dag.png"))
    print()

    # 5. Stokastik Optimal Kontrol (Kalman-LQR: u_t vs. w_t)
    ctrl_summary = stochastic_control_tevekkul.simulate_control_policies(trials=800, seed=args.seed)
    stochastic_control_tevekkul.print_summary(ctrl_summary)
    if not args.no_plot:
        stochastic_control_tevekkul.plot_results(ctrl_summary, str(out_dir / "stochastic_control.png"))
    print()

    # 6. Çok Ajanlı Ekosistem (Özgür İrade, Sünnetullah ve Ahlaki Tekâmül)
    mas_results = multi_agent_ecosystem.run_ecosystem_comparison(trials=25, seed=args.seed)
    multi_agent_ecosystem.print_summary(mas_results)
    if not args.no_plot:
        multi_agent_ecosystem.plot_results(mas_results, str(out_dir / "multi_agent_emergence.png"))

    if args.export_data or args.analytics:
        from src import dataset_analytics

        print()
        if args.export_data:
            dataset_analytics.export_simulation_datasets(REPO_ROOT / "data", seed=args.seed)
        if args.analytics:
            dataset_analytics.generate_all_analytics(REPO_ROOT / "data", out_dir, REPO_ROOT / "web")


if __name__ == "__main__":
    main()
