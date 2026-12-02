"""
AI-spelers voor 2048.

Klassen
-------
  Heuristic     : beoordeelt een bord met een gewogen som van kenmerken
                  (lege cellen, samenvoegingen, monotonie, grote tegels).
  AIPlayer      : basisklasse. Onthoudt na elke zet WAAROM die gekozen werd
                  (`last_info`), zodat het AI-paneel dat kan tonen.
  GreedyAI      : niveau Makkelijk. Kiest de zet die NU de meeste punten geeft.
  ExpectimaxAI  : niveaus Middelmatig en Moeilijk. Het gekozen algoritme.
  RandomAI      : vergelijkingspunt: kiest een willekeurige zet.
  MonteCarloAI  : geprobeerd alternatief: speelt willekeurige spelletjes uit.
  MinimaxAI     : geprobeerd alternatief: gaat uit van de slechtst mogelijke tegel.

Gebruik (met het bord uit game.py):

    from ai import make_ai
    ai, delay_ms = make_ai("Moeilijk")
    richting = ai.choose_move(board)   # "left", "right", "up", "down" of None
    ai.last_info                       # waarde per zet, diepte, rekentijd, ...

Expectimax
----------
2048 is geen spel tegen een tegenstander die jou wil laten verliezen, maar
tegen het toeval: na elke zet verschijnt er op een willekeurige lege cel een
2 (90%) of een 4 (10%). Daarom wisselt de zoekboom af tussen:
  * MAX-knopen   : de AI kiest de beste zet (maximum),
  * KANS-knopen  : het spel plaatst een tegel -> gewogen gemiddelde
                   (verwachtingswaarde) over alle mogelijke plaatsingen.
Aan de bladeren wordt het bord beoordeeld met de heuristiek.

Intern rekent de AI met een snellere voorstelling van het bord: een tuple van
16 getallen met de "rang" van elke tegel (0 = leeg, 1 = 2, 2 = 4, 3 = 8, ...).
Het bord uit game.py wordt daar één keer per zet naar omgezet.
"""
import random
import time

from game import DIRECTIONS, move, valid_moves


class _Timeout(Exception):
    """Wordt opgegooid als een diepere zoektocht over het tijdsbudget gaat."""


# ------------------------------------------------------- interne bordvorm
def _to_ranks(board):
    """Bord uit game.py (4 lijsten met 0, 2, 4, 8, ...) -> tuple van 16 rangen."""
    return tuple(v.bit_length() - 1 if v else 0 for row in board for v in row)


# Voor elke richting: de indexen van de 4 lijnen, telkens in de volgorde
# waarin de tegels naar voren schuiven.
_LINES = {
    "left": [(r * 4, r * 4 + 1, r * 4 + 2, r * 4 + 3) for r in range(4)],
    "right": [(r * 4 + 3, r * 4 + 2, r * 4 + 1, r * 4) for r in range(4)],
    "up": [(c, c + 4, c + 8, c + 12) for c in range(4)],
    "down": [(c + 12, c + 8, c + 4, c) for c in range(4)],
}

_slide_cache = {}


def _slide(row):
    """Schuift een lijn van 4 rangen naar voren en voegt gelijke tegels samen
    (zelfde regels als game.merge_row). Resultaat wordt onthouden."""
    res = _slide_cache.get(row)
    if res is not None:
        return res
    tiles = [v for v in row if v]
    out = []
    i = 0
    while i < len(tiles):
        if i + 1 < len(tiles) and tiles[i] == tiles[i + 1]:
            out.append(tiles[i] + 1)  # rang + 1 = waarde x 2
            i += 2
        else:
            out.append(tiles[i])
            i += 1
    res = tuple(out + [0] * (4 - len(out)))
    _slide_cache[row] = res
    return res


def _move(b, direction):
    """Snelle zet op de interne bordvorm. Geeft (nieuw_bord, verschoven?)."""
    nb = list(b)
    for i0, i1, i2, i3 in _LINES[direction]:
        nb[i0], nb[i1], nb[i2], nb[i3] = _slide((b[i0], b[i1], b[i2], b[i3]))
    nb = tuple(nb)
    return nb, nb != b


def _spawn(b, rng):
    """Zet een willekeurige nieuwe tegel op het interne bord (voor simulaties)."""
    empties = [i for i in range(16) if b[i] == 0]
    if not empties:
        return b
    i = rng.choice(empties)
    return b[:i] + (2 if rng.random() < 0.1 else 1,) + b[i + 1:]


# ---------------------------------------------------------------- heuristiek
# Startgewichten, overgenomen uit nneonneo (2014). train.py kan ze zelf leren.
DEFAULT_WEIGHTS = {
    "lost_penalty": 200000.0,  # vaste bonus zolang je niet verloren bent
    "empty_weight": 270.0,     # + per lege cel
    "merge_weight": 700.0,     # + per mogelijke samenvoeging
    "mono_weight": 47.0,       # - als een lijn niet netjes op- of afloopt
    "mono_power": 4.0,
    "sum_weight": 11.0,        # - voor grote tegels (verspreid = slecht)
    "sum_power": 3.5,
}


class Heuristic:
    """Beoordeelt een bord. Per rij en per kolom worden 4 kenmerken gemeten:

        waarde = vast + w_leeg * lege_cellen + w_samen * samenvoegingen
                      - w_mono * niet_monotoon - w_som * grote_tegels

    Dat is een gewogen som, net zoals één neuron in een neuraal netwerk.
    Hoger = beter bord."""

    def __init__(self, weights=None):
        self.weights = dict(DEFAULT_WEIGHTS)
        if weights:
            self.weights.update(weights)
        self._cache = {}  # per lijn van 4 tegels: waarde onthouden

    def line_features(self, row):
        """De 4 kenmerken van één lijn (rij of kolom) van 4 rangen."""
        w = self.weights
        total = empty = merges = 0
        prev = counter = 0
        for rank in row:
            total += rank ** w["sum_power"]
            if rank == 0:
                empty += 1
            else:
                if prev == rank:
                    counter += 1
                elif counter > 0:
                    merges += 1 + counter
                    counter = 0
                prev = rank
        if counter > 0:
            merges += 1 + counter

        mono_left = mono_right = 0.0
        for i in range(1, 4):
            a, b = row[i - 1], row[i]
            if a > b:
                mono_left += a ** w["mono_power"] - b ** w["mono_power"]
            else:
                mono_right += b ** w["mono_power"] - a ** w["mono_power"]
        return empty, merges, min(mono_left, mono_right), total

    def line_value(self, row):
        h = self._cache.get(row)
        if h is None:
            w = self.weights
            empty, merges, mono, total = self.line_features(row)
            h = (w["lost_penalty"] + w["empty_weight"] * empty + w["merge_weight"] * merges
                 - w["mono_weight"] * mono - w["sum_weight"] * total)
            self._cache[row] = h
        return h

    def evaluate(self, b):
        """Waarde van een intern bord (tuple van 16 rangen)."""
        value = self.line_value
        s = 0.0
        for r in range(0, 16, 4):
            s += value(b[r:r + 4])
        for c in range(4):
            s += value(b[c::4])
        return s

    def explain(self, board):
        """Uitleg voor het AI-paneel: elk kenmerk (opgeteld over 4 rijen en
        4 kolommen), het gewicht ervan en de bijdrage aan de totale waarde."""
        b = _to_ranks(board)
        lines = [b[r:r + 4] for r in range(0, 16, 4)] + [b[c::4] for c in range(4)]
        sums = [0.0, 0.0, 0.0, 0.0]
        for line in lines:
            for i, f in enumerate(self.line_features(line)):
                sums[i] += f
        w = self.weights
        parts = [
            ("Lege cellen", sums[0], w["empty_weight"], +1),
            ("Samenvoegingen", sums[1], w["merge_weight"], +1),
            ("Niet-monotoon", sums[2], w["mono_weight"], -1),
            ("Grote tegels", sums[3], w["sum_weight"], -1),
        ]
        features = [{"name": n, "value": v, "weight": wt, "contribution": sign * wt * v}
                     for n, v, wt, sign in parts]
        base = 8 * w["lost_penalty"]
        return {"features": features, "base": base,
                "total": base + sum(f["contribution"] for f in features)}


_DEFAULT_HEURISTIC = Heuristic()


def evaluate(board):
    """Heuristische waarde van een bord uit game.py. Hoger = beter."""
    return _DEFAULT_HEURISTIC.evaluate(_to_ranks(board))


# ------------------------------------------------------------ AI-spelers
class AIPlayer:
    """Basisklasse. `mistake_rate` = kans dat de AI bewust een willekeurige zet doet."""

    name = "AI"

    def __init__(self, mistake_rate=0.0, seed=None, heuristic=None):
        self.mistake_rate = mistake_rate
        self.rng = random.Random(seed)
        self.h = heuristic or _DEFAULT_HEURISTIC
        self.last_info = None
        self._values = {}
        self._depth = None
        self._nodes = 0

    def choose_move(self, board):
        """Krijgt het bord uit game.py en geeft een richting terug
        ("left", "right", "up" of "down"), of None als er geen zet meer is.
        Het bord zelf wordt niet aangepast. Daarna staat in `self.last_info`
        hoe de beslissing genomen werd."""
        t0 = time.perf_counter()
        info = {"algorithm": type(self).__name__, "values": {}, "best": None,
                "chosen": None, "mistake": False, "depth": None, "nodes": 0, "ms": 0.0}
        moves = valid_moves(board)
        if moves:
            self._values, self._depth, self._nodes = {}, None, 0
            best = self.best_move(board, moves)
            chosen = best
            if self.mistake_rate and self.rng.random() < self.mistake_rate:
                chosen = self.rng.choice(moves)
                info["mistake"] = chosen != best
            info.update(values=dict(self._values), best=best, chosen=chosen,
                        depth=self._depth, nodes=self._nodes)
        info["ms"] = (time.perf_counter() - t0) * 1000
        self.last_info = info
        return info["chosen"]

    def best_move(self, board, moves):
        raise NotImplementedError


class RandomAI(AIPlayer):
    """Vergelijkingspunt: denkt helemaal niet na."""

    name = "Willekeurig"

    def best_move(self, board, moves):
        return self.rng.choice(moves)


class GreedyAI(AIPlayer):
    """Makkelijk: kijkt maar één zet vooruit en wil alleen direct punten."""

    name = "Makkelijk"

    def best_move(self, board, moves):
        points = {d: move(board, d)[1] for d in moves}
        self._values = points
        self._depth = 0
        best_score = max(points.values())
        best = [d for d in moves if points[d] == best_score]
        return self.rng.choice(best)


class ExpectimaxAI(AIPlayer):
    """Expectimax-zoekalgoritme (het gekozen algoritme).

    depth       : aantal kans-lagen (tegel-plaatsingen) dat vooruit gekeken wordt
    adaptive    : diepte verhogen als het bord bijna vol is
    """

    name = "Expectimax"
    MIN_PROB = 1e-4  # takken die zeer onwaarschijnlijk zijn, niet verder zoeken

    def __init__(self, depth=2, adaptive=False, max_depth=3, time_budget=0.5, **kw):
        super().__init__(**kw)
        self.depth = depth
        self.adaptive = adaptive
        self.max_depth = max_depth
        self.time_budget = time_budget  # seconden voor de extra diepere zoektocht
        self._tt = {}
        self._deadline = None
        self._search_nodes = 0

    def _depth_for(self, b):
        if not self.adaptive:
            return self.depth
        # Weinig lege cellen = weinig takken (snel) én gevaarlijk (diep
        # zoeken loont). Veel lege cellen = veel takken (traag) en veilig.
        if b.count(0) <= 3:
            return self.max_depth
        return self.depth

    def best_move(self, board, moves):
        """Iterative deepening: eerst diepte `self.depth`, daarna (indien
        adaptief) dieper zolang het binnen het tijdsbudget lukt."""
        b = _to_ranks(board)
        target = self._depth_for(b)
        best = self._search(b, moves, self.depth, deadline=None)
        for depth in range(self.depth + 1, target + 1):
            try:
                best = self._search(b, moves, depth,
                                    deadline=time.perf_counter() + self.time_budget)
            except _Timeout:
                break  # te traag -> hou het resultaat van de vorige diepte
        return best

    def _search(self, b, moves, depth, deadline):
        self._tt = {}  # transpositietabel: hetzelfde bord niet 2x berekenen
        self._deadline = deadline
        self._search_nodes = 0
        values = {}
        try:
            for d in moves:
                nb, _ = _move(b, d)
                values[d] = self._chance(nb, depth, 1.0)
        finally:
            self._nodes += self._search_nodes
        # pas na een volledige zoektocht de waarden overnemen
        self._values, self._depth = values, depth
        return max(moves, key=lambda d: values[d])

    def _tick(self):
        self._search_nodes += 1
        if (self._deadline is not None and self._search_nodes % 256 == 0
                and time.perf_counter() > self._deadline):
            raise _Timeout

    def _chance(self, b, depth, prob):
        """KANS-knoop: verwachtingswaarde over alle mogelijke nieuwe tegels."""
        if depth <= 0 or prob < self.MIN_PROB:
            return self.h.evaluate(b)
        self._tick()
        key = (b, depth)
        cached = self._tt.get(key)
        if cached is not None:
            return cached

        empties = [i for i in range(16) if b[i] == 0]
        n = len(empties)
        total = 0.0
        for i in empties:
            for rank, p in ((1, 0.9), (2, 0.1)):  # tegel 2 (90%) of 4 (10%)
                nb = b[:i] + (rank,) + b[i + 1:]
                total += p * self._max(nb, depth - 1, prob * p / n)
        result = total / n
        self._tt[key] = result
        return result

    def _max(self, b, depth, prob):
        """MAX-knoop: de beste zet voor de AI."""
        best = 0.0  # geen zetten meer = verloren = slechtste waarde
        for d in DIRECTIONS:
            nb, moved = _move(b, d)
            if moved:
                v = self._chance(nb, depth, prob)
                if v > best:
                    best = v
        return best


class MinimaxAI(ExpectimaxAI):
    """Geprobeerd en afgewezen. Zelfde zoekboom als Expectimax, maar in de
    kans-knopen neemt hij het MINIMUM: hij gaat ervan uit dat de nieuwe tegel
    altijd op de slechtst mogelijke plek valt (alsof er een tegenstander is)."""

    name = "Minimax"

    def _chance(self, b, depth, prob):
        if depth <= 0:
            return self.h.evaluate(b)
        self._tick()
        key = (b, depth)
        cached = self._tt.get(key)
        if cached is not None:
            return cached
        worst = float("inf")
        for i in range(16):
            if b[i] == 0:
                for rank in (1, 2):
                    v = self._max(b[:i] + (rank,) + b[i + 1:], depth - 1, prob)
                    if v < worst:
                        worst = v
        result = worst if worst != float("inf") else self.h.evaluate(b)
        self._tt[key] = result
        return result


class MonteCarloAI(AIPlayer):
    """Geprobeerd alternatief. Speelt na elke mogelijke zet `rollouts`
    willekeurige spelletjes uit (max `length` zetten) en kiest de zet waarbij
    de borden gemiddeld het langst overleven en het meeste opleveren."""

    name = "Monte Carlo"

    def __init__(self, rollouts=20, length=60, **kw):
        super().__init__(**kw)
        self.rollouts = rollouts
        self.length = length

    def best_move(self, board, moves):
        b = _to_ranks(board)
        values = {}
        for d in moves:
            nb, _ = _move(b, d)
            values[d] = sum(self._rollout(nb) for _ in range(self.rollouts)) / self.rollouts
        self._values, self._depth = values, None
        return max(moves, key=lambda d: values[d])

    def _rollout(self, b):
        rng = self.rng
        for _ in range(self.length):
            b = _spawn(b, rng)
            options = [nb for nb, moved in (_move(b, d) for d in DIRECTIONS) if moved]
            if not options:
                break
            b = rng.choice(options)
        return sum(1 << r for r in b if r)  # som van de tegels: langer overleven = meer


# ------------------------------------------------------- moeilijkheidsgraden
DIFFICULTIES = {
    # naam: (fabriek voor de AI, wachttijd tussen zetten in ms)
    "Makkelijk": (lambda: GreedyAI(mistake_rate=0.30), 700),
    "Middelmatig": (lambda: ExpectimaxAI(depth=1, mistake_rate=0.05), 400),
    "Moeilijk": (lambda: ExpectimaxAI(depth=2, adaptive=True, max_depth=3), 180),
}


def make_ai(difficulty):
    """Geeft (ai, wachttijd_in_ms) terug voor "Makkelijk", "Middelmatig"
    of "Moeilijk"."""
    factory, delay_ms = DIFFICULTIES[difficulty]
    ai = factory()
    ai.name = difficulty
    return ai, delay_ms
