# Semestrálny projekt - Programovanie v Pythone

**Študent:** Danyil Sliesarev\
**Názov projektu:** CrisisCheck

Podrobné a aktuálne znenie zadania je na stránke predmetu:\
https://marek-horvath.github.io/python/projekt/

## Zadanie

Navrhnite a implementujte vlastný individuálny projekt v jazyku Python. Téma je voľná, projekt však musí riešiť konkrétny problém alebo poskytovať ucelenú funkcionalitu.

Projekt musí zmysluplne kombinovať minimálne **3 technologické oblasti**, napríklad:

- skriptovanie, súbory alebo automatizácia;
- GUI alebo webové používateľské rozhranie;
- HTTP a externé API;
- databáza;
- spracovanie alebo vizualizácia dát;
- web scraping alebo automatizácia prehliadača;
- web backend;
- iná primeraná Python technológia.

Samotný import knižnice sa nepočíta. Každá zvolená technológia musí riešiť reálnu časť projektu.

## Míľniky a hodnotenie

| Časť | Termín | Body |
| --- | --- | ---: |
| MVP - prvá funkčná verzia | 6. týždeň semestra | 30 |
| Finálna aplikácia | 11.-13. týždeň semestra | 40 |
| Technická dokumentácia PDF | finálne odovzdanie | 20 |
| Približne 5-minútové video | finálne odovzdanie | 10 |
| **Spolu** | | **100** |

MVP musí obsahovať reálny spustiteľný kód a základ hlavnej funkcionality. Nestačí prázdna štruktúra, mockup ani dokument s návrhom.

## Požadovaný obsah repozitára

- zdrojový kód rozdelený do zmysluplných modulov;
- tento `README.md` doplnený o informácie o projekte;
- `pyproject.toml` alebo `requirements.txt`;
- `.gitignore`;
- `.env.example`, ak projekt používa konfiguračné premenné;
- testy primerané typu projektu;
- potrebné assets alebo malé datasety;
- finálna technická dokumentácia v PDF, odporúčane v rozsahu približne 10-15 strán.

Video necommitujte ako veľký binárny súbor do Git repozitára. Spôsob jeho odovzdania bude oznámený samostatne.

## Pravidlá práce

- Commitujte priebežne. Jeden veľký commit na konci sa nepovažuje za priebežnú prácu.
- Projekt musí byť možné spustiť na inom počítači podľa návodu v README.
- Necommitujte heslá, API kľúče, tokeny, osobné dáta ani obsah súboru `.env`.
- Nepoužívajte hardcoded absolútne cesty závislé od vášho počítača.
- Ošetrite neplatné vstupy a bežné chybové situácie.
- Uprednostnite menší funkčný a kvalitný projekt pred veľkým nefunkčným riešením.

## Použitie AI

AI nástroje sú povolené. Za celý odovzdaný projekt však zodpovedáte vy. Musíte rozumieť použitému kódu, vedieť ho vysvetliť, upraviť a obhájiť svoje technické rozhodnutia.

Výraznejšie použitie AI, externých šablón, tutoriálov alebo prevzatého kódu uveďte v dokumentácii. Nepochopenie podstatnej časti riešenia môže viesť k bodovej penalizácii alebo k nesplneniu podmienok predmetu.

## Výskumné spracovanie

Odovzdaný projekt môže byť použitý na pedagogický alebo vedecký výskum. Pred spracovaním budú odstránené priame identifikátory študenta a výsledky budú prezentované iba v anonymizovanej alebo súhrnnej podobe.

---

## O projekte

CrisisCheck je lokálna aplikácia na prezeranie krízových upozornení a porovnávanie zadaného textu s dostupnými záznamami. Pomáha vyhľadať súvisiaci záznam, zobraziť jeho zdroj a spätne si pozrieť históriu kontrol. Prehľad obsahuje verejné výstrahy MeteoAlarm a pre mesto Košice aj dopravné obmedzenia a hlásenia o vode. Skóre meria slovnú podobnosť s dostupnými oznámeniami.

### Funkcionalita

- Registrácia a prihlásenie v profile. História je súkromná a ukladá iba kontroly prihláseného účtu.
- Spoločný prehľad počasia pre Slovensko, mestských dopravných obmedzení pre Košice a košických hlásení o poruchách a odstávkach VVS. Zdroje sa načítavajú nezávisle a ich stav sa zobrazuje v rozhraní.
- Lokálny profil s výberom okresu a počtom neprečítaných výstrah. Nastavenia a stav prečítania sa ukladajú v prehliadači. Aplikácia neposiela push notifikácie.
- Príručka na overenie počasia, povodní, dopravy, vody a civilnej ochrany pri oficiálnom zdroji.
- Zoznam upozornení, vyhľadávanie, filtrovanie podľa kategórie a detail so zdrojom.
- Porovnanie správy s dostupnými oznámeniami z externých zdrojov, výsledok s podobnosťou a história kontrol.

### Použité technologické oblasti

- **Webový backend:** FastAPI obsluhuje REST rozhranie a Pydantic validuje vstupné údaje.
- **Databáza:** SQLite ukladá účty, prihlásenia a históriu kontrol s voliteľnou väzbou na nájdené oznámenie.
- **Používateľské rozhranie:** React zobrazuje upozornenia, formulár porovnania a históriu.
- **Externé zdroje a web scraping:** HTTPX číta verejný Atom/CAP kanál [MeteoAlarm · EUMETNET](https://feeds.meteoalarm.org/) a HTML oznamy [Mesta Košice](https://modernizacie.kosice.sk/aktualne-dopravne-obmedzenia-v-meste) a [VVS](https://www.vodarne.eu/zakaznicka-zona/kalendar-odstavok/havarie-a-poruchy).

## Inštalácia a spustenie

Požiadavky: Python 3.10 alebo novší, Node.js 20 alebo novší s npm a webový prehliadač.

V koreňovom priečinku repozitára spustite backend (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.api:app
```

Na macOS alebo Linuxe použite namiesto `.\.venv\Scripts\python.exe` príkaz `.venv/bin/python`.

V druhom termináli spustite frontend:

```powershell
cd frontend
npm ci
npm run dev -- --strictPort
```

Otvorte <http://127.0.0.1:5173>. Backend beží na porte 8000, frontend na porte 5173. API sa dá prezerať na <http://127.0.0.1:8000/docs>. Súbor SQLite sa vytvorí v priečinku `data/`; aplikácia nepotrebuje API kľúč ani súbor .env.

## Základné použitie

V časti **Výstrahy** otvorte aktuálny prehľad pre Slovensko; v **Profile** si môžete zadať okres. Výber okresov je dostupný aj bez výstrah. Voľba **Bratislava (mesto)** zahŕňa okresy Bratislava I–V a **Košice (mesto)** okresy Košice I–IV. Okres Košice-okolie je samostatný. V Košiciach skúste filtre **Doprava** a **Voda**. Pre ostatné okresy je automaticky dostupný meteorologický kanál. Živý prehľad potrebuje internet. V časti **Overiť** je príručka na dohľadanie oficiálneho zdroja podľa typu udalosti.

Ak chcete ukladať históriu, v **Profile** zvoľte **Vytvoriť účet**. Používateľské meno musí mať 3 až 30 písmen bez diakritiky, číslic alebo podčiarkovníkov, heslo najmenej 8 znakov. E-mail je nepovinný. Ak ho vyplníte, môžete sa prihlásiť e-mailom alebo používateľským menom. Po registrácii sa otvorí história. Hosť môže porovnať text bez uloženia. Existujúce kontroly bez účtu ostávajú v databáze mimo účtov.

Na domovskej stránke vyhľadajte okres alebo názov oznámenia. V časti **Overiť** zadajte kľúčové slovo, napríklad `palackeho`, a porovnajte výsledok s pôvodným zdrojom. Vyhľadávanie aj porovnávanie fungujú bez diakritiky. Porovnanie rešpektuje okres v profile. Ak zdroje pre výber nemajú žiadne oznámenia, zobrazí sa prázdny stav. Výpadok jednotlivého zdroja je označený pri jeho odkaze.

Z koreňového priečinka spustite testy cez `python -m pytest -q` vo virtuálnom prostredí.
