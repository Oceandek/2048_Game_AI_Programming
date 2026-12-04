# Test hoe sterk de drie niveaus van het spel zijn, zonder website.
# Starten: python benchmark.py  (of python benchmark.py 10 0 voor 10 spellen zonder zettenlimiet)
import random
import sys
import time
from pathlib import Path

# game.py staat in de hoofdmap van het project, één map hoger dan Algoritme/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai import make_ai, DIFFICULTIES  # noqa: E402
from game import new_board, add_tile, move


def play(difficulty, seed, max_moves):
    # Laat één niveau één spel spelen, precies zoals in het spel zelf (via make_ai).
    ai, _ = make_ai(difficulty)  # de bot van dit niveau (de wachttijd hebben we hier niet nodig)
    rng = random.Random(seed)    # toevalsgenerator voor de nieuwe tegels
    board = new_board()          # het speelbord
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0  # score = punten tot nu toe, moves = aantal gespeelde zetten
    t0 = time.perf_counter()  # starttijd van het spel
    while max_moves == 0 or moves < max_moves:  # 0 = geen limiet
        direction = ai.choose_move(board)  # de zet die de bot kiest
        if direction is None:  # geen zetten meer: game over
            break
        board, points = move(board, direction)  # het nieuwe bord en de punten van deze zet
        score += points
        moves += 1
        add_tile(board, rng)
    dt = time.perf_counter() - t0  # hoe lang het hele spel duurde, in seconden
    return score, max(max(row) for row in board), moves, dt


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 5        # aantal spellen per niveau
    max_moves = int(sys.argv[2]) if len(sys.argv) > 2 else 400  # maximum aantal zetten per spel
    limit = "onbeperkt" if max_moves == 0 else f"max {max_moves}"  # de limiet als tekst, voor de uitvoer
    print(f"{games} spellen per niveau, {limit} zetten per spel\n")
    print(f"{'niveau':<12}{'gem. score':>11}{'gem. zetten':>13}"
          f"{'beste tegel':>13}{'ms/zet':>9}")
    for diff in DIFFICULTIES:  # diff = naam van het niveau (Makkelijk, Middelmatig, Moeilijk)
        results = [play(diff, seed, max_moves) for seed in range(games)]  # per spel: (score, tegel, zetten, tijd)
        avg_score = sum(r[0] for r in results) / games  # gemiddelde score
        avg_moves = sum(r[2] for r in results) / games  # gemiddeld aantal zetten
        best_tile = max(r[1] for r in results)          # hoogste tegel over alle spellen
        ms = 1000 * sum(r[3] for r in results) / max(1, sum(r[2] for r in results))  # gemiddelde tijd per zet in ms
        print(f"{diff:<12}{avg_score:>11.0f}{avg_moves:>13.0f}"
              f"{best_tile:>13}{ms:>9.1f}")


if __name__ == "__main__":
    main()
