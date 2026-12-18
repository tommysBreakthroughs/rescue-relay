#!/usr/bin/env python
"""Draw the architecture diagram for Rescue Relay."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"

INK = "#12333a"
INK_SOFT = "#436268"
TEAL = "#0e5960"
TEAL_SOFT = "#e2f2ee"
CORAL = "#ef7566"
CORAL_SOFT = "#ffe8e2"
AMBER = "#efb43d"
AMBER_SOFT = "#fff1cf"
PAPER = "#fffdf9"
LINE = "#d9cbbb"


def box(ax, x, y, w, h, title, lines, fc, ec=LINE, title_color=INK, title_size=12, line_size=8.4, lw=1.2, radius=0.09):
    patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={radius}", linewidth=lw, edgecolor=ec, facecolor=fc)
    ax.add_patch(patch)
    ax.text(x + 0.18, y + h - 0.23, title, color=title_color, fontsize=title_size, fontweight="bold", va="top")
    for i, line in enumerate(lines):
        ax.text(x + 0.18, y + h - 0.52 - i * 0.25, line, color=INK_SOFT, fontsize=line_size, va="top")


def arrow(ax, start, end, color=TEAL, style="<|-|>", lw=1.6, connectionstyle="arc3,rad=0"):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=13, linewidth=lw, color=color, connectionstyle=connectionstyle, shrinkA=4, shrinkB=4))


def main():
    fig, ax = plt.subplots(figsize=(14, 9))
    fig.patch.set_facecolor("#fff8ef")
    ax.set_facecolor("#fff8ef")
    ax.set_xlim(0, 14); ax.set_ylim(0, 9); ax.axis("off")

    ax.text(0.5, 8.62, "Rescue Relay — system architecture", fontsize=24, fontweight="bold", color=INK)
    ax.text(0.5, 8.28, "A low-cost fundraising loop: rank a pet, personalise an ask, verify an action, keep a ledger.", fontsize=11.5, color=INK_SOFT)
    ax.text(13.45, 8.65, "CPU-only\nno paid AI APIs", fontsize=9, color=TEAL, ha="right", va="top", fontweight="bold")

    # Browser
    box(ax, 0.45, 2.35, 3.55, 5.45, "Browser",
        ["Vanilla JS + HTML/CSS", "no build step, no external fonts", "", "• Relay feed & filters", "• Create-relay form", "• Donor modal", "• Share / verify action", "• Impact dashboard", "• Model explanations & ask tiers"],
        PAPER, title_size=13)
    # mobile note inside browser
    ax.text(0.65, 2.58, "Accessibility: labelled controls, keyboard close, responsive layout", fontsize=7.6, color=INK_SOFT, style="italic")

    # FastAPI
    box(ax, 4.55, 2.35, 5.0, 5.45, "FastAPI service",
        ["", "Pydantic request validation", "", "POST /api/score", "POST /api/campaigns", "GET  /api/campaigns/{id}/asks", "POST /api/donations", "POST /api/actions", "GET  /api/impact", "POST /api/reset (demo)"],
        "#f1f9f6", title_size=13, line_size=8.6)
    ax.text(6.98, 4.28, "Server-side rules", fontsize=8.6, color=TEAL, fontweight="bold", ha="center")
    ax.text(6.98, 3.99, "5 verified actions / session / day", fontsize=8.0, color=INK_SOFT, ha="center")
    ax.text(6.98, 3.75, "sponsor pool cap · $0.25 match", fontsize=8.0, color=INK_SOFT, ha="center")
    ax.text(6.98, 3.51, "no live PetFinder calls", fontsize=8.0, color=INK_SOFT, ha="center")

    # SQLite + runtime
    box(ax, 10.2, 4.15, 3.35, 3.65, "SQLite demo ledger",
        ["campaigns", "donations (simulated)", "actions (approved / blocked)", "derived totals + payout view", "", "Resets with POST /api/reset", "Same schema would hold real rails"],
        PAPER, title_size=13, line_size=8.5)
    box(ax, 10.2, 2.35, 3.35, 1.5, "Production-only rails",
        ["Payment processor", "Sponsor invoice + payout", "Simulated or not connected in demo"],
        "#fff6e5", title_size=10.5, line_size=7.8)

    # Models row
    box(ax, 0.45, 0.5, 4.1, 1.55, "Adoption appeal",
        ["TF-IDF + logistic regression", "14,993 real historical PetFinder profiles", "5-fold AUC 0.708 · triage, not donation behaviour"],
        TEAL_SOFT, title_size=11.5, line_size=8.1)
    box(ax, 4.85, 0.5, 4.1, 1.55, "Ask optimizer",
        ["one-hot context + ask interactions + logistic", "60k-row synthetic randomised-ask log", "simulated: +69% vs fixed $25 · 98% of oracle gap"],
        CORAL_SOFT, title_size=11.5, line_size=8.1)
    box(ax, 9.3, 0.5, 4.25, 1.55, "Abuse filter",
        ["logistic on timing + volume features", "12k synthetic actions incl. mimic bots", "AUC 0.899 · precision 1.00 @ 0.80, recall 0.729"],
        AMBER_SOFT, title_size=11.5, line_size=8.1)

    # Arrows
    arrow(ax, (4.0, 4.5), (4.55, 4.5), TEAL, "<|-|>")
    arrow(ax, (9.55, 4.5), (10.2, 4.5), TEAL, "<|-|>")
    arrow(ax, (6.2, 2.35), (2.5, 2.05), CORAL, "-|>", connectionstyle="arc3,rad=0.08")
    arrow(ax, (6.2, 2.35), (6.9, 2.05), CORAL, "-|>")
    arrow(ax, (6.2, 2.35), (11.4, 2.05), CORAL, "-|>", connectionstyle="arc3,rad=-0.08")
    ax.text(7.0, 1.92, "model calls (in-process, local CPU)", fontsize=7.6, color=CORAL, ha="center")
    ax.text(2.05, 4.72, "HTTPS / JSON", fontsize=8, color=TEAL, ha="center")
    ax.text(9.88, 4.72, "SQL", fontsize=8, color=TEAL, ha="center")

    # footer
    ax.text(0.5, 0.18, "Independent demo for the PetFinder.my · AI Fur Good 2027 challenge. No live scraping. No real payment processing. Model results are validation evidence, not guarantees.",
            fontsize=7.8, color=INK_SOFT)
    fig.tight_layout()
    fig.savefig(OUT / "architecture.png", dpi=200, facecolor=fig.get_facecolor())
    fig.savefig(OUT / "architecture.svg", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("wrote", OUT / "architecture.png", OUT / "architecture.svg")


if __name__ == "__main__":
    main()
