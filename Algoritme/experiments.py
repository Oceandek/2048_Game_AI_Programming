# Vergelijkt Expectimax met andere algoritmes: elk speelt dezelfde spellen.
# Starten: python experiments.py  (of python experiments.py 20 3000 voor 20 spellen, max 3000 zetten)
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

# game.py staat in de hoofdmap van het project, één map hoger dan Algoritme/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai import ExpectimaxAI, GreedyAI, MinimaxAI, MonteCarloAI, RandomAI
from game import add_tile, move, new_board

OUT = Path(__file__).parent / "resultaten"  # map waar de resultaten (vergelijking.json) komen
MILESTONES = (256, 512, 1024, 2048)          # de tegels waarvan we tellen hoe vaak ze gehaald worden

# De algoritmes die meedoen: naam -> (klasse, instellingen). Deze volgorde zie je ook in de grafieken.
ALGORITHMS = {
    "Willekeurig": (RandomAI, {}),
    "Greedy": (GreedyAI, {}),
    "Monte Carlo": (MonteCarloAI, {}),
    "Minimax (diepte 2)": (MinimaxAI, {"depth": 2}),
    "Expectimax (diepte 1)": (ExpectimaxAI, {"depth": 1}),
    "Expectimax (diepte 2-3)": (ExpectimaxAI, {"depth": 2, "adaptive": True, "max_depth": 3}),
}


def play_game(task):
    # Speelt één spel met één algoritme.
    name, seed, max_moves = task  # welk algoritme, welke seed (welke tegels) en het maximum aantal zetten
    cls, kwargs = ALGORITHMS[name]  # de klasse van het algoritme en zijn instellingen
    ai = cls(seed=seed, **kwargs)   # de AI-speler voor dit spel
    rng = random.Random(seed)       # toevalsgenerator voor de tegels: dezelfde seed = exact dezelfde tegels
    board = new_board()             # het speelbord (4 rijen van 4 getallen, 0 = leeg)
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0  # score = punten tot nu toe, moves = aantal gespeelde zetten
    think = 0.0        # totale denktijd van de AI in seconden
    while max_moves == 0 or moves < max_moves:  # 0 = geen limiet
        t0 = time.perf_counter()  # starttijd van deze zet
        direction = ai.choose_move(board)  # de zet die de AI kiest ("left", "right", "up" of "down")
        think += time.perf_counter() - t0  # alleen de denktijd van de AI meten
        if direction is None:
            break
        board, points = move(board, direction)  # het nieuwe bord en de punten van deze zet
        score += points
        moves += 1
        add_tile(board, rng)
    return {"algorithm": name, "seed": seed, "score": score, "moves": moves,
            "highest": max(max(row) for row in board),
            "stuck": ai.choose_move(board) is None,  # echt vast, of gestopt door de limiet?
            "ms_per_move": 1000 * think / max(1, moves)}


def summarize(games):
    # Per algoritme de gemiddelden en de percentages berekenen.
    summary = {}  # algoritme -> zijn resultaten
    for name in ALGORITHMS:
        g = [x for x in games if x["algorithm"] == name]  # alle spellen van dit algoritme
        n = len(g)                                        # aantal spellen van dit algoritme
        summary[name] = {
            "games": n,
            "avg_score": sum(x["score"] for x in g) / n,
            "avg_moves": sum(x["moves"] for x in g) / n,
            "best_tile": max(x["highest"] for x in g),
            "ms_per_move": sum(x["ms_per_move"] for x in g) / n,
            "pct_stuck": 100 * sum(x["stuck"] for x in g) / n,
            "pct_reached": {str(m): 100 * sum(x["highest"] >= m for x in g) / n
                            for m in MILESTONES},
        }
    return summary


def main():
    n_games = int(sys.argv[1]) if len(sys.argv) > 1 else 10      # aantal spellen per algoritme
    max_moves = int(sys.argv[2]) if len(sys.argv) > 2 else 2000  # maximum aantal zetten per spel
    # tasks = lijst van alle spellen die gespeeld moeten worden: (algoritme, seed, max zetten)
    tasks = [(name, seed, max_moves) for name in ALGORITHMS for seed in range(n_games)]
    # De traagste algoritmes eerst starten, dan zijn alle kernen ongeveer tegelijk klaar.
    tasks.sort(key=lambda t: "Expectimax (diepte 2-3)" not in t[0] and "Minimax" not in t[0])
    print(f"{len(ALGORITHMS)} algoritmes x {n_games} spellen, max {max_moves} zetten per spel")

    t0 = time.time()  # starttijd van het hele experiment
    games = []        # de resultaten van alle gespeelde spellen
    with mp.Pool() as pool:  # de spellen lopen tegelijk op alle processorkernen
        for i, result in enumerate(pool.imap_unordered(play_game, tasks), 1):  # i = hoeveelste klaar spel
            games.append(result)
            print(f"  [{i:>3}/{len(tasks)}] {result['algorithm']:<24} seed {result['seed']:>2}: "
                  f"score {result['score']:>6}, tegel {result['highest']:>4}, "
                  f"{result['moves']:>4} zetten  ({time.time() - t0:.0f} s)", flush=True)

    # Opslaan, zodat grafieken.py er de grafieken van kan maken.
    summary = summarize(games)  # de samenvatting per algoritme
    OUT.mkdir(exist_ok=True)
    data = {"n_games": n_games, "max_moves": max_moves, "milestones": MILESTONES,  # alles wat in het json-bestand komt
            "summary": summary, "games": sorted(games, key=lambda x: (x["algorithm"], x["seed"]))}
    (OUT / "vergelijking.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    print(f"\n{'algoritme':<25}{'gem. score':>11}{'256':>7}{'512':>7}{'1024':>7}{'2048':>7}{'ms/zet':>9}")
    for name, s in summary.items():  # s = de resultaten van één algoritme
        pct = "".join(f"{s['pct_reached'][str(m)]:>6.0f}%" for m in MILESTONES)  # de percentages als tekst
        print(f"{name:<25}{s['avg_score']:>11.0f}{pct}{s['ms_per_move']:>9.1f}")
    print(f"\nOpgeslagen in {OUT / 'vergelijking.json'}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
