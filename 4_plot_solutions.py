#!/usr/bin/env python3
"""
4_plot_anchor_net.py - 2D Matplotlib comparison of 4 UWB network adjustment solutions.

Reads:
  - ./RESULT/sol*.csv
  - ./RESULT/observation.csv

Draws 4 separate 2D subplots at identical 1:1 metric scale showing:
  - Adjusted anchor positions (FIXED vs FREE) and IDs
  - Inter-anchor observation links
  - 1-sigma error ellipses (scaled by --ellipse-scale for visibility)
  - Graphic scale bar in meters
"""

import argparse
from pathlib import Path
from typing import List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.patches import Ellipse, Rectangle


class AnchorNetPlotter:
    """Loads RESULT/sol*.csv and observation.csv and plots 4 equal-scale 2D subplots."""

    def __init__(self, indir: Path, obs_file: str = "observation.csv") -> None:
        self.indir = indir
        self.obs_path = indir / obs_file
        self.sol_files: List[Path] = []
        self.solutions: List[Tuple[str, pd.DataFrame]] = []
        self.obs_df = pd.DataFrame()

    def load_data(self) -> None:
        """Load observation.csv and all matching sol*.csv files."""
        self.obs_df = pd.read_csv(self.obs_path)
        self.sol_files = sorted(self.indir.glob("sol*.csv"))
        if not self.sol_files:
            raise FileNotFoundError(f"No 'sol*.csv' files found in {self.indir}")

        self.solutions = [(p.stem, pd.read_csv(p)) for p in self.sol_files[:4]]

    @staticmethod
    def _draw_scale_bar(
        ax: plt.Axes,
        x0: float,
        y0: float,
        length_m: float = 20.0,
        height_m: float = 1.2,
        n_seg: int = 4,
    ) -> None:
        """Draw an alternating black/white graphic scale bar in data units (meters)."""
        seg_len = length_m / n_seg
        for i in range(n_seg):
            face = "#222222" if i % 2 == 0 else "#ffffff"
            rect = Rectangle(
                (x0 + i * seg_len, y0),
                seg_len,
                height_m,
                facecolor=face,
                edgecolor="#222222",
                linewidth=0.8,
                zorder=10,
            )
            ax.add_patch(rect)

        ax.text(x0, y0 - height_m * 0.4, "0", fontsize=7.5, ha="center", va="top")
        ax.text(x0 + length_m / 2, y0 - height_m * 0.4, f"{length_m / 2:g}", fontsize=7.5, ha="center", va="top")
        ax.text(x0 + length_m, y0 - height_m * 0.4, f"{length_m:g} m", fontsize=7.5, ha="center", va="top")

    def _global_bounds(self, pad_x: float = 8.0, pad_y: float = 8.0) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """Compute shared (xlim, ylim) across all solutions so every subplot uses the exact same scale."""
        xs = np.concatenate([df["x_adj_m"].to_numpy() for _, df in self.solutions])
        ys = np.concatenate([df["y_adj_m"].to_numpy() for _, df in self.solutions])
        return (float(xs.min() - pad_x), float(xs.max() + pad_x)), (float(ys.min() - pad_y), float(ys.max() + pad_y))

    def _plot_single(
        self,
        ax: plt.Axes,
        name: str,
        df: pd.DataFrame,
        xlim: Tuple[float, float],
        ylim: Tuple[float, float],
        ellipse_scale: float,
        scale_bar_m: float,
        show_labels: bool,
    ) -> None:
        """Render one adjustment solution onto a 2D Axes."""
        lut = df.set_index("anchor_id")

        # 1. Observation links
        p1 = lut.loc[self.obs_df["from_id"], ["x_adj_m", "y_adj_m"]].to_numpy()
        p2 = lut.loc[self.obs_df["to_id"], ["x_adj_m", "y_adj_m"]].to_numpy()
        segments = np.stack([p1, p2], axis=1)
        lc = LineCollection(segments, colors="#2ca02c", linewidths=0.7, alpha=0.45, zorder=1, label="Observed Link")
        ax.add_collection(lc)

        # 2. Error ellipses (1-sigma scaled by ellipse_scale)
        free_df = df[df["status"] == "FREE"]
        for i, r in enumerate(free_df.itertuples(index=False)):
            ell = Ellipse(
                xy=(r.x_adj_m, r.y_adj_m),
                width=2.0 * r.a_m * ellipse_scale,
                height=2.0 * r.b_m * ellipse_scale,
                angle=r.theta_deg,
                facecolor="#ff7f0e",
                edgecolor="#d62728",
                linewidth=0.9,
                alpha=0.28,
                zorder=3,
                label=f"1σ Error Ellipse (×{ellipse_scale:g})" if i == 0 else None,
            )
            ax.add_patch(ell)

        # 3. Anchors (FREE vs FIXED)
        fixed_df = df[df["status"] == "FIXED"]
        if not free_df.empty:
            ax.scatter(
                free_df["x_adj_m"], free_df["y_adj_m"],
                c="#1f77b4", marker="o", s=24, zorder=4, label="Free Anchor",
            )
        if not fixed_df.empty:
            ax.scatter(
                fixed_df["x_adj_m"], fixed_df["y_adj_m"],
                c="#d62728", marker="^", s=55, edgecolors="black", linewidths=0.6, zorder=5, label="Fixed Anchor",
            )

        if show_labels:
            for r in df.itertuples(index=False):
                dy_txt = 1.1 if r.side == "L" else -1.6
                ax.text(r.x_adj_m, r.y_adj_m + dy_txt, r.anchor_id, fontsize=6.2, ha="center", va="center", color="#222222", zorder=6)

        # 4. Equal scale, grid, and graphic scale bar
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, linestyle=":", linewidth=0.6, alpha=0.7)

        bar_x = xlim[0] + 4.0
        bar_y = ylim[0] + 2.5
        self._draw_scale_bar(ax, bar_x, bar_y, length_m=scale_bar_m, height_m=1.1)

        max_a = float(df["a_m"].max())
        ax.set_title(f"{name}  (max 1σ a = {max_a:.3f} m)", fontsize=10, fontweight="bold")
        ax.set_xlabel("X (m)", fontsize=8.5)
        ax.set_ylabel("Y (m)", fontsize=8.5)
        ax.legend(loc="upper left", fontsize=7.5, framealpha=0.85)

    def plot_all(
        self,
        out_prefix: Path,
        ellipse_scale: float = 10.0,
        scale_bar_m: float = 20.0,
        layout: str = "2x2",
        show_labels: bool = True,
        show: bool = False,
    ) -> None:
        """Create 4-subplot figure with identical metric scale and save PNG + SVG."""
        if not self.solutions:
            self.load_data()

        if layout == "4x1":
            fig, axes = plt.subplots(4, 1, figsize=(14, 14), sharex=True, sharey=True, dpi=150)
        else:
            fig, axes = plt.subplots(2, 2, figsize=(16, 9), sharex=True, sharey=True, dpi=150)

        axes_flat = np.ravel(axes)
        xlim, ylim = self._global_bounds(pad_x=8.0, pad_y=10.0)

        for ax, (name, df) in zip(axes_flat, self.solutions):
            self._plot_single(ax, name, df, xlim, ylim, ellipse_scale, scale_bar_m, show_labels)

        for ax in axes_flat[len(self.solutions):]:
            ax.axis("off")

        fig.suptitle(
            f"UWB U-Corridor Network Adjustment — 4 Solutions (Error Ellipses ×{ellipse_scale:g})",
            fontsize=13,
            fontweight="bold",
        )
        plt.tight_layout()

        out_prefix.parent.mkdir(parents=True, exist_ok=True)
        for ext in (".png", ".svg"):
            out_path = out_prefix.with_suffix(ext)
            fig.savefig(out_path, dpi=300, bbox_inches="tight")
            print(f"[INFO] Saved plot : {out_path}")

        if show:
            plt.show()
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Plot 4 UWB adjustment solutions (anchors, links, error ellipses, scale bar).")
    p.add_argument("--indir", type=Path, default=Path("./RESULT"), help="Directory with sol*.csv & observation.csv (default: ./RESULT)")
    p.add_argument("--outdir", type=Path, default=Path("./RESULT"), help="Output directory for plots (default: ./RESULT)")
    p.add_argument("--ellipse-scale", type=float, default=10.0, help="Error ellipse exaggeration factor (default: 10.0)")
    p.add_argument("--scale-bar", type=float, default=20.0, help="Graphic scale bar length in meters (default: 20.0)")
    p.add_argument("--layout", choices=["2x2", "4x1"], default="2x2", help="Subplot layout (default: 2x2)")
    p.add_argument("--no-labels", action="store_true", help="Hide anchor ID text labels")
    p.add_argument("--show", action="store_true", help="Open interactive Matplotlib window")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    plotter = AnchorNetPlotter(args.indir)
    plotter.load_data()
    plotter.plot_all(
        out_prefix=args.outdir / "anchor_net_4_solutions",
        ellipse_scale=args.ellipse_scale,
        scale_bar_m=args.scale_bar,
        layout=args.layout,
        show_labels=not args.no_labels,
        show=args.show,
    )


if __name__ == "__main__":
    main()
