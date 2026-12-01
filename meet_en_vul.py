"""meet_en_vul.py - laat de AI per niveau veel spellen spelen en vult dia 15 in.

Gebruik (in de hoofdmap van de repo, naast game.py):
    python meet_en_vul.py --spellen 100 --pptx 2048_AI_lars.pptx --uit 2048_AI_ingevuld.pptx

Wat het doet:
  1. speelt per niveau --spellen volledige spellen (met een vaste seed per spel),
  2. telt hoe vaak 256 / 512 / 1024 / 2048 is gehaald en de gemiddelde score,
  3. bewaart alles in meetresultaten.json,
  4. zet tabel + grafiek in dia 15 van de presentatie.

Het script is gekoppeld aan jullie eigen game.py en Algoritme/ai.py (make_ai), dus het meet
de AI zoals de website hem gebruikt.
"""
import argparse
import json
import random
import time
from multiprocessing import Pool

# ======================= gekoppeld aan de code van het team =======================
# Dit script staat in de hoofdmap van de repo en gebruikt jullie eigen game.py en Algoritme/ai.py.
NIVEAUS = ["Makkelijk", "Middelmatig", "Moeilijk"]       # namen zoals in de tabel

import game as _game
from Algoritme.ai import make_ai as _make_ai

def nieuw_bord(rng):
    """Een nieuw bord met twee starttegels (zoals het spel zelf doet)."""
    bord = _game.new_board()
    _game.add_tile(bord, rng)
    _game.add_tile(bord, rng)
    return bord

def doe_zet(bord, richting, rng):
    """Zet uitvoeren + nieuwe tegel. Geeft (nieuw_bord, punten) of None als de zet niets doet."""
    nieuw, punten = _game.move(bord, richting)
    if nieuw == bord:
        return None
    _game.add_tile(nieuw, rng)
    return nieuw, punten

def maak_speler(niveau, seed):
    """De AI van dit niveau, precies zoals de website hem maakt."""
    ai, _wachttijd = _make_ai(niveau)
    ai.rng = random.Random(seed)
    return ai

def kies_zet(speler, bord):
    return speler.choose_move(bord)
# =========================================================================================

TEGELS = [256, 512, 1024, 2048]
MAX_ZETTEN = 20000                                        # veiligheid tegen oneindige spellen


def speel_spel(args):
    niveau, seed = args
    rng = random.Random(seed)
    speler = maak_speler(niveau, seed)
    bord, score, zetten = nieuw_bord(rng), 0, 0
    while zetten < MAX_ZETTEN:
        richting = kies_zet(speler, bord)
        if richting is None:
            break
        uitkomst = doe_zet(bord, richting, rng)
        if uitkomst is None:
            break
        bord, punten = uitkomst
        score += punten
        zetten += 1
    return niveau, max(max(r) for r in bord), score, zetten


def meet(spellen, niveaus, processen):
    taken = [(n, 1000 + i) for n in niveaus for i in range(spellen)]
    start = time.time()
    res = {n: {"tegels": [], "scores": []} for n in niveaus}
    with Pool(processen) as pool:
        for k, (n, hoogste, score, _zetten) in enumerate(pool.imap_unordered(speel_spel, taken), 1):
            res[n]["tegels"].append(hoogste)
            res[n]["scores"].append(score)
            if k % 5 == 0 or k == len(taken):
                print(f"  {k}/{len(taken)} spellen klaar ({time.time() - start:.0f}s)", flush=True)
    uit = {"spellen": spellen, "niveaus": {}}
    for n in niveaus:
        t, s = res[n]["tegels"], res[n]["scores"]
        uit["niveaus"][n] = {
            "percentages": {str(x): round(100 * sum(1 for h in t if h >= x) / len(t)) for x in TEGELS},
            "gem_score": round(sum(s) / len(s)),
        }
    return uit


def vul_dia(pptx_in, pptx_uit, uit):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.util import Pt

    p = Presentation(pptx_in)
    dia = next(s for s in p.slides
               if any(sh.has_text_frame and sh.text_frame.text.startswith("RESULTAAT · LARS") for sh in s.shapes)
               and any(sh.has_text_frame and sh.text_frame.text.strip() == "Meetresultaten" for sh in s.shapes))

    def zet_tekst(cel_of_shape, tekst):
        tf = cel_of_shape.text_frame
        runs = tf.paragraphs[0].runs
        runs[0].text = tekst
        for r in runs[1:]:
            r.text = ""

    tabel = next(sh for sh in dia.shapes if sh.has_table).table
    for rij in range(1, len(tabel.rows)):
        niveau = tabel.cell(rij, 0).text_frame.text.strip()
        if niveau not in uit["niveaus"]:
            continue
        d = uit["niveaus"][niveau]
        for kol, tegel in enumerate(TEGELS, start=1):
            zet_tekst(tabel.cell(rij, kol), f"{d['percentages'][str(tegel)]}%")
        zet_tekst(tabel.cell(rij, 5), f"{d['gem_score']:,}".replace(",", " "))

    for sh in dia.shapes:
        if sh.has_text_frame and sh.text_frame.text.startswith("[N]"):
            n = uit["spellen"]
            zet_tekst(sh, f"{n} spellen per niveau, met dezelfde spelregels")
            for r in sh.text_frame.paragraphs[0].runs:       # geen cursieve placeholder meer
                r.font.italic = False
                r.font.color.rgb = RGBColor(0x4B, 0x50, 0x5C)

    plek = next(sh for sh in dia.shapes if sh.has_text_frame and sh.text_frame.text.startswith("[Grafiek"))
    x, y, w, h = plek.left, plek.top, plek.width, plek.height
    plek._element.getparent().remove(plek._element)
    cd = CategoryChartData()
    cd.categories = [str(t) for t in TEGELS]
    for niveau, d in uit["niveaus"].items():
        cd.add_series(niveau, [d["percentages"][str(t)] for t in TEGELS])
    chart = dia.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, cd).chart
    chart.has_title = True
    chart.chart_title.text_frame.text = "% spellen per tegel"
    chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(12)
    chart.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(10)
    chart.value_axis.maximum_scale = 100
    chart.value_axis.minimum_scale = 0
    chart.value_axis.tick_labels.font.size = Pt(10)
    chart.category_axis.tick_labels.font.size = Pt(10)
    chart.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xDF, 0xD6)
    for serie, kleur in zip(chart.plots[0].series, ("D9C7A7", "D97706", "1F2430")):
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = RGBColor.from_string(kleur)
    chart.plots[0].gap_width = 60
    p.save(pptx_uit)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spellen", type=int, default=30, help="aantal spellen per niveau")
    ap.add_argument("--processen", type=int, default=4, help="aantal processen tegelijk")
    ap.add_argument("--niveaus", nargs="+", default=NIVEAUS)
    ap.add_argument("--pptx", help="presentatie om in te vullen (dia 15)")
    ap.add_argument("--uit", default="2048_AI_ingevuld.pptx")
    ap.add_argument("--json", default="meetresultaten.json")
    a = ap.parse_args()
    print(f"Meten: {a.spellen} spellen per niveau voor {', '.join(a.niveaus)}")
    uit = meet(a.spellen, a.niveaus, a.processen)
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(uit, f, ensure_ascii=False, indent=2)
    print(json.dumps(uit, ensure_ascii=False, indent=2))
    if a.pptx:
        vul_dia(a.pptx, a.uit, uit)
        print("Presentatie opgeslagen als", a.uit)
