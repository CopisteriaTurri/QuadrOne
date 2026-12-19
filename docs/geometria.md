# Geometria e campionamento

Usare mm, origine in alto a sinistra del foglio, x verso destra e y verso il basso. W e H indicano il fronte, t lo spessore, b l'abbondanza totale, e l'estensione esterna dei segni, d la distanza dal fronte. Valori iniziali t=20, b=30, e=10, d=10. Il risvolto misura b−t. Segnalare b<t. Richiedere dimensioni positive, distanze non negative e d<b+e per segni attivi.

## Rettangoli e segmenti

- Il foglio ha dimensioni W+2(b+e) e H+2(b+e). Il fronte ha estremi x₀=b+e, x₁=x₀+W e analogamente y₀, y₁.
- Espandere il fronte di t per i fianchi e di b per la grafica. La sicurezza si ottiene riducendo il fronte di 10 mm per lato. Se non resta spazio segnalare la guida incompatibile.
- Sulle rette x₀ e x₁ tracciare gli intervalli verticali [0, y₀−d] e [y₁+d, altezza foglio]. Sulle rette y₀ e y₁ usare [0, x₀−d] e [x₁+d, larghezza foglio]. Usare terminazioni piatte. Il tratto da 0,5 pt misura 0,5×300/72 pixel.
- Esempio 400×600 mm. Segni verticali a x=40 e 440, da y=0 a 30 e da 650 a 680. Orizzontali a y=40 e 640, da x=0 a 30 e da 450 a 480. Verificare che ogni segno sia nascosto dalla piega.

## Raster

Per coordinate fisiche non negative arrotondare con floor(mm×300/25,4 + 0,5). Calcolare ogni estremo assoluto una volta e usare intervalli semiaperti. Le larghezze sono differenze di estremi. Uno scarto di un pixel tra margini opposti è possibile. Campionare al centro del pixel. Il foglio dell'esempio misura 5669×8031 px.

## Trasformazione

Sia s la scala uniforme in mm per pixel originale dopo EXIF. PPI effettivi = 25,4/s. Fattore di ingrandimento = 300s/25,4. Senza rotazione, per sorgente w×h e riserva r simmetrica, la scala minima di Riempi è max((W+2r)/w, (H+2r)/h). Con rotazione trasformare inversamente i quattro vertici del rettangolo esteso e vincolare scala e traslazione alla copertura. Mantenere separato lo zoom della vista.

In modalità specchio riflettere oltre la linea a r=3 mm dal fronte. In automatico proseguire finché esiste sorgente valida. Specificare in Q16 il comportamento di giunzione quando cambia il supporto per riga. Verificare le combinazioni ai quattro angoli su griglia numerata. In Mantieni tutto usare la scala che contiene la foto e calcolare la maschera delle lacune.

## API Q11

`quadrone.core.geometry.geometry(Canvas, Sides, margin_mm=10)` restituisce
rettangoli immutabili in mm per foglio, fronte, fianchi, grafica e sicurezza.
`Rect.raster()` arrotonda gli estremi assoluti a 300 PPI e ricava le dimensioni
per differenza. Una sicurezza senza area viene omessa (`None`) con avviso.
Abbondanza insufficiente resta un avviso: i fianchi possono uscire dal foglio;
per tali coordinate negative si estende la stessa regola `floor(v + 0,5)`.
L'API non disegna crocini e non esegue stampa o campionamento.
