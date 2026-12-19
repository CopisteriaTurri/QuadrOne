# Q04 · Prova streaming sintetica

Su Linux x86_64, CPU Intel Core i5-9600KF (6 core), ambiente con 8 GiB
RAM, Python 3.13.5 e libvips 8.18.8, due processi separati hanno prodotto:

| Formato mm | Pixel a 300 PPI | Export secondi | Picco RSS MiB |
|---|---|---|---|
| 400×600 | 4724×7087 | 0,375 | 36,64 |
| 1000×1500 | 11811×17717 | 2,302 | 40,87 |

Riproduzione su Linux, dopo `uv sync --locked --group q03`:

```sh
VIPS_CONCURRENCY=2 uv run --locked --group q03 python scripts/q04_probe.py --mm 400 600
VIPS_CONCURRENCY=2 uv run --locked --group q03 python scripts/q04_probe.py --mm 1000 1500
```

Il grafo libvips genera un gradiente diagonale RGB 8 bit in coordinate globali,
scrive TIFF ZIP a tasselli 256×256 (cache libvips 32 MiB), poi rilegge e
confronta tutti i pixel con il riferimento analitico. Scarto massimo zero
su entrambi i formati: include giunzioni interne, angoli e tasselli parziali.
Non viene costruito un array completo Python. La durata va immediatamente
da prima a dopo `tiffsave`: include la
valutazione lazy del gradiente e la scrittura TIFF ZIP, esclude costruzione
del grafo, creazione della directory temporanea e rilettura. Il
picco RSS del processo comprende anche la verifica.

`resource.ru_maxrss` è espresso in KiB su Linux; eseguire ogni misura in un
processo nuovo. Il disco temporaneo e il carico della macchina influenzano i tempi.

Questi formati indicano il raster del solo fronte, senza margini o fianchi.
La prova misura il percorso streaming nativo, non ancora il renderer applicativo:
nessun Lanczos, rotazione, sorgente fotografica, ICC o confronto preview.
Il gradiente si comprime molto bene. La cache configurata non è un limite RSS.
Restano Windows (lo script usa resource Linux), hardware 16 GiB, contenuti meno
comprimibili e pipeline completa Q24. Non sono coinvolti GPU, Qt o stampanti.
La crescita contenuta osservata sostiene la prosecuzione con libvips, senza
costituire una garanzia per il carico di produzione.
