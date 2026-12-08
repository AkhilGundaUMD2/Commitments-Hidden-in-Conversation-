"""Make the data figures of the final report from the TEST result files.

Run from the repository root:

    python reports/final/figures/make_figures.py

Reads only these files (never edits them):

    results/test/systems.csv    one row per TEST run: P, R, F1, cost, seconds
    results/test/systems.md     paired-bootstrap table (used only to cross-check analysis.json)
    results/test/analysis.json  per-system F1 with 95% CI, paired differences, force confusion
    results/test/errors.json    miss rates, extra predictions, revision-link outcomes

Writes, next to this script, a vector PDF (fonts embedded) and a 200 dpi PNG preview of:

    fig_results          F1 with 95% CIs per system, and the three paired differences
    fig_cost             cost and time per run vs. F1, the 9 TEST runs
    fig_errors           miss rate by first-pass agreement, extra predictions, revision links
    fig_force_confusion  force confusion matrices (appendix)

No plotted number is typed in by hand: every value comes from the files above, and the
script stops with an error if those files disagree with each other.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap, to_hex  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEST = ROOT / "results" / "test"

# ---------------------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------------------

# Systems in a fixed order. Colors: the first three slots of the dataviz reference palette
# (blue, orange, aqua), validated colorblind-safe for all pairs on a white surface.
SYSTEMS = ["direct", "tracker", "summarize-then-extract"]
LABEL = {"direct": "direct", "tracker": "tracker", "summarize-then-extract": "summarize"}
COLOR = {"direct": "#257de0", "tracker": "#f47230", "summarize-then-extract": "#00b894"}
# Kinds of outcome in the stacked bars of the error figure (extra predictions, revision
# links): the next five slots of the same palette (yellow, pink, green, violet, red), so no
# segment shares a hue with a system. Assigned in this order; neighbouring segments are
# neighbouring slots, which validate_palette.js passes on white for colour-blind separation
# (worst deutan ΔE 17.0) and normal vision (20.5). Yellow and pink are below 3:1 against
# white, so every segment also has a legend entry and, where it fits, its value inside.
KIND_COLORS = ["#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MATCHERS = ["match", "match2"]
# The paired comparisons were run at the analysis plan's matching threshold. The key is
# checked against systems.md below, so a wrong key fails loudly instead of plotting the
# wrong numbers.
PLAN_THRESHOLD = "0.6"

INK = "#191919"  # primary text
INK2 = "#666666"  # secondary text
GRID = "#e7e7e7"  # hairline gridlines
AXIS = "#c2c2c2"  # baseline / axis
SURFACE = "#ffffff"

ONE_COL = 3.25  # inches
FULL = 6.75

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    # Matcher names are code in the paper (\texttt, Courier under ICML's `times` package):
    # $\mathtt{...}$ renders them in Courier New; everything else is Times.
    "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman",
    "mathtext.it": "Times New Roman:italic",
    "mathtext.bf": "Times New Roman:bold",
    "mathtext.tt": "Courier New",
    "font.size": 7.5,
    "axes.labelsize": 7.5,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": AXIS,
    "ytick.color": AXIS,
    "xtick.labelcolor": INK,
    "ytick.labelcolor": INK,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "xtick.major.pad": 2,
    "ytick.major.pad": 2,
    "axes.labelpad": 3,
    "legend.frameon": False,
    "legend.handlelength": 1.0,
    "legend.handletextpad": 0.4,
    "legend.borderaxespad": 0.0,
    "legend.borderpad": 0.0,
    "axes.unicode_minus": True,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.dpi": 200,
})


def tt(name: str) -> str:
    """A matcher name in typewriter font, as in the paper."""
    return r"$\mathtt{" + name + "}$"


def axes_in(fig, left, bottom, width, height):
    """Add axes positioned in inches (from the figure's bottom-left corner)."""
    w, h = fig.get_size_inches()
    return fig.add_axes([left / w, bottom / h, width / w, height / h])


def panel_label(ax, letter, dx=-0.0, dy=0.06, text=None):
    """'(a)' etc. at the top-left of a panel (not a title; the caption refers to it)."""
    s = f"({letter})" if text is None else f"({letter}) {text}"
    ax.text(dx, 1 + dy, s, transform=ax.transAxes, ha="left", va="bottom",
            fontsize=7.5, fontweight="bold" if text is None else "normal", color=INK)


def gray_from_lstar(L):
    y = ((L + 16) / 116) ** 3 if L > 8 else L / 903.3
    c = 12.92 * y if y <= 0.0031308 else 1.055 * y ** (1 / 2.4) - 0.055
    return to_hex((c, c, c))


def lstar_of_gray(hexcolor):
    c = int(hexcolor[1:3], 16) / 255
    y = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 116 * y ** (1 / 3) - 16 if y > 0.008856 else 903.3 * y


def ink_on(fill_hex):
    """Label color inside a gray fill: white on dark, near-black on light."""
    return SURFACE if lstar_of_gray(fill_hex) < 55 else INK


def relative_luminance(hexcolor):
    rgb = [int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ink_on_color(fill_hex):
    """Label color inside a colored fill: white or near-black, whichever contrasts more."""
    y = relative_luminance(fill_hex)
    on_white = (relative_luminance(SURFACE) + 0.05) / (y + 0.05)
    on_ink = (y + 0.05) / (relative_luminance(INK) + 0.05)
    return SURFACE if on_white >= on_ink else INK


def style_value_axis(ax, axis="x"):
    """Hairline gridlines, behind the data, on the given axis ("x", "y" or "both")."""
    ax.grid(axis=axis, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


def save(fig, name):
    pdf = HERE / f"{name}.pdf"
    png = HERE / f"{name}.png"
    fig.savefig(pdf)
    fig.savefig(png, dpi=200)
    plt.close(fig)
    print(f"wrote {pdf.relative_to(ROOT)} and {png.name}")


def fmt1(v):
    return f"{v:.1f}"


# ---------------------------------------------------------------------------------------
# Data (read from the result files only)
# ---------------------------------------------------------------------------------------


def load_runs():
    df = pd.read_csv(TEST / "systems.csv")
    missing = set(SYSTEMS) - set(df["group"])
    if missing:
        sys.exit(f"systems.csv has no runs for {sorted(missing)}")
    df = df[df["group"].isin(SYSTEMS)].copy()
    df["minutes"] = df["Seconds"] / 60.0
    df["tp"] = df["P"] * df["Pred"]  # true positives under `match`
    counts = df.groupby("group").size()
    if counts.nunique() != 1:
        sys.exit(f"systems.csv: unequal number of runs per system: {counts.to_dict()}")
    return df, int(counts.iloc[0])


def load_json(name):
    with open(TEST / name, encoding="utf-8") as f:
        return json.load(f)


def parse_pair_key(key):
    a, b = key.split(" - ")
    return a, b


def paired_from_systems_md():
    """The paired-bootstrap table in systems.md, as {(A, B, matcher): (diff, lo, hi)}."""
    out = {}
    num = r"([+\-−]?\d+\.\d+)"
    row = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*`(match2?)`\s*\|[^|]*\|[^|]*\|"
                     r"\s*\**" + num + r"\**\s*\|\s*\[" + num + r",\s*" + num + r"\]")
    for line in (TEST / "systems.md").read_text(encoding="utf-8").splitlines():
        m = row.match(line)
        if m:
            vals = [float(x.replace("−", "-")) for x in m.group(4, 5, 6)]
            out[(m.group(1), m.group(2), m.group(3))] = tuple(vals)
    return out


def check(cond, msg):
    if not cond:
        sys.exit("inconsistent result files: " + msg)


def load_paired(analysis):
    thr = analysis["thresholds"][PLAN_THRESHOLD]
    # The threshold section's per-system F1 must equal the per-system CI section's.
    for s in SYSTEMS:
        for m in MATCHERS:
            check(abs(thr["f1"][s][m] - analysis["f1_ci"][s][m]["f1"]) < 1e-9,
                  f"F1 of {s} under {m}: thresholds[{PLAN_THRESHOLD}] vs f1_ci")
    pairs = [k for k in thr if k != "f1"]
    md = paired_from_systems_md()
    check(len(md) == 2 * len(pairs), f"systems.md paired table has {len(md)} rows")
    for k in pairs:
        a, b = parse_pair_key(k)
        for m in MATCHERS:
            d = thr[k][m]
            ref = md[(a, b, m)]
            got = (d["diff"], d["lo"], d["hi"])
            check(all(abs(round(x, 3) - y) < 1e-9 for x, y in zip(got, ref)),
                  f"{k} under {m}: analysis.json {got} vs systems.md {ref}")
    return [(k, *parse_pair_key(k), thr[k]) for k in pairs]


# ---------------------------------------------------------------------------------------
# Figure: F1 with CIs, and paired differences
# ---------------------------------------------------------------------------------------

DY = 0.17  # vertical offset of the two matchers around a row


def marker_kw(color, matcher):
    if matcher == "match":
        return dict(marker="o", markersize=4.6, markerfacecolor=color,
                    markeredgecolor=SURFACE, markeredgewidth=0.6, linestyle="none")
    return dict(marker="o", markersize=4.0, markerfacecolor=SURFACE,
                markeredgecolor=color, markeredgewidth=1.0, linestyle="none")


def dot_ci(ax, y, est, lo, hi, color, matcher):
    ax.plot([lo, hi], [y, y], color=color, linewidth=1.1, solid_capstyle="butt", zorder=2)
    ax.plot([est], [y], zorder=3, **marker_kw(color, matcher))


def fig_results(analysis):
    f1 = analysis["f1_ci"]
    paired = load_paired(analysis)

    fig = plt.figure(figsize=(FULL, 1.62))
    bottom, height = 0.36, 1.08
    axa = axes_in(fig, 0.62, bottom, 2.35, height)
    axb = axes_in(fig, 4.0, bottom, 1.95, height)

    # (a) per-system F1, runs pooled
    for i, s in enumerate(SYSTEMS):
        for j, m in enumerate(MATCHERS):
            v = f1[s][m]
            dot_ci(axa, i + (j - 0.5) * 2 * DY, v["f1"], v["lo"], v["hi"], COLOR[s], m)
    axa.set_yticks(range(len(SYSTEMS)), [LABEL[s] for s in SYSTEMS])
    axa.set_ylim(len(SYSTEMS) - 0.5, -0.5)
    top = max(f1[s][m]["hi"] for s in SYSTEMS for m in MATCHERS)
    axa.set_xlim(0, np.ceil(top / 0.1) * 0.1 + 0.1)
    axa.set_xlabel("F1 (runs pooled), 95% CI")
    axa.spines["left"].set_visible(False)
    axa.tick_params(axis="y", length=0, pad=4)
    style_value_axis(axa)
    panel_label(axa, "a", dx=-0.24)

    handles = [Line2D([], [], **marker_kw(INK, m)) for m in MATCHERS]
    axa.legend(handles, [tt(m) for m in MATCHERS], loc="lower right",
               bbox_to_anchor=(1.0, 0.04), handlelength=0.8, labelspacing=0.5)

    # (b) paired differences A - B (bootstrap over meetings, runs pooled)
    lo_all, hi_all = [], []
    verdicts = []
    for i, (key, a, b, d) in enumerate(paired):
        excl = {}
        for j, m in enumerate(MATCHERS):
            v = d[m]
            dot_ci(axb, i + (j - 0.5) * 2 * DY, v["diff"], v["lo"], v["hi"], INK, m)
            lo_all.append(v["lo"])
            hi_all.append(v["hi"])
            excl[m] = v["lo"] > 0 or v["hi"] < 0
        if all(excl.values()):
            verdicts.append(("CI excludes 0\nunder both", INK))
        elif not any(excl.values()):
            verdicts.append(("CI includes 0\nunder both", INK2))
        else:
            only = [m for m in MATCHERS if excl[m]]
            verdicts.append((f"CI excludes 0\nunder {only[0]} only", INK2))
    axb.axvline(0, color=INK, linewidth=0.6, zorder=1)
    axb.set_yticks(range(len(paired)),
                   [f"{LABEL[a]} − {LABEL[b]}" for _, a, b, _ in paired])
    axb.set_ylim(len(paired) - 0.5, -0.5)
    step = 0.1
    axb.set_xlim(np.floor(min(lo_all) / step) * step - 0.02, np.ceil(max(hi_all) / step) * step)
    axb.set_xlabel("Difference in F1, A − B (paired bootstrap), 95% CI")
    axb.spines["left"].set_visible(False)
    axb.tick_params(axis="y", length=0, pad=4)
    style_value_axis(axb)
    for i, (text, color) in enumerate(verdicts):
        axb.text(1.04, i, text, transform=axb.get_yaxis_transform(), ha="left",
                 va="center", fontsize=7, color=color, linespacing=1.1)
    panel_label(axb, "b", dx=-0.52)

    save(fig, "fig_results")
    return f1, paired


# ---------------------------------------------------------------------------------------
# Figure: cost and time per run vs. F1
# ---------------------------------------------------------------------------------------


def fig_cost(runs):
    fig = plt.figure(figsize=(ONE_COL, 1.55))
    bottom, height = 0.34, 1.12
    ax1 = axes_in(fig, 0.40, bottom, 1.24, height)
    ax2 = axes_in(fig, 1.90, bottom, 1.24, height)

    ymax = np.ceil(runs["F1"].max() / 0.1) * 0.1
    panels = [(ax1, "Cost $", "Cost per run (USD)", 0.02), (ax2, "minutes", "Time per run (min)", 5)]
    for ax, col, xlabel, step in panels:
        for s in SYSTEMS:
            r = runs[runs["group"] == s]
            ax.plot(r[col], r["F1"], zorder=3, **marker_kw(COLOR[s], "match"))
        ax.set_xlim(0, np.ceil(runs[col].max() / step) * step + step * 0.25)
        ax.set_ylim(0, ymax)
        ax.set_xlabel(xlabel)
        style_value_axis(ax, "both")
    ax1.set_ylabel("F1 (" + tt("match") + ")")
    ax1.xaxis.set_major_formatter(lambda v, _: f"{v:.2f}")
    ax2.tick_params(axis="y", labelleft=False)
    ax2.set_xticks(np.arange(0, ax2.get_xlim()[1], 5))

    # Name each cluster of runs in both panels (identity never by color alone). Which side
    # of its cluster a name goes on is a layout choice: away from the neighboring cluster.
    side = {"direct": "left", "tracker": "left", "summarize-then-extract": "right"}
    for ax, col in [(ax1, "Cost $"), (ax2, "minutes")]:
        for s in SYSTEMS:
            r = runs[runs["group"] == s]
            y = r["F1"].mean()
            if side[s] == "right":
                ax.annotate(LABEL[s], (r[col].max(), y), xytext=(5, 0),
                            textcoords="offset points", ha="left", va="center", fontsize=7)
            else:
                ax.annotate(LABEL[s], (r[col].min(), y), xytext=(-5, 0),
                            textcoords="offset points", ha="right", va="center", fontsize=7)

    save(fig, "fig_cost")


# ---------------------------------------------------------------------------------------
# Figure: error analysis (three panels)
# ---------------------------------------------------------------------------------------

AGREEMENT = [  # (key in errors.json gold_agreement, tick label)
    ("agreed (both annotators)", "both\nannotators"),
    ("one annotator", "one\nannotator"),
    ("added in adjudication", "added in\nadjudication"),
]
EXTRA_KINDS = [  # (prefix of the key in errors.json extra, legend label), stacking order
    ("near miss", "near miss"),
    ("duplicate of a found record", "duplicate of a found record"),
    ("contested", "contested"),
    ("no counterpart", "no counterpart"),
]
LINK_OUTCOMES = [  # (key in errors.json revision gold_links, legend label), stacking order
    ("found", "found"),
    ("new version missed", "new version missed"),
    ("old version missed", "old version missed"),
    ("both found, not linked", "both found, not linked"),
    ("both found, linked to another record", "linked to another record"),
]


def key_with_prefix(d, prefix):
    hits = [k for k in d if k.startswith(prefix)]
    check(len(hits) == 1, f"expected one key starting {prefix!r}, got {hits}")
    return hits[0]


def stacked_hbars(ax, rows, colors, height=0.56):
    """Horizontal stacked bars, one per system; label a segment inside only if it fits."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for i, (s, values) in enumerate(rows):
        left = 0.0
        for v, c in zip(values, colors):
            if v > 0:
                ax.barh(i, v, left=left, height=height, color=c, edgecolor=SURFACE,
                        linewidth=0.8, zorder=2)
            left += v
    fig.canvas.draw()
    for i, (s, values) in enumerate(rows):
        left = 0.0
        for v, c in zip(values, colors):
            if v > 0:
                x0 = ax.transData.transform((left, i))[0]
                x1 = ax.transData.transform((left + v, i))[0]
                t = ax.text(left + v / 2, i, fmt1(v), ha="center", va="center", fontsize=7,
                            color=ink_on_color(c), zorder=3)
                w = t.get_window_extent(renderer).width
                if w + 4 * fig.dpi / 72 > (x1 - x0):  # needs 2 pt of padding on each side
                    t.remove()
            left += v


def fig_errors(errors, n_runs, runs):
    fig = plt.figure(figsize=(FULL, 2.12))
    bottom, height = 0.80, 1.10
    axa = axes_in(fig, 0.40, bottom, 1.70, height)
    axb = axes_in(fig, 2.78, bottom, 1.48, height)
    axc = axes_in(fig, 4.98, bottom, 1.48, height)
    legend_y = -0.31  # in axes fraction, below the x-axis label of (b) and (c)

    # (a) miss rate by first-pass agreement, under `match`
    missed = errors["missed"]["match"]
    n_gold = errors["gold_agreement"]
    width = 0.26
    for j, s in enumerate(SYSTEMS):
        xs, ys = [], []
        for g, (key, _) in enumerate(AGREEMENT):
            xs.append(g + (j - 1) * width)
            ys.append(missed[f"first passes: {key}"][s])
        axa.bar(xs, ys, width=width, color=COLOR[s], edgecolor=SURFACE, linewidth=0.8,
                zorder=2, label=LABEL[s])
    axa.set_xticks(range(len(AGREEMENT)),
                   [f"{lab}\n(n = {n_gold[key]})" for key, lab in AGREEMENT])
    axa.tick_params(axis="x", length=0, pad=3)
    axa.set_xlim(-0.5, len(AGREEMENT) - 0.5)
    axa.set_ylim(0, 1)
    axa.set_yticks(np.linspace(0, 1, 6))
    axa.set_ylabel("Miss rate (" + tt("match") + ")")
    style_value_axis(axa, "y")
    axa.spines["bottom"].set_color(AXIS)
    axa.legend(loc="lower right", bbox_to_anchor=(1.0, 1.03), ncol=3, columnspacing=1.0,
               handlelength=0.9)
    axa.text(0.5, -0.36, "Gold records, by annotators’ first passes", transform=axa.transAxes,
             ha="center", va="top", fontsize=7.5, color=INK)
    panel_label(axa, "a", dx=-0.2)

    # (b) extra predictions per run, by kind, under `match`
    extra = errors["extra"]["match"]
    keys = [key_with_prefix(extra, p) for p, _ in EXTRA_KINDS]
    covered = sum(extra[k][s] for k in keys for s in SYSTEMS)
    check(abs(covered - sum(v for k in extra for v in extra[k].values())) < 1e-9,
          "errors.json extra/match has kinds the figure does not show")
    rows = [(s, [extra[k][s] for k in keys]) for s in SYSTEMS]
    # cross-check: the kinds add up to the runs' false positives (Pred - TP), per run
    for s, vals in rows:
        r = runs[runs["group"] == s]
        fp = float((r["Pred"] - r["tp"]).mean())
        check(abs(sum(vals) - fp) < 0.05, f"extra predictions of {s}: {sum(vals)} vs {fp}")
    colors_b = KIND_COLORS[:len(EXTRA_KINDS)]
    stacked_hbars(axb, rows, colors_b)
    totals = [sum(v) for _, v in rows]
    axb.set_xlim(0, max(totals) * 1.2)
    for i, t in enumerate(totals):
        axb.text(t, i, " " + fmt1(t), ha="left", va="center", fontsize=7, color=INK2)
    axb.set_yticks(range(len(SYSTEMS)), [LABEL[s] for s in SYSTEMS])
    axb.set_ylim(len(SYSTEMS) - 0.5, -0.5)
    axb.tick_params(axis="y", length=0, pad=3)
    axb.spines["left"].set_visible(False)
    axb.set_xlabel("Extra predictions per run (" + tt("match") + ")")
    style_value_axis(axb, "x")
    axb.legend([Patch(color=c) for c in colors_b], [lab for _, lab in EXTRA_KINDS],
               loc="upper left", bbox_to_anchor=(-0.28, legend_y), ncol=2, columnspacing=0.8,
               handlelength=0.9)
    panel_label(axb, "b", dx=-0.28)

    # (c) gold revision links per run, by outcome
    rev = errors["revision"]
    totals_c = {s: sum(rev[s]["gold_links"].values()) for s in SYSTEMS}
    check(len(set(totals_c.values())) == 1, f"gold links differ by system: {totals_c}")
    for s in SYSTEMS:
        extra_keys = set(rev[s]["gold_links"]) - {k for k, _ in LINK_OUTCOMES}
        check(not extra_keys, f"revision outcomes not shown for {s}: {extra_keys}")
    per_run_total = next(iter(totals_c.values())) / n_runs
    rows = [(s, [rev[s]["gold_links"].get(k, 0) / n_runs for k, _ in LINK_OUTCOMES])
            for s in SYSTEMS]
    colors_c = KIND_COLORS[:len(LINK_OUTCOMES)]
    stacked_hbars(axc, rows, colors_c)
    axc.set_xlim(0, per_run_total)
    axc.set_yticks(range(len(SYSTEMS)), [LABEL[s] for s in SYSTEMS])
    axc.set_ylim(len(SYSTEMS) - 0.5, -0.5)
    axc.tick_params(axis="y", length=0, pad=3)
    axc.spines["left"].set_visible(False)
    axc.set_xlabel(f"Gold revision links per run, of {per_run_total:g} (" + tt("match") + ")")
    style_value_axis(axc, "x")
    axc.legend([Patch(color=c) for c in colors_c], [lab for _, lab in LINK_OUTCOMES],
               loc="upper left", bbox_to_anchor=(-0.28, legend_y), ncol=2, columnspacing=0.8,
               handlelength=0.9)
    panel_label(axc, "c", dx=-0.28)

    save(fig, "fig_errors")
    return rows


# ---------------------------------------------------------------------------------------
# Figure: force confusion matrices (appendix)
# ---------------------------------------------------------------------------------------

FORCE = [  # class key in analysis.json, axis label; weakest to strongest
    ("suggestion", "suggestion"),
    ("intention", "intention"),
    ("conditional_promise", "conditional\npromise"),
    ("firm_commitment", "firm\ncommitment"),
]


def fig_force_confusion(analysis, n_runs):
    conf = analysis["force_confusion"]
    classes = [k for k, _ in FORCE]
    for s in SYSTEMS:
        seen = {c for pair in conf[s] for c in pair.split("->")}
        check(seen <= set(classes), f"force classes not shown for {s}: {seen - set(classes)}")

    ramp_n = 256
    ramp = [gray_from_lstar(L) for L in np.linspace(97, 22, ramp_n)]
    cmap = ListedColormap(ramp)

    fig = plt.figure(figsize=(FULL, 2.3))
    size, gap, left, bottom = 1.42, 0.36, 0.78, 0.66
    axes = [axes_in(fig, left + i * (size + gap), bottom, size, size) for i in range(len(SYSTEMS))]
    k = len(classes)
    for idx, (ax, s) in enumerate(zip(axes, SYSTEMS)):
        m = np.zeros((k, k), dtype=int)
        for pair, n in conf[s].items():
            g, p = pair.split("->")
            m[classes.index(g), classes.index(p)] += n
        row_tot = m.sum(axis=1, keepdims=True)
        share = np.divide(m, row_tot, out=np.zeros_like(m, dtype=float), where=row_tot > 0)
        for r in range(k):
            for c in range(k):
                fill = cmap(share[r, c])
                ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=fill,
                                       edgecolor=SURFACE, linewidth=1.2))
                txt_color = ink_on(to_hex(fill)) if m[r, c] else INK2
                ax.text(c, r, str(m[r, c]), ha="center", va="center", fontsize=7,
                        color=txt_color)
        ax.set_xlim(-0.5, k - 0.5)
        ax.set_ylim(k - 0.5, -0.5)
        ax.set_aspect("equal")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0, pad=2)
        ax.set_xticks(range(k), [lab.replace("\n", " ") for _, lab in FORCE], rotation=30,
                      ha="right", rotation_mode="anchor")
        ax.set_yticks(range(k), [lab for _, lab in FORCE] if idx == 0 else [], linespacing=1.0)
        ax.set_xlabel("Predicted force")
        if idx == 0:
            ax.set_ylabel("Gold force")
        letter = "abc"[idx]
        panel_label(ax, letter, dy=0.04,
                    text=f"{LABEL[s]}: {m.sum()} matched pairs, {n_runs} runs")

    cax = axes_in(fig, left + 3 * size + 2 * gap + 0.14, bottom, 0.07, size)
    sm = matplotlib.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.Normalize(0, 1))
    cb = fig.colorbar(sm, cax=cax, ticks=[0, 0.5, 1])
    cb.outline.set_visible(False)
    cb.solids.set_rasterized(False)  # keep the PDF fully vector
    cb.ax.tick_params(length=2, width=0.6, color=AXIS, labelsize=7, pad=2)
    cb.set_label("Share of the gold row", fontsize=7.5)

    save(fig, "fig_force_confusion")
    return conf


# ---------------------------------------------------------------------------------------


def main():
    runs, n_runs = load_runs()
    analysis = load_json("analysis.json")
    errors = load_json("errors.json")

    f1, paired = fig_results(analysis)
    fig_cost(runs)
    fig_errors(errors, n_runs, runs)
    fig_force_confusion(analysis, n_runs)

    # Plotted values, for checking against the paper's text.
    print(f"\nruns per system: {n_runs}")
    for s in SYSTEMS:
        print(f"F1 {LABEL[s]:9s}", "  ".join(
            f"{m}: {f1[s][m]['f1']:.3f} [{f1[s][m]['lo']:.3f}, {f1[s][m]['hi']:.3f}]"
            for m in MATCHERS))
    for key, a, b, d in paired:
        print(f"{LABEL[a]} - {LABEL[b]}:", "  ".join(
            f"{m}: {d[m]['diff']:+.3f} [{d[m]['lo']:+.3f}, {d[m]['hi']:+.3f}]" for m in MATCHERS))
    for s in SYSTEMS:
        r = runs[runs["group"] == s]
        print(f"{LABEL[s]:9s} cost/run ${r['Cost $'].mean():.3f}  time/run "
              f"{r['minutes'].mean():.1f} min  F1 {r['F1'].round(3).tolist()}")
    miss = errors["missed"]["match"]
    for key, _ in AGREEMENT:
        print(f"miss rate, {key} (n = {errors['gold_agreement'][key]}):",
              "  ".join(f"{LABEL[s]} {miss['first passes: ' + key][s]:.2f}" for s in SYSTEMS))


if __name__ == "__main__":
    main()
