# Q30 · Finestra principale

Avvio: `uv run --locked --group q03 python -m quadrone.ui`.
La finestra parte senza documento. `Window.set_document(Recipe | None)` riceve
una revisione immutabile e aggiorna stato e anteprima schematica. Non apre file:
l'importazione è prevista in Q31. I controlli senza implementazione restano
disabilitati e i valori dimostrativi sono esplicitamente indicati.
La navigazione fra Ritaglio, Fronte e Stampa resta disponibile; Ctrl+1 e Ctrl+2
chiudono e ripristinano i pannelli. Le frecce cambiano vista con focus sulle schede.
Zoom vista e ricetta restano separati. La grafica è sintetica, non un renderer.

## Verifica riproducibile

```sh
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 uv run --locked --group q03 python -m quadrone.ui --qa /tmp/q30-100
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 uv run --locked --group q03 python -m quadrone.ui --qa /tmp/q30-150
```

La prova apre senza documento, carica una Recipe sintetica, cambia le tre viste,
verifica focus e frecce, chiude/ripristina pannelli, ridimensiona a 900×600,
rimuove il documento e chiude. Entrambe le scale superate su Linux offscreen.
CI esegue la stessa prova su Linux e Windows. Restano da verificare display fisico,
navigazione Tab completa, monitor con DPI differenti e interazione del window manager.

| Avvio senza documento (100%) | Documento sintetico ridotto (150%) |
|---|---|
| ![](q30/vuota.png) | ![](q30/ridotta-150.png) |

Il prototipo Q05 resta separato per confronto storico. Nessun dispositivo o
servizio esterno è collegato. Salvataggio, undo, export e modifica della ricetta
saranno collegati dalle issue successive.
