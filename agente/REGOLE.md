# Diderotly — regole per creare la partita del giorno

Queste regole riuniscono le specifiche iniziali del gioco, le regole sulla difficoltà
e le decisioni prese nelle chat di dicembre 2026. L'agente le segue ogni volta che
prepara una partita. Per cambiare il modo in cui nascono le domande basta modificare
questo file.

## 1. La voce

- La voce si pesca a caso da `agente/ELENCO.txt` e non dev'essere mai stata estratta
  (lo controlla lo script, che tiene il registro in `agente/usate.txt`). Quando l'elenco
  è esaurito si riparte da capo.
- Dall'elenco sono già state tolte: pagine pornografiche o sessuali, liste e classifiche,
  «Episodi di…», «Statistiche…», «Morti nel…» (vedi `agente/escluse.txt`).
- L'agente scarta comunque la voce (comando `scarta`) se è una disambiguazione o un
  elenco, se il testo è troppo povero per 7 buone domande o se il contenuto è sessuale
  esplicito.
- Le voci di cronaca nera sono ammesse: le domande riguardano i fatti (date, luoghi,
  persone note, esiti), mai dettagli macabri o morbosi.

## 2. Il formato: «Completa la frase»

- Le domande sono 7. Ognuna è una frase presa dalla voce in cui una parola o un gruppo
  di parole è sostituito da `_____` (cinque trattini bassi), una sola volta.
- La frase dev'essere fedele al testo di Wikipedia. Sono ammessi solo ritocchi minimi:
  togliere parentesi, note e incisi; accorciare una frase lunga eliminando parti che non
  servono; sostituire un pronome iniziale con il soggetto a cui si riferisce. Mai
  aggiungere informazioni che nella voce non ci sono.
- La frase deve capirsi da sola, senza il resto della pagina (no «Lì nacque…», no «Questo
  fu…»). Lunghezza indicativa: 50–220 caratteri.
- La risposta giusta è la parte tolta e deve comparire così com'è nel testo della voce.
- Ogni domanda viene da una frase diversa della voce.
- La risposta non può essere il titolo della voce né contenerne una parola (sarebbe ovvia).
- Una frase non deve contenere la risposta di una domanda successiva (darebbe un aiuto).

## 3. Numero di opzioni

| Domanda | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Opzioni (1 giusta + alternative) | 2 | 3 | 4 | 5 | 6 | 7 | 8 |

Una sola opzione è corretta. L'ordine delle opzioni lo mescola lo script.

## 4. Le alternative

- **Stesso tipo della risposta giusta**: nazione con nazioni, città con città, persona con
  persone, anno con anni, professione con professioni, nazionalità con nazionalità,
  numero con numeri, regione con regioni. Vale anche per tutto il resto: un'opera con
  opere dello stesso genere (per la «Gioconda» solo altri dipinti, al limite altre opere
  d'arte), un fiume con fiumi, una battaglia con battaglie, una squadra con squadre, un
  film con film, un album con album.
- **Simili** (dalle specifiche iniziali). Un'alternativa è simile alla risposta giusta quando:
  - richiama un argomento o un'informazione presente nella stessa voce;
  - è plausibile rispetto alla frase;
  - è plausibile rispetto alla risposta giusta;
  - è affine, analoga o vicina all'argomento della risposta giusta;
  - è vicina per forma o significato (anche quasi un sinonimo), purché resti sbagliata.
- **Sempre una sola risposta giusta.** Ogni alternativa dev'essere sicuramente sbagliata in
  quella frase: niente sinonimi che renderebbero la frase vera, niente altri nomi della
  stessa cosa, niente dati veri anch'essi (per esempio un altro anno in cui è successo lo
  stesso fatto). Nel dubbio, cambia alternativa.
- **Nessun indizio grammaticale.** Tutte le opzioni devono stare bene nella frase con lo
  stesso articolo, la stessa preposizione e le stesse concordanze di genere e numero. Se
  prima del vuoto c'è «un», «una», «uno», «l'», «lo», «gli», «il», «la»… tutte le opzioni
  devono essere compatibili; altrimenti includi l'articolo nella parte tolta oppure scegli
  un'altra frase.
- **Stessa forma**: nome e cognome se la risposta è nome e cognome, plurale se la risposta
  è plurale, lunghezza e stile simili.
- **Distanza secondo la difficoltà**: nelle prime domande alternative lontane, nelle ultime
  ravvicinate. Esempio dalle regole:
  - facile, «Quanti scudetti ha vinto il Milan?»: 5 — 19 — 42 — 80 (si va per esclusione);
  - difficile, stessa domanda: 18 — 19 — 20 — 21 (serve il dato esatto).

  Per gli anni: decenni di distanza nelle facili, 1–3 anni nelle difficili. Per le opere:
  «un'altra opera d'arte» nelle facili, «altri dipinti dello stesso autore» nelle difficili.
- Per anni e numeri le alternative non devono comparire nella stessa frase.
- Nomi propri reali e scritti correttamente.

## 5. Da dove prendere le domande

- Le informazioni più conosciute stanno di solito nell'introduzione: le domande 1, 2 e 3
  vengono dall'introduzione. Se l'introduzione non ha abbastanza frasi utili, lo si
  dichiara nel campo `eccezione_introduzione` con il motivo.
- Le domande successive possono venire dalle altre sezioni (storia, geografia,
  popolazione, opere…), che di solito contengono informazioni meno conosciute.

## 6. Difficoltà (da 0 a 10)

La difficoltà si misura come probabilità che un pubblico generalista italiano risponda
correttamente. Per ogni domanda assegna quattro punteggi da 0 a 2,5; la loro somma è la
difficoltà.

| Fattore | Basso | Alto | Esempi |
|---|---|---|---|
| Notorietà del tema | cultura nazionalpopolare (0) | nicchia per appassionati (2,5) | storia del Milan 0,5 · storia del curling 2,5 |
| Granularità del dato | concetto ampio (0) | dettaglio microscopico (2,5) | l'anno 1899 0,5 · il giorno 16 dicembre 2 · il nome del primo presidente 2,5 |
| Stabilità nel tempo | fatto storico immutabile (0) | dato che si aggiorna ogni anno (2) | anno di fondazione 0 · numero di scudetti 1,5 |
| Rischio di confusione | dato unico (0) | dati simili che traggono in inganno (2) | 1899 è unico 0 · 19 scudetti contro i 20 dell'Inter 2 |

Fasce:

- fino a 2,5 → **Facile** (riscaldamento, 80–90% di risposte esatte);
- fino a 5 → **Media** (serve un minimo di ragionamento o interesse, 50–70%);
- fino a 7,5 → **Difficile** (solo per chi conosce bene l'argomento, 20–40%);
- oltre 7,5 → **Esperta** (domanda «killer», sotto il 10%).

Controllo rapido: parti da 2 se l'argomento è cultura pop o nazionale; +1 o +2 se il
dato cambia nel tempo (record, classifiche, età); +2 se esistono dati molto simili che
ingannano; +3 se si chiede un dettaglio preciso (il giorno esatto invece del solo anno).
Conta anche la memoria: un anno simbolico (fine secolo, cifra tonda) si ricorda meglio di
uno anonimo, e un dato visto spesso (su stemmi, maglie, monumenti) è più facile.

Le 7 domande vanno dalla più facile alla più difficile: la difficoltà non scende mai da
una domanda alla successiva. Obiettivo indicativo: domande 1–2 Facili, 3–4 Medie,
5–6 Difficili, 7 Difficile o Esperta. La difficoltà percepita dipende anche dalle
alternative (sezione 4).

## 7. Varietà

- Al massimo 2 domande sugli anni e 2 sui numeri.
- Varia i tipi di risposta: persone, luoghi, opere, date, ruoli, organizzazioni.

## 8. Categoria della voce

Una sola, tra queste cinque:

- **Cultura**: arte, architettura, cinema, televisione, musica, letteratura, teatro,
  fumetti, videogiochi, spettacolo, mitologia.
- **Natura**: animali, piante, geografia fisica (fiumi, monti, isole), clima, ambiente, geologia.
- **Scienza**: scienze, matematica, medicina, tecnologia, informatica, astronomia,
  invenzioni, filosofia.
- **Società**: politica, economia, aziende, sport, religione, diritto, istituzioni,
  città e nazioni, lingue.
- **Tempo**: storia, guerre e battaglie, imperi e dinastie, epoche, eventi, anni e date.

Scegli quella prevalente nella voce.

## 9. Controllo finale

Prima di salvare rileggi ogni domanda come la leggerebbe un giocatore:

- c'è una e una sola risposta giusta?
- la frase si capisce da sola?
- nessuna opzione si esclude per motivi grammaticali?
- il dato giusto è esattamente quello della voce?
- la difficoltà cresce davvero dalla prima all'ultima?

Poi lancia `valida`: lo script controlla le regole misurabili, il giudizio resta tuo.
