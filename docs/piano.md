# Piano di implementazione

Il primo lavoro è Q00. Procedere in ordine di tabella saltando le attività non disponibili. Le dipendenze sono prerequisiti diretti indicati nel corpo delle issue. Controllare su GitHub lo stato corrente e le PR aperte. Le label di stato si aggiornano manualmente secondo [AGENTS.md](../AGENTS.md).

Dopo Q00 si possono avviare CI, modello e verifica dello stack in sessioni distinte. La GUI può avanzare mentre si collauda la stampa. Q312 prepara i pacchetti di prova. Per dichiarare v0.1 stampabile serve anche Q25. Q45 verifica il flusso di produzione v0.2. Q75 conclude v1.0.

## [M0 · Fondamenta tecniche](https://github.com/CopisteriaTurri/QuadrOne/milestone/1)

| Codice | Issue | Richiede |
|---|---|---|
| Q00 | [#1 Inizializzare il progetto Python](https://github.com/CopisteriaTurri/QuadrOne/issues/1) | — |
| Q01 | [#2 Eseguire la CI sui due sistemi](https://github.com/CopisteriaTurri/QuadrOne/issues/2) | Q00 |
| Q02 | [#3 Definire il modello di lavoro](https://github.com/CopisteriaTurri/QuadrOne/issues/3) | Q00 |
| Q03 | [#4 Verificare dipendenze native e licenze](https://github.com/CopisteriaTurri/QuadrOne/issues/4) | Q00 |
| Q04 | [#5 Misurare la pipeline a blocchi](https://github.com/CopisteriaTurri/QuadrOne/issues/5) | Q03 |
| Q05 | [#6 Prototipare il tema scuro e la navigazione](https://github.com/CopisteriaTurri/QuadrOne/issues/6) | Q03 |

## [M1 · Motore di elaborazione](https://github.com/CopisteriaTurri/QuadrOne/milestone/2)

| Codice | Issue | Richiede |
|---|---|---|
| Q10 | [#7 Aprire immagini e normalizzare EXIF](https://github.com/CopisteriaTurri/QuadrOne/issues/7) | Q02, Q03 |
| Q11 | [#8 Calcolare la geometria della tela](https://github.com/CopisteriaTurri/QuadrOne/issues/8) | Q02 |
| Q12 | [#9 Implementare ritaglio, zoom e rotazione](https://github.com/CopisteriaTurri/QuadrOne/issues/9) | Q11 |
| Q13 | [#10 Calcolare i PPI effettivi](https://github.com/CopisteriaTurri/QuadrOne/issues/10) | Q12 |
| Q14 | [#11 Recuperare l’originale e riflettere i bordi](https://github.com/CopisteriaTurri/QuadrOne/issues/11) | Q10, Q12 |
| Q15 | [#12 Estendere pixel e applicare tinte](https://github.com/CopisteriaTurri/QuadrOne/issues/12) | Q10, Q12 |
| Q16 | [#13 Comporre bordi automatici e per lato](https://github.com/CopisteriaTurri/QuadrOne/issues/13) | Q14, Q15 |
| Q17 | [#14 Disegnare i crocini alla scala finale](https://github.com/CopisteriaTurri/QuadrOne/issues/14) | Q11, Q10 |
| Q18 | [#15 Ricampionare con Lanczos](https://github.com/CopisteriaTurri/QuadrOne/issues/15) | Q04, Q10, Q12 |
| Q19 | [#16 Integrare il rendering completo senza Qt](https://github.com/CopisteriaTurri/QuadrOne/issues/16) | Q16, Q17, Q18 |

## [M2 · Colore ed esportazione](https://github.com/CopisteriaTurri/QuadrOne/milestone/3)

| Codice | Issue | Richiede |
|---|---|---|
| Q20 | [#17 Gestire profili ICC e conversione sRGB](https://github.com/CopisteriaTurri/QuadrOne/issues/17) | Q10, Q03 |
| Q21 | [#18 Produrre grigio monocanale](https://github.com/CopisteriaTurri/QuadrOne/issues/18) | Q20 |
| Q22 | [#19 Scrivere TIFF ZIP a 300 PPI](https://github.com/CopisteriaTurri/QuadrOne/issues/19) | Q19, Q21 |
| Q23 | [#20 Validare il TIFF prima della consegna](https://github.com/CopisteriaTurri/QuadrOne/issues/20) | Q22 |
| Q24 | [#21 Validare il carico massimo su 16 GB](https://github.com/CopisteriaTurri/QuadrOne/issues/21) | Q23 |
| Q25 | [#22 Confrontare CADlink e riferimento Photoshop](https://github.com/CopisteriaTurri/QuadrOne/issues/22) | Q23 |

## [M3 · Applicazione desktop](https://github.com/CopisteriaTurri/QuadrOne/milestone/4)

| Codice | Issue | Richiede |
|---|---|---|
| Q30 | [#23 Costruire la finestra principale](https://github.com/CopisteriaTurri/QuadrOne/issues/23) | Q05, Q02 |
| Q31 | [#24 Collegare apertura e trascinamento](https://github.com/CopisteriaTurri/QuadrOne/issues/24) | Q30, Q10 |
| Q32 | [#25 Navigare nel canvas interattivo](https://github.com/CopisteriaTurri/QuadrOne/issues/25) | Q31 |
| Q33 | [#26 Selezionare formato e orientamento](https://github.com/CopisteriaTurri/QuadrOne/issues/26) | Q30, Q11 |
| Q34 | [#27 Modificare il ritaglio dalla GUI](https://github.com/CopisteriaTurri/QuadrOne/issues/27) | Q32, Q33, Q12 |
| Q35 | [#28 Mostrare guide e qualità effettiva](https://github.com/CopisteriaTurri/QuadrOne/issues/28) | Q34, Q13 |
| Q36 | [#29 Configurare bordi e contagocce](https://github.com/CopisteriaTurri/QuadrOne/issues/29) | Q34, Q16 |
| Q37 | [#30 Regolare i crocini](https://github.com/CopisteriaTurri/QuadrOne/issues/30) | Q33, Q17 |
| Q38 | [#31 Confrontare Fronte e Stampa](https://github.com/CopisteriaTurri/QuadrOne/issues/31) | Q35, Q36, Q37, Q23 |
| Q39 | [#32 Esportare dalla GUI senza bloccarla](https://github.com/CopisteriaTurri/QuadrOne/issues/32) | Q38 |
| Q310 | [#33 Gestire annulla e ripristina](https://github.com/CopisteriaTurri/QuadrOne/issues/33) | Q38 |
| Q311 | [#34 Ricordare preferenze locali](https://github.com/CopisteriaTurri/QuadrOne/issues/34) | Q30 |
| Q312 | [#35 Preparare pacchetti di prova v0.1](https://github.com/CopisteriaTurri/QuadrOne/issues/35) | Q39, Q310, Q311, Q01, Q24 |

## [M4 · Progetti e produzione](https://github.com/CopisteriaTurri/QuadrOne/milestone/5)

| Codice | Issue | Richiede |
|---|---|---|
| Q40 | [#36 Definire contenitore autonomo .qone](https://github.com/CopisteriaTurri/QuadrOne/issues/36) | Q02, Q19 |
| Q41 | [#37 Salvare e riaprire i progetti](https://github.com/CopisteriaTurri/QuadrOne/issues/37) | Q40, Q310 |
| Q42 | [#38 Archiviare automaticamente progetto e TIFF](https://github.com/CopisteriaTurri/QuadrOne/issues/38) | Q41, Q39, Q311 |
| Q43 | [#39 Consultare lo storico con miniature](https://github.com/CopisteriaTurri/QuadrOne/issues/39) | Q42 |
| Q44 | [#40 Ristampare dalla hot folder](https://github.com/CopisteriaTurri/QuadrOne/issues/40) | Q43 |
| Q45 | [#41 Collaudare revisioni e disconnessioni v0.2](https://github.com/CopisteriaTurri/QuadrOne/issues/41) | Q44, Q312 |

## [M5 · Strumenti fotografici](https://github.com/CopisteriaTurri/QuadrOne/milestone/6)

| Codice | Issue | Richiede |
|---|---|---|
| Q50 | [#42 Regolare luminosità, contrasto e saturazione](https://github.com/CopisteriaTurri/QuadrOne/issues/42) | Q38, Q310 |
| Q51 | [#43 Regolare la nitidezza finale](https://github.com/CopisteriaTurri/QuadrOne/issues/43) | Q50 |
| Q52 | [#44 Miscelare i canali per il BN](https://github.com/CopisteriaTurri/QuadrOne/issues/44) | Q50, Q21 |
| Q53 | [#45 Confrontare dettagli al 100%](https://github.com/CopisteriaTurri/QuadrOne/issues/45) | Q51, Q52 |
| Q54 | [#46 Importare HEIC, AVIF e PSD composito](https://github.com/CopisteriaTurri/QuadrOne/issues/46) | Q10, Q03 |
| Q55 | [#47 Visualizzare la tela intelaiata in 3D](https://github.com/CopisteriaTurri/QuadrOne/issues/47) | Q38, Q03 |

## [M6 · Intelligenza artificiale](https://github.com/CopisteriaTurri/QuadrOne/milestone/7)

| Codice | Issue | Richiede |
|---|---|---|
| Q60 | [#48 Definire le interfacce AI opzionali](https://github.com/CopisteriaTurri/QuadrOne/issues/48) | Q40, Q19 |
| Q61 | [#49 Integrare Real-ESRGAN NCNN CLI](https://github.com/CopisteriaTurri/QuadrOne/issues/49) | Q60, Q53 |
| Q62 | [#50 Ricostruire localmente i bordi](https://github.com/CopisteriaTurri/QuadrOne/issues/50) | Q60, Q16 |
| Q63 | [#51 Integrare outpainting OpenAI](https://github.com/CopisteriaTurri/QuadrOne/issues/51) | Q60 |
| Q64 | [#52 Aggiungere Mantieni tutto](https://github.com/CopisteriaTurri/QuadrOne/issues/52) | Q62, Q63, Q34 |
| Q65 | [#53 Gestire Riprova e risultati accettati](https://github.com/CopisteriaTurri/QuadrOne/issues/53) | Q64, Q41 |
| Q66 | [#54 Avvisare dei volti vicino alla piega](https://github.com/CopisteriaTurri/QuadrOne/issues/54) | Q35, Q60 |

## [M7 · Distribuzione](https://github.com/CopisteriaTurri/QuadrOne/milestone/8)

| Codice | Issue | Richiede |
|---|---|---|
| Q70 | [#55 Preparare installer Windows](https://github.com/CopisteriaTurri/QuadrOne/issues/55) | Q45, Q54, Q61 |
| Q71 | [#56 Preparare pacchetto Linux](https://github.com/CopisteriaTurri/QuadrOne/issues/56) | Q45, Q54, Q61 |
| Q72 | [#57 Collaudare installazioni pulite](https://github.com/CopisteriaTurri/QuadrOne/issues/57) | Q70, Q71, Q55, Q65, Q66 |
| Q73 | [#58 Scrivere il manuale operatore](https://github.com/CopisteriaTurri/QuadrOne/issues/58) | Q45, Q55, Q65, Q66 |
| Q74 | [#59 Verificare licenze degli artefatti](https://github.com/CopisteriaTurri/QuadrOne/issues/59) | Q70, Q71, Q55, Q66 |
| Q75 | [#60 Automatizzare la release v1.0](https://github.com/CopisteriaTurri/QuadrOne/issues/60) | Q72, Q73, Q74, Q25 |
