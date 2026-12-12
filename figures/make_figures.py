"""Figures for README.md. Every number is hard-coded from the results files cited next to it.

Run: python figures/make_figures.py   (needs matplotlib; writes figures/fig*.png)
"""
import math
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parent

# Palette: validated categorical slots 1-3 (light mode), text inks, recessive axes.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, AXIS, GRID = "#191919", "#666666", "#bdbdbd", "#ececec"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.labelcolor": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 10.5,
    "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left",
    "figure.dpi": 100, "savefig.dpi": 220, "savefig.bbox": "tight",
})


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def style(ax, grid_axis="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.tick_params(length=0)


def rate_bars(ax, labels, ks, ns, colors, title, ylabel="% of trials", note=None):
    """Vertical bars of k/n as %, Wilson 95% CI whiskers, k/n labels above each bar."""
    x = range(len(labels))
    vals = [100 * k / n for k, n in zip(ks, ns)]
    ax.bar(x, vals, width=0.62, color=colors, edgecolor="white", linewidth=2)
    for i, (k, n) in enumerate(zip(ks, ns)):
        lo, hi = wilson(k, n)
        ax.plot([i, i], [100 * lo, 100 * hi], color=INK2, linewidth=1.2)
        ax.plot([i - 0.06, i + 0.06], [100 * hi] * 2, color=INK2, linewidth=1.2)
        ax.plot([i - 0.06, i + 0.06], [100 * lo] * 2, color=INK2, linewidth=1.2)
        ax.text(i + 0.09, vals[i] + 1.5, f"{k}/{n}\n({vals[i]:.0f}%)", ha="left", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(list(x), labels)
    ax.set_ylim(0, 118)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    style(ax)
    if note:
        ax.text(0.5, -0.24, note, transform=ax.transAxes, ha="center", fontsize=8.5, color=INK2)


# ---------------------------------------------------------------- Fig 1: SWE-bench Pro V1 vs V2
# experiments/SWE_bench_pro/V1_V2_ANALYSIS.md (TL;DR, §1)
def fig1():
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.6))
    rate_bars(axs[0], ["V1\n(48 random tasks)", "V2\n(192 tasks)"], [25, 179], [48, 192], [ORANGE, BLUE],
              "(a) Resolve rate by benchmark version", ylabel="% resolved")
    rate_bars(axs[1], ["Patch written\nfrom V1 text", "Patch written\nfrom V2 text"], [12, 24], [26, 26], [ORANGE, BLUE],
              "(b) Same 26 tasks, V1 grader", ylabel="% resolved")
    rate_bars(axs[2], ["Text omits an\nidentifier tests use", "Text names every\nidentifier tests use"], [3, 22], [16, 31],
              [ORANGE, BLUE], "(c) V1 tasks by text coverage", ylabel="% resolved", note="Fisher exact p = 0.002")
    fig.suptitle("SWE-bench Pro: the V1/V2 gap comes from the task text, not the grader", x=0.01, ha="left",
                 fontsize=11.5, fontweight="bold", y=1.04)
    fig.text(0.01, -0.06, "DeepSeek-V4.1-Flash, passed_workflow_1. Whiskers: Wilson 95% CI.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_swebench_pro_v1_v2.png")


# ---------------------------------------------------------------- Fig 2: dev24 near-misses
# experiments/DeepSWE/results/RESULTS.md §5
def fig2():
    rows = [("expr-try-catch-errors", 66339, 66344, "B"), ("bandit-structured-nosec", 348, 351, "A"),
            ("clack-async-autocomplete", 723, 725, "A+B"), ("scc-bounded-memory-spilling", 314, 317, "A+"),
            ("gql-incremental-delivery", 827, 828, "C"), ("ipython-session-replay", 45, 46, "C"),
            ("textual-kitty-key-phases", 76, 80, "A")]
    rows.sort(key=lambda r: r[1] / r[2])
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    for i, (name, k, n, cls) in enumerate(rows):
        v = 100 * k / n
        ax.plot([94.2, v], [i, i], color=GRID, linewidth=2, zorder=1)
        ax.scatter([v], [i], s=70, color=BLUE, edgecolor="white", linewidth=2, zorder=3)
        ax.text(v - 0.12, i + 0.28, f"{k:,}/{n:,}", ha="right", va="bottom", fontsize=8.5, color=INK2)
        ax.text(100.35, i, cls, ha="left", va="center", fontsize=9, color=INK, fontweight="bold")
    ax.axvline(100, color=INK2, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(100.35, len(rows) - 0.45, "class", ha="left", va="bottom", fontsize=8.5, color=INK2)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlim(94.2, 101.3)
    ax.set_ylim(-0.6, len(rows) + 0.1)
    ax.set_xticks([95, 96, 97, 98, 99, 100], ["95%", "96%", "97%", "98%", "99%", "100%"])
    ax.set_xlabel("hidden tests passed (F2P + P2P); reward 1 needs 100%")
    style(ax, grid_axis="x")
    ax.set_title("DeepSWE dev24: all 7 DeepSeek failures are near-misses (17/24 solved)")
    fig.text(0.01, -0.04, "Class A: breaks an explicitly stated rule (A+: the agent saw the violation and weakened its check). "
             "B: breaks an implied rule.\nC: the text does not settle it.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_dev24_near_misses.png")


# ---------------------------------------------------------------- Fig 3: guard pipeline diagram
def fig3():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def box(x, y, w, h, title, body, edge=AXIS, fill="#f7f7f7", tcolor=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", linewidth=1.2,
                                    edgecolor=edge, facecolor=fill))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=9.5, fontweight="bold", color=tcolor)
        ax.text(x + w / 2, y + h - 6.0, body, ha="center", va="top", fontsize=8, color=INK2, linespacing=1.35)

    def arrow(p, q, label=None, lx=0, ly=0, color=INK2, rad=0.0, ha="center"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, linewidth=1.3, color=color,
                                     connectionstyle=f"arc3,rad={rad}"))
        if label:
            ax.text((p[0] + q[0]) / 2 + lx, (p[1] + q[1]) / 2 + ly, label, ha=ha, va="center", fontsize=8, color=color)

    ax.text(0.5, 45.5, "Before the run (offline, per task)", fontsize=9.5, color=INK2, fontweight="bold", va="top")
    ax.text(0.5, 21.5, "During the run (online, at each submission)", fontsize=9.5, color=INK2, fontweight="bold", va="top")
    ty = 26
    box(0.5, ty, 19, 15, "Task text + repo", "instruction.md\nstarting repository\n(no tests, no solution)")
    box(23.5, ty, 19, 15, "Spec writer", "Claude Code subagent\nreads text + repo only")
    box(46.5, ty, 21, 15, "Specification", "requirements (quoted)\nkind, category, pins\nbash probes, regression")
    box(71.5, ty, 19, 15, "Validation", "probes fail on base\nprobes pass on a mock\n3x base regression")
    box(94.5, ty, 15, 15, "Frozen", "spec hidden\nfrom the agent")
    for a, b in [(19.9, 23.3), (42.9, 46.3), (67.9, 71.3), (90.9, 94.3)]:
        arrow((a, ty + 7.5), (b, ty + 7.5))

    by = 2
    box(0.5, by, 19, 15, "Agent", "DeepSeek V4.1 Flash\nmini-swe-agent\n(bash only)", edge=AXIS)
    box(26.5, by, 21, 15, "Gate", "runs probes + regression\ntests in the agent's\ncontainer", edge=BLUE)
    box(54.5, by, 21, 15, "Lean GuardPolicy", "input: holds / violated /\nno info per probe\nverified refuse / accept", edge=BLUE,
        fill="#eef5fd")
    box(85.5, by, 24, 15, "Hidden tests", "benchmark grader on\nthe final patch\n(reward 0 / 1)")
    arrow((20, by + 9.5), (26.2, by + 9.5), "submit", ly=1.6)
    arrow((48, by + 9.5), (54.2, by + 9.5))
    arrow((76, by + 9.5), (85.2, by + 9.5), "accept", ly=1.6)
    arrow((65, by - 0.3), (10, by - 0.3), color=ORANGE, rad=-0.18)
    ax.text(37.5, -8.2, "refuse (once): message quoting the violated requirement, expected vs observed output",
            ha="center", fontsize=8, color=INK)
    arrow((102, ty - 0.3), (37, by + 15.5), color=INK2, rad=0.0)
    ax.text(75, 23.0, "frozen spec", fontsize=8, color=INK2, ha="center", va="bottom")
    ax.set_ylim(-10, 46)
    fig.savefig(OUT / "fig3_guard_pipeline.png")


# ---------------------------------------------------------------- Fig 4: end-to-end arms
# RESULTS.md "ho24 held-out" and "ho24b held-out"
def fig4():
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    groups = [("ho24 (guard v1)", [("Baseline", 19, AQUA), ("Control", 13, ORANGE), ("Guarded", 20, BLUE)]),
              ("ho24b (guard v2)", [("Baseline", 14, AQUA), ("Control", 19, ORANGE), ("Guarded", 15, BLUE), ("Guarded", 18, BLUE)])]
    w, x0, ticks, tl = 0.26, 0, [], []
    seen = set()
    for g, arms in groups:
        n = len(arms)
        for j, (arm, v, c) in enumerate(arms):
            xi = x0 + (j - (n - 1) / 2) * (w + 0.03)
            ax.bar(xi, v, width=w, color=c, edgecolor="white", linewidth=2, label=arm if arm not in seen else None)
            seen.add(arm)
            tag = "\nrun 1" if (g.startswith("ho24b") and arm == "Guarded" and j == 2) else ("\nrun 2" if (g.startswith("ho24b") and arm == "Guarded" and j == 3) else "")
            ax.text(xi, v + 0.4, f"{v}/24{tag}", ha="center", va="bottom", fontsize=9, color=INK)
        ticks.append(x0)
        tl.append(g)
        x0 += 1.15
    ax.set_xticks(ticks, tl)
    ax.set_ylim(0, 26)
    ax.set_ylabel("tasks solved (of 24)")
    style(ax)
    ax.legend(frameon=False, loc="upper left", ncol=3, fontsize=9, bbox_to_anchor=(0.0, 1.14))
    ax.set_title("End to end: differences are within run-to-run noise", pad=30)
    fig.text(0.01, -0.06, "One trial per task. On ho24b the same agent scored between 14 and 19 across four runs of identical tasks;\n"
             "end-to-end differences of this size are noise. The paired measure (Fig. 5) removes it.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_end_to_end.png")


# ---------------------------------------------------------------- Fig 5: paired before/after (key result)
# guards/ANALYSIS.md §8.2
def fig5():
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8))
    rate_bars(axs[0], ["Guard\n(specific refusal)", "Control\n(generic refusal)"], [7, 1], [13, 15], [BLUE, ORANGE],
              "(a) Rescued: failing at refusal → passing at end", ylabel="% of refused trials",
              note="Fisher exact p = 0.011")
    rate_bars(axs[1], ["Guard\n(specific refusal)", "Control\n(generic refusal)"], [2, 0], [14, 29], [BLUE, ORANGE],
              "(b) Broken: passing at refusal → failing at end", ylabel="% of refused trials",
              note="Fisher exact p = 0.10")
    fig.suptitle("Paired before/after: each refused trial graded at the refusal and at the end", x=0.01, ha="left",
                 fontsize=11.5, fontweight="bold", y=1.03)
    fig.text(0.01, -0.08, "Guard: 27 measurable refusals in 3 runs (ho24 v1 specs; ho24b v2 specs, twice). Control: 44 measurable refusals "
             "in 2 runs (ho24, ho24b).\nWhiskers: Wilson 95% CI. Runs on the same tasks are not fully independent.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig5_paired_rescue_break.png")


# ---------------------------------------------------------------- Fig 6: guard v1 vs v2 as a classifier
# guards/ANALYSIS.md §8.3
def fig6():
    metrics = [("False alarms on correct\nagent patches", (9, 19), (2, 14)),
               ("Failing agent patches\ncaught (recall)", (3, 5), (3, 10)),
               ("Reference solutions\nflagged", (19, 24), (20, 24))]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    w = 0.34
    for i, (m, a, b) in enumerate(metrics):
        for j, ((k, n), c, lab) in enumerate([(a, ORANGE, "v1 specs (ho24)"), (b, BLUE, "v2 specs (ho24b)")]):
            xi = i + (j - 0.5) * (w + 0.04)
            v = 100 * k / n
            ax.bar(xi, v, width=w, color=c, edgecolor="white", linewidth=2, label=lab if i == 0 else None)
            ax.text(xi, v + 1.5, f"{k}/{n}", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(range(len(metrics)), [m[0] for m in metrics])
    ax.set_ylim(0, 100)
    ax.set_ylabel("%")
    style(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.set_title("Spec v2 cut false alarms on correct patches from 47% to 14%, at a cost in recall")
    fig.text(0.01, -0.05, "Each set's 24 baseline patches and 24 reference solutions replayed through that set's frozen "
             "specs, policy default.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig6_classifier_v1_v2.png")


# ---------------------------------------------------------------- Fig 7: offline policy re-score
# tmp/guard_eval/quoted_pin/RESULT.md
def fig7():
    pols = [("Observed\n(default policy)", 20, 5, 2), ("Stated details\n+ regressions", 14, 5, 0),
            ("Stated details\nonly", 10, 4, 0), ("explicit_only\n(writer's label)", 19, 5, 2)]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    w = 0.34
    for i, (p, nref, r, b) in enumerate(pols):
        for j, (v, c, lab) in enumerate([(r, BLUE, "rescued (fail → pass)"), (b, ORANGE, "broken (pass → fail)")]):
            xi = i + (j - 0.5) * (w + 0.04)
            ax.bar(xi, v, width=w, color=c, edgecolor="white", linewidth=2, label=lab if i == 0 else None)
            ax.text(xi, v + 0.1, str(v), ha="center", va="bottom", fontsize=9, color=INK)
        ax.text(i, 6.35, f"net {r - b:+d}\n{nref} refusals", ha="center", va="bottom", fontsize=8.5, color=INK2)
    ax.set_xticks(range(len(pols)), [p[0] for p in pols])
    ax.set_ylim(0, 7.6)
    ax.set_yticks(range(0, 7))
    ax.set_ylabel("trials (of 20 refusals)")
    style(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9, bbox_to_anchor=(0.0, 1.13), ncol=2)
    ax.set_title("Offline re-score: refusing only on stated details keeps every rescue", pad=30)
    fig.text(0.01, -0.05, "In-sample (ho24 + ho24b are build data); stated/inferred classification by one annotator, "
             "not blind to outcomes.", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "fig7_policy_rescore.png")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7):
        f()
        plt.close("all")
    print("wrote", sorted(p.name for p in OUT.glob("fig*.png")))
