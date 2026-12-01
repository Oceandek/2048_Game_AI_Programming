# 2048 AI

Schoolproject AI Programming (VIVES Brugge, Elektronica-ICT, 2026-2027).

We maken het spel 2048, maar dan speelt een AI het zelf. Voor elke zet kijkt de AI vooruit naar wat er kan gebeuren, inclusief de willekeurige nieuwe tegel, en kiest daarna de beste zet.

## Wie doet wat

<img src="https://github.com/LarsYse.png" width="24" align="center"> **[Lars Ysebaert](https://github.com/LarsYse)**: interface (het spel op het scherm tonen)

<img src="https://github.com/Oceandek.png" width="24" align="center"> **[Ocean Dekeyser](https://github.com/Oceandek)**: main (spelregels, bord en alles aan elkaar koppelen)

<img src="https://github.com/Brent69420809.png" width="24" align="center"> **[Brent Vileyn](https://github.com/Brent69420809)**: algoritme (de AI die de beste zet kiest)

In elk onderdeel staat bij elk stuk tekst wie het geschreven heeft: `[LarsYsebaert]`, `[OceanDekeyser]` of `[BrentVileyn]`.

| Onderdeel van het rapport | Wie |
|---|---|
| 1. Doelstellingen | Ocean |
| 2. Probleemstelling | Lars |
| 3. Analyse | Brent |
| 4. Resultaat: overzicht, spelregels, main, testen | Ocean |
| 4. Resultaat: interface, meetresultaten | Lars |
| 4. Resultaat: AI | Brent |
| 5. Uitbreiding | Lars |
| 6. Conclusie | Brent, en iedereen een eigen reflectie |
| 7. Bibliografie | iedereen zijn eigen bronnen |

## Starten

Je hebt enkel Python 3 nodig, er zijn geen extra pakketten nodig.

```
python main.py              # start de website, er opent vanzelf een tabblad in je browser
python main.py terminal     # zelf spelen in de terminal met z/q/s/d (x = stoppen)
```

De website draait op `http://localhost:8000`. Stoppen doe je met `Ctrl+C` in de terminal.

**Gamemodes**

- **Singleplayer**: je speelt alleen en probeert de 2048-tegel te halen. Je kan een zet ongedaan maken.
- **Tegen de bot**: jij speelt links, de bot rechts. Jullie doen om de beurt een zet en krijgen dezelfde tegels. Wie als eerste de doelscore haalt (1 000, 2 500 of 5 000), wint. Zit iemand vast, dan wint de hoogste score.

**Besturing**: pijltjestoetsen of W, A, S, D. Op een AZERTY-toetsenbord werken Z, Q, S, D vanzelf ook.

---

## 1. Doelstellingen

[OceanDekeyser]

**Hoofddoelstelling**: een AI maken die zelfstandig 2048 speelt en daarbij zo hoog mogelijk scoort, door vooruit te kijken naar zijn eigen zetten én naar de willekeurige nieuwe tegel.

**Subdoelstellingen**:

1. De spelregels van 2048 correct en los van de rest programmeren, zodat de AI en de interface dezelfde regels gebruiken. *(Ocean)*
2. Een zoekalgoritme maken dat de beste zet kiest, met verschillende moeilijkheden. *(Brent)*
3. Een interface waarin je het spel ziet, zelf kan spelen en tegen de AI kan spelen. *(Lars)*
4. Alles koppelen tot één programma dat je start met `python main.py`. *(Ocean)*
5. Meten hoe goed de AI speelt, met cijfers en grafieken. *(iedereen)*

## 2. Probleemstelling

[LarsYsebaert]

**Probleem.** In 2048 schuif je tegels over een bord van 4 bij 4. Gelijke tegels smelten samen, en het doel is de tegel 2048 te halen. Het moeilijke is dat er na elke zet op een willekeurig leeg vak een nieuwe tegel verschijnt: in 90% van de gevallen een 2, anders een 4. Je weet dus nooit precies hoe het bord er na je zet uitziet. Een AI die alleen kijkt naar de punten die een zet nu oplevert, ziet dat toeval niet. Hij schuift tegels door elkaar, het bord loopt vol en het spel stopt al snel. De vraag van ons project is: hoe laat je een AI goed beslissen als een deel van wat er gebeurt door toeval bepaald wordt?

**Maatschappelijke context.** Beslissen zonder alles te weten komt overal voor: een route plannen als je het verkeer niet kent, een voorraad bestellen als je de vraag niet zeker weet, of een zet kiezen in een spel met dobbelstenen. 2048 is daar een kleine en duidelijke testcase voor. De regels zijn eenvoudig, het toeval is precies gekend, en je kan meten hoe goed een AI speelt aan de hand van de tegels en de score die hij haalt.

**Doelgroep.** Medestudenten en spelers die zelf 2048 willen spelen of het tegen een AI willen opnemen, en iedereen die wil zien hoe een zoekalgoritme met toeval omgaat. Daarom kan je in ons spel ook kiezen hoe sterk de bot is.

## 3. Analyse

[BrentVileyn]

### Welk algoritme?

Ik heb gekozen voor **Expectimax**. Dat is een zoekalgoritme dat een boom opbouwt van wat er na een zet allemaal kan gebeuren. In die boom wisselen twee soorten knopen elkaar af:

- **MAX-knopen**: hier kiest de AI zelf een zet (links, rechts, omhoog of omlaag) en neemt hij de zet met de hoogste waarde.
- **KANS-knopen**: hier legt het spel een nieuwe tegel op een willekeurig leeg vak, een 2 (90%) of een 4 (10%). De AI kan dat niet kiezen, dus hij neemt het **gewogen gemiddelde** over alle mogelijke plaatsen en tegels.

```mermaid
flowchart TD
    B[Huidig bord] -->|links| C1((KANS))
    B -->|rechts| C2((KANS))
    B -->|omhoog| C3((KANS))
    B -->|omlaag| C4((KANS))
    C1 -->|"2 op vak 1 (90%)"| M1[MAX: beste zet]
    C1 -->|"4 op vak 1 (10%)"| M2[MAX: beste zet]
    C1 -->|"... alle lege vakken"| M3[MAX: beste zet]
    M1 --> H[Heuristiek geeft het bord een waarde]
```

Onderaan de boom kan je niet verder zoeken, anders duurt het te lang. Daar geeft een **heuristiek** het bord een waarde. Die kijkt per rij en per kolom naar vier dingen:

| Kenmerk | Effect | Waarom |
|---|---|---|
| Lege vakken | + | Meer plaats = minder kans dat je vastloopt |
| Mogelijke samenvoegingen | + | Gelijke buren leveren straks punten op |
| Niet netjes oplopend (monotonie) | − | Tegels die mooi oplopen naar één hoek zijn makkelijk samen te voegen |
| Grote tegels | − | Grote tegels die verspreid liggen, raken geblokkeerd |

Elk kenmerk krijgt een gewicht en alles wordt opgeteld. De gewichten heb ik overgenomen uit nneonneo (2014).

### Waarom Expectimax en niet iets anders?

Ik ben op Expectimax gekomen via bestaande 2048-AI's. Het open-source project *2048-ai* van nneonneo (2014) gebruikt Expectimax en haalt er heel hoge scores mee, en ook in de bekende Stack Overflow-vraag over het beste algoritme voor 2048 (Stack Overflow, 2014) komt het telkens terug. Uit dat project heb ik ook de gewichten van de heuristiek gehaald.

Dat het daar werkte, betekende nog niet dat het voor ons de beste keuze was. Daarom ging ik eerst na waarom het past: 2048 is geen spel tegen een tegenstander maar tegen het **toeval**, en Expectimax is net gemaakt voor spellen met toeval, want het rekent met de echte kansen van 90% en 10%. Daarna heb ik het ook getest. De andere algoritmes zitten ook als klasse in `Algoritme/ai.py`, en met `experiments.py` liet ik ze allemaal **dezelfde 10 spellen** spelen (zelfde seeds, dus hetzelfde toeval) tot ze vastzaten, met een maximum van 2000 zetten. Alle algoritmes die vooruitkijken, gebruiken dezelfde heuristiek. Zo komt het verschil echt van het zoekalgoritme.

| Algoritme | Hoe werkt het? | Gemeten (10 spellen) | Mijn besluit |
|---|---|---|---|
| **Willekeurig** | Kiest een willekeurige zet | gem. 964 punten, nooit 512 | De ondergrens: zo slecht is niet nadenken. |
| **Greedy** | Kiest de zet die nu de meeste punten geeft | gem. 1 886, nooit 512 | Kijkt niet vooruit en zit na ±170 zetten vast. Wel goed als niveau Makkelijk. |
| **Monte Carlo** | Speelt na elke zet 20 willekeurige spelletjes uit en kiest de zet met het beste gemiddelde | gem. 19 980, 40% haalt 2048 | Werkt, maar willekeurige spelletjes geven veel ruis en het is trager. |
| **Minimax** (2 diep) | Gaat ervan uit dat de nieuwe tegel altijd op de slechtst mogelijke plek valt | gem. 27 234, 70% haalt 2048 | Sterker dan ik dacht, maar te voorzichtig: in elk spel zat hij vast voor 2000 zetten. |
| **Expectimax** (1 diep) | Rekent met de echte kansen, 1 tegel vooruit | gem. 29 956, 80% haalt 2048 | Al beter dan Minimax, en heel snel (±1,4 ms per zet). |
| **Expectimax** (2 tot 3 diep) ✅ | Idem, 2 tegels vooruit en 3 als het bord bijna vol is | **gem. 38 571, 80% haalt 2048, 70% zit na 2000 zetten nog niet vast** | Het beste resultaat. Dit wordt niveau Moeilijk. |
| **Reinforcement learning / deep learning** | Leert een strategie door miljoenen spelletjes te spelen | niet gebouwd | Vraagt dagen training en veel rekenkracht, en is moeilijk uit te leggen. Het project mocht ook niet louter ML/DL zijn. |

![Gemiddelde score per algoritme](resultaten/vergelijking_score.png)

![Percentage spellen dat 512, 1024 en 2048 haalt](resultaten/vergelijking_tegels.png)

### Hoe kwam ik tot de conclusie dat het werkt?

1. **Startpunt**: bestaande 2048-AI's zoals die van nneonneo (2014) gebruiken Expectimax met succes.
2. **Theorie**: Expectimax is bedoeld voor spellen met toeval (Russell & Norvig, 2021). Minimax gaat uit van een tegenstander die er in 2048 niet is.
3. **Eerlijk meten**: alle algoritmes spelen dezelfde spellen met dezelfde heuristiek.
4. **Meer dan één cijfer**: ik keek naar de gemiddelde score, het percentage spellen dat 512, 1024 en 2048 haalt, en hoe lang het algoritme overleeft.
5. **Resultaat**: Expectimax (2 tot 3 diep) heeft de hoogste score: 20 keer meer dan Greedy, 42% meer dan Minimax en 93% meer dan Monte Carlo. Het is ook het enige dat in de meeste spellen na 2000 zetten nog niet vastzit. Hoe dieper het zoekt, hoe beter: van 1 naar 2-3 diep geeft +29%.

### Plus- en minpunten

**Pluspunten**

- Het rekent het toeval van 90% en 10% exact mee.
- Je hebt geen dataset en geen GPU nodig, de AI werkt meteen.
- Het is uitlegbaar: bij elke zet kan je zien welke waarde elke richting kreeg (zie het AI-paneel bij Resultaat).
- De sterkte is makkelijk in te stellen met de zoekdiepte en een foutkans. Zo maak ik de drie moeilijkheden met dezelfde code.

**Minpunten**

- Het werk groeit heel snel met de diepte: op een half vol bord duurt 1 diep ±3 ms, 2 diep ±64 ms en 3 diep ±1 s per zet. Daarom zoek ik maar 3 diep als het bord bijna vol is.
- Hoe goed het speelt, hangt sterk af van de gewichten in de heuristiek.
- Python is traag. In C++ of met bitborden zou je veel dieper kunnen zoeken.

### Tools, hardware en libraries

- **Taal**: Python 3.13, op Windows 11.
- **Libraries**: de AI gebruikt alleen de standaardbibliotheek (`random`, `time`). De experimenten en de training verdelen de spellen over alle processorkernen met `multiprocessing`. Alleen `grafieken.py` gebruikt **matplotlib** om de grafieken te maken.
- **Hardware**: een gewone laptop (CPU met 16 kernen). Een zet kiezen gebeurt lokaal op de CPU. Er is geen GPU nodig, ook niet voor het leren van de gewichten (dat duurt minder dan een minuut).

## 4. Resultaat

### Overzicht

[OceanDekeyser]

Het project bestaat uit drie delen die via `main.py` en `app.py` aan elkaar hangen:

```
 Browser (Web/)                Python-server (app.py)
 index.html, style.css,  --->  POST /api/start, /api/move,  ---> game.py (spelregels)
 app.js                  <---  /api/bot, /api/undo (JSON)  ---> Algoritme/ai.py (AI)
```

1. **Spelregels (`game.py`)**: het bord, schuiven, samenvoegen, score, nieuwe tegel en game over.
2. **AI (`Algoritme/ai.py`)**: kiest de zet voor de bot.
3. **Interface (`Web/`)**: toont de schermen in de browser. Hier kies je de modus, de moeilijkheid en de doelscore.

### Bestanden, functies en klassen

| Bestand | Wat | Functies en klassen |
|---|---|---|
| `main.py` | Startpunt: start de website, of het spel in de terminal | `play()` |
| `game.py` | Spelregels | `new_board`, `add_tile`, `merge_row`, `move_left`, `reverse`, `transpose`, `move`, `valid_moves`, `game_over`, `print_board` |
| `app.py` | Webserver: koppelt de website aan de spelregels en de AI | klassen `Player`, `Match`, `Handler`, `Server`; functies `api_start`, `api_move`, `api_bot`, `api_undo`, `main` |
| `Algoritme/ai.py` | De AI met drie moeilijkheden | klassen `AIPlayer`, `GreedyAI`, `ExpectimaxAI`; functies `evaluate`, `make_ai` |
| `Web/` | De website | `index.html`, `style.css`, `app.js` |
| `interface_layout/` | Het ontwerp van de schermen | |
| `interface/` | Eerste versie van de interface in tkinter (wordt niet gebruikt door `main.py`) | |

### Spelregels (`game.py`)

[OceanDekeyser]

Het bord is een lijst van 4 rijen met elk 4 getallen, waarbij `0` een leeg vak is. Bij een zet schuiven alle tegels in één richting, en gelijke tegels smelten samen. Elke tegel smelt maar één keer per zet: `[2, 2, 2, 2]` wordt `[4, 4, 0, 0]`. De punten van een zet zijn de som van de nieuwe tegels.

Alleen naar links schuiven is echt uitgeschreven (`merge_row` en `move_left`). De andere richtingen draaien het bord eerst om, schuiven naar links en draaien het terug:

| Richting | Hoe |
|---|---|
| links | `move_left` |
| rechts | rijen omkeren (`reverse`), naar links, terug omkeren |
| boven | rijen en kolommen wisselen (`transpose`), naar links, terug wisselen |
| onder | `transpose` en `reverse`, naar links, terug |

Zo staat de logica van het samenvoegen maar op één plaats. Na een geldige zet zet `add_tile` op een willekeurig leeg vak een nieuwe tegel: in 90% van de gevallen een 2, anders een 4. `add_tile` krijgt een eigen toevalsgenerator mee, zodat de speler en de bot in "tegen de bot" exact dezelfde tegels krijgen. Het spel is gedaan (`game_over`) als geen enkele zet nog iets verandert.

### Main en server (`main.py`, `app.py`)

[OceanDekeyser]

Main is de lijm tussen de spelregels, de AI en de interface. `main.py` start alles, `app.py` is een kleine webserver (alleen de standaardbibliotheek van Python). De browser stuurt elke actie naar de server (bv. `POST /api/move`) en krijgt het nieuwe bord terug als JSON. De server:

- start een nieuw spel met de modus, de moeilijkheid en de doelscore die op het startscherm gekozen zijn,
- voert de zet van de speler uit, telt de punten op bij de score en zet een nieuwe tegel op het bord,
- houdt de vorige zetten bij, zodat je in singleplayer een zet ongedaan kan maken,
- laat in de modus "tegen de bot" daarna de AI zijn zet kiezen, met een korte pauze zodat je kan volgen wat hij doet,
- controleert na elke zet of iemand de doelscore haalt of vastloopt.

De klasse `Player` is één bord met een score en een geschiedenis. `Match` bevat twee spelers die om de beurt spelen en beslist wie wint. De AI denkt na buiten de lock van de server, zodat andere verzoeken niet hoeven te wachten.

### De interface (`Web/`)

[LarsYsebaert]

Ik heb eerst alle schermen ontworpen (map `interface_layout/`), en ze daarna scherm per scherm nagebouwd in tkinter (map `interface/`, met een bestand per scherm: `screen_start.py`, `screen_single.py`, `screen_versus.py`, `screen_result.py` en een gemeenschappelijke basis in `ui_base.py`). Die tkinter-versie was onze eerste interface. De website in `Web/`, die `main.py` nu start, volgt hetzelfde ontwerp.

| Startscherm | Tegen de bot |
|---|---|
| ![Startscherm](interface_layout/2048_1_Startscherm.png) | ![Tegen de bot](interface_layout/2048_3_Tegen_de_bot.png) |

| Singleplayer | Einde van de ronde |
|---|---|
| ![Singleplayer](interface_layout/2048_2_Singleplayer.png) | ![Einde van de ronde](interface_layout/2048_4_Einde_van_de_ronde.png) |

- **Startscherm**: je kiest Singleplayer of Tegen de bot, en bij de bot ook de moeilijkheid en de doelscore. In het ontwerp staat nog "Tegen een vriend"; die modus lieten we vallen (zie Uitbreiding).
- **Singleplayer**: je bord met je score en je beste score, en een knop om een zet ongedaan te maken.
- **Tegen de bot**: jouw bord links en dat van de bot rechts. In het midden zie je wie aan de beurt is en hoe ver elk al staat tegenover de doelscore. Oranje ben jij, blauw is de bot.
- **Einde van de ronde**: wie gewonnen heeft, met de scores van beide spelers.

De interface toont alleen wat er gebeurt. Ze beslist zelf niets over het spel: elke zet gaat naar de spelregels in `game.py`, zodat de speler en de AI precies dezelfde regels volgen.

### De AI (`Algoritme/ai.py`)

[BrentVileyn]

**Hoe kiest de bot een zet?** De server roept `choose_move(board)` op. Die zoekt eerst alle geldige zetten, en dan berekent `best_move` voor elke zet de verwachte waarde. Bij Expectimax gaat dat zo:

1. `_search` doet de zet op een kopie van het bord en vraagt de waarde aan `_chance`.
2. `_chance` is de KANS-knoop: voor elk leeg vak en voor een 2 en een 4 vraagt hij de waarde aan `_max`, en neemt hij het gewogen gemiddelde.
3. `_max` is de MAX-knoop: die probeert de 4 zetten en houdt de beste.
4. Is de diepte op, dan geeft `Heuristic.evaluate` het bord een waarde.

De zet met de hoogste waarde wint. In `last_info` onthoudt de bot ook waarom hij die zet koos: de waarde van elke richting, de diepte, het aantal knopen en de rekentijd. Dat gebruikt het AI-paneel.

**De drie moeilijkheden** maak ik met dezelfde code, door de zoekdiepte en een foutkans aan te passen:

| Niveau | Algoritme | Bewuste fouten | Tempo |
|---|---|---|---|
| Makkelijk | Greedy (kijkt niet vooruit) | 30% | 1 zet per 0,7 s |
| Middelmatig | Expectimax, 1 tegel vooruit | 5% | 1 zet per 0,4 s |
| Moeilijk | Expectimax, 2 tegels vooruit, 3 als het bord bijna vol is | 0% | 1 zet per 0,18 s |

De pauze tussen de zetten zit er alleen in zodat je kan volgen wat de bot doet.

**Snel genoeg maken.** In pure Python is de zoekboom eerst te traag. Daarom:

- rekent de AI met een eigen, snellere vorm van het bord: een tuple van 16 getallen (`_to_ranks`);
- onthoudt hij het resultaat van het schuiven van een rij (`_slide`) en de waarde van een rij in een cache;
- zoekt hij een bord dat via een andere weg opnieuw opduikt, niet opnieuw (transpositietabel);
- zoekt hij takken met minder dan 0,01% kans niet verder uit;
- zoekt hij eerst 2 diep, en alleen 3 diep als dat binnen 0,5 s lukt.

**Klassen en functies in `Algoritme/ai.py`**

```mermaid
classDiagram
    class Heuristic {
        weights
        evaluate(board)
        explain(board)
    }
    class AIPlayer {
        mistake_rate
        last_info
        choose_move(board)
        best_move(board, moves)
    }
    class ExpectimaxAI {
        depth, adaptive
        _search()
        _chance() KANS-knoop
        _max() MAX-knoop
    }
    AIPlayer <|-- GreedyAI
    AIPlayer <|-- ExpectimaxAI
    AIPlayer <|-- RandomAI
    AIPlayer <|-- MonteCarloAI
    ExpectimaxAI <|-- MinimaxAI
    AIPlayer --> Heuristic : beoordeelt borden met
```

| Klasse of functie | Wat doet het? |
|---|---|
| `Heuristic` | Geeft een bord een waarde: een gewogen som van de 4 kenmerken. `explain()` geeft elk kenmerk met zijn gewicht en bijdrage terug. |
| `AIPlayer` | Basisklasse. `choose_move(board)` geeft een richting terug en bewaart in `last_info` waarom. |
| `ExpectimaxAI` | Mijn algoritme, voor Middelmatig en Moeilijk. |
| `GreedyAI` | Niveau Makkelijk. |
| `RandomAI`, `MonteCarloAI`, `MinimaxAI` | De alternatieven die ik getest heb (zie Analyse). |
| `make_ai(niveau)` | Maakt de bot voor Makkelijk, Middelmatig of Moeilijk. |
| `experiments.py` | Laat alle algoritmes dezelfde spellen spelen en berekent de percentages. |
| `train.py` | Laat de AI de gewichten van de heuristiek leren (zie hieronder). |
| `grafieken.py` | Maakt de grafieken in `resultaten/`. |

**Leert de AI?** Eerlijk: Expectimax zelf leert niet. Het rekent bij elke zet opnieuw vooruit, zoals een schaakcomputer. Maar de 4 gewichten van de heuristiek kan de AI wel leren uit ervaring. Dat doet `train.py` met een (1+1)-evolutiestrategie (Beyer & Schwefel, 2002):

1. Begin met alle gewichten op 1, dus elk kenmerk weegt even zwaar.
2. Verander de gewichten een beetje willekeurig.
3. Speel daarmee 32 spellen. Is het gemiddelde beter, dan hou je de nieuwe gewichten.
4. Doe dat 100 keer. Lukt het vaak, dan worden de stappen groter, anders kleiner.

Ik leer op diepte 0: de AI kijkt alleen naar het bord na zijn eigen zet, dus de score hangt volledig af van de heuristiek. Mijn eerste poging op diepte 1 werkte niet goed: bijna elk spel liep tot het maximum aantal zetten, dus de score zat aan een plafond en er viel niets te verbeteren.

![Leercurve](resultaten/leercurve.png)

De score ging van gemiddeld 2 877 naar 20 039 punten op de 32 oefenspellen. Om te checken dat de AI die spellen niet gewoon vanbuiten leerde, testte ik op **64 nieuwe spellen**:

| Gewichten | Gem. score | Haalt 512 | Haalt 1024 |
|---|---|---|---|
| Start (alles 1) | 3 043 | 9% | 0% |
| **Geleerd** | **15 687** | **98%** | **77%** |
| Met de hand (nneonneo) | 5 176 | 50% | 0% |

![Test op nieuwe spellen](resultaten/leren_test.png)

Het leren werkt dus: de geleerde gewichten zijn 5 keer beter dan de start en zelfs 3 keer beter dan de gewichten die ik met de hand had overgenomen. **Maar** in het echte spel, waar de bot vooruitzoekt, maakte het bijna geen verschil: op diepte 1 haalden de geleerde gewichten gemiddeld 40 703 en de handmatige 41 516 (16 spellen). Het vooruitzoeken vangt zwakkere gewichten op. Daarom gebruikt het spel nog de handmatige gewichten. De kracht van onze AI zit dus vooral in het zoekalgoritme.

**AI-paneel.** Om te tonen hoe de bot beslist, maakte ik een AI-paneel. Speel je tegen de bot, dan opent de link "Open AI-paneel" onderaan (of `http://127.0.0.1:8000/admin`) een pagina die live toont:

- de **beslissingsboom** van de laatste zet: het bord, de 4 richtingen met hun verwachte waarde, de kans-knopen en de gekozen zet (en of het een bewuste fout was);
- de **heuristiek als één neuron**: de 4 kenmerken van het bord, hun gewicht en hun bijdrage. Een gewogen som is wiskundig hetzelfde als één neuron, al is het geen echt neuraal netwerk;
- grafieken van de waarde van het bord en de rekentijd per zet;
- een logboek van de laatste beslissingen.

### Meetresultaten

[LarsYsebaert]

**Werkwijze.** Elke speler speelde 20 volledige spellen met de spelregels uit `game.py` en de AI uit `Algoritme/ai.py` (via `make_ai`). We telden in hoeveel spellen hij minstens 256, 512, 1024 en 2048 haalde, en wat zijn gemiddelde eindscore was. Om te zien of de AI echt iets bijdraagt, vergeleken we ook met twee basislijnen: een speler die willekeurig schuift en Greedy zonder fouten.

| Speler | 256 | 512 | 1024 | 2048 | Gem. score |
|---|---|---|---|---|---|
| Willekeurige zetten (basislijn) | 5% | 0% | 0% | 0% | 1 017 |
| Greedy zonder fouten (basislijn) | 30% | 0% | 0% | 0% | 1 701 |
| Makkelijk (Greedy, 30% willekeurige zetten) | 30% | 0% | 0% | 0% | 1 558 |
| Middelmatig (Expectimax, 1 zet vooruit, 5% fouten) | 95% | 65% | 20% | 5% | 8 036 |
| Moeilijk (Expectimax, 2 tot 3 zetten vooruit) | 100% | 100% | 100% | 100% | 123 772 |

![Meetresultaten](meetresultaten.png)

**Wat tonen de cijfers?** Willekeurig schuiven en Greedy halen nooit 512. Zodra de AI met Expectimax vooruitkijkt en rekening houdt met de willekeurige tegel, gaat het veel beter: op 1 zet haalt hij 512 in 65% van de spellen, op 2 tot 3 zetten haalt hij in alle 20 spellen 2048. Expectimax leert niet uit voorbeelden, maar het bewijs dat het werkt voor ons probleem is dat de resultaten stijgen met de zoekdiepte en ver boven de basislijnen liggen. Een zet op Moeilijk duurde in onze meting gemiddeld zo'n 30 ms.

### Testen

[OceanDekeyser]

- `python main.py terminal`: test enkel de spelregels, zonder website of AI. Je ziet na elke zet het bord en de score, en op het einde "Game over!" als er geen zetten meer zijn.
- `python main.py`: test alles samen in de browser: singleplayer (met zet ongedaan maken) en tegen de bot op de drie moeilijkheden.

## 5. Uitbreiding

[LarsYsebaert]

- **De heuristiek laten leren.** De gewichten in de heuristiek (lege vakken, samensmelten, netjes oplopen) zijn met de hand gekozen. Een volgende stap is ze automatisch af te stellen door de AI duizenden spellen te laten spelen en telkens de beste gewichten te houden. Dan leert de AI wel echt iets bij.
- **Multiplayer voor 2 spelers.** We hadden een modus "Tegen een vriend" gemaakt, waarin twee spelers elk op hun eigen toestel tegen elkaar spelen. Dat werkt alleen als beide toestellen op hetzelfde wifi zitten, en het wifi van VIVES blokkeert die verbinding. Omdat het ook geen deel was van de opdracht (het heeft niets met de AI te maken), lieten we het vallen.
- **Animaties.** De tegels springen nu meteen naar hun nieuwe plaats. Ze zichtbaar laten schuiven en samensmelten maakt het spel aangenamer om te volgen, vooral als je kijkt hoe de bot speelt.
- **Grotere meting.** We maten 20 spellen per speler. Met meer spellen worden de percentages nauwkeuriger, vooral bij Middelmatig.

## 6. Conclusie

[BrentVileyn]

**Hoofddoelstelling: een AI die zelf 2048 speelt en zo hoog mogelijk scoort.** Gelukt. Op Moeilijk haalde de AI in alle 20 spellen van de meetresultaten de 2048-tegel, met een gemiddelde score van 123 772. Een willekeurige speler komt gemiddeld niet verder dan 1 017 punten en Greedy niet verder dan 1 701.

**Subdoelstellingen**

| Subdoelstelling | Resultaat | Gehaald? |
|---|---|---|
| 1. Spelregels apart programmeren | `game.py` wordt door de AI, de server en de interface gebruikt | ✅ |
| 2. Een zoekalgoritme met verschillende moeilijkheden | Expectimax met 3 niveaus die duidelijk verschillen: Makkelijk haalt nooit 512, Middelmatig in 65% van de spellen, Moeilijk altijd 2048 | ✅ |
| 3. Een interface om te kijken en tegen de AI te spelen | De website, plus het AI-paneel dat toont hoe de bot beslist | ✅ |
| 4. Alles starten met `python main.py` | Ja | ✅ |
| 5. Meten met cijfers en grafieken | Meetresultaten per niveau, een vergelijking met 5 andere algoritmes en een leercurve | ✅ |

**Wat werkt goed?** Expectimax is de juiste keuze voor dit probleem: in mijn vergelijking scoorde het hoger dan Greedy, Monte Carlo en Minimax op dezelfde spellen, en hoe dieper het zoekt, hoe beter het speelt. Het blijft ook uitlegbaar: je kan bij elke zet zien waarom de bot die koos.

**Wat werkt minder goed?** Het leren van de gewichten werkt op zich (5 keer beter dan de start op nieuwe spellen), maar het maakt de bot in het echte spel niet sterker. En omdat Python traag is, kan de bot maar 2 tot 3 tegels vooruitkijken. Dieper zoeken zou nog betere resultaten geven.

### Persoonlijk besluit en reflectie

[LarsYsebaert]

**Besluit**: mijn doel was een interface waarin je het spel ziet, zelf kan spelen en tegen de AI kan spelen. Ik heb alle schermen ontworpen en een eerste versie in tkinter gebouwd, en de website volgt dat ontwerp. Met de metingen toonde ik aan dat de AI van Brent werkt: op Moeilijk haalt hij in elk spel 2048.

**Reflectie**: ik heb geleerd de interface los te houden van de spelregels, zodat ze alleen toont en niets beslist. Daardoor kon ik werken zonder te wachten op de AI. Ik bouwde in kleine stappen, scherm per scherm, met een commit per stap. Een volgende keer test ik vroeger samen met de AI, zodat we sneller zien of alles goed samenwerkt.

[OceanDekeyser]

**Besluit**: mijn doel was de spelregels van 2048 correct te programmeren en alle delen aan elkaar te koppelen tot één programma. Dat is gelukt: `game.py` bevat alle regels, en met `python main.py` start de website, waarin je zelf kan spelen of tegen de AI van Brent. Omdat de AI en de interface dezelfde spelregels gebruiken, speelt de bot volgens exact dezelfde regels als de speler.

**Reflectie**: ik heb geleerd hoe belangrijk het is om eerst een duidelijke basis te leggen. Doordat `game.py` al vroeg klaar was, konden Brent en Lars meteen verder op dezelfde functies. Het lastigste was het koppelen van de delen, omdat de code van de anderen in een andere structuur zat en ik die stap voor stap in de repo moest inpassen. Ik heb ook geleerd om in kleine stappen te werken en vaak te testen, zodat een fout snel opvalt. Een volgende keer zou ik op voorhand beter afspreken hoe de bestanden en functies heten, zodat het samenvoegen vlotter gaat.

[BrentVileyn]

**Besluit**: mijn doel was een algoritme dat zelf de beste zet kiest, met verschillende moeilijkheden. Dat is gelukt: Expectimax haalt op Moeilijk in elk spel 2048, en de drie niveaus liggen duidelijk uit elkaar. Ik heb ook aangetoond dat het de juiste keuze was, door de alternatieven echt te programmeren en op dezelfde spellen te laten spelen.

**Reflectie**: ik heb vooral geleerd dat je beter meet dan aanneemt. Ik dacht dat Minimax slecht zou spelen, maar met een goede heuristiek haalde het toch in 70% van de spellen 2048. Het verschil met Expectimax zie je pas als je kijkt hoe lang het overleeft. Ik heb de andere algoritmes pas later in het project echt gebouwd en met elkaar vergeleken. Een volgende keer doe ik dat van in het begin, zodat de keuze van het algoritme meteen goed is. Bij het leren van de gewichten leerde ik ook dat een test kan mislukken door de opzet: op diepte 1 zat de score aan een plafond, en pas op diepte 0 zag je echt een leercurve.

## 7. Bibliografie

[LarsYsebaert]

- Cirulli, G. (2014). *2048* [Broncode]. GitHub. https://github.com/gabrielecirulli/2048
- Hurbans, R. (2020). *Grokking artificial intelligence algorithms*. Manning Publications.

[BrentVileyn]


- nneonneo. (2014). *2048-ai* [Broncode]. GitHub. https://github.com/nneonneo/2048-ai
- Stack Overflow. (2014). *What is the optimal algorithm for the game 2048?* https://stackoverflow.com/questions/22342854



*Ocean: voeg hier je eigen bronnen toe. Op de bronnendia staan ook nog aj-r (2014), Python Software Foundation (z.d.) en Xiao (2014).*
