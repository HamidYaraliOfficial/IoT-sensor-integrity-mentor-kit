#!/usr/bin/env python3
"""Build paper figures directly from the reproduced result CSV tables."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def save(fig: plt.Figure, out: Path, stem: str) -> None:
    fig.savefig(out / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(out / f"{stem}.svg", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Figure 1: split protocol sensitivity. Missing random-split event metrics
    # are intentionally left absent, not imputed as zero.
    split_names = ["Random within-capture", "Chronological 80/20", "LOCO capture holdout"]
    point = [0.986870, 0.464158, 0.716621]
    event = [np.nan, 0.387302, 0.495897]
    etapr = [np.nan, 0.667245, 0.671594]
    x = np.arange(len(split_names))
    width = 0.24
    fig, ax = plt.subplots(figsize=(10.2, 5.7))
    ax.bar(x - width, point, width, label="Point F1")
    ax.bar(x, event, width, label="Event F1")
    ax.bar(x + width, etapr, width, label="eTaPR F1")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.08)
    ax.set_xticks(x, split_names, rotation=10, ha="right")
    ax.set_title("HAI 21.03: performance depends on the validation protocol")
    ax.legend(ncols=3, frameon=False, loc="upper right")
    ax.grid(axis="y", alpha=0.25)
    ax.text(0 - width, point[0] + 0.025, f"{point[0]:.3f}", ha="center", fontsize=9)
    for i in [1, 2]:
        for off, val in [(-width, point[i]), (0, event[i]), (width, etapr[i])]:
            ax.text(i + off, val + 0.025, f"{val:.3f}", ha="center", fontsize=8)
    ax.text(0, -0.22, "Random-split event metrics are not reported: its test rows are temporally interleaved.",
            transform=ax.transAxes, ha="left", va="top", fontsize=8)
    fig.subplots_adjust(bottom=0.27)
    save(fig, args.output_dir, "Figure_3_HAI_split_protocol_sensitivity")

    # Figure 2: matched global/local and level/temporal ablation.
    variants = ["P4-only input\nlevels", "P4-only input\ntemporal", "All P1-P4\nlevels", "All P1-P4\ntemporal"]
    p = [0.393623, 0.479178, 0.530570, 0.716621]
    e = [0.227609, 0.245350, 0.446513, 0.495897]
    t = [0.415615, 0.435680, 0.580209, 0.671594]
    x = np.arange(len(variants))
    fig, ax = plt.subplots(figsize=(10.2, 5.7))
    w = 0.24
    ax.bar(x - w, p, w, label="Point F1")
    ax.bar(x, e, w, label="Event F1")
    ax.bar(x + w, t, w, label="eTaPR F1")
    ax.set_xticks(x, variants)
    ax.set_ylabel("Score")
    ax.set_ylim(0, 0.82)
    ax.set_title("HAI 21.03: global-attack input-scope and temporal ablation")
    ax.legend(ncols=3, frameon=False)
    ax.grid(axis="y", alpha=0.25)
    for i, series in enumerate([p, e, t]):
        for j, v in enumerate(series):
            off = [-w, 0, w][i]
            ax.text(j + off, v + 0.016, f"{v:.3f}", ha="center", fontsize=8)
    save(fig, args.output_dir, "Figure_2_HAI_global_temporal_feature_ablation")

    # Figure 3: Extra Trees operating point trade-off.
    d = pd.read_csv(args.data_dir / "HAI_temporal_LOCO_threshold_summary.csv").sort_values("threshold")
    fig, ax = plt.subplots(figsize=(9.8, 5.7))
    ax.plot(d.threshold, d.f1_mean, marker="o", linewidth=2, label="Point F1")
    ax.plot(d.threshold, d.event_f1_mean, marker="s", linewidth=2, label="Event F1")
    ax.plot(d.threshold, d.eTaPR_f1_mean, marker="^", linewidth=2, label="eTaPR F1")
    ax.set_xlabel("Fixed probability threshold")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 0.82)
    ax.set_xticks(d.threshold, [f"{v:.2f}" for v in d.threshold])
    ax.set_title("HAI 21.03: threshold choice changes point and event rankings")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, ncols=3, loc="upper right")
    ax2 = ax.twinx()
    ax2.plot(d.threshold, d.false_positive_rate_mean, linestyle="--", marker="d", label="FPR")
    ax2.set_ylabel("False-positive rate")
    ax2.set_ylim(0, max(0.10, d.false_positive_rate_mean.max() * 1.18))
    ax2.legend(frameon=False, loc="center right")
    save(fig, args.output_dir, "Figure_1_HAI_threshold_operating_points")

    # Figure 4: BATADAL PCA calibration budget.
    b = pd.read_csv(args.data_dir / "BATADAL_all_operating_points.csv")
    b = b[b.model.eq("pca_reconstruction")].sort_values("nominal_normal_calibration_fpr")
    budgets = b.nominal_normal_calibration_fpr.to_numpy() * 100
    fig, ax = plt.subplots(figsize=(9.8, 5.7))
    ax.plot(budgets, b.f1, marker="o", linewidth=2, label="Point F1")
    ax.plot(budgets, b.event_f1, marker="s", linewidth=2, label="Event F1")
    ax.plot(budgets, b.eTaPR_f1, marker="^", linewidth=2, label="eTaPR F1")
    ax.set_xlabel("Nominal source-normal calibration budget (%)")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 0.82)
    ax.set_xticks(budgets, [f"{v:g}" for v in budgets])
    ax.set_title("BATADAL: calibration budget and event-level trade-offs")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, ncols=3, loc="upper right")
    ax2 = ax.twinx()
    ax2.plot(budgets, b.false_positive_rate, linestyle="--", marker="d", label="Target FPR")
    ax2.set_ylabel("Target false-positive rate")
    ax2.set_ylim(0, max(0.10, b.false_positive_rate.max() * 1.18))
    ax2.legend(frameon=False, loc="center right")
    save(fig, args.output_dir, "Figure_4_BATADAL_PCA_calibration_tradeoff")

    # Figure 5: incremental PID contribution (not a claim of significance).
    ptab = pd.read_csv(args.data_dir / "HAI_PID_LOCO_summary.csv")
    ptab = ptab[ptab.threshold.eq(0.75)]
    order = ["physics_only", "global_temporal_only", "global_temporal_plus_physics"]
    ptab = ptab.set_index("feature_variant").loc[order]
    labels = ["Control-loop\nfeatures only", "Global temporal\nonly", "Temporal +\nadapted control-loop"]
    x = np.arange(3)
    fig, ax = plt.subplots(figsize=(9.2, 5.6))
    ax.bar(x - 0.24, ptab.f1_mean, 0.24, yerr=ptab.f1_sd, capsize=3, label="Point F1")
    ax.bar(x, ptab.event_f1_mean, 0.24, yerr=ptab.event_f1_sd, capsize=3, label="Event F1")
    ax.bar(x + 0.24, ptab.eTaPR_f1_mean, 0.24, label="eTaPR F1")
    ax.set_xticks(x, labels)
    ax.set_ylabel("Score (mean across five held-out captures)")
    ax.set_ylim(0, 0.9)
    ax.set_title("HAI 21.03: adapted control-loop feature ablation at threshold 0.75")
    ax.legend(frameon=False, ncols=3)
    ax.grid(axis="y", alpha=0.25)
    save(fig, args.output_dir, "Figure_5_HAI_PID_feature_ablation")

    print(f"Created {len(list(args.output_dir.glob('Figure_*.png')))} PNG and {len(list(args.output_dir.glob('Figure_*.svg')))} SVG figures in {args.output_dir}")

if __name__ == "__main__":
    main()
