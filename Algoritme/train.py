"""
train.py - de AI leert zelf de gewichten van zijn heuristiek.

Expectimax zelf leert niet: het rekent bij elke zet opnieuw vooruit. Maar hoe
goed het speelt, hangt af van de heuristiek (lege cellen, samenvoegingen,
monotonie, grote tegels) en vooral van hoe zwaar elk kenmerk weegt. Die
gewichten laten we hier LEREN met een (1+1)-evolutiestrategie:

  1. Start met naïeve gewichten: elk kenmerk weegt evenveel (1).
  2. Maak een kandidaat: verander elk gewicht een beetje (willekeurig).
  3. Laat de AI met de kandidaat 32 spellen spelen (vaste seeds).
  4. Hoger gemiddelde dan de huidige beste? Dan neemt de AI die gewichten over.
  5. Herhaal. Lukt het vaak, dan worden de stappen groter, anders kleiner.

Om eerlijk te meten of de AI echt beter werd (en niet alleen die 8 spellen
uit het hoofd leerde), testen we op het einde op 64 NIEUWE spellen:
de startgewichten, de geleerde gewichten en de handmatige gewichten uit
nneonneo (2014).

Gebruik:
    python train.py            # 100 leerstappen
    python train.py 200        # 200 leerstappen

We leren op diepte 0: de AI kijkt alleen naar het bord na zijn eigen zet en
hangt dus volledig af van de heuristiek. Zo zie je het effect van de gewichten
het duidelijkst. (Op diepte 1 overleven bijna alle spellen tot de limiet,
dan zit de score aan een plafond en valt er weinig te leren.)

Resultaat: resultaten/training.json  (grafieken: python grafieken.py)
"""
import json
import math
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

# game.py staat in de hoofdmap van het project, één map hoger dan Algoritme/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai import DEFAULT_WEIGHTS, ExpectimaxAI, Heuristic
from game import add_tile, move, new_board

OUT = Path(__file__).parent / "resultaten"
TUNED = ("empty_weight", "merge_weight", "mono_weight", "sum_weight")
START = {k: 1.0 for k in TUNED}             # naïef: alles weegt even zwaar
HAND = {k: DEFAULT_WEIGHTS[k] for k in TUNED}  # handmatig (nneonneo)
TRAIN_SEEDS = list(range(100, 132))          # spellen om van te leren
TEST_SEEDS = list(range(1000, 1064))         # nieuwe spellen om te testen
DEPTH = 0                                    # alleen de heuristiek telt (zie uitleg boven)
MAX_MOVES = 5000


def play(task):
    """Eén spel met bepaalde gewichten. task = (gewichten, seed). Geeft de score."""
    weights, seed = task
    ai = ExpectimaxAI(depth=DEPTH, heuristic=Heuristic(weights))
    rng = random.Random(seed)
    board = new_board()
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0
    while moves < MAX_MOVES:
        direction = ai.choose_move(board)
        if direction is None:
            break
        board, points = move(board, direction)
        score += points
        moves += 1
        add_tile(board, rng)
    return {"score": score, "highest": max(max(row) for row in board), "moves": moves}


def evaluate(pool, weights, seeds):
    results = pool.map(play, [(weights, s) for s in seeds])
    return sum(r["score"] for r in results) / len(results), results


def test_summary(results):
    n = len(results)
    return {"avg_score": sum(r["score"] for r in results) / n,
            "pct_reached": {str(m): 100 * sum(r["highest"] >= m for r in results) / n
                            for m in (256, 512, 1024, 2048)},
            "scores": [r["score"] for r in results]}


def main():
    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    rng = random.Random(42)  # vaste seed: het leren is te herhalen
    sigma = 1.0              # hoe groot de willekeurige veranderingen zijn
    t0 = time.time()

    with mp.Pool() as pool:
        best = dict(START)
        best_fit, _ = evaluate(pool, best, TRAIN_SEEDS)
        history = [{"iteration": 0, "fitness": best_fit, "best_fitness": best_fit,
                    "accepted": True, "sigma": sigma, "weights": dict(best)}]
        print(f"start: gemiddelde score {best_fit:.0f}")

        for it in range(1, iterations + 1):
            # gewicht x e^(toeval): blijft positief, kan zowel groeien als krimpen
            cand = {k: v * math.exp(rng.gauss(0, sigma)) for k, v in best.items()}
            fit, _ = evaluate(pool, cand, TRAIN_SEEDS)
            accepted = fit > best_fit
            if accepted:
                best, best_fit = cand, fit
                sigma = min(2.0, sigma * 1.5)    # 1/5-regel: lukt het, grotere stappen
            else:
                sigma = max(0.05, sigma * 0.95)  # lukt het niet, kleinere stappen
            history.append({"iteration": it, "fitness": fit, "best_fitness": best_fit,
                            "accepted": accepted, "sigma": sigma, "weights": cand})
            print(f"stap {it:>3}: kandidaat {fit:>7.0f}  beste {best_fit:>7.0f}  "
                  f"{'OVERGENOMEN' if accepted else '           '}  ({time.time() - t0:.0f} s)",
                  flush=True)

        print(f"\nTesten op {len(TEST_SEEDS)} nieuwe spellen...")
        test = {}
        for label, weights in (("start", START), ("geleerd", best), ("handmatig", HAND)):
            _, results = evaluate(pool, weights, TEST_SEEDS)
            test[label] = test_summary(results)
            print(f"  {label:<10} gemiddelde score {test[label]['avg_score']:>7.0f}  "
                  f"512 gehaald: {test[label]['pct_reached']['512']:.0f}%  "
                  f"1024 gehaald: {test[label]['pct_reached']['1024']:.0f}%")

    OUT.mkdir(exist_ok=True)
    data = {"depth": DEPTH, "max_moves": MAX_MOVES, "train_seeds": TRAIN_SEEDS,
            "test_seeds": TEST_SEEDS, "start": START, "learned": best, "hand": HAND,
            "history": history, "test": test}
    (OUT / "training.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("\nGeleerde gewichten:", {k: round(v, 2) for k, v in best.items()})
    print(f"Opgeslagen in {OUT / 'training.json'}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
