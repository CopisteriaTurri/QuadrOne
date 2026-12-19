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
