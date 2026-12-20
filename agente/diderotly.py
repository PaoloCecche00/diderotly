#!/usr/bin/env python3
"""Diderotly - strumenti dell'agente che prepara le partite.

Uso (dalla cartella principale del repository):
  python3 agente/diderotly.py stato              # inizio esecuzione: ruota domani->oggi, dice cosa preparare
  python3 agente/diderotly.py pesca              # sceglie a caso una voce non ancora usata
  python3 agente/diderotly.py scarica            # scarica il testo della voce in agente/lavoro/voce.txt
  python3 agente/diderotly.py scarta "motivo"    # scarta la voce candidata (non verrà più pescata)
  python3 agente/diderotly.py valida             # controlla agente/lavoro/domande.json
  python3 agente/diderotly.py scrivi --data AAAA-MM-GG   # scrive oggi.ini o domani.ini e l'archivio
  python3 agente/diderotly.py registro --esito ok        # annota l'esecuzione e stampa il report

Solo libreria standard di Python 3.9+.
"""
import argparse
import csv
import datetime as dt
import json
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AG = os.path.join(RADICE, 'agente')
LAV = os.path.join(AG, 'lavoro')
ELENCO = os.path.join(AG, 'ELENCO.txt')
USATE = os.path.join(AG, 'usate.txt')
SCARTATE = os.path.join(AG, 'scartate.txt')
REGISTRO = os.path.join(AG, 'registro.csv')
OGGI = os.path.join(RADICE, 'oggi.ini')
DOMANI = os.path.join(RADICE, 'domani.ini')
ARCHIVIO = os.path.join(RADICE, 'archivio')
CANDIDATO = os.path.join(LAV, 'candidato.json')
VOCE_JSON = os.path.join(LAV, 'voce.json')
VOCE_TXT = os.path.join(LAV, 'voce.txt')
DOMANDE = os.path.join(LAV, 'domande.json')
SESSIONE = os.path.join(LAV, 'sessione.json')

API = 'https://it.wikipedia.org/w/api.php'
UA = 'Diderotly/1.0 (https://github.com/PaoloCecche00/diderotly; gioco quiz giornaliero)'
ROMA = ZoneInfo('Europe/Rome')
NQ = 7
CATS = ['Cultura', 'Natura', 'Scienza', 'Società', 'Tempo']
BLANK = '_____'
MAX_CARATTERI = 25000          # testo massimo passato all'AI (controlla il consumo)
MIN_CARATTERI = 2500
STOP = re.compile(r'^(Note|Voci correlate|Bibliografia|Collegamenti esterni|Altri progetti|Annotazioni|'
                  r'Riferimenti|Fonti|Filmografia|Discografia|Onorificenze|Premi|Riconoscimenti|'
                  r'Statistiche|Palmarès|Pubblicazioni|Videografia|Doppiatori|Programmi televisivi|'
                  r'Teatrografia|Tournée|Rosa|Albo d)', re.I)


# ---------------------------------------------------------------- utilità
def ora_roma():
    return dt.datetime.now(ROMA)


def giorno_di_gioco():
    """Il giorno di gioco cambia alle 00:01 (ora italiana), come nel gioco."""
    return (ora_roma() - dt.timedelta(seconds=60)).date()


def leggi(p, default=''):
    try:
        with open(p, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return default


def scrivi_file(p, testo):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(testo)


def leggi_json(p, default=None):
    t = leggi(p)
    return json.loads(t) if t.strip() else default


def scrivi_json(p, obj):
    scrivi_file(p, json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def leggi_ini(p):
    """INI a sezioni: {'Giorno': {...}, 'Domanda1': {...}}"""
    out, sez = {}, None
    for riga in leggi(p).splitlines():
        r = riga.strip()
        if not r or r[0] in ';#':
            continue
        if r.startswith('[') and r.endswith(']'):
            sez = r[1:-1].strip()
            out.setdefault(sez, {})
            continue
        if '=' in r and sez is not None:
            k, v = r.split('=', 1)
            out[sez][k.strip()] = v.strip()
    return out


def data_ini(p):
    return leggi_ini(p).get('Giorno', {}).get('Data')


def titolo_da_riga(riga):
    t = riga.strip()
    i = t.find('/wiki/')
    if i >= 0:
        t = t[i + 6:]
    t = urllib.parse.unquote(t).split('#')[0].replace('_', ' ').strip()
    return t


def norm(s):
    s = unicodedata.normalize('NFC', s or '')
    s = s.replace('\u00a0', ' ').replace('’', "'").replace('‘', "'")
    s = re.sub(r'[«»“”„"]', '"', s)
    s = re.sub(r'[–—]', '-', s)
    return re.sub(r'\s+', ' ', s).strip().lower()


def parole(s):
    return re.findall(r"[0-9a-zà-öø-ÿ]+", norm(s))


def righe_tsv(p):
    out = []
    for r in leggi(p).splitlines():
        if r.strip() and not r.startswith('#'):
            out.append(r.split('\t'))
    return out


def sessione():
    return leggi_json(SESSIONE, None) or {'inizio': ora_roma().isoformat(timespec='seconds'),
                                           'caratteri_letti': 0, 'voci_lette': [], 'scartate': [],
                                           'partite': [], 'tentativi_validazione': 0}


def salva_sessione(s):
    scrivi_json(SESSIONE, s)


# ---------------------------------------------------------------- stato
def cmd_stato(a):
    os.makedirs(LAV, exist_ok=True)
    s = leggi_json(SESSIONE, None)
    vecchia = s and (ora_roma() - dt.datetime.fromisoformat(s['inizio'])).total_seconds() > 6 * 3600
    if not s or s.get('registrato') or vecchia:      # nuova esecuzione: lavoro pulito
        for f in os.listdir(LAV):
            os.remove(os.path.join(LAV, f))
        s = sessione()
        salva_sessione(s)
    # se «stato» viene richiamato nella stessa esecuzione, la sessione in corso resta com'è
    g = giorno_di_gioco()
    oggi, domani = g.isoformat(), (g + dt.timedelta(days=1)).isoformat()
    ruotato = False
    if os.path.exists(DOMANI) and data_ini(DOMANI) == oggi:
        os.replace(DOMANI, OGGI)
        ruotato = True
    serve = []
    if data_ini(OGGI) != oggi:
        serve.append(oggi)
    if data_ini(DOMANI) != domani:
        serve.append(domani)
    print(json.dumps({'giorno_di_gioco': oggi, 'domani_ruotato_in_oggi': ruotato,
                      'partite_da_preparare': serve,
                      'voci_rimaste_nel_ciclo': len(voci_disponibili()[0])}, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- pesca / scarica / scarta
def voci_disponibili():
    elenco = [r.strip() for r in leggi(ELENCO).splitlines() if r.strip() and not r.startswith('#')]
    usate = {r[2] for r in righe_tsv(USATE) if len(r) >= 3}
    scartate = {r[1] for r in righe_tsv(SCARTATE) if len(r) >= 2}
    libere = [r for r in elenco if r not in usate and r not in scartate]
    return libere, elenco, scartate


def cmd_pesca(a):
    libere, elenco, scartate = voci_disponibili()
    if not libere:                                   # elenco esaurito: nuovo ciclo
        n = 1
        while os.path.exists(os.path.join(AG, f'usate_ciclo_{n}.txt')):
            n += 1
        if os.path.exists(USATE):
            os.replace(USATE, os.path.join(AG, f'usate_ciclo_{n}.txt'))
        libere = [r for r in elenco if r not in scartate]
        print(f'Elenco esaurito: inizia il ciclo {n + 1}.')
    if not libere:
        sys.exit('ERRORE: nessuna voce disponibile in ELENCO.txt')
    riga = random.SystemRandom().choice(libere)
    cand = {'riga': riga, 'titolo_richiesto': titolo_da_riga(riga)}
    scrivi_json(CANDIDATO, cand)
    print(json.dumps({**cand, 'voci_libere': len(libere)}, ensure_ascii=False, indent=2))


def api_url(titolo):
    return API + '?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'formatversion': '2', 'redirects': '1',
        'prop': 'extracts|categories|pageprops', 'explaintext': '1', 'exsectionformat': 'wiki',
        'cllimit': 'max', 'clshow': '!hidden', 'ppprop': 'disambiguation', 'titles': titolo})


def scarica_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    ultimo = None
    for tentativo in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            ultimo = e
            time.sleep(3 * (tentativo + 1))
    sys.exit(f'ERRORE di rete verso it.wikipedia.org: {ultimo}\n'
             f'Se l\'errore parla di 403 o di host non consentito, it.wikipedia.org va aggiunto ai '
             f'domini consentiti in claude.ai > Impostazioni > Funzionalità.')


def sezioni_da_testo(testo):
    """Divide l'estratto (formato wiki) in [(livello, titolo, [paragrafi])].
    Salta le sezioni-elenco (filmografia, note, premi…) con tutte le loro sottosezioni
    e le righe che non sono frasi (voci di elenco)."""
    sez, cur, liv, par = [], 'Introduzione', 1, []
    stop_liv = None
    for riga in testo.replace('\u00a0', ' ').splitlines():
        r = riga.strip()
        m = re.match(r'^(=+)\s*(.*?)\s*=+$', r)
        if m:
            if par and stop_liv is None:
                sez.append((liv, cur, par))
            cur, liv, par = m.group(2), len(m.group(1)), []
            if stop_liv is not None and liv <= stop_liv:
                stop_liv = None
            if stop_liv is None and STOP.match(cur):
                stop_liv = liv
            continue
        r = re.sub(r'\s+', ' ', r)
        if re.search(r'\bISBN\b|\bISSN\b', r):          # voci di bibliografia
            continue
        if r and (len(r) >= 80 or re.search(r'[.!?»"”:]$', r)):
            par.append(r)
    if par and stop_liv is None:
        sez.append((liv, cur, par))
    return sez


def scarta_candidato(motivo, uscita=3):
    cand = leggi_json(CANDIDATO, {})
    if cand.get('riga'):
        with open(SCARTATE, 'a', encoding='utf-8', newline='\n') as f:
            f.write(f"{ora_roma().date().isoformat()}\t{cand['riga']}\t{motivo}\n")
        s = sessione()
        s['scartate'].append({'voce': cand.get('titolo_richiesto'), 'motivo': motivo})
        salva_sessione(s)
    for p in (CANDIDATO, VOCE_JSON, VOCE_TXT, DOMANDE):
        if os.path.exists(p):
            os.remove(p)
    print(f'Voce scartata ({motivo}). Ripeti con: pesca, poi scarica.')
    sys.exit(uscita)


def cmd_scarica(a):
    cand = leggi_json(CANDIDATO)
    if not cand:
        sys.exit('ERRORE: prima lancia "pesca".')
    dati = json.loads(leggi(a.json)) if a.json else scarica_json(api_url(cand['titolo_richiesto']))
    pagine = (dati.get('query') or {}).get('pages') or []
    if not pagine or pagine[0].get('missing') or pagine[0].get('invalid'):
        scarta_candidato('pagina inesistente')
    p = pagine[0]
    titolo = p['title']
    if 'disambiguation' in (p.get('pageprops') or {}):
        scarta_candidato('pagina di disambiguazione')
    cat = [c['title'].replace('Categoria:', '') for c in p.get('categories') or []]
    if any(re.search(r'pornograf', c, re.I) for c in cat):
        scarta_candidato('categoria pornografica')
    usati = {r[1] for r in righe_tsv(USATE) if len(r) >= 2}
    if titolo in usati:
        scarta_candidato(f'doppione di «{titolo}», già usata')
    sezioni = [(t, ps) for _, t, ps in sezioni_da_testo(p.get('extract') or '')]
    tenute, tot = [], 0
    for t, ps in sezioni:
        keep = []
        for par in ps:
            if tot + len(par) > MAX_CARATTERI and tenute:
                break
            keep.append(par)
            tot += len(par)
        if keep:
            tenute.append((t, keep))
        if tot >= MAX_CARATTERI:
            break
    intro = sum(len(x) for t, ps in tenute if t == 'Introduzione' for x in ps)
    if tot < MIN_CARATTERI or intro < 60:
        scarta_candidato(f'testo troppo breve ({tot} caratteri, introduzione {intro})')
    link = 'https://it.wikipedia.org/wiki/' + urllib.parse.quote(titolo.replace(' ', '_'), safe="()',")
    righe = [f'# {titolo}', f'Fonte: {link}', '']
    for t, ps in tenute:
        righe.append(f'## {t}')
        righe.extend(ps)
        righe.append('')
    testo = '\n'.join(righe)
    scrivi_file(VOCE_TXT, testo)
    scrivi_json(VOCE_JSON, {'titolo': titolo, 'riga': cand['riga'], 'link': link, 'categorie_wikipedia': cat,
                            'testo_completo': p.get('extract') or ''})
    s = sessione()
    s['caratteri_letti'] += len(testo)
    s['voci_lette'].append(titolo)
    salva_sessione(s)
    print(json.dumps({'titolo': titolo, 'link': link, 'caratteri': len(testo),
                      'sezioni': [t for t, _ in tenute], 'categorie_wikipedia': cat[:12],
                      'file_da_leggere': os.path.relpath(VOCE_TXT, RADICE)}, ensure_ascii=False, indent=2))


def cmd_scarta(a):
    scarta_candidato(a.motivo, uscita=0)


# ---------------------------------------------------------------- validazione
_UNO = re.compile(r"^(s[^aeiouàèéìòù]|z|gn|ps|pn|x|y)", re.I)
_VOC = re.compile(r"^[aeiouàèéìòùh]", re.I)
_ROMANO = re.compile(r"^[IVXLCDM]+\b")          # «al IX secolo»: si legge «nono», niente apostrofo


class _Vocale:
    @staticmethod
    def match(x):
        return bool(_VOC.match(x)) and not _ROMANO.match(x)


VOC = _Vocale()


class _Uno:
    @staticmethod
    def match(x):
        return bool(_UNO.match(x)) and not _ROMANO.match(x)


UNO = _Uno()
ART_IL = {'il', 'i', 'del', 'dei', 'al', 'ai', 'nel', 'nei', 'dal', 'dai', 'sul', 'sui', 'col', 'coi'}
ART_LO = {'lo', 'gli', 'dello', 'degli', 'allo', 'agli', 'nello', 'negli', 'dallo', 'dagli', 'sullo', 'sugli'}


def livello(d):
    return 'Facile' if d <= 2.5 else 'Media' if d <= 5 else 'Difficile' if d <= 7.5 else 'Esperta'


def controlla(doc, voce):
    err, avv = [], []
    testo = norm(voce.get('testo_completo', ''))
    testo_np = norm(re.sub(r'\([^()]*\)', '', voce.get('testo_completo', '')))
    vocab = set(parole(voce.get('testo_completo', '')))
    titolo = voce.get('titolo', '')
    if doc.get('pagina') != titolo:
        err.append(f'"pagina" dev\'essere esattamente «{titolo}» (trovato «{doc.get("pagina")}»)')
    if doc.get('categoria') not in CATS:
        err.append(f'"categoria" dev\'essere una tra {", ".join(CATS)}')
    qs = doc.get('domande')
    if not isinstance(qs, list) or len(qs) != NQ:
        return err + [f'servono esattamente {NQ} domande'], avv, []
    tparole = {w for w in parole(titolo) if len(w) >= 4}
    diffs, tipi, frasi = [], {}, []
    for i, q in enumerate(qs):
        n = i + 1
        pre = f'Domanda {n}: '
        f, r, alt = q.get('frase', ''), (q.get('risposta') or '').strip(), q.get('alternative') or []
        if f.count(BLANK) != 1 or '______' in f:
            err.append(pre + f'la frase deve contenere "{BLANK}" (5 trattini bassi) una sola volta')
            continue
        if not r:
            err.append(pre + 'manca la risposta')
            continue
        if not 40 <= len(f) <= 260:
            avv.append(pre + f'frase di {len(f)} caratteri (indicativo 50-220)')
        if len(alt) != n:
            err.append(pre + f'servono {n} alternative (trovate {len(alt)})')
        opz = [r] + [str(x).strip() for x in alt]
        nn = [norm(x) for x in opz]
        if len(set(nn)) != len(nn) or any(not x for x in nn):
            err.append(pre + 'opzioni vuote o ripetute')
        tipo = norm(q.get('tipo', ''))
        numerico = tipo in ('anno', 'numero', 'data')
        if not numerico:
            for a_, b_ in ((x, y) for x in nn for y in nn if x != y):
                if a_ and a_ in b_.split() or (len(a_) > 3 and re.search(r'\b' + re.escape(a_) + r'\b', b_)):
                    err.append(pre + f'«{a_}» è contenuta in «{b_}»: indizio troppo facile')
                    break
        if tipo == 'anno':
            if not all(re.fullmatch(r'\d{1,4}', x) for x in nn):
                err.append(pre + 'tipo "anno": tutte le opzioni devono essere anni (solo cifre)')
            for x in nn[1:]:
                if re.search(r'\b' + re.escape(x) + r'\b', norm(f)):
                    err.append(pre + f'l\'alternativa {x} compare già nella frase')
        if tipo == 'numero' and not all(re.fullmatch(r'[\d.,]+', x) for x in nn):
            avv.append(pre + 'tipo "numero": non tutte le opzioni sono solo cifre')
        tipi[tipo] = tipi.get(tipo, 0) + 1
        # la risposta giusta viene dalla voce
        if norm(r) not in testo:
            err.append(pre + f'la risposta «{r}» non compare nel testo della voce')
        piena = f.replace(BLANK, r)
        cont = [w for w in parole(piena) if len(w) >= 4]
        if cont:
            quota = sum(w in vocab for w in cont) / len(cont)
            if quota < 0.7:
                err.append(pre + f'frase poco fedele alla voce ({quota:.0%} delle parole presenti): usa il testo di Wikipedia')
            elif quota < 0.85:
                avv.append(pre + f'frase ritoccata ({quota:.0%} delle parole presenti nella voce): ricontrolla che sia fedele')
        prima = f.split(BLANK)[0]
        ctx = ' '.join(prima.split()[-2:])
        if ctx and norm(ctx + ' ' + r) not in testo and norm(ctx + ' ' + r) not in testo_np and norm(ctx + r) not in testo:
            avv.append(pre + f'nel testo non c\'è «{ctx} {r}» così com\'è: ricontrolla la frase')
        # il titolo non deve dare la risposta
        rp = {w for w in parole(r) if len(w) >= 4}
        if norm(r) == norm(titolo) or (tparole & rp):
            err.append(pre + f'la risposta «{r}» è (o contiene) il titolo della voce')
        # indizi grammaticali
        m = re.search(r"(\w+)'\s*" + re.escape(BLANK), f)
        prec = norm(f.split(BLANK)[0].split()[-1]) if f.split(BLANK)[0].split() else ''
        if m:
            cattive = [x for x in opz if not VOC.match(x)]
            if cattive:
                err.append(pre + f'dopo «{m.group(1)}\'» tutte le opzioni devono iniziare per vocale ({", ".join(cattive)})')
        elif prec == 'un':
            cattive = [x for x in opz if UNO.match(x)]
            if cattive:
                err.append(pre + f'«un» non va bene con {", ".join(cattive)} (servirebbe «uno»)')
        elif prec == 'uno':
            cattive = [x for x in opz if not UNO.match(x)]
            if cattive:
                err.append(pre + f'«uno» non va bene con {", ".join(cattive)}')
        elif prec == 'una':
            cattive = [x for x in opz if VOC.match(x)]
            if cattive:
                err.append(pre + f'«una» non va bene con {", ".join(cattive)} (servirebbe «un\'»)')
        elif prec in ART_IL:
            cattive = [x for x in opz if UNO.match(x) or VOC.match(x)]
            if cattive:
                err.append(pre + f'«{prec}» non va bene con {", ".join(cattive)}')
        elif prec in ART_LO:
            cattive = [x for x in opz if not (UNO.match(x) or VOC.match(x))]
            if cattive:
                err.append(pre + f'«{prec}» non va bene con {", ".join(cattive)}')
        if r[:1].isupper() != all(x[:1].isupper() for x in opz) and not numerico:
            avv.append(pre + 'maiuscole non coerenti tra le opzioni')
        # difficoltà
        d = q.get('difficolta') or {}
        try:
            parti = [float(d[k]) for k in ('notorieta', 'granularita', 'stabilita', 'interferenza')]
        except (KeyError, TypeError, ValueError):
            err.append(pre + 'difficolta: servono notorieta, granularita, stabilita, interferenza (numeri)')
            parti = [0, 0, 0, 0]
        if any(x < 0 or x > 2.5 for x in parti):
            err.append(pre + 'ogni fattore di difficoltà va da 0 a 2,5')
        diffs.append(round(sum(parti), 2))
        # sezione
        if i < 3 and norm(q.get('sezione', '')) != 'introduzione' and not doc.get('eccezione_introduzione'):
            err.append(pre + 'le prime 3 domande devono venire dall\'introduzione (oppure compila "eccezione_introduzione")')
        frasi.append(norm(f))
    for i in range(1, len(diffs)):
        if diffs[i] + 1e-9 < diffs[i - 1]:
            err.append(f'Difficoltà non crescente: domanda {i} = {diffs[i - 1]}, domanda {i + 1} = {diffs[i]}')
    if len(set(frasi)) != len(frasi):
        err.append('Ci sono frasi ripetute: ogni domanda deve venire da una frase diversa')
    if tipi.get('anno', 0) > 2:
        err.append('Al massimo 2 domande sugli anni')
    if tipi.get('numero', 0) > 2:
        err.append('Al massimo 2 domande sui numeri')
    for i, qi in enumerate(qs):
        for j in range(i + 1, len(qs)):
            rj = norm(qs[j].get('risposta', ''))
            if rj and re.search(r'(?<!\w)' + re.escape(rj) + r'(?!\w)', norm(qi.get('frase', ''))):
                err.append(f'La frase della domanda {i + 1} contiene la risposta della domanda {j + 1} («{qs[j]["risposta"]}»)')
    if diffs and diffs[-1] <= 5:
        avv.append(f'L\'ultima domanda è solo «{livello(diffs[-1])}» ({diffs[-1]}): se puoi, chiudi con una Difficile o Esperta')
    return err, avv, diffs


def cmd_valida(a):
    doc, voce = leggi_json(a.file), leggi_json(VOCE_JSON)
    if not doc or not voce:
        sys.exit('ERRORE: mancano domande.json o voce.json')
    s = sessione()
    s['tentativi_validazione'] += 1
    salva_sessione(s)
    err, avv, diffs = controlla(doc, voce)
    for x in avv:
        print('AVVISO  ', x)
    for x in err:
        print('ERRORE  ', x)
    if diffs:
        print('Difficoltà:', ' · '.join(f'{i + 1}) {d} {livello(d)}' for i, d in enumerate(diffs)))
    print('ESITO:', 'OK' if not err else f'{len(err)} errori da correggere')
    sys.exit(0 if not err else 1)


# ---------------------------------------------------------------- scrittura
def pulito(v):
    return re.sub(r'\s+', ' ', str(v)).strip()


def cmd_scrivi(a):
    doc, voce = leggi_json(a.file), leggi_json(VOCE_JSON)
    if not doc or not voce:
        sys.exit('ERRORE: mancano domande.json o voce.json')
    err, avv, diffs = controlla(doc, voce)
    if err:
        sys.exit('ERRORE: la validazione non è passata, lancia "valida" e correggi.')
    g = giorno_di_gioco()
    data = dt.date.fromisoformat(a.data)
    if data == g:
        dest = OGGI
    elif data == g + dt.timedelta(days=1):
        dest = DOMANI
    else:
        sys.exit(f'ERRORE: la data deve essere oggi ({g}) o domani ({g + dt.timedelta(days=1)})')
    rng = random.SystemRandom()
    ora = ora_roma()
    righe = ['; Diderotly - partita del giorno, preparata automaticamente dall\'agente',
             f'; il {ora:%d/%m/%Y} alle {ora:%H:%M}. Non modificare a mano mentre l\'agente lavora.',
             '', '[Giorno]', f'Data={data.isoformat()}', f'Pagina={pulito(voce["titolo"])}',
             f'Categoria={doc["categoria"]}', f'Link={voce["link"]}', '']
    posizioni = []
    for i, q in enumerate(doc['domande']):
        opz = [pulito(q['risposta'])] + [pulito(x) for x in q['alternative']]
        ordine = opz[:]
        for _ in range(5):                         # evita la giusta sempre nello stesso posto
            rng.shuffle(ordine)
            if ordine.index(opz[0]) not in posizioni[-2:] or len(opz) == 2:
                break
        posizioni.append(ordine.index(opz[0]))
        righe += [f'[Domanda{i + 1}]', f'Frase={pulito(q["frase"])}']
        righe += [f'Opzione{k + 1}={o}' for k, o in enumerate(ordine)]
        righe += [f'Corretta={ordine.index(opz[0]) + 1}', f'Livello={livello(diffs[i])}',
                  f'Difficolta={diffs[i]:g}'.replace('.', ','), f'Tipo={pulito(q.get("tipo", ""))}', '']
    testo = '\n'.join(righe)
    scrivi_file(dest, testo)
    scrivi_file(os.path.join(ARCHIVIO, f'{data.isoformat()}.ini'), testo)
    with open(USATE, 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'{data.isoformat()}\t{voce["titolo"]}\t{voce["riga"]}\n')
    s = sessione()
    s['partite'].append({'data': data.isoformat(), 'voce': voce['titolo'], 'categoria': doc['categoria'],
                         'difficolta': diffs, 'caratteri_scritti': len(json.dumps(doc, ensure_ascii=False))})
    salva_sessione(s)
    for p in (CANDIDATO, VOCE_JSON, VOCE_TXT, DOMANDE):
        if os.path.exists(p):
            os.remove(p)
    print(f'Scritto {os.path.relpath(dest, RADICE)} e archivio/{data.isoformat()}.ini: «{voce["titolo"]}» ({doc["categoria"]})')


# ---------------------------------------------------------------- registro e report
CAMPI = ['esecuzione', 'durata_min', 'partite', 'voci', 'scartate', 'tentativi_validazione',
         'caratteri_letti', 'token_stimati', 'esito', 'note']


def cmd_registro(a):
    s = sessione()
    if s.get('registrato'):                          # una sola riga di registro per esecuzione
        print(s.get('report', 'Esecuzione già registrata.'))
        return
    fine = ora_roma()
    inizio = dt.datetime.fromisoformat(s['inizio'])
    durata = round((fine - inizio).total_seconds() / 60, 1)
    fissi = len(leggi(os.path.join(AG, 'REGOLE.md'))) + len(leggi(os.path.join(AG, 'ISTRUZIONI.md')))
    scritti = sum(p.get('caratteri_scritti', 0) for p in s['partite'])
    token = round((s['caratteri_letti'] + fissi + scritti) / 3.5)
    riga = {'esecuzione': fine.isoformat(timespec='minutes'), 'durata_min': durata,
            'partite': len(s['partite']), 'voci': ' | '.join(p['voce'] for p in s['partite']),
            'scartate': len(s['scartate']), 'tentativi_validazione': s['tentativi_validazione'],
            'caratteri_letti': s['caratteri_letti'], 'token_stimati': token,
            'esito': a.esito, 'note': pulito(a.note or '')}
    nuovo = not os.path.exists(REGISTRO)
    with open(REGISTRO, 'a', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=CAMPI)
        if nuovo:
            w.writeheader()
        w.writerow(riga)
    righe = list(csv.DictReader(open(REGISTRO, encoding='utf-8')))
    limite = fine - dt.timedelta(days=7)
    sett = [r for r in righe if dt.datetime.fromisoformat(r['esecuzione']) >= limite]

    def somma(rr, k, tipo=float):
        return sum(tipo(r[k] or 0) for r in rr)

    out = []
    out.append('## Report Diderotly\n')
    for p in s['partite']:
        out.append(f'- Partita del {dt.date.fromisoformat(p["data"]):%d/%m/%Y}: **{p["voce"]}** ({p["categoria"]}), '
              f'difficoltà {" → ".join(f"{d:g}" for d in p["difficolta"])}')
    for x in s['scartate']:
        out.append(f'- Voce scartata: {x["voce"]} ({x["motivo"]})')
    out.append(f'- Esito: {a.esito}' + (f' · {riga["note"]}' if riga['note'] else ''))
    out.append('\n| Consumo | Questa esecuzione | Ultimi 7 giorni |\n|---|---|---|')
    out.append(f'| Esecuzioni | 1 | {len(sett)} |')
    out.append(f'| Partite preparate | {riga["partite"]} | {int(somma(sett, "partite", int))} |')
    out.append(f'| Durata | {durata:g} min | {somma(sett, "durata_min"):g} min |')
    out.append(f'| Testo letto | {s["caratteri_letti"]:,} caratteri | {int(somma(sett, "caratteri_letti", int)):,} caratteri |'.replace(',', '.'))
    out.append(f'| Token stimati (parte variabile) | ~{token:,} | ~{int(somma(sett, "token_stimati", int)):,} |'.replace(',', '.'))
    out.append('\nLa stima conta solo il testo letto e scritto per le domande; il consumo reale del piano '
          '(che include anche il lavoro della sessione) è in claude.ai > Impostazioni > Utilizzo.')
    report = '\n'.join(out)
    s['registrato'] = True
    s['report'] = report
    salva_sessione(s)
    print(report)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description='Strumenti dell\'agente Diderotly')
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('stato').set_defaults(f=cmd_stato)
    sp.add_parser('pesca').set_defaults(f=cmd_pesca)
    p = sp.add_parser('scarica')
    p.add_argument('--json', help='usa una risposta dell\'API già salvata (per le prove)')
    p.set_defaults(f=cmd_scarica)
    p = sp.add_parser('scarta')
    p.add_argument('motivo')
    p.set_defaults(f=cmd_scarta)
    p = sp.add_parser('valida')
    p.add_argument('file', nargs='?', default=DOMANDE)
    p.set_defaults(f=cmd_valida)
    p = sp.add_parser('scrivi')
    p.add_argument('--data', required=True)
    p.add_argument('file', nargs='?', default=DOMANDE)
    p.set_defaults(f=cmd_scrivi)
    p = sp.add_parser('registro')
    p.add_argument('--esito', default='ok')
    p.add_argument('--note', default='')
    p.set_defaults(f=cmd_registro)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
