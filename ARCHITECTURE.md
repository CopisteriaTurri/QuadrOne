# Architettura prevista

Il piano descrive il sistema da costruire. Q00 introduce il progetto Python 3.13 nel layout `src/quadrone`, senza dipendenze applicative; `uv.lock` blocca gli strumenti di sviluppo. Q03 e Q04 verificano le scelte native prima di vincolarne la distribuzione.

| Modulo previsto | Responsabilità | Dipendenze consentite |
|---|---|---|
| core | Dati immutabili del lavoro, unità fisiche, trasformazioni, validazione | Libreria standard |
| imaging | Lettura orientata, campionamento, bordi e composizione per regione | core, color, adattatori immagini |
| color | Conversioni ICC e grigio, descrizione dei canali | core, motore ICC |
| export | Rendering a blocchi, TIFF, rilettura e validazione | imaging, color |
| projects | Manifest, asset, revisioni e archivio | core, filesystem |
| ai | Adattatori opzionali per CLI locale e generazione remota | core, processi o rete |
| application | Coordinamento dei lavori, cancellazione e consegna | Moduli precedenti |
| ui | Stato di vista, comandi e anteprime | application, core, Qt |

## Contratti

La ricetta contiene identificativo della sorgente, orientamento normalizzato, trasformazione foto, tela in mm, impostazioni dei lati, regolazioni e uscita. Lo zoom di navigazione e le preferenze di macchina restano esterni. Le operazioni producono nuove revisioni. Un comando di export congela la ricetta e conserva i riferimenti agli asset per tutta la durata del lavoro.

Il renderer riceve ricetta, regione di uscita, scala e segnale di annullamento. Restituisce blocchi con origine, estensione, canali e profilo dichiarati. Coordina i campioni nello spazio globale, espande ogni richiesta per il supporto dei filtri e ritaglia solo il nucleo valido. L'anteprima usa lo stesso percorso a scala ridotta. La GUI scarta i risultati con revisione superata e aggiorna Qt sul thread grafico.

Ordine previsto della pipeline

1. Orientare una sola volta, interpretare il profilo e calcolare la copertura.
2. Completare le zone richieste prima dell'upscale generativo o tradizionale. Conservare separatamente il risultato AI accettato.
3. Campionare originale e bordi secondo la geometria finale. Applicare regolazioni e nitidezza prima dei segni.
4. Comporre margine e crocini, convertire nell'uscita scelta, codificare e validare il TIFF.
5. Archiviare la revisione e consentire la consegna esplicita. Un errore di rete deve indicare se il lavoro è già salvato.

## Persistenza e guasti

Proposta per Q40 e Q42. Un contenitore .qone include manifest JSON versionato, originale e asset accettati con digest. Validare limiti, percorsi e integrità prima dell'estrazione. Preferenze macchina, chiavi e hot folder restano esterne. Riapertura offline senza rigenerazioni.

Preparare una directory temporanea sulla destinazione, verificare entrambi i file e pubblicare una revisione univoca solo quando completa. Verificare in Q45 le garanzie di rinomina sul NAS. Se insufficienti, usare un indicatore di completamento per lo storico. Nella hot folder verificare con il RIP come evitare che il watcher importi copie incomplete. In caso di esito incerto controllare la destinazione prima di riprovare.

## Decisioni e verifiche

Consultare [ADR 001](docs/adr/001-motore.md), [ADR 002](docs/adr/002-stack.md) e [ADR 003](docs/adr/003-archivio.md). Aggiornare con misure riproducibili su entrambi i sistemi. Per ogni nuovo ADR descrivere contesto, stato, scelta, alternative e conseguenze.

## Modello Q02

`quadrone.core` espone dataclass frozen `Source`, `Transform`, `Canvas`,
`Sides`, `PrintOptions` e `Recipe`, senza dipendenze esterne. `Source` identifica
un asset con dimensioni intere dopo EXIF; non apre file. `Transform` conserva
scala mm/pixel, origine sul foglio e angolo orario, senza zoom di navigazione.
I cinque `Preset` producono mm anche in orientamento orizzontale. L'uscita ha
300 PPI fissi. Le dimensioni devono essere finite e positive; spessore e
abbondanza possono essere zero. `Sides.warnings` segnala abbondanza inferiore
allo spessore senza impedire la revisione. Creare nuove ricette con
`dataclasses.replace`. Serializzazione, regolazioni fotografiche, tinta dei
bordi e geometria dei crocini restano alle rispettive issue successive.

## Lettura Q10

`quadrone.imaging.open_image` decodifica JPEG, PNG e TIFF con Pillow, senza Qt.
Restituisce pixel indipendenti dal file, dimensioni memorizzate prima di EXIF,
ICC originale e avvisi. Gli otto orientamenti vengono normalizzati una volta;
non resta il tag Orientation. RGB senza profilo produce un avviso sRGB;
il grigio senza profilo resta non caratterizzato. ICC corrotti o incompatibili,
modalità ambigue, profondità oltre 8 bit e sorgenti multiframe sono rifiutati.
La profondità PNG è verificata nel campo IHDR prima della decodifica; un ICC
presente ma scartato dal decoder come corrotto non è trattato come assente.
Alfa e trasparenza palette sono composti su bianco prima del ricampionamento.
La lettura è completa in memoria: rendering a blocchi e conversioni ICC restano
alle rispettive issue. L'oggetto Pillow restituito è mutabile; il chiamante ne
possiede i pixel. Non viene conservato un handle del file.

## Conversione Q20

`open_image(..., working_srgb=True)` converte tramite LittleCMS verso sRGB
prima di comporre le trasparenze su bianco. L'ICC originale rimane nel campo
`icc_profile` di `OpenedImage`; `image.info["icc_profile"]` descrive invece i
pixel risultanti e va passato esplicitamente al salvataggio Pillow. Il profilo
sRGB di lavoro ha data stabile: il medesimo profilo già associato ai pixel non
viene trasformato una seconda volta. RGB senza ICC è assunto sRGB con avviso;
il grigio senza ICC viene rifiutato perché non caratterizzato. La lettura
predefinita conserva il comportamento Q10. `quadrone.color.to_srgb` offre la
stessa conversione per immagini Pillow RGB/RGBA/L/LA a 8 bit; conserva alfa
e normalizza la trasparenza tRNS di RGB e grigio in un canale alfa; non
compone e richiede un ICC compatibile con i canali quando presente.

## Conversione Q21

`quadrone.color.to_gray` converte un composito opaco sRGB, crocini inclusi,
in `L` tramite un profilo ICC grigio configurabile. Il profilo predefinito usa
la curva sRGB ed è provvisorio fino al collaudo CADlink. Il risultato porta il
profilo di destinazione nei metadati Pillow; il salvataggio deve incorporarlo
esplicitamente. La conversione opera interamente in memoria.

## Scrittura Q22

`quadrone.export.write_tiff` pubblica un TIFF Deflate RGB o monocanale a
300 PPI, con ICC compatibile, tramite file temporaneo nella stessa directory.
La codifica richiede un'immagine Pillow già interamente in memoria; il segnale
di annullamento è verificato prima e dopo la codifica. Q23 valida il file
prima della consegna; le garanzie di pubblicazione su NAS restano da verificare.

## Validazione Q23

`quadrone.export.validate_tiff` verifica tag, dimensioni e profilo attesi e
rilegge tutti i pixel prima che `write_tiff` pubblichi il file temporaneo.
La rilettura usa Pillow e richiede memoria per l'intera immagine.

## Carico Q24

La prova riproducibile `scripts/q24_probe.py` attraversa il renderer Q19,
la conversione ICC BN quando richiesta e `write_tiff`, inclusa la rilettura
prima della pubblicazione e la rimozione dei temporanei. Il caso sintetico
usa campionamento 1:1 senza rotazione e crocini attivi. Per questo caso il
renderer copia i pixel allineati per righe; trasformazioni e bordi diversi
mantengono il percorso generale. Misure e confini sono in
[Q24](docs/q24-carico.md).

## Esportazione a strisce Q24

`imaging.render_blocks` usa il renderer di riferimento con intervalli di righe
in coordinate globali: Lanczos, rotazioni e bordi conservano gli stessi campioni.
Ogni striscia di massimo 256 righe è posseduta dal generatore e viene chiusa
quando il consumer avanza. I crocini neri vengono applicati sul blocco posseduto,
senza copiare l'intero foglio. `render` resta disponibile per anteprima e
confronto in memoria; `draw_marks` conserva il contratto pubblico su copia.

`export.blocks.write_blocks` consuma strisce ordinate RGB o L già profilate.
La conversione `color.to_gray` si applica prima della consegna di ciascun blocco.
Il writer produce TIFF classico little endian, Deflate per striscia, 8 bit,
300 PPI e ICC incorporato, senza alfa. Non supporta BigTIFF né pagine multiple:
il massimo ammesso resta il foglio Q24. Una rilettura verifica tutti i tag
richiesti e decomprime integralmente ogni striscia entro un buffer limitato,
prima di `os.replace` sullo stesso filesystem. Errori e annullamento eliminano
il temporaneo senza modificare una destinazione esistente. L'annullamento si
controlla anche tra le strisce della rilettura; il renderer mantiene avanzamento
per riga. La sorgente Pillow resta decodificata integralmente in memoria.

## Finestra Q30

`quadrone.ui` carica Qt solo all'avvio esplicito tramite `python -m quadrone.ui`.
La shell riceve `Recipe | None` con `Window.set_document`, senza I/O. Q31 collega dialogo e drop al lettore Q10: decodifica sRGB e
anteprima vengono preparate prima di sostituire il documento. Lo stato
vuoto è esplicito; le azioni future sono disabilitate. Le viste schematiche e la
navigazione non modificano la ricetta. Prove e limiti in `docs/q30-desktop.md`.

## Bordi Q36

`Recipe.borders` contiene `BorderSettings` immutabile: modalità globale, tinta
RGB sRGB, riserva in mm e override per lato. La UI risolve le modalità effettive
prima di invocare `compose_coordinates`; la preview ridotta conserva lo stesso
spazio foglio del compositore. I campi modalità storici di `Sides` restano
compatibili per i chiamanti esistenti. Il collegamento dell'export GUI resta
alle issue successive.

## Crocini Q37

`Recipe.marks` contiene `MarksSettings` immutabile: modo colore (automatico,
nero, bianco, personalizzato), tinta RGB, distanza in mm e spessore in punti.
L'attivazione è `PrintOptions.marks`, unica fonte per on/off: disattivare e
riattivare conserva i valori di `MarksSettings`. La UI mostra i valori
iniziali (10 mm, 0,5 pt, automatico) e segnala la geometria incompatibile
quando la distanza supera il margine disponibile. L'anteprima disegna i
segmenti Q17 con terminazioni piatte, spessore fisico con minimo di 1,5 px
visibile e, in automatico, nero o bianco per segmento in base al contrasto
medio dello sfondo simulato (area grafica composta, margine bianco).
`scripts/q37_qa.py` guida i controlli reali con foto sintetica; prove e limiti
in `docs/q30-desktop.md`.
