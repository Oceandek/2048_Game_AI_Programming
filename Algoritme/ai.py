# De AI van 2048: Expectimax (Middelmatig en Moeilijk), Greedy (Makkelijk)
# en de algoritmes die ik ter vergelijking getest heb.
import random
import time

from game import DIRECTIONS, move, valid_moves


class _Timeout(Exception):
    # Gebruik ik om een diepe zoektocht af te breken als die te lang duurt.
    pass


#  snelle bordvorm

def _to_ranks(board):
    # Zet het bord van game.py om naar 16 kleine getallen: 0 = leeg, 1 = 2, 2 = 4, 3 = 8, ...
    # Een tuple is sneller en kan als sleutel in een dictionary (nodig voor de cache).
    return tuple(v.bit_length() - 1 if v else 0 for row in board for v in row)


# Per richting: welke vakjes samen een lijn vormen, in de volgorde waarin de tegels schuiven.
# Zo hoef ik maar één schuiffunctie te schrijven voor alle vier de richtingen.
_LINES = {
    "left": [(r * 4, r * 4 + 1, r * 4 + 2, r * 4 + 3) for r in range(4)],
    "right": [(r * 4 + 3, r * 4 + 2, r * 4 + 1, r * 4) for r in range(4)],
    "up": [(c, c + 4, c + 8, c + 12) for c in range(4)],
    "down": [(c + 12, c + 8, c + 4, c) for c in range(4)],
}

_slide_cache = {}  # lijn voor het schuiven -> lijn na het schuiven, zodat we niets twee keer berekenen


def _slide(row):
    # Schuift één lijn van 4 naar voren en voegt gelijke tegels samen (zelfde regels als game.py).
    res = _slide_cache.get(row)  # het resultaat uit de cache, of None als het er nog niet in zit
    if res is not None:
        return res  # deze lijn heb ik al eens berekend
    tiles = [v for v in row if v]  # de tegels van de lijn, zonder de lege vakken
    out = []  # de nieuwe lijn, die we tegel per tegel opbouwen
    i = 0     # positie in tiles
    while i < len(tiles):
        if i + 1 < len(tiles) and tiles[i] == tiles[i + 1]:
            out.append(tiles[i] + 1)  # twee gelijke tegels: rang + 1, dus de waarde verdubbelt
            i += 2                    # beide tegels zijn gebruikt, zo smelt elke tegel maar één keer
        else:
            out.append(tiles[i])
            i += 1
    res = tuple(out + [0] * (4 - len(out)))  # aanvullen met lege vakken tot er weer 4 zijn
    _slide_cache[row] = res
    return res


def _move(b, direction):
    # Doet een zet op de snelle bordvorm. Geeft het nieuwe bord terug en of er iets verschoof.
    nb = list(b)  # nb = het nieuwe bord, eerst een kopie van het oude
    for i0, i1, i2, i3 in _LINES[direction]:  # i0..i3 = de 4 vakjes van één lijn
        nb[i0], nb[i1], nb[i2], nb[i3] = _slide((b[i0], b[i1], b[i2], b[i3]))
    nb = tuple(nb)
    return nb, nb != b


def _spawn(b, rng):
    # Legt een willekeurige nieuwe tegel: 10% kans op een 4 (rang 2), anders een 2 (rang 1).
    empties = [i for i in range(16) if b[i] == 0]  # posities van alle lege vakken
    if not empties:
        return b
    i = rng.choice(empties)  # het lege vak waar de nieuwe tegel komt
    return b[:i] + (2 if rng.random() < 0.1 else 1,) + b[i + 1:]


#  heuristiek

# De gewichten van de heuristiek. Overgenomen uit nneonneo (2014), train.py kan ze zelf leren.
DEFAULT_WEIGHTS = {
    "lost_penalty": 200000.0,  # vaste bonus zolang je nog niet verloren bent
    "empty_weight": 270.0,     # plus per leeg vak
    "merge_weight": 700.0,     # plus per mogelijke samenvoeging
    "mono_weight": 47.0,       # min als een lijn niet netjes oploopt of afloopt
    "mono_power": 4.0,         # macht: grote sprongen tussen buren wegen veel zwaarder
    "sum_weight": 11.0,        # min voor grote tegels (die verspreid liggen)
    "sum_power": 3.5,          # macht: hoe groter de tegel, hoe zwaarder die meetelt
}


class Heuristic:
    # Geeft een bord een score: elk kenmerk maal zijn gewicht, alles opgeteld.
    # Hoe hoger, hoe beter het bord.

    def __init__(self, weights=None):
        self.weights = dict(DEFAULT_WEIGHTS)  # de gewichten die deze heuristiek gebruikt
        if weights:
            self.weights.update(weights)  # train.py geeft hier zijn eigen gewichten mee
        self._cache = {}  # lijn -> haar score, zodat elke lijn maar één keer beoordeeld wordt

    def line_features(self, row):
        # Meet de 4 kenmerken van één rij of kolom.
        w = self.weights  # korte naam voor de gewichten
        total = empty = merges = 0  # total = grootte van de tegels, empty = lege vakken, merges = samenvoegingen
        prev = counter = 0          # prev = vorige tegel die we zagen, counter = hoeveel keer dezelfde na elkaar
        for rank in row:            # rank = de tegel op dit vak (0 = leeg)
            total += rank ** w["sum_power"]  # grote tegels wegen veel zwaarder door
            if rank == 0:
                empty += 1
            else:
                if prev == rank:
                    counter += 1  # zelfde tegel als de vorige: die kunnen samensmelten
                elif counter > 0:
                    merges += 1 + counter
                    counter = 0
                prev = rank
        if counter > 0:
            merges += 1 + counter

        # Monotonie: hoeveel een lijn "fout" loopt, in beide richtingen.
        # We houden de kleinste, want oplopen naar links of naar rechts is allebei goed.
        mono_left = mono_right = 0.0  # hoe fout de lijn loopt als ze naar links / naar rechts zou moeten oplopen
        for i in range(1, 4):
            a, b = row[i - 1], row[i]  # twee buren in de lijn
            if a > b:
                mono_left += a ** w["mono_power"] - b ** w["mono_power"]
            else:
                mono_right += b ** w["mono_power"] - a ** w["mono_power"]
        return empty, merges, min(mono_left, mono_right), total

    def line_value(self, row):
        h = self._cache.get(row)  # de score van deze lijn, als we ze al kennen
        if h is None:
            w = self.weights
            empty, merges, mono, total = self.line_features(row)  # de 4 kenmerken van deze lijn
            # De eigenlijke formule: plus voor goede dingen, min voor slechte dingen.
            h = (w["lost_penalty"] + w["empty_weight"] * empty + w["merge_weight"] * merges
                 - w["mono_weight"] * mono - w["sum_weight"] * total)
            self._cache[row] = h
        return h

    def evaluate(self, b):
        # Score van het hele bord = de 4 rijen + de 4 kolommen samen.
        value = self.line_value  # korte naam voor de functie die een lijn beoordeelt
        s = 0.0  # de totale score van het bord
        for r in range(0, 16, 4):
            s += value(b[r:r + 4])  # rij
        for c in range(4):
            s += value(b[c::4])     # kolom
        return s

    def explain(self, board):
        # Voor het AI-paneel: per kenmerk de waarde, het gewicht en hoeveel het bijdraagt.
        b = _to_ranks(board)  # het bord in de snelle vorm
        lines = [b[r:r + 4] for r in range(0, 16, 4)] + [b[c::4] for c in range(4)]  # de 4 rijen en 4 kolommen
        sums = [0.0, 0.0, 0.0, 0.0]  # elk kenmerk opgeteld over alle 8 lijnen
        for line in lines:
            for i, f in enumerate(self.line_features(line)):  # i = welk kenmerk, f = de waarde ervan
                sums[i] += f
        w = self.weights
        parts = [  # per kenmerk: naam, waarde, gewicht en of het plus (+1) of min (-1) telt
            ("Lege cellen", sums[0], w["empty_weight"], +1),
            ("Samenvoegingen", sums[1], w["merge_weight"], +1),
            ("Niet-monotoon", sums[2], w["mono_weight"], -1),
            ("Grote tegels", sums[3], w["sum_weight"], -1),
        ]
        # features = dezelfde info als parts, maar met de bijdrage erbij, in de vorm die het paneel verwacht
        features = [{"name": n, "value": v, "weight": wt, "contribution": sign * wt * v}
                     for n, v, wt, sign in parts]
        base = 8 * w["lost_penalty"]  # 8 lijnen, elk met de vaste bonus
        return {"features": features, "base": base,
                "total": base + sum(f["contribution"] for f in features)}


_DEFAULT_HEURISTIC = Heuristic()  # de heuristiek met de standaardgewichten, die het spel gebruikt


def evaluate(board):
    # Score van een bord uit game.py met de standaardgewichten.
    return _DEFAULT_HEURISTIC.evaluate(_to_ranks(board))


#  AI-spelers

class AIPlayer:
    # Basisklasse voor alle AI's. Elke AI moet alleen best_move zelf invullen.

    name = "AI"  # naam van de AI

    def __init__(self, mistake_rate=0.0, seed=None, heuristic=None):
        self.mistake_rate = mistake_rate  # kans op een bewuste fout (voor de makkelijke niveaus)
        self.rng = random.Random(seed)    # toevalsgenerator voor de fouten en bij gelijkspel
        self.h = heuristic or _DEFAULT_HEURISTIC  # de heuristiek die borden beoordeelt
        self.last_info = None  # waarom de laatste zet gekozen werd (voor het AI-paneel)
        self._values = {}      # de waarde die elke richting kreeg bij de laatste zet
        self._depth = None     # hoe diep er gezocht werd bij de laatste zet
        self._nodes = 0        # hoeveel knopen er doorzocht werden bij de laatste zet

    def choose_move(self, board):
        # Dit roept de server op: geeft "left", "right", "up" of "down" terug, of None als het gedaan is.
        t0 = time.perf_counter()  # starttijd, om de rekentijd te meten
        # info = alles over deze beslissing, dat later in last_info komt
        info = {"algorithm": type(self).__name__, "values": {}, "best": None,
                "chosen": None, "mistake": False, "depth": None, "nodes": 0, "ms": 0.0}
        moves = valid_moves(board)  # alle zetten waarbij er echt iets verschuift
        if moves:
            self._values, self._depth, self._nodes = {}, None, 0
            best = self.best_move(board, moves)  # de beste zet volgens de AI (hier denkt hij na)
            chosen = best                        # de zet die we echt doen
            # Op Makkelijk en Middelmatig doet de bot soms expres een willekeurige zet.
            if self.mistake_rate and self.rng.random() < self.mistake_rate:
                chosen = self.rng.choice(moves)
                info["mistake"] = chosen != best
            info.update(values=dict(self._values), best=best, chosen=chosen,
                        depth=self._depth, nodes=self._nodes)
        info["ms"] = (time.perf_counter() - t0) * 1000
        self.last_info = info  # bewaren zodat het AI-paneel het kan tonen
        return info["chosen"]

    def best_move(self, board, moves):
        raise NotImplementedError


class RandomAI(AIPlayer):
    # Kiest gewoon iets willekeurigs. Dient als ondergrens bij het vergelijken.

    name = "Willekeurig"

    def best_move(self, board, moves):
        return self.rng.choice(moves)


class GreedyAI(AIPlayer):
    # Niveau Makkelijk: kiest de zet die nu meteen de meeste punten geeft, zonder vooruit te kijken.

    name = "Makkelijk"

    def best_move(self, board, moves):
        points = {d: move(board, d)[1] for d in moves}  # richting -> hoeveel punten die zet nu oplevert
        self._values = points
        self._depth = 0
        best_score = max(points.values())  # de meeste punten die je met één zet kan halen
        best = [d for d in moves if points[d] == best_score]  # alle zetten die zoveel punten geven
        return self.rng.choice(best)  # bij gelijkspel kiest hij er willekeurig één


class ExpectimaxAI(AIPlayer):
    # Ons algoritme. Kijkt vooruit en rekent met de kans op een 2 (90%) of een 4 (10%).

    name = "Expectimax"
    MIN_PROB = 1e-4  # takken met minder dan 0,01% kans rekenen we niet verder uit

    def __init__(self, depth=2, adaptive=False, max_depth=3, time_budget=0.5, **kw):
        super().__init__(**kw)
        self.depth = depth              # hoeveel nieuwe tegels hij standaard vooruitkijkt
        self.adaptive = adaptive        # True = dieper zoeken als het bord bijna vol is
        self.max_depth = max_depth      # hoe diep hij maximaal mag zoeken
        self.time_budget = time_budget  # hoeveel seconden een extra diepe zoektocht mag duren
        self._tt = {}                   # transpositietabel: (bord, diepte) -> al berekende waarde
        self._deadline = None           # tijdstip waarop de diepe zoektocht moet stoppen
        self._search_nodes = 0          # aantal doorzochte knopen in de huidige zoektocht

    def _depth_for(self, b):
        if not self.adaptive:
            return self.depth
        # Bijna vol bord: weinig mogelijkheden (dus snel) en gevaarlijk, dus dan loont dieper zoeken.
        if b.count(0) <= 3:
            return self.max_depth
        return self.depth

    def best_move(self, board, moves):
        b = _to_ranks(board)        # het bord in de snelle vorm
        target = self._depth_for(b)  # hoe diep we deze zet willen zoeken
        # Eerst altijd de gewone diepte, zodat we zeker een antwoord hebben.
        best = self._search(b, moves, self.depth, deadline=None)  # de beste zet tot nu toe
        # Daarna dieper zoeken zolang dat binnen de tijd lukt (iterative deepening).
        for depth in range(self.depth + 1, target + 1):
            try:
                best = self._search(b, moves, depth,
                                    deadline=time.perf_counter() + self.time_budget)
            except _Timeout:
                break  # te traag: we houden het antwoord van de vorige diepte
        return best

    def _search(self, b, moves, depth, deadline):
        self._tt = {}  # transpositietabel leegmaken: komt hetzelfde bord opnieuw voor, dan rekenen we het niet opnieuw
        self._deadline = deadline
        self._search_nodes = 0
        values = {}  # richting -> verwachte waarde van die zet
        try:
            for d in moves:
                nb, _ = _move(b, d)  # het bord na onze zet
                values[d] = self._chance(nb, depth, 1.0)  # na onze zet is het spel aan de beurt
        finally:
            self._nodes += self._search_nodes
        self._values, self._depth = values, depth  # pas overnemen als de zoektocht helemaal klaar is
        return max(moves, key=lambda d: values[d])  # de zet met de hoogste verwachte waarde

    def _tick(self):
        # Telt de knopen en kijkt af en toe of de tijd al om is.
        self._search_nodes += 1
        if (self._deadline is not None and self._search_nodes % 256 == 0
                and time.perf_counter() > self._deadline):
            raise _Timeout

    def _chance(self, b, depth, prob):
        # KANS-knoop: het spel legt een tegel. We nemen het gemiddelde over alle mogelijkheden.
        # prob = hoe waarschijnlijk het is dat we op dit bord uitkomen
        if depth <= 0 or prob < self.MIN_PROB:
            return self.h.evaluate(b)  # niet verder zoeken: de heuristiek beoordeelt het bord
        self._tick()
        key = (b, depth)  # sleutel voor de transpositietabel
        cached = self._tt.get(key)  # de waarde als we dit bord al eens berekenden
        if cached is not None:
            return cached

        empties = [i for i in range(16) if b[i] == 0]  # posities van de lege vakken
        n = len(empties)  # aantal lege vakken
        total = 0.0       # som van de gewogen waarden van alle mogelijkheden
        for i in empties:  # elk leeg vak...
            for rank, p in ((1, 0.9), (2, 0.1)):  # ...met een 2 (90%) of een 4 (10%); p = de kans
                nb = b[:i] + (rank,) + b[i + 1:]  # het bord met de nieuwe tegel erop
                # gewogen met de kans, en daarna is de AI weer aan zet (MAX-knoop)
                total += p * self._max(nb, depth - 1, prob * p / n)
        result = total / n  # het gemiddelde, want elk leeg vak is even waarschijnlijk
        self._tt[key] = result
        return result

    def _max(self, b, depth, prob):
        # MAX-knoop: de AI is aan zet en kiest de beste zet.
        best = 0.0  # de hoogste waarde tot nu toe; geen enkele zet mogelijk = verloren = 0
        for d in DIRECTIONS:
            nb, moved = _move(b, d)  # het bord na deze zet, en of er iets verschoof
            if moved:
                v = self._chance(nb, depth, prob)  # de verwachte waarde van deze zet
                if v > best:
                    best = v
        return best


class MinimaxAI(ExpectimaxAI):
    # Getest en niet gekozen. Zelfde zoekboom, maar in de kans-knoop neemt hij het slechtste geval,
    # alsof een tegenstander de tegel altijd op de slechtste plek legt. Daardoor speelt hij te voorzichtig.

    name = "Minimax"

    def _chance(self, b, depth, prob):
        if depth <= 0:
            return self.h.evaluate(b)
        self._tick()
        key = (b, depth)  # sleutel voor de transpositietabel
        cached = self._tt.get(key)
        if cached is not None:
            return cached
        worst = float("inf")  # de laagste waarde tot nu toe (we beginnen bij oneindig)
        for i in range(16):
            if b[i] == 0:
                for rank in (1, 2):
                    v = self._max(b[:i] + (rank,) + b[i + 1:], depth - 1, prob)  # waarde met deze tegel
                    if v < worst:
                        worst = v  # hier het verschil met Expectimax: minimum in plaats van gemiddelde
        result = worst if worst != float("inf") else self.h.evaluate(b)
        self._tt[key] = result
        return result


class MonteCarloAI(AIPlayer):
    # Getest en niet gekozen. Speelt na elke zet een aantal willekeurige spelletjes uit
    # en kiest de zet waarbij die gemiddeld het best aflopen.

    name = "Monte Carlo"

    def __init__(self, rollouts=20, length=60, **kw):
        super().__init__(**kw)
        self.rollouts = rollouts  # hoeveel spelletjes per zet
        self.length = length      # hoeveel zetten per spelletje

    def best_move(self, board, moves):
        b = _to_ranks(board)  # het bord in de snelle vorm
        values = {}  # richting -> gemiddelde uitkomst van de spelletjes na die zet
        for d in moves:
            nb, _ = _move(b, d)  # het bord na deze zet
            values[d] = sum(self._rollout(nb) for _ in range(self.rollouts)) / self.rollouts
        self._values, self._depth = values, None
        return max(moves, key=lambda d: values[d])

    def _rollout(self, b):
        # Eén willekeurig spelletje: telkens een nieuwe tegel en een willekeurige zet.
        rng = self.rng
        for _ in range(self.length):
            b = _spawn(b, rng)
            options = [nb for nb, moved in (_move(b, d) for d in DIRECTIONS) if moved]  # alle mogelijke borden na één zet
            if not options:
                break  # vastgelopen
            b = rng.choice(options)
        return sum(1 << r for r in b if r)  # som van de tegels: hoe langer overleefd, hoe hoger


#  moeilijkheden

# Elk niveau: hoe de AI gemaakt wordt, en hoeveel ms de bot wacht voor zijn zet
# (zodat je in het spel kan volgen wat hij doet).
DIFFICULTIES = {
    "Makkelijk": (lambda: GreedyAI(mistake_rate=0.30), 700),
    "Middelmatig": (lambda: ExpectimaxAI(depth=1, mistake_rate=0.05), 400),
    "Moeilijk": (lambda: ExpectimaxAI(depth=2, adaptive=True, max_depth=3), 180),
}


def make_ai(difficulty):
    # Maakt de bot voor een niveau. Geeft (ai, wachttijd in ms) terug.
    factory, delay_ms = DIFFICULTIES[difficulty]  # factory = functie die de AI maakt, delay_ms = wachttijd
    ai = factory()  # de bot zelf
    ai.name = difficulty
    return ai, delay_ms
