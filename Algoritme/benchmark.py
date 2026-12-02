"""
Test hoe sterk elke moeilijkheidsgraad is (zonder interface).

Gebruik:
    python benchmark.py                 # 5 spellen per niveau, max 400 zetten
    python benchmark.py 10 0            # 10 spellen, onbeperkt aantal zetten
"""
import random
import sys
import time
from pathlib import Path

# game.py staat in de hoofdmap van het project, één map hoger dan Algoritme/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai import make_ai, DIFFICULTIES  # noqa: E402
from game import new_board, add_tile, move


def play(difficulty, seed, max_moves):
    ai, _ = make_ai(difficulty)
    rng = random.Random(seed)
    board = new_board()
    add_tile(board, rng)
    add_tile(board, rng)
    score = moves = 0
    t0 = time.perf_counter()
    while max_moves == 0 or moves < max_moves:
        direction = ai.choose_move(board)
        if direction is None:  # geen zetten meer: game over
            break
        board, points = move(board, direction)
        score += points
        moves += 1
        add_tile(board, rng)
    dt = time.perf_counter() - t0
    return score, max(max(row) for row in board), moves, dt


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    max_moves = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    limit = "onbeperkt" if max_moves == 0 else f"max {max_moves}"
    print(f"{games} spellen per niveau, {limit} zetten per spel\n")
    print(f"{'niveau':<12}{'gem. score':>11}{'gem. zetten':>13}"
          f"{'beste tegel':>13}{'ms/zet':>9}")
    for diff in DIFFICULTIES:
        results = [play(diff, seed, max_moves) for seed in range(games)]
        avg_score = sum(r[0] for r in results) / games
        avg_moves = sum(r[2] for r in results) / games
        best_tile = max(r[1] for r in results)
        ms = 1000 * sum(r[3] for r in results) / max(1, sum(r[2] for r in results))
        print(f"{diff:<12}{avg_score:>11.0f}{avg_moves:>13.0f}"
              f"{best_tile:>13}{ms:>9.1f}")


if __name__ == "__main__":
    main()
