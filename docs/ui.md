# Interazione desktop

Tema scuro. Proposta iniziale con fondo #181a1d, pannelli #25282d, testo #f2f3f5 e accento #67d6ce. Usare focus visibile, etichette oltre ai colori, numeri tabulari e unità accanto ai valori. Controllare contrasto e leggibilità alle scale 100% e 150%.

| Zona | Comportamento |
|---|---|
| Barra superiore | Apri, salva progetto, annulla, ripristina, esporta TIFF |
| Sinistra riducibile | Strumenti foto, rotazione, contagocce e navigazione |
| Centro | Sfondo neutro, foto grande e selettore Ritaglio, Fronte, Stampa, poi 3D |
| Destra riducibile | Formato, posizione, bordi, qualità, colore e crocini |
| Stato | Pixel originali, PPI utili, fattore, formato finale e modalità colore |

All'apertura offrire selezione o trascinamento. Da M4 mostrare anche lo storico. Il trascinamento nello strumento foto muove il ritaglio. La navigazione con spazio e trascinamento muove solo la vista. Distinguere il controllo di scala della foto dallo zoom vista. Una gestualità continua produce un solo passo di annullamento.

Ritaglio mostra le aree escluse attenuate e guide disattivabili. Fronte simula il solo quadro. Stampa include grafica, bianco e segni. La guida di sicurezza e gli avvisi non entrano nel TIFF. Permettere confronto su dettaglio a scala reale e disattivare la vista 3D se indisponibile.

Mostrare destinazione, progresso, annullamento e messaggi recuperabili. Distinguere archiviazione riuscita da invio al RIP. Un errore di rete permette di riprovare la copia senza rigenerare il file. Per AI remota mostrare area inviata, eventuale costo e azione esplicita, con un risultato alla volta.

Q35: la barra di stato calcola PPI effettivi e fattore di ingrandimento dalla
scala fisica della foto, anche durante gli aggiornamenti del ritaglio. Lo zoom
vista non entra nel calcolo. Il comando Guide mostra griglia dei terzi, fronte
(turchese), fianchi (bianco), limite del risvolto (arancio) e sicurezza interna
(giallo). Le guide sono stato della vista, esterno alla ricetta e al renderer.

Confronti sintetici a finestra 900×600: [100% con guide](qa/q35/100-True.png),
[100% senza guide](qa/q35/100-False.png), [150% con guide](qa/q35/150-True.png)
e [150% senza guide](qa/q35/150-False.png). QA offscreen: nessuna prova su
monitor fisico o stampa; le viste restano l'anteprima sorgente descritta in Q30.

Il comando Guide dispone della scorciatoia Ctrl+G, disponibile anche quando
la barra mostra il menu di overflow a 900 px. Reset ritaglio aggiorna subito
sia i PPI effettivi sia il fattore di ingrandimento.

Q36 collega Bordi globali (automatico, specchio, estendi pixel, tinta) ai quattro
lati. La voce Globale mantiene il collegamento; una modalità esplicita sblocca
il lato. Ripristina tutti al globale elimina gli override conservando modalità,
tinta e offset globali. Il contagocce campiona la sorgente sRGB normalizzata,
anche con zoom e pan; un click fuori dalla foto mantiene lo strumento attivo.
Il campionamento imposta Tinta globale e conserva gli override espliciti.

Originale conservato varia da 0 a 30 mm (iniziale 3 mm): cambiare il valore
riapplica il riempimento centrato alla rotazione corrente e aggiorna la porzione
conservata, visibile nella guida viola tratteggiata. Scala e posizione del
ritaglio vengono quindi ricalcolate. L'anteprima dei bordi usa le coordinate del
compositore Q16 con campionamento ridotto al pixel più vicino, senza modificare
la sorgente. Le aree non coperte sono rosso scuro; Reset ritaglio ripristina la
copertura. Non è un confronto al 100% né la simulazione finale Q38.

`Recipe.borders` conserva lo stato immutabile globale, tinta RGB, offset e
override. I campi storici `Sides` restano compatibili; i nuovi controlli usano
`Recipe.borders`. L'esportazione da GUI resta prevista nelle issue successive.

Il contagocce segue esattamente la trasformazione di disegno anche con
rotazione, zoom e pan; Spazio + trascina ha precedenza sul campionamento.
Dopo una modifica dell'offset il controllo Scala foto torna a ×1, coerente
con il riempimento ricalcolato. Cambiare soltanto modalità conserva anche
un offset con precisione superiore a quella mostrata nel campo.

Q37 rende operativi i crocini nel pannello Impostazioni: casella Crocini attivi
(collega `PrintOptions.marks`), modo colore (Automatico, Nero, Bianco,
Personalizzato con tinta da dialogo), distanza in mm (iniziale 10) e spessore
in pt (iniziale 0,5). Disattivare e riattivare conserva tutti i valori; una
distanza troppo grande per la geometria corrente mostra un avviso nel pannello.
L'anteprima disegna i segmenti con terminazioni piatte e spessore fisico con
minimo visibile di 1,5 px; in Automatico sceglie nero o bianco per segmento sul
contrasto medio dello sfondo (area grafica e margine bianco, come il renderer
Q19). Prove sintetiche in [Q37](q30-desktop.md#crocini-q37).
