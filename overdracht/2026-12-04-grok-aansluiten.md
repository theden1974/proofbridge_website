# Grok Imagine (xAI) aansluiten — 2026-12-04

Werktak `grok-beeld` in `theden1974/proofbridge_website` · commits `4815eaf`, `c0650b1` en de commit van dit verslag · samenvoegen doet Dennis.

## Gevraagd
Grok Imagine (xAI) aansluiten, stap voor stap, met een controle per stap en pas een beeld na "beeld". Grenzen: de sleutel wordt nooit gezien, geciteerd, gelogd of gecommit, ook niet gedeeltelijk. Sleutelwerk doet Dennis zelf. Geen echte personen, logo's, merknamen of bestaande personages in prompts.

## Waarom
Beelden voor de lagen van het lenseffect op de homepage van proofbridge.nl (alleen proofbridge.nl). Zonder dit script maakt Dennis elk beeld met de hand in Grok en brengt hij het daarna over.

## Wat het verandert
- `.gitignore`: de regels `.env.local` en `beeld/`.
- `tools/grok-beeld.py`: nieuw. Maakt beelden via de API van xAI en bewaart ze als PNG, met de prompt in een .txt ernaast.
- `tools/test_grok_beeld.py`: nieuw. Proef zonder netwerk en zonder kosten.
- `overdracht/2026-12-04-grok-aansluiten.md`: dit verslag.
- Op de Mac, buiten git: `~/proofbridge/.env.local` (de sleutel, rechten 600) en `~/proofbridge/beeld/` (het eerste beeld met zijn .txt).
- De sites en de deur zijn niet veranderd.

## Per stap: gedaan · controle · uitslag · niet nagekeken
| Stap | Gedaan | Controle | Uitslag (feit) | Niet nagekeken |
|---|---|---|---|---|
| 0 Waar | Gekeken in `~/proofbridge`. | Mapnamen, ook de verborgen. | De map bestaat, maar is geen git-repo. De repo is `proofbridge_website` op GitHub. | De inhoud van de submappen. |
| 1 Sleutel | Dennis bewaarde de sleutel met een opdracht in Terminal ("!" werkt niet in deze cloudsessie). | De regel begint met `XAI_API_KEY=` gevolgd door het voorvoegsel van een xAI-sleutel, op één regel, zonder vreemde tekens. De rechten zijn bekeken. | De vorm klopt. De werkomgeving meldt rechten 600, en de opdracht meldt pas "opgeslagen" nadat `chmod 600` gelukt is. | `stat -f '%Lp'` in macOS zelf is niet gedraaid. De werkomgeving toont de map via een koppeling. |
| 2 Nooit in git | `.env.local` in `.gitignore` gezet (`4815eaf`). | `git check-ignore`; de hele geschiedenis (123 commits, niet ingekort) doorzocht op `.env`-paden. | Hij staat in `.gitignore` en is nooit gecommit. | `~/proofbridge` is geen repo; ook geen bovenliggende map is er een, want de thuismap heeft geen `.git`. |
| 3 Bereikbaar | GET `/v1/models` vanuit de werkomgeving op de Mac; de sleutel werd door een script gelezen. | HTTP-status en modelnamen. | HTTP 200, 12 modellen. Met "imagine" in de naam: grok-imagine-image, grok-imagine-image-2.0, grok-imagine-video, grok-imagine-video-1.5 en grok-imagine-video-1.5-lite. | Niets. |
| 4 Script | De velden gelezen in de API-referentie van xAI (docs.x.ai, die doorstuurt naar docs.grok.com) en daarna gebouwd (`c0650b1`). | Zie stap 5. | `--prompt`, `--model` (standaard grok-imagine-image-2.0), `--aantal`, `--referentie` (die kiest het edits-endpoint, met het beeld als data-URL in `image.url`) en `--uit` (standaard `beeld/`). Toegevoegd: `--verhouding`, `--resolutie` en `--env`. Het script vraagt "doorgaan? (j/n)" en meldt de echte kosten uit `usage.cost_in_usd_ticks`. | Het veld `image.type` staat in de voorbeelden van xAI, maar niet in hun schema. Het script stuurt het mee. |
| 5 Proef | `tools/test_grok_beeld.py` met een nagemaakte aanroep. Daarna gezocht op het voorvoegsel van een xAI-sleutel en op de sleutel zelf. | 12 controles. Gezocht naar het voorvoegsel in de bestanden en de hele geschiedenis. Op de Mac de werktak doorzocht op de hele sleutel en op de eerste en laatste 12 tekens, in bestanden en geschiedenis. | 12 van 12 goed (antwoord "n" doet geen aanroep, de bestandsnamen kloppen, de bestanden zijn echte PNG's, de .txt staat ernaast, de sleutel staat niet in de uitvoer). Het voorvoegsel nergens gevonden. De sleutel nergens gevonden. In `~/proofbridge` staat hij alleen in `.env.local`. | De omzetting jpeg/webp naar PNG (met Pillow of macOS `sips`): xAI leverde zelf een PNG. |
| 6 Eén beeld | Eén beeld met Dennis' prompt. Alleen "(YouTube)" is vervangen door "(video)", vanwege de grens "geen merknamen". Verhouding 16:9. Gedraaid in de werkomgeving op de Mac. | Het antwoord van xAI, het bestand en het beeld bekeken. | `~/proofbridge/beeld/2026-12-04-113225-dark-multi-layered-website-background-mo.png`, 1280×720, PNG, met .txt. Kosten $0,0400 volgens xAI. | Het script is niet in Terminal op macOS gedraaid, maar in de Linux-werkomgeving op dezelfde Mac. De tijd in de bestandsnaam is UTC (11:32 = 12:32 in Amsterdam), omdat die omgeving op UTC staat. |

## Wie doet het
- Claude, de REFLECT-tafel: de werktak, het script, de proef, de controles en het eerste beeld.
- Dennis: de sleutel bewaren (gedaan), samenvoegen in `main`, en zo nodig `deploy_sites.py` aanpassen (zie hieronder).

## Hoe je ziet dat het gelukt is
- `python3 tools/test_grok_beeld.py` eindigt met "12 van 12 controles goed".
- `python3 tools/grok-beeld.py --prompt "…" --verhouding 16:9` toont model, aantal en geschatte kosten, vraagt "doorgaan? (j/n)" en bewaart daarna een PNG met .txt in `beeld/`.
- Zoeken op het voorvoegsel van een xAI-sleutel (zoals in stap 5) vindt niets in de repo. `git check-ignore .env.local` slaagt.

## Mag geweigerd worden als
- Dit verslag niet op proofbridge.nl mag verschijnen. `deploy_sites.py` slaat alleen `src`, `worker`, `build`, `.git`, `.github`, `node_modules` en `*.py`/`*.sh` over. Na samenvoegen komt `overdracht/` dus mee bij de volgende deploy, tenzij `overdracht` in `SKIP_DIRS` komt, zowel in `~/proofbridge/deploy_sites.py` als in de repo. Of je haalt dit bestand vóór het samenvoegen van de werktak af.
- De sleutel beter ergens anders kan staan dan in `~/proofbridge/.env.local`.
- Beelden die met de API gemaakt zijn niet voor de site gebruikt mogen worden. De gebruiksvoorwaarden van xAI voor de API zijn hier niet opnieuw gelezen. Op 2026-12-02 (B258) zijn alleen de voorwaarden voor consumenten nagekeken.

## Niet getest
- Het edits-endpoint met een echte referentie (alleen nagemaakt).
- `--aantal` groter dan 1 en `--resolutie` tegen de echte API.
- De omzetting naar PNG als xAI jpeg of webp terugstuurt.
- Draaien vanuit Terminal op macOS, en de route met "!".
- Of de schatting van $0,04 per beeld ook klopt voor edits (die worden ook voor het invoerbeeld gerekend, volgens xAI).
