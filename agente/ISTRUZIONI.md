# Diderotly — procedura dell'agente notturno

Ogni notte verso le 4 l'agente prepara la partita del giorno dopo (`domani.ini`) e, se
serve, anche quella di oggi (`oggi.ini`). Alle 00:01 il gioco passa da solo alla partita
con la data giusta. Tutti i comandi si lanciano dalla cartella principale del repository.

## 1. Inizio

```
python3 agente/diderotly.py stato
```

Il comando sposta `domani.ini` in `oggi.ini` quando la sua data è oggi e stampa
`partite_da_preparare`: l'elenco delle date (oggi e/o domani) per cui manca la partita.
Se l'elenco è vuoto non c'è niente da preparare: vai al punto 5.

## 2. Per ogni data da preparare

1. `python3 agente/diderotly.py pesca` sceglie a caso una voce non ancora usata.
2. `python3 agente/diderotly.py scarica` scarica il testo in `agente/lavoro/voce.txt`.
   Se esce con codice 3 la voce è stata scartata in automatico: torna al passo 1.
3. Leggi **tutto** `agente/REGOLE.md` (la prima volta) e `agente/lavoro/voce.txt`.
   Se la voce non è adatta secondo le regole, lancia
   `python3 agente/diderotly.py scarta "motivo"` e torna al passo 1.
4. Scrivi le 7 domande in `agente/lavoro/domande.json` con questo formato:

```json
{
  "pagina": "titolo esatto, come nella prima riga di voce.txt",
  "categoria": "Cultura | Natura | Scienza | Società | Tempo",
  "eccezione_introduzione": "",
  "domande": [
    {
      "frase": "Frase della voce con _____ al posto della risposta.",
      "risposta": "risposta giusta, scritta come nel testo",
      "alternative": ["1 alternativa per la domanda 1, 2 per la domanda 2, …, 7 per la domanda 7"],
      "tipo": "anno | numero | persona | città | nazione | regione | professione | nazionalità | opera | luogo | evento | organizzazione | altro",
      "sezione": "Introduzione (per le domande 1-3) oppure il nome della sezione",
      "difficolta": {"notorieta": 0.5, "granularita": 0.5, "stabilita": 0, "interferenza": 0.5}
    }
  ]
}
```

   La risposta giusta va solo in `risposta`: l'ordine delle opzioni lo mescola lo script.

5. `python3 agente/diderotly.py valida` controlla le regole misurabili. Correggi gli
   ERRORI e valuta gli AVVISI, poi rilancia. Dopo 3 tentativi falliti sulla stessa voce,
   scartala (`scarta "non bastano domande valide"`) e torna al passo 1. Al massimo 5 voci
   per data: se non basta, fermati e segnala il problema nel report.
6. `python3 agente/diderotly.py scrivi --data AAAA-MM-GG` scrive `oggi.ini` o
   `domani.ini`, la copia in `archivio/` e aggiorna `agente/usate.txt`.

## 3. Pubblicazione

```
git add -A
git commit -m "Partita del GG/MM/AAAA: Titolo della voce"
git push
```

Se il push viene rifiutato perché il repository è cambiato nel frattempo:
`git pull --rebase` e di nuovo `git push`. Non cancellare mai file che non hai creato tu.

## 4. Errori

Se qualcosa non va (rete, Wikipedia irraggiungibile, push rifiutato), non inventare
domande e non pubblicare file incompleti. Pubblica quello che è pronto e annota il
problema nel report con `--esito errore --note "descrizione"`.

## 5. Report finale

```
python3 agente/diderotly.py registro --esito ok
```

Poi committa e pubblica anche `agente/registro.csv` (stesso procedimento del punto 3).
Chiudi l'esecuzione riportando nel messaggio finale il report stampato dal comando, così
com'è.

Il registro va scritto una sola volta per esecuzione: dopo `registro` non rilanciare
`stato` né rifare la procedura per controllo. Se ti serve rileggere il report, rilancia
`registro`: lo ristampa senza aggiungere righe.
