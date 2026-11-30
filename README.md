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

[LarsYsebaert] *TODO*

## 3. Analyse

[BrentVileyn] *TODO*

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

[LarsYsebaert] *TODO: uitleg van de interface, met screenshots van de schermen.*

### De AI (`Algoritme/ai.py`)

[BrentVileyn] *TODO: uitleg van Expectimax, de heuristiek en de drie moeilijkheden.*

### Meetresultaten

[LarsYsebaert] *TODO: per niveau een groot aantal spellen laten spelen en tonen hoe vaak de AI 256, 512, 1024 en 2048 haalt (in %), met een grafiek.*

### Testen

[OceanDekeyser]

- `python main.py terminal`: test enkel de spelregels, zonder website of AI. Je ziet na elke zet het bord en de score, en op het einde "Game over!" als er geen zetten meer zijn.
- `python main.py`: test alles samen in de browser: singleplayer (met zet ongedaan maken) en tegen de bot op de drie moeilijkheden.

## 5. Uitbreiding

[LarsYsebaert] *TODO*

## 6. Conclusie

[BrentVileyn] *TODO: vergelijk de doelstellingen met het resultaat, met de meetresultaten erbij. Is het gelukt?*

### Persoonlijk besluit en reflectie

[LarsYsebaert] *TODO*

[OceanDekeyser]

**Besluit**: mijn doel was de spelregels van 2048 correct te programmeren en alle delen aan elkaar te koppelen tot één programma. Dat is gelukt: `game.py` bevat alle regels, en met `python main.py` start de website, waarin je zelf kan spelen of tegen de AI van Brent. Omdat de AI en de interface dezelfde spelregels gebruiken, speelt de bot volgens exact dezelfde regels als de speler.

**Reflectie**: ik heb geleerd hoe belangrijk het is om eerst een duidelijke basis te leggen. Doordat `game.py` al vroeg klaar was, konden Brent en Lars meteen verder op dezelfde functies. Het lastigste was het koppelen van de delen, omdat de code van de anderen in een andere structuur zat en ik die stap voor stap in de repo moest inpassen. Ik heb ook geleerd om in kleine stappen te werken en vaak te testen, zodat een fout snel opvalt. Een volgende keer zou ik op voorhand beter afspreken hoe de bestanden en functies heten, zodat het samenvoegen vlotter gaat.

[BrentVileyn] *TODO*

## 7. Bibliografie

*TODO: iedereen voegt hier zijn eigen bronnen toe, in APA.*
