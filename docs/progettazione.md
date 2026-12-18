# QuadrOne · Specifiche di produzione

Applicazione desktop scura per Windows e Linux, destinata alla preparazione di singole tele. Repository pubblico AGPLv3. Tenere fuori dal repository foto dei clienti, credenziali, percorsi di rete e progetti reali.

## Il lavoro quotidiano

1. Trascina la fotografia nell'area centrale. Scegli un telaio da 30×40, 40×50, 40×60, 50×70 o 70×100 cm, scambia i lati o inserisci misure al millimetro.
2. Posiziona, ingrandisci e ruota liberamente. Mostra fronte, fianco, risvolto e sicurezza interna di 10 mm con guide disattivabili. Mostra dimensioni originali, PPI effettivi dopo il ritaglio e fattore di ingrandimento. Calcola i PPI dalla scala della foto sul fronte, indipendentemente dai metadati.
3. Controlla la vista fronte o il foglio di stampa completo. Il pannello destro raccoglie formato, bordi, qualità, colore e crocini. Mantieni a portata di mano annulla e ripristina.
4. Esporta un unico TIFF a 300 PPI. Esempio di nome proposto, `nomeoriginale_40x60_RGB.tif` o `nomeoriginale_40x60_BN.tif`.

## Geometria verificabile

Tutte le misure sono configurabili salvo i 300 PPI. Conservare le coordinate fisiche fino alla rasterizzazione. Arrotondare i bordi assoluti con una regola coerente per evitare errori cumulativi.

| Rettangolo centrato | Esempio in mm |
|---|---:|
| Fronte | 400 × 600 |
| Con fianchi da 20 mm | 440 × 640 |
| Con abbondanza complessiva di 30 mm per lato | 460 × 660 |
| Con margine bianco esterno da 10 mm | 480 × 680 |

La grafica copre anche il risvolto di 10 mm. Avvisare se l'abbondanza è inferiore allo spessore. Tracciare otto segmenti allineati ai lati prolungati del fronte, senza riferimenti centrali. Ogni segmento parte a 10 mm dall'angolo frontale e termina 10 mm oltre la grafica. La piega nasconde la parte sul fianco. Spessore iniziale 0,5 pt (circa 2,08 px). Nero, bianco, automatico o personalizzato, senza contorno. In automatico valutare il contrasto anche sul margine bianco.

Per il caso in tabella il TIFF misura 5669 × 8031 px. Verificare su stampa in scala 1:1 distanza fra i segni opposti, orientamento e piega.

## Bordi e qualità

- In modalità Riempi con specchio riservare 3 mm di originale oltre il fronte già nel ritaglio. Controllare anche gli angoli dopo la rotazione. Mostrare quanto cambia il ritaglio.
- In automatico utilizzare l'originale disponibile e completare le aree scoperte con lo specchio. Consentire override per lato, estensione dei pixel e tinta con contagocce. Controllare le giunzioni agli angoli.
- Lanczos predefinito. In seguito aggiungere nitidezza, regolazioni fotografiche, miscelatore monocromatico e confronto al 100% su un dettaglio.
- Prevedere Real-ESRGAN ncnn tramite CLI opzionale. Misurare i tempi su GPU integrata e 16 GB di RAM. Obiettivo indicativo di due minuti per il lavoro ordinario. Usare anteprime ridotte ed esportazione a blocchi. Provare anche il formato 100×150 cm.
- In seguito aggiungere Mantieni tutto con riempimento locale o generativo prima dell'ingrandimento. Evidenziare le zone mancanti, inviare al servizio esterno solo su comando, proporre un risultato e Riprova. Preservare i pixel originali fuori dalla maschera. Rimandare il pennello di ritocco.

## File e ristampe

Ingressi previsti JPEG, PNG, TIFF, WebP, HEIC, AVIF e PSD con composito. Verificare i decoder nei pacchetti per entrambi i sistemi. Valutare PDF separatamente.

TIFF ZIP a 8 bit per canale, senza alfa, RGB o grigio reale a un canale. Lasciare la conversione CMYK a CADlink. Riaprire il TIFF e verificare dimensioni, risoluzione in pollici, compressione, numero di canali, interpretazione fotometrica e profilo ICC. Confrontare una stampa monocromatica con il riferimento Photoshop sulla stessa tela.

L’operatore sceglie nelle impostazioni la cartella di archivio, locale o di rete (NAS), indipendente dalla hot folder di CADlink. A ogni esportazione salvare automaticamente nella stessa cartella di lavoro sia il TIFF verificato sia il progetto autonomo `.qone` con originale, istruzioni versionate e generazioni accettate. Conservare le revisioni senza sovrascrivere.

Flusso proposto per CADlink. Copiare in hot folder solo il TIFF completo su comando esplicito. Se la copia fallisce conservare il lavoro e permettere un nuovo invio. Per una ristampa identica riutilizzare il TIFF archiviato.

## Architettura proposta

Motore Python indipendente da Qt, riutilizzabile da CopyaGo. Valutare PySide6/QML e libvips con LittleCMS tramite una prova di esportazione sui due sistemi. Verificare le licenze prima della distribuzione. Dopo la validazione della stampa aggiungere vista 3D e avviso volti. Ambientazione su parete e quadri modulari hanno priorità bassa. Nessuna coda o esportazione multiformato nella prima versione.

## Riscontro sui file esistenti

I due TIFF campione hanno profilo incorporato sRGB IEC61966-2.1, tre canali RGB da 8 bit, nessun alfa e compressione LZW con predittore orizzontale. Solo uno riporta 300 PPI. Usare sRGB come proposta iniziale per l'uscita RGB, mantenendo ZIP e 300 PPI come richiesto. Resta da identificare il profilo di grigio su un campione monocanale già stampato con successo.
