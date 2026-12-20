# Diderotly

Il gioco enciclopedico giornaliero su it.wikipedia.org: https://paolocecche00.github.io/diderotly/

## Come funziona

- Ogni notte verso le 4 un agente Claude (attività pianificata) prepara la partita del
  giorno dopo in `domani.ini`. Alle 00:01 il gioco passa da solo alla partita con la data
  giusta, quindi tutti i giocatori hanno la stessa voce e le stesse domande.
- Il gioco (`index.html`) legge `oggi.ini` e `domani.ini`; testi e font si cambiano in
  `setting.ini` (formato `Oggetto=Didascalia | Font`).
- Punteggi e statistiche restano nel browser di ogni giocatore.
- Privacy: niente cookie, font ospitati nel sito (`fonts/`, nessuna richiesta a Google), conteggio
  anonimo dei giocatori con GoatCounter (disattivabile con «Non contarmi»). Dettagli in `privacy.html`.
- Le frasi delle domande vengono da Wikipedia in italiano e sono distribuite con licenza CC BY-SA 4.0.

## File

| File | Cosa contiene |
|---|---|
| `index.html` | il gioco |
| `setting.ini` | testi e font degli oggetti del gioco |
| `privacy.html` | informativa privacy |
| `fonts/` | i font usati dal gioco, con le loro licenze (`fonts.css` li elenca) |
| `oggi.ini`, `domani.ini` | la partita di oggi e quella di domani |
| `archivio/` | tutte le partite pubblicate, una per giorno |
| `agente/REGOLE.md` | le regole con cui l'agente crea domande e risposte |
| `agente/ISTRUZIONI.md` | la procedura che l'agente segue ogni notte |
| `agente/ELENCO.txt` | le voci da cui pescare (già filtrate; le tolte sono in `escluse.txt`) |
| `agente/usate.txt`, `scartate.txt` | le voci già estratte e quelle scartate |
| `agente/registro.csv` | una riga per ogni esecuzione dell'agente, con i consumi stimati |
| `agente/diderotly.py` | gli strumenti dell'agente (scelta della voce, controlli, scrittura dei file) |
