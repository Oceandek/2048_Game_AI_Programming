"""
grafieken.py - maakt de grafieken uit de resultaten van experiments.py en train.py.

Gebruik:
    python grafieken.py

Leest  resultaten/vergelijking.json en resultaten/training.json
Maakt  resultaten/vergelijking_score.png, vergelijking_tegels.png,
       leercurve.png en leren_test.png

Nodig: matplotlib (pip install matplotlib). Alleen voor de grafieken;
het spel zelf heeft geen extra packages nodig.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # geen venster openen, alleen bestanden maken
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).parent / "resultaten"
ORANGE = "#e08a00"          # gekozen algoritme / geleerd
GREY = "#b9bdc6"            # de rest
INK = "#1f2329"
MUTED = "#6b7280"
SHADES = ["#fcd9a0", "#f5a524", "#b45309"]  # 512 -> 1024 -> 2048 (licht -> donker)
CHOSEN = "Expectimax (diepte 2-3)"


def style(ax, grid_axis="x"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#d1d5db")
    ax.tick_params(colors=MUTED, labelsize=10)
    ax.grid(axis=grid_axis, color="#e5e7eb", linewidth=0.8)
    ax.set_axisbelow(True)


def title(fig, ax, text, sub):
    ax.set_title(text, loc="left", fontsize=14, fontweight="bold", color=INK, pad=26)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10, color=MUTED)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(fig)
    print("gemaakt:", OUT / name)


def comparison():
    file = OUT / "vergelijking.json"
    if not file.exists():
        print("overgeslagen: draai eerst python experiments.py")
        return
    data = json.loads(file.read_text(encoding="utf-8"))
    s = data["summary"]
    names = list(s)[::-1]  # beste onderaan in de lijst = bovenaan in de grafiek
    sub = f"{data['n_games']} spellen per algoritme, zelfde seeds, max {data['max_moves']} zetten"

    # 1. gemiddelde score
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    scores = [s[n]["avg_score"] for n in names]
    bars = ax.barh(names, scores, height=0.62, color=[ORANGE if n == CHOSEN else GREY for n in names],
                   edgecolor="white", linewidth=2)
    for bar, v in zip(bars, scores):
        ax.text(bar.get_width() + max(scores) * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{v:,.0f}".replace(",", " "), va="center", fontsize=10, color=INK)
    ax.set_xlim(0, max(scores) * 1.13)
    ax.set_xlabel("gemiddelde score", color=MUTED)
    style(ax)
    title(fig, ax, "Gemiddelde score per algoritme", sub + "  ·  oranje = ons algoritme")
    save(fig, "vergelijking_score.png")

    # 2. % spellen dat een tegel haalt
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    h = 0.26
    for i, (m, color) in enumerate(zip(("512", "1024", "2048"), SHADES)):
        vals = [s[n]["pct_reached"][m] for n in names]
        ys = [y + (1 - i) * h for y in range(len(names))]
        ax.barh(ys, vals, height=h, color=color, edgecolor="white", linewidth=1.5, label=f"tegel {m}")
        for y, v in zip(ys, vals):
            if v > 0:
                ax.text(v + 1, y, f"{v:.0f}%", va="center", fontsize=8.5, color=INK)
    for y, n in enumerate(names):
        if s[n]["pct_reached"]["512"] == 0:
            ax.text(1, y, "geen enkel spel haalt 512", va="center", fontsize=9.5, color=MUTED)
    ax.set_yticks(range(len(names)), names)
    ax.set_xlim(0, 112)
    ax.set_xticks(range(0, 101, 20), [f"{x}%" for x in range(0, 101, 20)])
    ax.set_xlabel("percentage van de spellen", color=MUTED)
    style(ax)
    ax.legend(loc="upper right", frameon=False, fontsize=10, reverse=True)
    title(fig, ax, "Hoeveel procent van de spellen haalt 512, 1024 en 2048?", sub)
    save(fig, "vergelijking_tegels.png")


def training():
    file = OUT / "training.json"
    if not file.exists():
        print("overgeslagen: draai eerst python train.py")
        return
    data = json.loads(file.read_text(encoding="utf-8"))
    hist = data["history"]

    # 3. leercurve
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    xs = [h["iteration"] for h in hist]
    ax.scatter(xs, [h["fitness"] for h in hist], s=22, color=GREY, zorder=2, label="geprobeerde gewichten")
    acc = [h for h in hist if h["accepted"]]
    ax.scatter([h["iteration"] for h in acc], [h["fitness"] for h in acc], s=40, color=ORANGE,
               edgecolor="white", linewidth=1.5, zorder=4, label="overgenomen (beter)")
    ax.step(xs, [h["best_fitness"] for h in hist], where="post", color=ORANGE, linewidth=2,
            zorder=3, label="beste tot nu toe")
    ax.set_xlabel("leerstap", color=MUTED)
    ax.set_ylabel(f"gemiddelde score ({len(data['train_seeds'])} spellen)", color=MUTED)
    ax.set_ylim(bottom=0)
    style(ax, "y")
    ax.legend(loc="lower right", frameon=False, fontsize=10)
    first, last = hist[0]["best_fitness"], hist[-1]["best_fitness"]
    num = lambda v: f"{v:,.0f}".replace(",", " ")  # noqa: E731  3 412 i.p.v. 3,412
    title(fig, ax, "Leercurve: de AI leert de gewichten van zijn heuristiek",
          f"(1+1)-evolutiestrategie, Expectimax diepte {data['depth']}  ·  "
          f"van {num(first)} naar {num(last)} punten (+{100 * (last - first) / first:.0f}%)")
    save(fig, "leercurve.png")

    # 4. test op nieuwe spellen
    t = data["test"]
    labels = [("start", "Start\n(alles gewicht 1)"), ("geleerd", "Geleerd\n(train.py)"),
              ("handmatig", "Handmatig\n(nneonneo)")]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    vals = [t[k]["avg_score"] for k, _ in labels]
    bars = ax.bar([l for _, l in labels], vals, width=0.55,
                  color=[GREY, ORANGE, GREY], edgecolor="white", linewidth=2)
    for bar, (k, _) in zip(bars, labels):
        pct = t[k]["pct_reached"]
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(vals) * 0.02,
                f"{bar.get_height():,.0f}".replace(",", " ") + f"\n512: {pct['512']:.0f}%  ·  1024: {pct['1024']:.0f}%",
                ha="center", va="bottom", fontsize=9.5, color=INK)
    ax.set_ylim(0, max(vals) * 1.3)
    ax.set_ylabel("gemiddelde score", color=MUTED)
    style(ax, "y")
    title(fig, ax, f"Test op {len(data['test_seeds'])} nieuwe spellen (niet gebruikt tijdens het leren)",
          f"Expectimax diepte {data['depth']}, max {data['max_moves']} zetten per spel")
    save(fig, "leren_test.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    comparison()
    training()
