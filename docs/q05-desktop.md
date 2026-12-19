# Q05 · Studio desktop sintetico

Avvio: `uv run --locked --group q03 python scripts/q05_desktop.py`.
Schermata esplorativa separata dal pacchetto applicativo: nessun file viene
aperto, salvato o esportato. I controlli delle impostazioni sono dimostrativi.
I tre selettori cambiano anteprima, le azioni Strumenti e Impostazioni chiudono
e riaprono i pannelli. Tab permette la navigazione con contorno turchese.

## Prove riproducibili

Su Linux senza display:

```sh
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 uv run --locked --group q03 python scripts/q05_desktop.py --qa /tmp/q05-100
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 uv run --locked --group q03 python scripts/q05_desktop.py --qa /tmp/q05-150
```

QTest invia click ai tre selettori, verifica il focus, chiude e ripristina
entrambi i pannelli e prova Tab. Le schermate includono solo forme sintetiche.
Esecuzione locale Linux: entrambe le scale superate, 15 test core superati.
Il plugin offscreen segnala `propagateSizeHints` non supportato; manca un
collaudo su display fisico, Windows e gestione DPI fra monitor differenti.
Le proporzioni, i PPI e le impostazioni sono campioni, non calcoli produttivi.

| Vista | 100% | 150% |
|---|---|---|
| Ritaglio | ![](q05/100/ritaglio.png) | ![](q05/150/ritaglio.png) |
| Fronte | ![](q05/100/fronte.png) | ![](q05/150/fronte.png) |
| Stampa | ![](q05/100/stampa.png) | ![](q05/150/stampa.png) |
