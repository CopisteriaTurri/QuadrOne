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

## API Q12

`quadrone.core.transform.fill(Source, front, rotation_deg=0, reserve_mm=3,
zoom=1, offset_x_mm=0, offset_y_mm=0)` calcola la scala minima sui quattro
vertici del fronte esteso. Lo zoom relativo deve essere almeno 1. Gli offset
in mm negli assi foglio spostano il centro della foto e vengono limitati negli
assi ruotati della sorgente per mantenere la copertura. La riserva è simmetrica.
`to_sheet` e `to_source` applicano trasformazione e inversa senza rasterizzare;
le coordinate sorgente sono continue fra 0 e dimensione, con centri a n+0,5.
La rotazione positiva è oraria nel sistema con y verso il basso. Lo zoom della
vista resta esterno. Questa API non campiona immagini né genera bordi.

## API Q13

`quadrone.core.quality.quality(Transform)` restituisce `Quality` immutabile:
`effective_ppi = 25,4/s` e `enlargement = 300s/25,4`, dove s è la scala
fisica in mm per pixel della sorgente già orientata. Un fattore inferiore a
1 indica riduzione. Traslazione e rotazione a scala invariata non cambiano
la qualità. Raddoppiare lo zoom della foto dimezza i PPI; lo zoom della vista
e i metadati DPI non entrano nell'API. Per 1024² su 400×600 mm con Riempi
senza riserva si ottengono 43,35 PPI e 6,92×. Non si valuta qui la qualità
percettiva né l'effetto di interpolazione o generazione AI.

## API Q14

`quadrone.imaging.borders.original_coordinates` recupera coordinate sorgente
valide anche oltre il fronte, oppure restituisce `None` per le lacune.
`border_coordinates` riflette separatamente gli assi del foglio oltre il
fronte esteso di `reserve_mm` (3 mm predefiniti, ammesso zero), poi applica
l'inversa della trasformazione. Il chiamante deve garantire la copertura del
rettangolo esteso tramite `fill`. La riflessione è periodica anche per bordi
più larghi del fronte e combina entrambi gli assi agli angoli. Le coordinate
sono continue: filtro, composizione automatica e scelta per lato restano Q16.
I test usano centri di caselle numerate sintetiche e recupero su due lati;
non costituiscono una verifica del renderer né della stampa fisica.

## API Q15

`quadrone.imaging.edges.extend_edges(front, padding, *, tints=None)` estende un
fronte Pillow già campionato RGB o L a 8 bit. `padding` contiene pixel interi
non negativi nell'ordine sinistra, alto, destra, basso. Ripete il pixel valido
più vicino; ogni riga laterale conserva il proprio colore. Le tinte opzionali
usano chiavi `left`, `top`, `right`, `bottom` e valori nei canali del fronte,
senza conversioni ICC. Alto e basso possiedono gli angoli; in assenza di tinta
ripetono la riga già estesa lateralmente. Il fronte resta identico e indipendente, inclusi i metadati annidati copiati.
I test confrontano ogni pixel di gradienti sintetici e le quattro tinte.
Composizione automatica, trasformazione e rendering a blocchi restano a Q16
e alle issue successive; questa API lavora in memoria sul raster del fronte.

## API Q16

`quadrone.imaging.composition.compose_coordinates` sceglie per ogni punto le
coordinate originali valide in automatico, altrimenti quelle riflesse con la
riserva Q14. Gli override `Border` permettono specchio, estensione del punto
più vicino al fronte e tinta solida. Alto e basso possiedono gli angoli, anche
quando il lato orizzontale usa un'altra modalità; i lati opposti e il fronte
restano indipendenti. La sorgente deve coprire il fronte esteso della riserva;
un supporto non valido solleva `ValueError`. Le tinte sono interi L o terne
RGB, senza conversione ICC; il chiamante verifica i canali dell'immagine.

Con rotazione il confine di validità dell'originale può cambiare per riga:
la scelta è puntuale e passa allo specchio appena l'originale manca. La giunzione
può presentare un salto, poiché lo specchio usa la riserva fissa e non il
confine variabile della sorgente. Nessuna sfumatura è applicata. Le coordinate
sono continue e non rappresentano ancora un renderer, un filtro Lanczos o una
verifica di stampa; queste integrazioni restano alle issue successive.

L'estensione calcola l'inversa senza perdita di precisione nelle operazioni
aritmetiche sui coefficienti della trasformazione e verifica il dominio
sorgente prima dell'arrotondamento finale. Se un valore interno arrotonda al
limite superiore, viene riportato al float interno più vicino; una lacuna
reale resta un errore. I coefficienti trigonometrici sono floating point, con valori esatti per
rotazioni cardinali. Sul bordo escluso si usa il limite dal fronte interno. Il calcolo puntuale esatto ha un costo da valutare
nell'integrazione con il renderer a blocchi.

## API Q17

`quadrone.imaging.marks.segments(geometry, distance_mm=10)` restituisce otto
segmenti in mm con estremi sulle rette del fronte, dal foglio alla distanza
indicata. `draw_marks` disegna su una copia del foglio Pillow RGB o L a 300 PPI,
con terminazioni piatte e copertura frazionaria dei pixel per lo spessore in
punti (0,5 pt predefiniti). I colori sono nero, bianco, tinta nei canali del
foglio o automatico: quest'ultimo sceglie nero o bianco in base alla luminanza
media lungo ogni segmento, incluso il margine. Non garantisce contrasto locale
su sfondi misti. Il foglio deve avere dimensioni raster coerenti con la
geometria; il disegno opera in memoria e non è ancora integrato nel renderer a
blocchi. [Confronto sintetico](q17/confronto.png): prima a sinistra, dopo a
destra. Restano da verificare stampa fisica, piegatura e gestione ICC.

## API Q18

`quadrone.imaging.resample.resample` campiona una regione raster semiaperta in
coordinate globali, usando l'inversa Q12 al centro di ogni pixel. Il filtro
Lanczos-3 separabile sugli assi sorgente amplia il supporto in riduzione,
normalizza i pesi ed estende la sorgente ai bordi ripetendo il pixel estremo.
Ogni pixel è calcolato direttamente dalla sorgente, senza raster intermedi.
I test confrontano linee sottili ruotate in un render unico e a blocchi con
scarto massimo zero, e verificano identità, riduzione e ingrandimento.
È un riferimento Python in memoria: prestazioni e consumo con immagini grandi,
integrazione con bordi, gestione ICC e stampa restano da verificare. Il filtro
separabile allineato alla sorgente è una approssimazione per rotazioni in
riduzione, non un filtro isotropo esatto.
[Confronto sintetico](q18/confronto.png): render unico, blocchi e differenza
amplificati per mostrare i singoli pixel; il pannello differenza è nero.

## API Q19

`quadrone.imaging.render.render` compone un foglio Pillow RGB o L a 300 PPI:
usa la trasformazione e Lanczos per fronte e bordi, lascia bianco il margine e
applica i crocini neri opzionali. Accetta le impostazioni dei lati Q16 e la
riserva; la sorgente deve coprire il supporto richiesto. Il callback `progress`
riceve righe completate e totali; `cancelled` viene interrogato tra le righe
e prima dei crocini e provoca `RenderCancelled`. Il chiamante conserva la
proprietà della sorgente e deve chiudere il risultato. In caso di errore o
annullamento il foglio temporaneo viene chiuso.

È un riferimento Python interamente in memoria, non ottimizzato per grandi
formati: prestazioni e memoria restano da misurare. Il disegno dei crocini non
è interrompibile durante il suo svolgimento e il progresso misura solo le righe
di composizione. Il profilo ICC viene conservato senza conversione; stampa
fisica e resa cromatica restano da verificare.

Il limite del grafico usa gli estremi raster assoluti di `Rect.raster()`;
[confronto sintetico](q19/confronto.png): sorgente asimmetrica e risultato
ruotato di 90 gradi, ingranditi senza interpolazione per mostrare i pixel.
