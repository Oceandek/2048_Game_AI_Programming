"""
experiments.py - bewijs dat Expectimax het juiste algoritme is.

Elk algoritme speelt dezelfde spellen (zelfde seeds = zelfde toeval) tot het
vastzit of tot het maximum aantal zetten. We meten:
  * gemiddelde score
  * hoeveel procent van de spellen de tegel 256 / 512 / 1024 / 2048 haalt
  * rekentijd per zet

Gebruik:
    python experiments.py            # 10 spellen per algoritme, max 2000 zetten
    python experiments.py 20 3000    # 20 spellen, max 3000 zetten

Resultaat: resultaten/vergelijking.json  (grafieken: python grafieken.py)
De spellen worden verdeeld over alle processorkernen.
"""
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

OUT = Path(__file__).parent / "resultaten"
MILESTONES = (256, 512, 1024, 2048)

# naam: (klasse, instellingen). De volgorde is ook de volgorde in de grafieken.
ALGORITHMS = {
    "Willekeurig": (RandomAI, {}),
    "Greedy": (GreedyAI, {}),
    "Monte Carlo": (MonteCarloAI, {}),
    "Minimax (diepte 2)": (MinimaxAI, {"depth": 2}),
    "Expectimax (diepte 1)": (ExpectimaxAI, {"depth": 1}),
    "Expectimax (diepte 2-3)": (ExpectimaxAI, {"depth": 2, "adaptive": True, "max_depth": 3}),
}


def play_game(task):
    """Speelt één spel. task = (algoritme, seed, max_zetten)."""
    name, seed, max_moves = task
    cls, kwargs = ALGORITHMS[name]
    ai = cls(seed=seed, **kwargs)
    rng = random.Random(seed)
    board = new_board()
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0
    think = 0.0
    while max_moves == 0 or moves < max_moves:
        t0 = time.perf_counter()
        direction = ai.choose_move(board)
        think += time.perf_counter() - t0
        if direction is None:
            break
        board, points = move(board, direction)
        score += points
        moves += 1
        add_tile(board, rng)
    return {"algorithm": name, "seed": seed, "score": score, "moves": moves,
            "highest": max(max(row) for row in board),
            "stuck": ai.choose_move(board) is None,
            "ms_per_move": 1000 * think / max(1, moves)}


def summarize(games):
    """Per algoritme: gemiddelden en percentages."""
    summary = {}
    for name in ALGORITHMS:
        g = [x for x in games if x["algorithm"] == name]
        n = len(g)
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
    n_games = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    max_moves = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    tasks = [(name, seed, max_moves) for name in ALGORITHMS for seed in range(n_games)]
    # de traagste eerst starten, zodat alle kernen tegelijk klaar zijn
    tasks.sort(key=lambda t: "Expectimax (diepte 2-3)" not in t[0] and "Minimax" not in t[0])
    print(f"{len(ALGORITHMS)} algoritmes x {n_games} spellen, max {max_moves} zetten per spel")

    t0 = time.time()
    games = []
    with mp.Pool() as pool:
        for i, result in enumerate(pool.imap_unordered(play_game, tasks), 1):
            games.append(result)
            print(f"  [{i:>3}/{len(tasks)}] {result['algorithm']:<24} seed {result['seed']:>2}: "
                  f"score {result['score']:>6}, tegel {result['highest']:>4}, "
                  f"{result['moves']:>4} zetten  ({time.time() - t0:.0f} s)", flush=True)

    summary = summarize(games)
    OUT.mkdir(exist_ok=True)
    data = {"n_games": n_games, "max_moves": max_moves, "milestones": MILESTONES,
            "summary": summary, "games": sorted(games, key=lambda x: (x["algorithm"], x["seed"]))}
    (OUT / "vergelijking.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    print(f"\n{'algoritme':<25}{'gem. score':>11}{'256':>7}{'512':>7}{'1024':>7}{'2048':>7}{'ms/zet':>9}")
    for name, s in summary.items():
        pct = "".join(f"{s['pct_reached'][str(m)]:>6.0f}%" for m in MILESTONES)
        print(f"{name:<25}{s['avg_score']:>11.0f}{pct}{s['ms_per_move']:>9.1f}")
    print(f"\nOpgeslagen in {OUT / 'vergelijking.json'}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
