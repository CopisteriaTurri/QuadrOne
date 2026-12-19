# Q24 · Carico massimo sintetico

Riprodurre su Linux, in processi nuovi, dopo `uv sync --locked --group q03`:

```sh
uv run --locked python scripts/q24_probe.py --mode RGB
uv run --locked python scripts/q24_probe.py --mode BN
```

Il foglio 1080×1580 mm a 300 PPI misura 12756×18661 pixel. La sorgente
RGB deterministica ha la stessa estensione del foglio, senza rotazione,
trasformazione 1:1, fronte 1000×1500 mm, abbondanza 30 mm e margine 10 mm.
Il renderer applicativo compone il foglio e i crocini; BN converte poi tramite
LittleCMS e il profilo grigio provvisorio. La scrittura applicativa comprende
Deflate, fsync, validazione completa del temporaneo e pubblicazione atomica.
Il tempo totale include generazione sintetica, rendering, conversione,
validazione e pulizia. La sorgente viene chiusa appena il composito è pronto.

Misure Linux x86_64, Python 3.13.5, Pillow 11.3.0, 19 dicembre 2026:

| Uscita | Preparazione s | Scrittura e validazione s | Totale s | Picco RSS MiB | TIFF e temporaneo byte |
|---|---:|---:|---:|---:|---:|
| RGB | 1,603 | 3,291 | 4,922 | 2768,17 | 13174082 |
| BN | 6,480 | 1,189 | 7,682 | 2768,01 | 4473562 |

Entrambi i comandi terminano con codice 0, senza temporanei residui. La
misura del temporaneo è campionata ogni 10 ms; in queste prove raggiunge la
dimensione finale. I file sono eliminati dopo la misura. Il picco RSS Linux
è il massimo dell'intera vita del processo; il campo separato relativo ai
figli può ereditare il massimo del padre durante fork e non misura da solo
la memoria effettiva del validatore. Non sommare questi massimi come se
fossero simultanei. Il temporaneo è sullo stesso filesystem della destinazione;
in questa sessione è tmpfs e i suoi byte consumano anche memoria del cgroup.

Il limite cgroup effettivo è **8589934592 byte (8 GiB)**, non 16 GB.
Prima della prova erano occupati circa 5,13 GiB, prevalentemente cache file.
L'esito dimostra il completamento in questo ambiente limitato; restano da
verificare hardware fisico 16 GB e Windows. Entrambi i tempi sono inferiori
all'obiettivo indicativo di 120 secondi, ma il motivo ripetitivo è molto
comprimibile e il percorso 1:1 usa la copia per righe verificata contro il
ricampionamento generale. Non dimostra lo stesso risultato con fotografie,
rotazioni, riduzioni, specchio, sorgenti grandi aggiuntive, disco lento,
pressione RAM diversa o pipeline interattiva. Il rendering generale resta
un percorso Python di riferimento e può richiedere molto più tempo.

La prima prova ha scoperto il limite anti decompression bomb di Pillow:
la rilettura di 238 milioni di pixel era rifiutata. Per i file grandi la
validazione ora usa un processo isolato con limite esplicito, vincolato
alle dimensioni attese e al massimo Q24, senza cambiare la soglia globale
del processo applicativo. Restano necessari i collaudi CADlink, NAS e fisici
previsti da docs/colore.md; nessuna stampa o consegna è eseguita dalla prova.

Il benchmark calcola il raster dagli estremi del foglio con `mm_to_px`,
come il renderer, e rifiuta l'area oltre il massimo Q24 prima di allocare
la sorgente. Se il file cgroup non è leggibile, il JSON conserva tutte le
misure e indica `indisponibile`. Il validatore isolato usa Python `-I`,
escludendo la directory corrente e `PYTHONPATH` dalla risoluzione dei moduli.

Dopo le correzioni di review, ripetizione completa: RGB 5,024 s e
2766,86 MiB; BN 7,715 s e 2768,74 MiB. Entrambi exit 0, stesse dimensioni
TIFF e temporanei della tabella, cgroup sempre 8 GiB.

## Riduzione del picco (#94)

Il percorso predefinito della probe ora usa `render_blocks` e `write_blocks`.
Per il riferimento precedente aggiungere `--reference`; il confronto usa la
stessa sorgente deterministica e lo stesso ambiente, con processi nuovi.
Comandi per ciascun valore `RGB` e `BN`:

```sh
uv run --locked python scripts/q24_probe.py --mode RGB --mm 480 680 --reference
uv run --locked python scripts/q24_probe.py --mode RGB --mm 480 680
uv run --locked python scripts/q24_probe.py --mode RGB --mm 1080 1580 --reference
uv run --locked python scripts/q24_probe.py --mode RGB --mm 1080 1580
```

Il fronte è rispettivamente 400×600 e 1000×1500 mm: entrambi includono
80 mm aggiuntivi per il foglio. Il blocco è largo quanto il foglio e alto
256 righe (ultimo parziale). Sul massimo RGB il buffer pixel compatto è
circa 9,34 MiB; Pillow usa internamente quattro byte per pixel RGB. Restano
la sorgente completa, blocco RGB, eventuale blocco ICC L, buffer compressi,
cache degli allocatori e metadati. Nessun validatore separato nel nuovo
percorso. Il TIFF usa strisce più alte di quelle Pillow: dimensioni compresse
diverse non implicano differenze nei pixel.

I test confrontano tutti i pixel e ICC con il renderer di riferimento in RGB
e BN, comprendendo dettaglio sintetico, giunzioni, ultimo blocco parziale,
rotazioni 17° e 90° e crocini. Verificano inoltre errori del produttore,
corruzione Deflate, cancellazione e conservazione della destinazione.
Il rendering generale conserva il costo Python per pixel: queste misure
1:1 non garantiscono 120 secondi con rotazioni o riduzioni. Windows e
hardware fisico 16 GB rimangono da misurare; nessuna stampa o consegna reale.

Misure ripetute 19 dicembre 2026, Linux x86_64, Python 3.13.5 e Pillow
13.0.0, cgroup 8 GiB. Campionamento ogni 10 ms dei RSS simultanei del processo
e di tutti i discendenti tramite `/proc`; massimi dell'albero riportati sotto,
non somme di massimi indipendenti. Temporaneo sul filesystem della destinazione;
spazio campionato massimo coincide con TIFF finale, nessun residuo, tutti exit 0.

| Foglio mm | Modalità | RSS prima/dopo MiB | Totale prima/dopo s | Temporaneo prima/dopo byte |
|---|---|---:|---:|---:|
| 480×680 | RGB | 543,09 / 214,69 | 1,018 / 0,992 | 2214608 / 990659 |
| 480×680 | BN | 542,96 / 212,39 | 1,475 / 1,648 | 729686 / 303060 |
| 1080×1580 | RGB | 2770,26 / 988,97 | 4,870 / 4,619 | 13174082 / 4962008 |
| 1080×1580 | BN | 2770,16 / 971,17 | 7,535 / 7,658 | 4473562 / 1774126 |

Riduzione sul massimo: 64,3% RGB e 64,9% BN. Il lavoro ordinario sintetico
rimane ampiamente sotto 120 secondi. Il limite del campionamento è 10 ms;
allocazioni transitorie più brevi potrebbero sfuggire. Il massimo RSS del
processo principale è anche registrato da `resource` e concorda con quello
dell'albero. La prova non include consumo di memoria del filesystem tmpfs nel
RSS dei processi: non è una misura del picco globale del cgroup.

L'API `export.blocks.export_sheet` coordina rendering, ICC grigio, codifica e
validazione, senza dover replicare la logica della probe. Progress e cancelled
sono inoltrati al renderer; cancelled viene controllato anche nel writer.

Il campionatore riproducibile Linux `scripts/q24_measure.py` esegue entrambe
le modalità e i due formati in processi nuovi. Usare
`uv run --locked python scripts/q24_measure.py --reference` e poi
`uv run --locked python scripts/q24_measure.py`, da un ambiente con `/proc`
leggibile per i processi figli. La sandbox che nasconde `/proc` restituisce
zero e rende la misura RSS dell'albero inutilizzabile.

La review ha aggiunto l'allineamento TIFF su parola dell'IFD e di ogni valore
esterno: rispetto alle dimensioni misurate sopra il file può contenere un byte
di padding prima dell'IFD (e padding fra valori esterni di lunghezza dispari).
I pixel e la compressione delle strisce restano identici.

La probe separa `seconds_generate_synthetic` da
`seconds_render_convert_write_validate_publish`: il secondo intervallo include
rendering e conversione ICC in entrambi i percorsi. Le misure storiche sopra
restano totali; non sono state ripetute dopo questa correzione.
L’API `export_sheet` espone sempre `ExportCancelled` per l’annullamento,
anche durante il rendering. I generatori chiudono esplicitamente i buffer
quando avanzano o vengono chiusi. Un errore di finalizzazione impedisce
la pubblicazione e non maschera un errore precedente di produzione.
