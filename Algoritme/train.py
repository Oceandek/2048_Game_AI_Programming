# Laat de AI zelf de gewichten van zijn heuristiek leren (met een evolutiestrategie).
# Starten: python train.py  (of python train.py 200 voor 200 leerstappen)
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

OUT = Path(__file__).parent / "resultaten"  # map waar training.json komt
TUNED = ("empty_weight", "merge_weight", "mono_weight", "sum_weight")  # de 4 gewichten die we leren
START = {k: 1.0 for k in TUNED}                # startgewichten: naïef, alles weegt even zwaar
HAND = {k: DEFAULT_WEIGHTS[k] for k in TUNED}  # de overgenomen gewichten (nneonneo), om mee te vergelijken
TRAIN_SEEDS = list(range(100, 132))            # 32 spellen waarop de AI leert
TEST_SEEDS = list(range(1000, 1064))           # 64 andere spellen om achteraf eerlijk te testen
DEPTH = 0          # zoekdiepte: 0 = niet vooruitkijken, zodat de score volledig van de gewichten afhangt
MAX_MOVES = 5000   # maximum aantal zetten per spel


def play(task):
    # Speelt één spel met bepaalde gewichten en geeft de score terug.
    weights, seed = task  # de gewichten om te testen en de seed (welke tegels er komen)
    ai = ExpectimaxAI(depth=DEPTH, heuristic=Heuristic(weights))  # de AI met deze gewichten
    rng = random.Random(seed)  # toevalsgenerator: zelfde seed = elke keer dezelfde tegels
    board = new_board()        # het speelbord
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0  # score = punten tot nu toe, moves = aantal gespeelde zetten
    while moves < MAX_MOVES:
        direction = ai.choose_move(board)  # de zet die de AI kiest
        if direction is None:
            break  # geen zetten meer
        board, points = move(board, direction)  # het nieuwe bord en de punten van deze zet
        score += points
        moves += 1
        add_tile(board, rng)
    return {"score": score, "highest": max(max(row) for row in board), "moves": moves}


def evaluate(pool, weights, seeds):
    # Laat de gewichten alle spellen spelen (verdeeld over de processorkernen) en geeft het gemiddelde.
    results = pool.map(play, [(weights, s) for s in seeds])  # het resultaat van elk gespeeld spel
    return sum(r["score"] for r in results) / len(results), results


def test_summary(results):
    n = len(results)  # aantal gespeelde testspellen
    return {"avg_score": sum(r["score"] for r in results) / n,
            "pct_reached": {str(m): 100 * sum(r["highest"] >= m for r in results) / n
                            for m in (256, 512, 1024, 2048)},
            "scores": [r["score"] for r in results]}


def main():
    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 100  # aantal leerstappen
    rng = random.Random(42)  # toevalsgenerator voor de aanpassingen, vaste seed zodat je het leren kan herhalen
    sigma = 1.0              # hoe groot de willekeurige aanpassingen zijn
    t0 = time.time()         # starttijd, om de duur te tonen

    with mp.Pool() as pool:  # groep processen: de spellen lopen tegelijk op alle kernen
        best = dict(START)   # de beste gewichten tot nu toe
        best_fit, _ = evaluate(pool, best, TRAIN_SEEDS)  # de gemiddelde score van die beste gewichten
        # history = wat er bij elke leerstap gebeurde (voor de leercurve)
        history = [{"iteration": 0, "fitness": best_fit, "best_fitness": best_fit,
                    "accepted": True, "sigma": sigma, "weights": dict(best)}]
        print(f"start: gemiddelde score {best_fit:.0f}")

        for it in range(1, iterations + 1):  # it = nummer van de leerstap
            # cand = nieuwe kandidaat: elk gewicht maal e^(toeval), zo blijft het positief en kan het groeien of krimpen
            cand = {k: v * math.exp(rng.gauss(0, sigma)) for k, v in best.items()}
            fit, _ = evaluate(pool, cand, TRAIN_SEEDS)  # gemiddelde score van de kandidaat
            accepted = fit > best_fit  # True als de kandidaat beter speelt, dan houden we hem
            if accepted:
                best, best_fit = cand, fit
                sigma = min(2.0, sigma * 1.5)    # het lukt: grotere stappen proberen
            else:
                sigma = max(0.05, sigma * 0.95)  # het lukt niet: voorzichtiger zoeken
            history.append({"iteration": it, "fitness": fit, "best_fitness": best_fit,
                            "accepted": accepted, "sigma": sigma, "weights": cand})
            print(f"stap {it:>3}: kandidaat {fit:>7.0f}  beste {best_fit:>7.0f}  "
                  f"{'OVERGENOMEN' if accepted else '           '}  ({time.time() - t0:.0f} s)",
                  flush=True)

        # Test op spellen die de AI tijdens het leren nooit gezien heeft,
        # om te zien of hij echt beter werd en niet alleen die 32 spellen vanbuiten kent.
        print(f"\nTesten op {len(TEST_SEEDS)} nieuwe spellen...")
        test = {}  # testresultaten per set gewichten: start, geleerd en handmatig
        for label, weights in (("start", START), ("geleerd", best), ("handmatig", HAND)):
            _, results = evaluate(pool, weights, TEST_SEEDS)  # resultaten van alle testspellen
            test[label] = test_summary(results)
            print(f"  {label:<10} gemiddelde score {test[label]['avg_score']:>7.0f}  "
                  f"512 gehaald: {test[label]['pct_reached']['512']:.0f}%  "
                  f"1024 gehaald: {test[label]['pct_reached']['1024']:.0f}%")

    # Alles opslaan, zodat grafieken.py er de leercurve van kan tekenen.
    OUT.mkdir(exist_ok=True)
    data = {"depth": DEPTH, "max_moves": MAX_MOVES, "train_seeds": TRAIN_SEEDS,  # alles wat in het json-bestand komt
            "test_seeds": TEST_SEEDS, "start": START, "learned": best, "hand": HAND,
            "history": history, "test": test}
    (OUT / "training.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("\nGeleerde gewichten:", {k: round(v, 2) for k, v in best.items()})
    print(f"Opgeslagen in {OUT / 'training.json'}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
