# Colore e collaudo di stampa

## Ingresso

Rispettare il profilo incorporato. Assumere sRGB per RGB senza profilo e informare l'operatore. Segnalare profili corrotti o modalità ambigue evitando conversioni silenziose. Come proposta iniziale, comporre le trasparenze su bianco evitando aloni nei bordi ricampionati. Testare gradienti, primari, trasparenze e orientamento.

## Contratto TIFF

| Campo | Valore atteso |
|---|---|
| Compression | ZIP/Deflate senza perdita |
| XResolution, YResolution, ResolutionUnit | 300, 300, pollici |
| ImageWidth, ImageLength | Estremi del foglio secondo geometria.md |
| BitsPerSample | 8 per campione |
| RGB | SamplesPerPixel 3, PhotometricInterpretation RGB, ICC sRGB IEC61966-2.1 proposto |
| BN | SamplesPerPixel 1, PhotometricInterpretation BlackIsZero, ICC grigio da validare |
| ExtraSamples | Assenti |

Decodificare il risultato con lettore indipendente, controllare tag, profilo coerente con i canali, righe finali e campioni noti. Un'immagine RGB a canali uguali fallisce il controllo BN. Tenere il file fuori dalla hot folder fino al completamento. CADlink gestisce la separazione CMYK.

## Protocollo CADlink

1. Recuperare un riferimento monocanale già stampato con successo oppure esportare da Photoshop una mira sintetica con le impostazioni abituali. Annotare localmente profilo, curva, tag e versione. I due esempi esaminati finora sono RGB.
2. Preparare la stessa rampa 0–255 con campiture neutre, ombre, alte luci e linee fini. Produrre il TIFF QuadrOne e il riferimento alla stessa scala. Confrontare anche il caso RGB.
3. Stampare su autorizzazione, sulla stessa tela con identiche impostazioni RIP, modalità supporto e scala 100%. Registrare condizioni di osservazione, eventuali dominanti e differenze rispetto al riferimento.
4. Misurare separazione dei segni, continuità dei bordi e visibilità dopo la piega. Annotare scostamenti in mm, esito e correzioni. Se la stampa è indisponibile lasciare aperta la verifica fisica. Pubblicare solo risultati anonimi.

## Conversione Q20

La conversione esplicita a sRGB usa LittleCMS con intento percettivo predefinito
Pillow e conserva il profilo sRGB nei metadati dell'immagine. Per salvare con
Pillow occorre passare `icc_profile=image.info["icc_profile"]` a `save`.
La lettura con `working_srgb=True` applica la conversione prima della
composizione su bianco; i pixel con ICC mancante sono assunti sRGB solo per
RGB. Un grigio non caratterizzato richiede un profilo. Le immagini sono
elaborate interamente in memoria; il rendering a blocchi e la scrittura TIFF
finale restano alle rispettive issue. I test sintetici non sostituiscono la
verifica visiva o la stampa fisica secondo il protocollo CADlink.

## Conversione Q21

`quadrone.color.to_gray` converte il composito RGB opaco nello spazio di lavoro
sRGB dopo la composizione dei crocini, usando LittleCMS e producendo pixel a
8 bit in modalità `L`. Il profilo ICC di destinazione è configurabile; quello
predefinito è un profilo grigio provvisorio con curva tonale sRGB, generato dal
profilo sRGB di lavoro. Non proviene da un campione di produzione e non è
validato su CADlink. Il risultato conserva i byte ICC nei metadati Pillow;
per salvarli occorre passarli esplicitamente a `save`. La conversione opera in
memoria; scrittura TIFF e validazione di produzione sono demandate a Q22 e Q23.
Restano necessarie la prova fisica e il confronto Photoshop secondo il
protocollo CADlink; le mire sintetiche non li sostituiscono.

## Scrittura Q22

`quadrone.export.write_tiff` accetta immagini Pillow RGB o L a 8 bit con
profilo ICC compatibile, scrive TIFF Deflate a 300 PPI in un file temporaneo
nella directory di destinazione e lo pubblica con `os.replace` solo dopo la
chiusura. Errori e annullamento prima della pubblicazione eliminano il file
temporaneo; un file preesistente resta integro. La codifica Pillow opera sul
composito già in memoria e non è interrompibile durante `save`; l'annullamento
è controllato prima e dopo la codifica. Le garanzie di rinomina su NAS e la
validazione prima della consegna restano da verificare in Q45 e Q23. Il
profilo grigio predefinito resta provvisorio e richiede prova CADlink fisica.
Il controllo indipendente con tifffile richiede `uv run --locked --group q03
pytest tests/test_export.py`.

## Validazione Q23

Prima della pubblicazione `write_tiff` riapre il file temporaneo, controlla
formato, dimensioni, canali, tag, risoluzione e profilo atteso e decodifica
l'intera immagine. Un errore solleva `TiffValidationError` e conserva il file
preesistente. La rilettura usa Pillow e richiede memoria per l'immagine completa;
il confronto indipendente con tifffile è svolto nei test sintetici. Il collaudo
fisico CADlink e le garanzie su NAS restano aperti.
