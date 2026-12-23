"""Leyse fi'l-İmkân simülasyon modülleri için birim testleri (6 modül)."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import (  # noqa: E402
    causal_dag_intervention as dag,
    local_vs_global_optimum as opt,
    multi_agent_ecosystem as mas,
    pareto_multi_objective as pareto,
    pomdp_partial_observability as pomdp,
    stochastic_control_tevekkul as ctrl,
)


class TestLocalVsGlobalOptimum(unittest.TestCase):
    def test_global_minimum_is_deeper_than_local(self) -> None:
        local_min, global_min = opt.find_true_extrema()
        self.assertLess(local_min[0], 0.0)
        self.assertGreater(global_min[0], 0.0)
        self.assertLess(global_min[1], local_min[1] - 4.0)

    def test_simulated_annealing_beats_gradient_descent(self) -> None:
        gd = opt.run_gradient_descent(x0=-2.8, steps=600)
        sa = opt.run_simulated_annealing(x0=-2.8, steps=600, seed=42)
        self.assertEqual(gd.uphill_accepted, 0)
        self.assertGreater(sa.uphill_accepted, 0)
        self.assertLess(sa.best_cost, gd.best_cost - 4.0)


class TestPomdpPartialObservability(unittest.TestCase):
    def test_bayes_update_stays_within_probability_bounds(self) -> None:
        cfg = pomdp.SimulationConfig()
        b = 0.5
        for t in range(cfg.horizon):
            b_pos = pomdp.bayes_update(b, obs=1, t=t, cfg=cfg)
            b_neg = pomdp.bayes_update(b, obs=0, t=t, cfg=cfg)
            self.assertGreaterEqual(b_pos, 0.0)
            self.assertLessEqual(b_pos, 1.0)
            self.assertGreaterEqual(b_neg, 0.0)
            self.assertLessEqual(b_neg, 1.0)
            self.assertGreater(b_pos, b_neg)

    def test_bayesian_outperforms_myopic_and_trails_oracle(self) -> None:
        cfg = pomdp.SimulationConfig()
        rng = np.random.default_rng(123)
        results = [pomdp.run_single_episode(cfg, rng) for _ in range(500)]
        myopic_avg = float(np.mean([r["myopic_reward"] for r in results]))
        bayes_avg = float(np.mean([r["bayes_reward"] for r in results]))
        oracle_avg = float(np.mean([r["oracle_reward"] for r in results]))
        self.assertGreater(bayes_avg, myopic_avg)
        self.assertLessEqual(bayes_avg, oracle_avg + 1e-9)


class TestParetoMultiObjective(unittest.TestCase):
    def test_pareto_frontier_contains_no_dominated_points(self) -> None:
        pts = np.array(
            [
                [0.9, 0.2],
                [0.5, 0.5],
                [0.2, 0.9],
                [0.4, 0.4],  # dominated by [0.5, 0.5]
                [0.1, 0.8],  # dominated by [0.2, 0.9]
            ]
        )
        mask = pareto.compute_pareto_mask(pts)
        np.testing.assert_array_equal(mask, np.array([True, True, True, False, False]))

    def test_balanced_world_is_pareto_optimal_and_beats_comfort_only(self) -> None:
        ev = pareto.run_simulation(samples=1200, seed=42)
        self.assertTrue(bool(ev.pareto_mask[ev.balanced_idx]))
        bal_mean = float(np.mean(ev.objectives[ev.balanced_idx]))
        com_mean = float(np.mean(ev.objectives[ev.comfort_idx]))
        self.assertGreater(bal_mean, com_mean + 0.4)


class TestCausalDagIntervention(unittest.TestCase):
    def test_local_cost_yields_positive_global_counterfactual_gain(self) -> None:
        summary = dag.simulate_counterfactuals(trials=1500, seed=42)
        self.assertLess(summary.local_diff_mean, 0.0)
        self.assertGreater(summary.global_diff_mean, 0.0)
        self.assertGreater(summary.net_beneficial_rate, 60.0)


class TestStochasticControlTevekkul(unittest.TestCase):
    def test_gains_are_finite_and_positive(self) -> None:
        cfg = ctrl.ControlConfig()
        k = ctrl.compute_lqr_gain(cfg.a, cfg.b, cfg.q_state, cfg.r_control)
        l = ctrl.compute_kalman_gain(cfg.a, cfg.sigma_w, cfg.sigma_v)
        self.assertTrue(math.isfinite(k) and k > 0.0)
        self.assertTrue(math.isfinite(l) and 0.0 < l < 1.0)

    def test_kalman_lqr_beats_passive_and_overcontrol(self) -> None:
        summary = ctrl.simulate_control_policies(trials=400, seed=42)
        passive_c = summary.stats["passive"].mean_total_cost
        over_c = summary.stats["overcontrol"].mean_total_cost
        lqr_c = summary.stats["tevekkul_lqr"].mean_total_cost
        oracle_c = summary.stats["oracle"].mean_total_cost
        self.assertLess(lqr_c, passive_c * 0.25)
        self.assertLess(lqr_c, over_c * 0.65)
        self.assertGreaterEqual(lqr_c, oracle_c * 0.95)


class TestMultiAgentEcosystem(unittest.TestCase):
    def test_balanced_regime_achieves_highest_hikmet_score(self) -> None:
        results = mas.run_ecosystem_comparison(trials=15, seed=42)
        bal = results["balanced_hikmet"]
        zfw = results["zero_free_will"]
        chs = results["chaotic_laws"]
        hyp = results["hyper_intervention"]

        self.assertGreater(bal.moral_virtue_index, zfw.moral_virtue_index + 0.3)
        self.assertGreater(bal.social_welfare, chs.social_welfare + 0.3)
        self.assertGreater(bal.system_resilience, hyp.system_resilience + 0.3)
        self.assertGreater(bal.hikmet_emergence_score, zfw.hikmet_emergence_score)
        self.assertGreater(bal.hikmet_emergence_score, chs.hikmet_emergence_score)
        self.assertGreater(bal.hikmet_emergence_score, hyp.hikmet_emergence_score)


if __name__ == "__main__":
    unittest.main()
