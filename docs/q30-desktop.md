# Q30 · Finestra principale

Avvio: `uv run --locked --group q03 python -m quadrone.ui`.
La finestra parte senza documento. `Window.set_document(Recipe | None)` riceve
una revisione immutabile e aggiorna stato e anteprima schematica. L’apertura Q31 da dialogo o trascinamento mostra la sorgente orientata;
le viste produttive restano previste nelle issue successive. I controlli senza implementazione restano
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

## Apertura Q31

Apri (Ctrl+O) e il drop di un singolo file locale usano il lettore Q10 con
conversione sRGB. JPEG, PNG e TIFF sono i formati disponibili. La sostituzione
avviene dopo decodifica e creazione dell’anteprima; errore e annullamento
conservano documento e pixel precedenti. Lo stato riporta dimensioni dopo EXIF,
avvisi di profilo e problemi di lettura. URL con host, percorsi UNC e drop multipli sono rifiutati prima della lettura.
Il drop accetta esplicitamente solo CopyAction se offerta; Move senza Copy
è rifiutato, così la sorgente non riceve il permesso di rimuovere l’originale.

La QA precedente ora verifica anche dialogo con selezione simulata, EXIF 6,
drop tramite eventi Qt, annullamento e file corrotto. Superata localmente Linux
alle scale 100% e 150%; la medesima prova è configurata in CI Linux/Windows.
Restano da provare il dialogo nativo e il trascinamento dal file manager reali.
La lettura è sincrona e completa in memoria: file grandi possono bloccare la GUI.
Le tre schede mostrano per ora la stessa sorgente, senza rendering produttivo.

| Prima: stato vuoto 100% | Dopo: sorgente EXIF 150% |
|---|---|
| ![](q31/vuota.png) | ![](q31/aperta-150.png) |

La QA include proposta Move con Copy e Move offerte, rifiuto Move-only e
URL host/UNC con verifica di assenza di chiamate al lettore.

## Navigazione Q32

La rotella ingrandisce la vista attorno al cursore (da 0,1× a 20× rispetto
all'adattamento). Spazio e trascinamento sinistro spostano la vista;
«Adatta vista» ripristina scala e posizione complete. Aprire un nuovo documento
ripristina la navigazione. Le coordinate restano nel widget, fuori dalla ricetta.
La scala foto resta disabilitata; il controllo dimostrativo «Zoom vista» è rimosso.

QA Qt offscreen Linux superata a 100% e 150%: ancoraggio, spazio e drag,
Adatta e identità della ricetta prima/dopo. La suite del motore verifica l'export;
il comando export desktop non è ancora collegato, quindi non è disponibile
una prova TIFF end-to-end dalla GUI. Restano display fisico, rotella reale e Windows.

| Adatta 100% | Navigazione 150% |
|---|---|
| ![](q32/adatta.png) | ![](q32/navigata-150.png) |

La regressione `tests/test_navigation.py`, eseguita nel job nativo CI alle due
scale, invia eventi rotella, spazio/drag, focus-out e click su Adatta. Confronta
i byte del rendering sintetico del motore prima, durante e dopo navigazione.

## Formato Q33

Con un documento aperto, Formato offre i cinque preset in cm e la voce
Personalizzato. Larghezza e altezza accettano mm interi positivi (1–100000);
Invio o l'uscita dal campo confermano il valore. Lo zero digitato è rifiutato
senza modificare il formato precedente. «Inverti lati» scambia esattamente le
misure della ricetta, inclusi eventuali decimali già presenti. L'editing di un
solo lato conserva l'altro valore senza arrotondarlo nella ricetta.
Ogni modifica produce una nuova ricetta; sorgente, trasformazione, bordi e
uscita restano conservati, così come i pixel e la navigazione dell'anteprima.
Il rendering del ritaglio secondo formato resta previsto in Q34.

`tests/test_format.py` verifica cinque preset, 305×407 da tastiera, zero da
tastiera su entrambi i campi, doppia inversione e conservazione dei decimali.
Eseguito offscreen Linux a 100% e 150%, insieme alla QA desktop precedente.
Restano da verificare display fisico, input nativo Windows e DPI misti.

| Formato personalizzato 100% | Formato personalizzato 150% |
|---|---|
| ![](q33/formato-100.png) | ![](q33/formato-150.png) |

La conferma di un valore digitato è distinta dalla sola variazione del valore
mostrato: digitare 400 sopra una misura preesistente di 400,5 applica 400 alla
ricetta. Il semplice cambio di focus e lo zero rifiutato conservano invece il
valore esatto. Le regressioni coprono entrambe le dimensioni. La barra di stato
mantiene dimensioni sorgente, modalità colore e PPI anche dopo preset e inversione.

## Ritaglio Q34

Trascinare la foto modifica la posizione fisica; spazio e trascinamento
mantengono la navigazione indipendente. Scala foto indica il fattore rispetto
al riempimento minimo alla rotazione corrente. Rotazione libera e spostamento
passano da `core.transform.fill`, che limita il movimento e conserva 3 mm di
originale oltre tutti i vertici del fronte. Reset ritaglio ripristina scala
minima, centro e angolo zero. Cambiare formato conserva la trasformazione:
Reset riapplica il riempimento al nuovo fronte.

L'anteprima applica la stessa `Recipe.transform` del renderer: origine in mm
foglio, rotazione oraria e scala mm/pixel. Zoom e pan restano esterni.
La GUI di esportazione e le viste finali complete restano attività successive.
`tests/test_crop.py` verifica controlli, reset, riserva ruotata e corrispondenza
andata/ritorno delle coordinate; la regressione navigazione verifica il renderer.

Prove Linux offscreen alle scale 100% e 150%, con sorgente sintetica RGB.
Restano input/display fisici Windows, DPI misti e verifica di stampa.

| Reset 100% | Rotazione 100% |
|---|---|
| ![](q34/reset-1.png) | ![](q34/rotazione-1.png) |

| Reset 150% | Rotazione 150% |
|---|---|
| ![](q34/reset-1.5.png) | ![](q34/rotazione-1.5.png) |

Il trascinamento conserva esattamente scala e angolo del modello, anche dopo
un cambio formato e quando il fattore relativo supera l'intervallo mostrato
dal controllo. I valori arrotondati dei campi non vengono riletti per spostare
la foto. Con un formato che richiederebbe una scala maggiore, il drag conserva
la scala esistente; Reset ripristina esplicitamente la copertura con riserva.

## Bordi Q36

Bordi globali, quattro override, offset e contagocce sono operativi. I dock
scorrono quando i controlli superano l'altezza disponibile. La tinta campionata
è indicata anche in esadecimale. Le impostazioni sono nella ricetta e lo zoom
vista non le modifica. Dettagli e limiti del campionamento in [UI](ui.md).

Confronti sintetici Qt offscreen (100% e 150%):

| Globale | Offset 8 mm | Tinta campionata |
|---|---|---|
| ![](qa/q36/globale-1.png) | ![](qa/q36/offset-1.png) | ![](qa/q36/tinta-1.png) |
| ![](qa/q36/globale-1.5.png) | ![](qa/q36/offset-1.5.png) | ![](qa/q36/tinta-1.5.png) |

Prova con eventi Qt: offset, click contagocce dopo zoom/pan, override e
ripristino globale. Restano da verificare display fisici, input nativo Windows e DPI misti.
Nessuna stampa o destinazione esterna coinvolta.

## Crocini Q37

Crocini attivi (collega `PrintOptions.marks`), modo colore, tinta personalizzata,
distanza e spessore sono operativi nel pannello Impostazioni. I valori iniziali
sono 10 mm, 0,5 pt e Automatico; disattivare e riattivare conserva i valori. Una
distanza incompatibile con la geometria mostra un avviso nel pannello. L'anteprima
disegna i segmenti Q17 con terminazioni piatte, spessore fisico con minimo visibile
di 1,5 px e contrasto automatico per segmento sul fondo simulato.

Verifica riproducibile (finestra reale con foto sintetica, controlli veri e
dialogo colore mockato, pannello scrollato a fondo, pixel della tinta verificati):

```sh
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 uv run --locked --group q03 python scripts/q37_qa.py docs/q37
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 uv run --locked --group q03 python scripts/q37_qa.py docs/q37
```

Confronti sintetici Qt offscreen (100% e 150%):

| Automatici | Fondo chiaro | Personalizzati |
|---|---|---|
| ![](q37/auto-1.png) | ![](q37/auto-fondo-chiaro-1.png) | ![](q37/personalizzati-1.png) |
| ![](q37/auto-1.5.png) | ![](q37/auto-fondo-chiaro-1.5.png) | ![](q37/personalizzati-1.5.png) |

| Disattivati | Geometria incompatibile |
|---|---|
| ![](q37/disattivati-1.png) | ![](q37/incompatibile-1.png) |
| ![](q37/disattivati-1.5.png) | ![](q37/incompatibile-1.5.png) |

`tests/test_marks_ui.py` copre valori iniziali, switch on/off con conservazione,
avviso di geometria, contrasto automatico e pixel della tinta nel preview.
Restano da verificare display fisici, input nativo Windows e DPI misti.
Il renderer TIFF continua a usare i crocini neri predefiniti. L’integrazione delle regolazioni con l’esportazione resta fuori da Q37.
