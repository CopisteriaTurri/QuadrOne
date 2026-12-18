# 002 · Stack desktop e immagini

**Proposta, da validare con Q04 e prima della distribuzione.** La prova Q03
confronta il caricamento PySide6/QML, libvips tramite pyvips, LittleCMS tramite
Pillow e la lettura indipendente TIFF tramite tifffile. La scelta definitiva del
motore resta subordinata alle misure di memoria e prestazioni di Q04.

## Prova riproducibile

`uv sync --locked --group q03` e `uv run --locked --group q03 python
scripts/q03_probe.py` avviano QML fuori schermo, creano un profilo sRGB e una
trasformazione ICC, producono due TIFF RGB ZIP sintetici e li rileggono con
tifffile confrontando tutti i pixel. Il primo usa libvips; l'alternativa usa
NumPy e scrittura per tasselli con tifffile. I dati sono piccoli e temporanei:
non dimostrano prestazioni, consumo di memoria su immagini grandi, gestione
completa ICC, metadati di stampa, decoder o compatibilità RIP. Q04 e le issue
sul colore e sull'export devono verificare questi aspetti.

Versioni Python bloccate in `uv.lock`: PySide6 Essentials 6.9.3, pyvips 3.0.0,
pyvips-binary 8.18.8, Pillow 11.3.0, NumPy 2.3.3, tifffile 2025.9.20.
Linux locale: Qt 6.9.3, libvips 8.18.8, LittleCMS 2.17; i log CI riportano le
versioni effettive e l'esito separato su Ubuntu e Windows. La prova non è un
collaudo di installer o hardware fisico.

## Licenze e distribuzione

- [Qt for Python](https://doc.qt.io/qtforpython-6.10/) è disponibile sotto
  LGPLv3/GPLv3 o licenza commerciale. Alcuni moduli Qt hanno licenze diverse;
  verificare moduli inclusi, avvisi, sorgenti e possibilità di sostituzione delle
  librerie secondo le licenze applicabili prima di distribuire.
- [pyvips e pacchetto binario](https://libvips.github.io/pyvips/README.html):
  verificare le licenze di libvips e di tutte le librerie native e codec inclusi
  nello specifico artefatto per ciascun sistema, non solo il wrapper Python.
- [Pillow](https://pillow.readthedocs.io/en/stable/about.html) e LittleCMS,
  [NumPy](https://numpy.org/doc/stable/license.html) e
  [tifffile](https://pypi.org/project/tifffile/2025.9.20/) richiedono la
  verifica delle rispettive licenze e delle dipendenze binarie distribuite.

Q74 farà l'inventario degli artefatti effettivi e degli obblighi; questa prova
non costituisce approvazione legale né valida i codec facoltativi. Motore 3D,
modelli e profili restano da verificare separatamente.
