# 2048 AI

Schoolproject AI Programming (VIVES Brugge, Elektronica-ICT, 2026-2027).

We maken het spel 2048, maar dan speelt een AI het zelf. Voor elke zet kijkt de AI vooruit naar wat er kan gebeuren. Ook de willekeurige nieuwe tegel rekent hij mee. Daarna kiest hij de beste zet.

## Wie doet wat

<img src="https://github.com/LarsYse.png" width="24" align="center"> **[Lars Ysebaert](https://github.com/LarsYse)**: interface (het spel op het scherm tonen)

<img src="https://github.com/Oceandek.png" width="24" align="center"> **[Ocean Dekeyser](https://github.com/Oceandek)**: main (spelregels, bord en alles aan elkaar koppelen)

<img src="https://github.com/Brent69420809.png" width="24" align="center"> **[Brent Vileyn](https://github.com/Brent69420809)**: algoritme (de AI die de beste zet kiest)

Bij elk stuk tekst staat wie het geschreven heeft: `[LarsYsebaert]`, `[OceanDekeyser]` of `[BrentVileyn]`.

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

Je hebt enkel Python 3 nodig. Extra pakketten zijn niet nodig.

```
python main.py              # start de website, er opent vanzelf een tabblad in je browser
python main.py terminal     # zelf spelen in de terminal met z/q/s/d (x = stoppen)
```

De website draait op `http://localhost:8000`. Stoppen doe je met `Ctrl+C` in de terminal.

**Gamemodes**

- **Singleplayer**: je speelt alleen en probeert de 2048-tegel te halen. Je kan een zet ongedaan maken.
- **Tegen de bot**: jij speelt links en de bot rechts. Jullie doen om de beurt een zet en krijgen dezelfde tegels. Wie als eerste de doelscore haalt (1 000, 2 500 of 5 000) wint. Zit iemand vast, dan wint de hoogste score.

**Besturing**: pijltjestoetsen of W, A, S, D. Op een AZERTY-toetsenbord werken Z, Q, S, D vanzelf ook.

---

## 1. Doelstellingen

[OceanDekeyser]

**Hoofddoelstelling**: een AI maken die zelf 2048 speelt en zo hoog mogelijk scoort. Hij doet dat door vooruit te kijken naar zijn eigen zetten én naar de willekeurige nieuwe tegel.

**Subdoelstellingen**:

1. De spelregels van 2048 correct en apart programmeren, zodat de AI en de interface dezelfde regels gebruiken. *(Ocean)*
2. Een zoekalgoritme maken dat de beste zet kiest, met verschillende moeilijkheden. *(Brent)*
3. Een interface waarin je het spel ziet, zelf kan spelen en tegen de AI kan spelen. *(Lars)*
4. Alles koppelen tot één programma dat je start met `python main.py`. *(Ocean)*
5. Meten hoe goed de AI speelt, met cijfers en grafieken. *(iedereen)*

## 2. Probleemstelling

[LarsYsebaert]

**Probleem.** In 2048 schuif je tegels over een bord van 4 bij 4. Gelijke tegels smelten samen. Het doel is de tegel 2048 te halen. Het moeilijke is dat er na elke zet een nieuwe tegel verschijnt op een willekeurig leeg vak. Meestal is dat een 2 (90%) en soms een 4. Je weet dus nooit precies hoe het bord er na je zet uitziet. Een AI die alleen kijkt naar de punten van nu ziet dat toeval niet. Hij schuift de tegels door elkaar en het bord loopt snel vol. De vraag van ons project is dan ook: hoe laat je een AI goed beslissen als een deel van het spel toeval is?

**Maatschappelijke context.** Beslissen zonder alles te weten komt overal voor. Denk aan een route plannen als je het verkeer niet kent, of een voorraad bestellen als je niet zeker weet hoeveel je zal verkopen. 2048 is daar een kleine en duidelijke testcase voor. De regels zijn eenvoudig en het toeval is precies gekend. Hoe goed een AI speelt, kan je meten aan de tegels en de score die hij haalt.

**Doelgroep.** Medestudenten en spelers die 2048 willen spelen of het tegen een AI willen opnemen. Maar ook iedereen die wil zien hoe een zoekalgoritme met toeval omgaat. Daarom kan je in ons spel kiezen hoe sterk de bot is.

## 3. Analyse

[BrentVileyn]

### Welk algoritme?

Voor de AI heb ik Expectimax gebruikt. Dat is een zoekalgoritme dat vooruitkijkt naar wat er na een zet allemaal kan gebeuren. Het verschil met een gewoon zoekalgoritme is dat het rekening houdt met toeval. In de zoekboom wisselen twee soorten stappen elkaar af. In een MAX-knoop kiest de AI zelf. Hij neemt dan de zet met de hoogste waarde. In een KANS-knoop beslist het spel waar de nieuwe tegel komt. Daar kan de AI niets aan doen. Hij neemt dus het gemiddelde over alle mogelijkheden en houdt rekening met de kans op een 2 (90%) of een 4 (10%).

![Zoekboom van Expectimax](Algoritme/resultaten/expectimax_boom.png)

Je kan die boom niet tot het einde van het spel doorzoeken, want dan duurt één zet uren. Daarom stopt de AI na een paar stappen en schat hij hoe goed het bord op dat moment is. Dat doet een heuristiek. Die kijkt naar vier dingen: hoeveel lege vakken er zijn, hoeveel tegels kunnen samensmelten, of de tegels netjes oplopen naar een hoek en hoe groot en verspreid de tegels liggen. Elk van die dingen krijgt een gewicht en alles wordt opgeteld. Een bord met veel ruimte en een mooie volgorde krijgt dus een hoge score.

### Waarom Expectimax?

Ik ben op Expectimax gekomen door te kijken hoe anderen een AI voor 2048 gemaakt hebben. Het project *2048-ai* van nneonneo (2014) gebruikt het. Het komt ook telkens terug in de bekende Stack Overflow-vraag over het beste algoritme voor 2048 (Stack Overflow, 2014). De gewichten van mijn heuristiek heb ik uit dat project overgenomen.

Dat het bij hen werkte, wou nog niet zeggen dat het voor ons de beste keuze was. Op papier klopt het wel. 2048 speel je niet tegen een tegenstander maar tegen het toeval, en daar is Expectimax precies voor bedoeld (Russell & Norvig, 2021). Om zeker te zijn heb ik het ook getest tegen andere algoritmes. Ze speelden allemaal dezelfde 10 spellen met hetzelfde toeval en dezelfde heuristiek. Zo hangt het verschil alleen af van hoe het algoritme zoekt.

| Algoritme | Idee | Gem. score | Haalt 2048 |
|---|---|---|---|
| Willekeurig | geen strategie | 964 | 0% |
| Greedy | beste zet voor nu, kijkt niet vooruit | 1 886 | 0% |
| Monte Carlo | speelt willekeurige spelletjes uit | 19 980 | 40% |
| Minimax | verwacht altijd de slechtste tegel | 27 234 | 70% |
| Expectimax, 1 diep | rekent met de echte kansen | 29 956 | 80% |
| Expectimax, 2 tot 3 diep (gekozen) | hetzelfde, maar dieper | 38 571 | 80% |

Ik heb dit gemeten met `Algoritme/experiments.py`: elk algoritme speelde dezelfde 10 spellen, met een maximum van 2000 zetten per spel. Daardoor liggen de scores lager dan in de meetresultaten van Lars, waar elk spel zonder limiet tot het einde gespeeld werd.

![Gemiddelde score per algoritme](Algoritme/resultaten/vergelijking_score.png)

![Percentage spellen dat 512, 1024 en 2048 haalt](Algoritme/resultaten/vergelijking_tegels.png)

Greedy kijkt niet vooruit en zit al snel vast. Monte Carlo doet het niet slecht. Maar omdat het met willekeurige spelletjes werkt, zit er veel toeval in de resultaten. Minimax viel beter mee dan ik verwachtte. Toch speelt het te voorzichtig, omdat het denkt dat een tegenstander de tegel altijd op de slechtste plek legt. Aan reinforcement learning of deep learning ben ik niet begonnen. Dat vraagt veel training en rekenkracht en het is moeilijk uit te leggen hoe het tot een beslissing komt. Het project mocht ook niet enkel ML/DL zijn.

### Hoe kwam ik tot de conclusie dat het werkt?

Ik heb het niet op één ding gebaseerd. Bestaande projecten gebruiken het, de theorie zegt dat het past en mijn eigen metingen bevestigen het. Bij die metingen keek ik niet alleen naar de score. Ik keek ook naar welke tegels gehaald werden en hoe lang het algoritme volhield. Expectimax scoorde het hoogst: ongeveer 20 keer meer dan Greedy en 42% meer dan Minimax. Het hield het ook het langst vol. In 70% van de spellen zat het na 2000 zetten nog altijd niet vast. De andere algoritmes liepen allemaal vast. Wat me het meest overtuigde: het speelt beter naarmate het verder vooruitkijkt (+29% van 1 naar 2-3 diep). Het vooruitkijken maakt dus echt het verschil.

### Plus- en minpunten

Het grote voordeel van Expectimax is dat het het toeval van 2048 meerekent. Je hebt geen dataset of GPU nodig. Je kan bij elke zet nagaan waarom de AI die gekozen heeft. Je kan het ook makkelijk sterker of zwakker maken door meer of minder vooruit te laten kijken. Het nadeel is dat het rekenwerk heel snel groeit met elke stap die je verder kijkt. In Python ben je daardoor beperkt tot een paar stappen. Hoe goed het speelt, hangt ook sterk af van de heuristiek.

### Tools, hardware en libraries

Alles is geschreven in Python 3.13 op Windows 11. De AI zelf gebruikt alleen de standaardbibliotheek van Python. Voor de experimenten verdeel ik het werk over alle processorkernen met `multiprocessing`. De grafieken maak ik met matplotlib. Een gewone laptop is genoeg. Er is geen GPU nodig, ook niet om de gewichten te leren.

We gebruiken geen dataset. Expectimax rekent bij elke zet vooruit, en om de gewichten te leren speelt de AI zijn eigen spellen. Deployen is niet nodig: je start alles met python main.py, zonder .exe, Docker of pip install. Het spel gebruikt alleen de standaardbibliotheek van Python. Enkel wie de grafieken opnieuw wil maken, heeft matplotlib nodig.

## 4. Resultaat

### Overzicht

[OceanDekeyser]

Het project bestaat uit drie delen. Ze hangen aan elkaar via `main.py` en `app.py`:

```
 Browser (Web/)                Python-server (app.py)
 index.html, style.css,  --->  POST /api/start, /api/move,  ---> game.py (spelregels)
 app.js                  <---  /api/bot, /api/undo (JSON)  ---> Algoritme/ai.py (AI)
```

1. **Spelregels (`game.py`)**: het bord, schuiven, samenvoegen, score, nieuwe tegel en game over.
2. **AI (`Algoritme/ai.py`)**: kiest de zet voor de bot.
3. **Interface (`Web/`)**: toont de schermen in de browser. Hier kies je de modus, de moeilijkheid en de doelscore.

### Bestanden, functies en klassen

[OceanDekeyser]

| Bestand | Wat | Functies en klassen |
|---|---|---|
| `main.py` | Startpunt: start de website, of het spel in de terminal | `play()` |
| `game.py` | Spelregels | `new_board`, `add_tile`, `merge_row`, `move_left`, `reverse`, `transpose`, `move`, `valid_moves`, `game_over`, `print_board` |
| `app.py` | Webserver: koppelt de website aan de spelregels en de AI | klassen `Player`, `Match`, `Handler`, `Server`; functies `api_start`, `api_move`, `api_bot`, `api_undo`, `api_admin`, `main` |
| `Algoritme/ai.py` | De AI: Expectimax, de drie moeilijkheden en de geteste alternatieven | klassen `Heuristic`, `AIPlayer`, `GreedyAI`, `ExpectimaxAI`, `RandomAI`, `MonteCarloAI`, `MinimaxAI`; functies `evaluate`, `make_ai` |
| `Algoritme/experiments.py` | Vergelijkt de algoritmes op dezelfde spellen | `play_game`, `summarize`, `main` |
| `Algoritme/train.py` | Laat de AI de gewichten van de heuristiek leren | `play`, `evaluate`, `test_summary`, `main` |
| `Algoritme/grafieken.py` | Maakt de grafieken in `Algoritme/resultaten/` | `comparison`, `training` |
| `Algoritme/benchmark.py` | Meet de drie moeilijkheden | `play`, `main` |
| `meet_en_vul.py` | Meetscript: laat elk niveau een aantal spellen spelen en telt de gehaalde tegels en de score | `nieuw_bord`, `doe_zet`, `maak_speler`, `kies_zet`, `speel_spel`, `meet`, `vul_dia` |
| `Web/` | De website | `index.html`, `style.css`, `app.js` |
| `Web/admin.html`, `admin.css`, `admin.js` | Het AI-paneel op `/admin`: toont live hoe de bot beslist | `poll`, `renderTree`, `renderNeuron`, `renderCharts`, `renderLog` |
| `interface_layout/` | Het ontwerp van de schermen | |
| `interface/` | Eerste versie van de interface in tkinter (wordt niet gebruikt door `main.py`) | |

### Spelregels (`game.py`)

[OceanDekeyser]

Het bord is een lijst van 4 rijen met elk 4 getallen. Een `0` is een leeg vak. Bij een zet schuiven alle tegels in één richting en smelten gelijke tegels samen. Elke tegel smelt maar één keer per zet: `[2, 2, 2, 2]` wordt `[4, 4, 0, 0]`. De punten van een zet zijn de som van de nieuwe tegels.

Alleen naar links schuiven is echt uitgeschreven (`merge_row` en `move_left`). Voor de andere richtingen draai je het bord eerst om. Daarna schuif je naar links en draai je het terug:

| Richting | Hoe |
|---|---|
| links | `move_left` |
| rechts | rijen omkeren (`reverse`), naar links, terug omkeren |
| boven | rijen en kolommen wisselen (`transpose`), naar links, terug wisselen |
| onder | `transpose` en `reverse`, naar links, terug |

Zo staat de logica van het samenvoegen maar op één plaats. Na een geldige zet zet `add_tile` een nieuwe tegel op een willekeurig leeg vak. In 90% van de gevallen is dat een 2, anders een 4. `add_tile` krijgt een eigen toevalsgenerator mee. Daardoor krijgen de speler en de bot in "tegen de bot" exact dezelfde tegels. Het spel is gedaan (`game_over`) als geen enkele zet nog iets verandert.

### Main en server (`main.py`, `app.py`)

[OceanDekeyser]

Main is de lijm tussen de spelregels, de AI en de interface. `main.py` start alles. `app.py` is een kleine webserver die alleen de standaardbibliotheek van Python gebruikt. De browser stuurt elke actie naar de server (bv. `POST /api/move`) en krijgt het nieuwe bord terug als JSON. De server doet het volgende:

- Hij start een nieuw spel met de modus, de moeilijkheid en de doelscore van het startscherm.
- Hij voert de zet van de speler uit, telt de punten op en zet een nieuwe tegel op het bord.
- Hij houdt de vorige zetten bij. Zo kan je in singleplayer een zet ongedaan maken.
- In "tegen de bot" laat hij daarna de AI een zet kiezen. Er zit een korte pauze tussen, zodat je kan volgen wat de bot doet.
- Na elke zet kijkt hij of iemand de doelscore haalt of vastloopt.

De klasse `Player` is één bord met een score en een geschiedenis. `Match` bevat twee spelers die om de beurt spelen en beslist wie wint. De AI denkt na buiten de lock van de server. Andere verzoeken moeten dus niet wachten.

### De interface (`Web/`)

[LarsYsebaert]

Ik heb eerst alle schermen ontworpen in de map `interface_layout/`. Daarna heb ik ze scherm per scherm nagebouwd in tkinter, in de map `interface/`. Elk scherm heeft daar een eigen bestand (`screen_start.py`, `screen_single.py`, `screen_versus.py` en `screen_result.py`), met een gedeelde basis in `ui_base.py`. Die tkinter-versie was onze eerste interface. De website in `Web/` volgt hetzelfde ontwerp en is wat `main.py` nu start.

| Startscherm | Tegen de bot |
|---|---|
| ![Startscherm](interface_layout/2048_1_Startscherm.png) | ![Tegen de bot](interface_layout/2048_3_Tegen_de_bot.png) |

| Singleplayer | Einde van de ronde |
|---|---|
| ![Singleplayer](interface_layout/2048_2_Singleplayer.png) | ![Einde van de ronde](interface_layout/2048_4_Einde_van_de_ronde.png) |

- **Startscherm**: je kiest Singleplayer of Tegen de bot. Bij de bot kies je ook de moeilijkheid en de doelscore. In het ontwerp staat nog "Tegen een vriend". Die modus lieten we vallen (zie Uitbreiding).
- **Singleplayer**: je bord met je score en je beste score. Met een knop maak je een zet ongedaan.
- **Tegen de bot**: jouw bord staat links en dat van de bot rechts. In het midden zie je wie aan de beurt is en hoe ver iedereen staat. Oranje ben jij, blauw is de bot.
- **Einde van de ronde**: wie gewonnen heeft en de scores van beide spelers.

De interface toont alleen wat er gebeurt. Ze beslist zelf niets. Elke zet gaat naar de spelregels in `game.py`. Zo volgen de speler en de AI precies dezelfde regels.

### De AI (`Algoritme/ai.py`)

[BrentVileyn]

Als de bot aan de beurt is, probeert hij elke mogelijke zet uit in de zoekboom. Hij berekent hoeveel elke zet gemiddeld oplevert en kiest de zet met de hoogste waarde. Hij onthoudt ook waarom hij die zet koos: welke waarde elke richting kreeg, hoe diep hij zocht en hoe lang dat duurde. Die informatie gebruik ik in het AI-paneel.

De drie moeilijkheden komen uit dezelfde code. Het enige verschil is hoe ver de bot vooruitkijkt en hoe vaak hij bewust een fout maakt:

| Niveau | Algoritme | Bewuste fouten |
|---|---|---|
| Makkelijk | Greedy, kijkt niet vooruit | 30% |
| Middelmatig | Expectimax, 1 tegel vooruit | 5% |
| Moeilijk | Expectimax, 2 tot 3 tegels vooruit | 0% |

Python is niet zo snel. In het begin was de zoekboom daardoor te traag om vlot tegen te spelen. Ik heb dat op vier manieren opgelost. Het bord wordt intern compacter opgeslagen. Berekeningen die al gedaan zijn, worden onthouden. Takken die bijna nooit voorkomen, worden overgeslagen. En de bot zoekt alleen dieper als dat binnen een halve seconde lukt.

Alle AI-spelers erven van dezelfde basisklasse en gebruiken dezelfde heuristiek. Daardoor kon ik de andere algoritmes eerlijk vergelijken met Expectimax.

![Klassendiagram van de AI](Algoritme/resultaten/klassendiagram.png)

| Onderdeel | Wat het doet |
|---|---|
| `Heuristic` | geeft een bord een waarde en kan uitleggen hoe die tot stand komt |
| `AIPlayer` | de basisklasse: kiest een zet en onthoudt waarom |
| `ExpectimaxAI` | ons algoritme, voor Middelmatig en Moeilijk |
| `GreedyAI` | niveau Makkelijk |
| `RandomAI`, `MonteCarloAI`, `MinimaxAI` | de alternatieven die ik getest heb |
| `Algoritme/experiments.py` | laat de algoritmes tegen elkaar spelen |
| `Algoritme/train.py` | laat de AI de gewichten van de heuristiek leren |
| `Algoritme/grafieken.py` | maakt de grafieken |

**Leert de AI iets?** Expectimax zelf leert niet. Het denkt bij elke zet opnieuw na, zoals een schaakcomputer. Wat wel geleerd kan worden, zijn de gewichten in de heuristiek. Die bepalen hoe zwaar elk van de vier kenmerken doorweegt. Daarvoor heb ik een evolutiestrategie gebruikt (Beyer & Schwefel, 2002). De AI past de gewichten telkens een beetje willekeurig aan en speelt daarmee 32 spellen. Scoort hij beter, dan houdt hij de nieuwe gewichten. Ik liet hem beginnen met gewichten die allemaal gelijk waren. Tijdens het leren keek hij niet vooruit. Zo hing zijn score volledig af van de heuristiek.

![Leercurve](Algoritme/resultaten/leercurve.png)

Daarna heb ik gecontroleerd of hij echt iets geleerd had en niet gewoon die 32 spellen vanbuiten kende. Ik liet hem 64 nieuwe spellen spelen. Met de startgewichten haalde hij gemiddeld 3 043 punten en met de geleerde gewichten 15 687. Dat is zelfs beter dan de gewichten die ik overgenomen had (5 176).

![Test op nieuwe spellen](Algoritme/resultaten/leren_test.png)

In het echte spel kijkt de bot wel vooruit. Daar maakte het bijna geen verschil: 40 703 punten met de geleerde gewichten en 41 516 met de overgenomen. Het vooruitkijken vangt zwakkere gewichten blijkbaar zelf op. Daarom heb ik in het spel de overgenomen gewichten laten staan. De kracht van onze AI zit dus vooral in het vooruitkijken en niet in het leren.

**AI-paneel.** Om te tonen hoe de bot nadenkt, heb ik een apart paneel gemaakt (`/admin`). Terwijl je tegen de bot speelt, zie je daar live welke waarde elke richting kreeg en welke zet hij koos. Je ziet ook hoe de heuristiek tot haar oordeel komt. Die heuristiek teken ik als één neuron. De vier kenmerken gaan er met hun gewicht in en eruit komt de waarde van het bord. Er staan ook grafieken bij van de rekentijd en de waarde van het bord per zet.

### Meetresultaten

[LarsYsebaert]

**Werkwijze.** Elke speler speelde 20 volledige spellen met de spelregels uit `game.py` en de AI uit `Algoritme/ai.py`. Een spel liep altijd door tot er geen zet meer mogelijk was. Er was dus geen limiet op het aantal zetten. Per speler telden we in hoeveel spellen hij minstens 256, 512, 1024 en 2048 haalde. We noteerden ook de gemiddelde eindscore. Om te zien of de AI echt iets bijdraagt, vergeleken we met twee basislijnen: iemand die willekeurig schuift en Greedy zonder fouten.

| Speler | 256 | 512 | 1024 | 2048 | Gem. score |
|---|---|---|---|---|---|
| Willekeurige zetten (basislijn) | 5% | 0% | 0% | 0% | 1 017 |
| Greedy zonder fouten (basislijn) | 30% | 0% | 0% | 0% | 1 701 |
| Makkelijk (Greedy, 30% willekeurige zetten) | 30% | 0% | 0% | 0% | 1 558 |
| Middelmatig (Expectimax, 1 zet vooruit, 5% fouten) | 95% | 65% | 20% | 5% | 8 036 |
| Moeilijk (Expectimax, 2 tot 3 zetten vooruit) | 100% | 100% | 100% | 100% | 123 772 |

**Hoe lees je de tabel?** Elke rij is een speler die 20 spellen speelde, telkens tot hij vastzat.

- **Willekeurige zetten** schuift zomaar wat. Zo slecht speel je zonder enig nadenken.
- **Greedy zonder fouten** kiest altijd de zet die nu meteen de meeste punten geeft. Verder kijkt hij niet.
- **Makkelijk, Middelmatig en Moeilijk** zijn de drie niveaus van onze bot, precies zoals in het spel. Makkelijk is Greedy die in 30% van de zetten expres iets willekeurigs doet. Middelmatig is Expectimax die 1 zet vooruitkijkt en in 5% van de zetten expres een fout maakt. Moeilijk is Expectimax die 2 tot 3 zetten vooruitkijkt, zonder fouten.

De kolommen 256 tot 2048 tonen in hoeveel van de 20 spellen de speler minstens die tegel haalde. Middelmatig heeft bijvoorbeeld 65% bij 512. Dat wil zeggen dat hij in 13 van de 20 spellen een tegel van 512 of hoger had. De laatste kolom is de gemiddelde eindscore. Die is bij Moeilijk zo hoog omdat het spel na 2048 niet stopt. De bot speelt gewoon verder en maakt nog grotere tegels.

![Meetresultaten](meetresultaten.png)

**Wat tonen de cijfers?** Willekeurig schuiven en Greedy halen nooit 512. Zodra de AI vooruitkijkt en het toeval meerekent, gaat het veel beter. Op 1 zet diep haalt hij 512 in 65% van de spellen. Op 2 tot 3 zetten diep haalt hij in alle 20 spellen 2048. Hoe verder de AI vooruitkijkt, hoe beter hij speelt. En alle niveaus met Expectimax liggen ver boven de basislijnen. Dat toont dat het algoritme werkt voor ons probleem. Een zet op Moeilijk duurde in onze meting gemiddeld zo'n 30 ms.

De scores liggen hoger dan in de vergelijking van Brent bij de analyse. Dat komt doordat de twee metingen anders opgezet zijn. Wij speelden elk spel tot het einde en meten de niveaus zoals ze in het spel zitten.

### Testen

[OceanDekeyser]

- `python main.py terminal`: test enkel de spelregels, zonder website of AI. Na elke zet zie je het bord en de score. Op het einde verschijnt "Game over!" als er geen zetten meer zijn.
- `python main.py`: test alles samen in de browser. Je test singleplayer (met zet ongedaan maken) en tegen de bot op de drie moeilijkheden.

## 5. Uitbreiding

[LarsYsebaert]

- **Multiplayer voor 2 spelers.** We hadden een modus "Tegen een vriend" gemaakt. Twee spelers speelden daarin elk op hun eigen toestel tegen elkaar. Dat werkt alleen als beide toestellen op hetzelfde wifi zitten, en het wifi van VIVES blokkeert die verbinding. Het hoorde ook niet bij de opdracht, want het heeft niets met de AI te maken. Daarom lieten we het vallen.
- **Animaties.** De tegels springen nu meteen naar hun nieuwe plaats. Als ze zichtbaar schuiven en samensmelten, is het spel veel aangenamer om te volgen. Vooral als je kijkt hoe de bot speelt.
- **Sneller rekenen.** Python is traag. Daardoor kan de bot maar 2 tot 3 zetten vooruitkijken. In een snellere taal zoals C kan hij dieper zoeken en wordt hij nog sterker.
- **Grotere meting.** We maten 20 spellen per speler. Met meer spellen worden de percentages nauwkeuriger, vooral bij Middelmatig.

## 6. Conclusie

[BrentVileyn]

Ons hoofddoel was een AI die zelf 2048 speelt en zo hoog mogelijk scoort. Dat is gelukt. Op Moeilijk haalde de AI in alle 20 gemeten spellen de 2048-tegel, met een gemiddelde score van 123 772. Ter vergelijking: iemand die willekeurig schuift, haalt gemiddeld 1 017 punten en Greedy 1 701. Daarmee is ook de vraag uit de probleemstelling beantwoord: door het toeval mee te rekenen in plaats van het te negeren, beslist de AI goed, ook al weet hij niet waar de volgende tegel komt.

Ook de subdoelstellingen zijn gehaald:

| Subdoelstelling | Resultaat | Gehaald? |
|---|---|---|
| 1. Spelregels apart programmeren | de AI, de server en de interface gebruiken dezelfde spelregels | ja |
| 2. Zoekalgoritme met verschillende moeilijkheden | drie niveaus die duidelijk van elkaar verschillen | ja |
| 3. Interface om te kijken en tegen de AI te spelen | de website, plus een AI-paneel dat de beslissingen toont | ja |
| 4. Alles starten met `python main.py` | werkt | ja |
| 5. Meten met cijfers en grafieken | meetresultaten per niveau, een vergelijking van algoritmes en een leercurve | ja |

Expectimax bleek een goede keuze voor dit probleem. Het deed het beter dan de andere algoritmes die we getest hebben. Het werd sterker naarmate het verder vooruitkeek. En je kan altijd nagaan waarom het een bepaalde zet koos. Er zijn wel twee beperkingen. Het leren van de gewichten werkt, maar het helpt nauwelijks zodra de bot vooruitkijkt. En omdat Python vrij traag is, kan de bot maar een paar stappen ver kijken.

### Persoonlijk besluit en reflectie

[LarsYsebaert]

**Besluit**: mijn doel was een interface waarin je het spel ziet, zelf kan spelen en tegen de AI kan spelen. Ik heb alle schermen ontworpen en een eerste versie in tkinter gebouwd. De website volgt dat ontwerp. Met de metingen toonde ik aan dat de AI van Brent werkt: op Moeilijk haalt hij in elk spel 2048.

**Reflectie**: ik heb geleerd de interface los te houden van de spelregels. Ze toont alleen en beslist niets. Daardoor kon ik werken zonder te wachten op de AI. Ik bouwde in kleine stappen, scherm per scherm, met een commit per stap. Een volgende keer test ik vroeger samen met de AI. Dan zien we sneller of alles goed samenwerkt.

[OceanDekeyser]

**Besluit**: mijn doel was de spelregels van 2048 correct te programmeren en alle delen aan elkaar te koppelen tot één programma. Dat is gelukt. `game.py` bevat alle regels en met `python main.py` start de website. Daar kan je zelf spelen of tegen de AI van Brent. De AI en de interface gebruiken dezelfde spelregels. Zo speelt de bot volgens exact dezelfde regels als de speler.

**Reflectie**: ik heb geleerd hoe belangrijk het is om eerst een duidelijke basis te leggen. Omdat `game.py` al vroeg klaar was, konden Brent en Lars meteen verder op dezelfde functies. Het lastigste was het koppelen van de delen. De code van de anderen zat in een andere structuur en ik moest die stap voor stap in de repo inpassen. Ik heb ook geleerd om in kleine stappen te werken en vaak te testen. Dan valt een fout snel op. Een volgende keer spreek ik op voorhand beter af hoe de bestanden en functies heten. Dan gaat het samenvoegen vlotter.

[BrentVileyn]

**Besluit**: mijn doel was een algoritme dat zelf de beste zet kiest, met verschillende moeilijkheden. Dat is gelukt. Expectimax haalt op Moeilijk in elk spel 2048 en de drie niveaus liggen duidelijk uit elkaar. Ik heb ook aangetoond dat het de juiste keuze was. Ik heb de alternatieven echt geprogrammeerd en op dezelfde spellen laten spelen.

**Reflectie**: ik heb vooral geleerd dat je beter meet dan aanneemt. Ik dacht dat Minimax slecht zou spelen. Met een goede heuristiek haalde het toch in 70% van de spellen 2048. Het verschil met Expectimax zie je pas als je kijkt hoe lang het overleeft. Ik heb de andere algoritmes pas laat in het project echt gebouwd en vergeleken. Een volgende keer doe ik dat van in het begin, zodat de keuze van het algoritme meteen goed is. Bij het leren van de gewichten leerde ik ook dat een test kan mislukken door de opzet. Op diepte 1 zat de score aan een plafond. Pas op diepte 0 zag je echt een leercurve.

## 7. Bibliografie

[LarsYsebaert]

- Cirulli, G. (2014). *2048* [Broncode]. GitHub. https://github.com/gabrielecirulli/2048
- Hurbans, R. (2020). *Grokking artificial intelligence algorithms*. Manning Publications.

[BrentVileyn]

- nneonneo. (2014). *2048-ai* [Broncode]. GitHub. https://github.com/nneonneo/2048-ai
- Beyer, H.-G., & Schwefel, H.-P. (2002). Evolution strategies – A comprehensive introduction. *Natural Computing, 1*(1), 3–52. https://doi.org/10.1023/A:1015059928466
- Russell, S., & Norvig, P. (2021). *Artificial intelligence: A modern approach* (4th ed.). Pearson.
- Stack Overflow. (2014). *What is the optimal algorithm for the game 2048?* https://stackoverflow.com/questions/22342854

[OceanDekeyser]

- Cirulli, G. (2014). *2048* [Broncode]. GitHub. https://github.com/gabrielecirulli/2048
- Python Software Foundation. (z.d.-a). *http.server: HTTP servers*. Python 3 documentation. Geraadpleegd op 17 november 2026, van https://docs.python.org/3/library/http.server.html
- Python Software Foundation. (z.d.-b). *json: JSON encoder and decoder*. Python 3 documentation. Geraadpleegd op 17 november 2026, van https://docs.python.org/3/library/json.html
- Python Software Foundation. (z.d.-c). *random: Generate pseudo-random numbers*. Python 3 documentation. Geraadpleegd op 17 november 2026, van https://docs.python.org/3/library/random.html
- Python Software Foundation. (z.d.-d). *threading: Thread-based parallelism*. Python 3 documentation. Geraadpleegd op 17 november 2026, van https://docs.python.org/3/library/threading.html
