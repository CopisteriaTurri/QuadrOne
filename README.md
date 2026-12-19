# QuadrOne
Un programma per ottimizzare le immagini per la stampa di tele Canvas da intelaiare

[Specifiche di produzione e decisioni aperte](docs/progettazione.md)

## Stato del progetto

Scheletro Python disponibile. Le funzionalità applicative e gli installer sono previsti nelle prossime milestone.

- [Piano e dipendenze delle issue](docs/piano.md)
- [Istruzioni per una sessione pulita](AGENTS.md)
- [Architettura e decisioni](ARCHITECTURE.md)
- [Geometria](docs/geometria.md), [colore e collaudo](docs/colore.md), [interfaccia](docs/ui.md)

## Sviluppo

Base Q00: Python 3.13 (riferimento 3.13.5 in `.python-version`), layout
`src/quadrone` e nessuna dipendenza applicativa. Qt e motore immagini saranno
valutati in Q03 e Q04. La versione `0.0.0` identifica lo scheletro iniziale.

Installare [uv](https://docs.astral.sh/uv/) e, da un checkout pulito, eseguire
su Linux o PowerShell Windows:

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

`uv sync --locked` crea `.venv` e installa le versioni esatte di `uv.lock`,
compresi gli strumenti di sviluppo. Se Python manca, uv può scaricarlo.
Il primo avvio richiede accesso all’indice Python e ai download di uv.
Per applicare la formattazione usare `uv run --locked ruff format .`.
Per aggiornare intenzionalmente le dipendenze modificare `pyproject.toml`,
rigenerare con `uv lock` e verificare insieme manifest e lock.

Il test importa il pacchetto da una directory temporanea, senza aggiungere
`src` al percorso Python, e controlla che non venga caricato Qt.
I controlli non richiedono display, immagini reali, servizi esterni o stampanti.
Il workflow `.github/workflows/ci.yml` esegue questi stessi comandi su ogni
push e pull request, su `ubuntu-latest` e `windows-latest`, con permesso di
sola lettura dei contenuti. Ogni sistema ha un risultato distinto; un errore
fa fallire il relativo job senza interrompere la verifica dell’altro sistema.
La versione Python segue `.python-version`; uv è fissato nel workflow.

Se il filesystem non supporta i collegamenti usati dalla cache di uv,
usare `uv sync --locked --link-mode copy`.

Su Ubuntu, installare prima le librerie di sistema necessarie a Qt con
`sudo apt-get install libegl1 libxkbcommon0`.

La prova esplorativa Q03 delle librerie native è separata dall'applicazione:
`uv sync --locked --group q03` e `uv run --locked --group q03 python
scripts/q03_probe.py`. Usa dati sintetici e viene eseguita in CI su entrambi i
sistemi. Risultati e limiti sono descritti nell'[ADR 002](docs/adr/002-stack.md).

La [prova Q04 della pipeline a blocchi](docs/q04-pipeline.md) documenta
comandi, misure Linux e limiti del benchmark sintetico libvips.

Il [prototipo desktop Q05](docs/q05-desktop.md) si avvia con
`uv run --locked --group q03 python scripts/q05_desktop.py`.
