# Lavorare su QuadrOne

Scrivere issue, PR e documentazione in italiano. Il repository è pubblico. Usare campioni sintetici e percorsi fittizi. Escludere foto, credenziali, indirizzi di rete privati, log identificativi e progetti reali anche da schermate e allegati.

## Inizio di una sessione pulita

1. Leggere README.md, ARCHITECTURE.md, docs/progettazione.md e la sezione pertinente di docs/piano.md. Verificare branch, modifiche locali e stato di origin/main. Preservare il lavoro altrui.
2. Se viene chiesta la prossima issue, consultare `gh issue list --state open --limit 100 --json number,title,labels,milestone` e `gh pr list`. Seguire l'ordine del piano tra le attività disponibili. Escludere quelle in corso o già coperte da PR. Leggere `gh issue view NUMERO --comments` e verificare che ciascuna dipendenza sia completata su main. Una issue chiusa come abbandonata richiede verifica. Lo stato delle dipendenze prevale sulle label obsolete. Con accesso in sola lettura segnalare la discrepanza.
3. Leggere gli ADR e i documenti tecnici richiamati. Individuare criteri di accettazione, test e confini. Partire da main aggiornato su un branch dedicato come `feat/8-geometria`. Una issue per PR. Usare worktree separati per sessioni concorrenti su attività indipendenti.
4. Se autorizzati a gestire il tracker, sostituire ready o blocked con in-progress quando si inizia. Usare blocked per prerequisiti mancanti, ready quando risolti. Dopo il merge ricontrollare le dipendenze delle issue successive. Le label sono manuali.

## Consegna

- Eseguire i test mirati e i controlli documentati nel README. Q00 deve introdurre i comandi riproducibili. Fino ad allora verificare riferimenti e `git diff --check`. Per modifiche visive allegare confronti sintetici. Per le prove fisiche seguire docs/colore.md e registrare ciò che resta da verificare.
- Aggiornare documentazione e ADR se cambiano i contratti. Per ogni PR autorizzata includere `Closes #NUMERO`, sintesi, prove, limiti e rischi. Tenere separata la pubblicazione dalla richiesta di implementazione locale.
- Per passare a una sessione pulita lasciare branch, commit, test eseguiti e punti aperti nella PR o nel riepilogo di consegna. Per la review partire da issue, diff rispetto a main e criteri di accettazione. Verificare regressioni e prove mancanti prima del merge.
- Evitare chiamate a pagamento, invii in hot folder reali e stampa in CI. Usare simulatori. Le prove reali richiedono un'azione esplicita dell'operatore.
