"""Login ad Argo (portale famiglia / DiDUP) con codice scuola, utente e password.

Fa gli stessi passaggi della libreria `argofamiglia` (OAuth2 con PKCE, come l'app DiDUP) ma segue anche
la pagina intermedia che Argo ora mostra al posto dell'ultimo reindirizzamento: «Accesso completato ...
Continua». La libreria, ferma al 2023, cercava l'intestazione Location in quella pagina, non la trovava
e il login falliva con l'errore `'location'`.

Nei messaggi di errore e nel registro non finiscono mai password, codici di accesso o token: gli indirizzi
vengono ridotti a host, percorso e NOMI dei parametri.
"""
import base64
import html
import re
import secrets
import time
from hashlib import sha256
from urllib.parse import parse_qs, urljoin, urlsplit

import requests

try:  # stessi valori della libreria, cosi' restano allineati
    from argofamiglia import auth as _auth
    from argofamiglia.CONSTANTS import USER_AGENT
    CHALLENGE_URL = _auth.CHALLENGE_URL
    LOGIN_URL = _auth.LOGIN_URL
    TOKEN_URL = _auth.TOKEN_URL
    REDIRECT_URI = _auth.REDIRECT_URI
    CLIENT_ID = _auth.CLIENT_ID
except Exception:  # pragma: no cover
    CHALLENGE_URL = "https://auth.portaleargo.it/oauth2/auth"
    LOGIN_URL = "https://www.portaleargo.it/auth/sso/login"
    TOKEN_URL = "https://auth.portaleargo.it/oauth2/token"
    REDIRECT_URI = "it.argosoft.didup.famiglia.new://login-callback"
    CLIENT_ID = "72fd6dea-d0ab-4bb9-8eaa-3ac24c84886c"
    USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/106.0.0.0 Safari/537.36")

# API REST di Argo. Dal 17 novembre 2026 l'indirizzo dell'app (quello della libreria argofamiglia) risponde
# 503 ai programmi che non sono l'app ufficiale, qualunque intestazione si mandi. Il portale web «Famiglia»
# (didUP Famiglia Web) serve gli stessi dati con gli stessi percorsi e lo stesso token OAuth: si usa quello,
# con le intestazioni che manda il portale. L'indirizzo dell'app resta come ultima possibilita'.
ENDPOINT_FAMIGLIA = "https://didattica.portaleargo.it/famiglia/api/"
ENDPOINT_APP = "https://www.portaleargo.it/appfamiglia/api/rest/"
INDIRIZZI_API_NOTI = (ENDPOINT_FAMIGLIA, ENDPOINT_APP)
ARGO_CLIENT_VERSION = "4.1.0"   # versione di didUP Famiglia Web che il portale dichiara nelle richieste
_endpoint_attivo = ENDPOINT_FAMIGLIA
_cod_min_profili = {}           # token del profilo -> codice scuola (codMin) che Argo associa a quel profilo
PAUSA_RIPROVA = 2   # secondi prima di riprovare dopo un errore 5xx di Argo

MAX_PASSAGGI = 15
_CODICE_RE = re.compile(r"[?&#]code=([0-9a-zA-Z._\-]+)")
_SCHEMA_APP_RE = re.compile(r"""[A-Za-z][A-Za-z0-9+.\-]*://login-callback\?[^"'\s<>\\]+""")
_META_REFRESH_RE = re.compile(r"""<meta[^>]+http-equiv\s*=\s*["']?refresh["']?[^>]*content\s*=\s*["'][^"']*?url\s*=\s*([^"'>\s]+)""", re.I)
_JS_LOCATION_RE = re.compile(r"""(?:location(?:\.href)?\s*=\s*|location\.(?:replace|assign)\(\s*)["']([^"']+)["']""", re.I)
_ANCHOR_RE = re.compile(r"""<a\b[^>]*\bhref\s*=\s*["']([^"']+)["'][^>]*>(.*?)</a>""", re.I | re.S)


class ArgoLoginError(Exception):
    """Login ad Argo non riuscito: il messaggio e' pensato per essere letto da una persona."""


def _indirizzi_api():
    """L'indirizzo attivo per primo, poi gli altri noti (senza doppioni)."""
    risultato = [_endpoint_attivo]
    for base in INDIRIZZI_API_NOTI:
        if base not in risultato:
            risultato.append(base)
    return risultato


def intestazioni_api(access_token, token_profilo=None, cod_min=None):
    """Intestazioni delle richieste all'API di Argo, come le manda il portale web «Famiglia».
    `token_profilo` (x-auth-token) e `cod_min` (x-cod-min) servono per le richieste legate a un profilo."""
    h = {"User-Agent": USER_AGENT, "Content-Type": "Application/json", "Accept": "Application/json",
         "Authorization": "Bearer " + access_token,
         "argo-client-version": ARGO_CLIENT_VERSION, "os-type": "WEB"}
    if token_profilo:
        h["x-auth-token"] = token_profilo
    if cod_min:
        h["x-cod-min"] = cod_min
    return h


def cod_min_di(token_profilo):
    """Codice scuola (codMin) che Argo ha indicato per quel profilo, se lo ha indicato."""
    return _cod_min_profili.get(token_profilo)


def _sicuro(url):
    """Indirizzo senza valori: host + percorso + NOMI dei parametri (mai codici o token)."""
    p = urlsplit(url or "")
    nomi = ",".join(sorted(parse_qs(p.query).keys()))
    base = f"{p.scheme}://{p.netloc}{p.path}" if p.scheme else (url or "")[:80]
    return base + (f" [parametri: {nomi}]" if nomi else "")


def _codice(url):
    m = _CODICE_RE.search(url or "")
    return m.group(1) if m else None


def _decodifica(testo):
    t = html.unescape(testo or "")
    for a, b in (("\\/", "/"), ("\\u0026", "&"), ("\\u003d", "="), ("\\x26", "&"), ("\\x3d", "=")):
        t = t.replace(a, b)
    return t


def _prossimo_indirizzo(testo, base):
    """Cerca nella pagina intermedia dove Argo manda l'app: l'indirizzo dell'app con il codice,
    un meta refresh, uno script con location=..., oppure il link «Continua». None se non trova niente."""
    t = _decodifica(testo)
    candidati = [m.group(0) for m in _SCHEMA_APP_RE.finditer(t)]
    candidati += [urljoin(base, m.group(1)) for m in _META_REFRESH_RE.finditer(t)]
    candidati += [urljoin(base, m.group(1)) for m in _JS_LOCATION_RE.finditer(t)]
    for href, etichetta in _ANCHOR_RE.findall(t):
        if re.search(r"continu|prosegui|torna|app", re.sub(r"<[^>]+>", " ", etichetta), re.I) or "login-callback" in href:
            candidati.append(urljoin(base, href))
    visti = []
    for c in candidati:
        if c not in visti:
            visti.append(c)
    for c in visti:             # prima chi contiene gia' il codice
        if _codice(c):
            return c
    for c in visti:
        if c.startswith(("http://", "https://")):
            return c
    return None


def _descrivi(r):
    """Breve descrizione della pagina ricevuta (titolo e inizio del testo), per i messaggi di errore."""
    testo = r.text or ""
    m = re.search(r"<title[^>]*>(.*?)</title>", testo, re.I | re.S)
    titolo = re.sub(r"\s+", " ", m.group(1)).strip()[:80] if m else "senza titolo"
    pulito = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", testo, flags=re.S | re.I)
    pulito = re.sub(r"\s+", " ", html.unescape(pulito)).strip()[:140]
    return f"HTTP {r.status_code}, «{titolo}»: {pulito}"


def login(school, username, password, timeout=30, log=None):
    """Login con utente e password. Ritorna (token, tokens) come `codeChallengeLogin` della libreria:
    `token` e' l'x-auth-token del primo profilo, `tokens` contiene access_token e refresh_token.
    `log`, se dato, riceve una riga per passaggio (senza dati sensibili)."""
    def nota(testo):
        if log:
            log(testo)

    verifier = secrets.token_hex(64)
    challenge = base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).replace(b"=", b"").decode()
    params = {
        "redirect_uri": REDIRECT_URI, "client_id": CLIENT_ID, "response_type": "code", "prompt": "login",
        "state": secrets.token_urlsafe(32), "scope": "openid offline profile user.roles argo",
        "code_challenge": challenge, "code_challenge_method": "S256",
    }
    s = requests.Session()

    r = s.get(CHALLENGE_URL, params=params, timeout=timeout)
    nota(f"1 richiesta di accesso: HTTP {r.status_code} {_sicuro(r.url)}")
    m = re.search(r"login_challenge=([0-9a-f]+)", r.url)
    if not m:
        raise ArgoLoginError(f"Argo non ha avviato il login (manca login_challenge). {_descrivi(r)}")

    dati = {"challenge": m.group(1), "client_id": CLIENT_ID, "prefill": "true", "famiglia_customer_code": school,
            "username": username, "password": password, "login": "true"}
    r = s.post(LOGIN_URL, data=dati, allow_redirects=False, timeout=timeout)
    nota(f"2 invio credenziali: HTTP {r.status_code} Location: {'si' if 'Location' in r.headers else 'no'}")
    if "Location" not in r.headers:
        raise ArgoLoginError("Argo ha rifiutato le credenziali (codice scuola, utente o password): "
                             "controlla di riuscire ad accedere al portale con gli stessi dati")

    loc = urljoin(r.url, r.headers["Location"])
    visitati = set()
    for passo in range(3, MAX_PASSAGGI + 3):
        codice = _codice(loc)
        if codice:
            nota(f"{passo} trovato il codice di accesso: {_sicuro(loc)}")
            break
        errore = parse_qs(urlsplit(loc).query).get("error")
        if errore:
            raise ArgoLoginError(f"Argo ha rifiutato l'accesso ({errore[0]})")
        if not loc.startswith(("http://", "https://")):
            raise ArgoLoginError(f"Reindirizzamento inatteso verso {_sicuro(loc)}")
        if loc in visitati:
            raise ArgoLoginError(f"Il login di Argo gira in tondo su {_sicuro(loc)}")
        visitati.add(loc)
        r = s.get(loc, allow_redirects=False, timeout=timeout)
        nota(f"{passo} HTTP {r.status_code} {_sicuro(r.url)}")
        if "Location" in r.headers:
            loc = urljoin(r.url, r.headers["Location"])
            continue
        prossimo = _prossimo_indirizzo(r.text, r.url)
        if prossimo is None:
            raise ArgoLoginError("Argo ha risposto con una pagina che non so seguire. " + _descrivi(r))
        nota(f"{passo} pagina intermedia, passaggio successivo: {_sicuro(prossimo)}")
        loc = prossimo
    else:
        raise ArgoLoginError("Troppi passaggi senza arrivare al codice di accesso")

    tokens = s.post(TOKEN_URL, data={
        "code": codice, "grant_type": "authorization_code", "redirect_uri": REDIRECT_URI,
        "code_verifier": verifier, "client_id": CLIENT_ID}, timeout=timeout).json()
    if not isinstance(tokens, dict) or "access_token" not in tokens:
        motivo = tokens.get("error") if isinstance(tokens, dict) else "risposta inattesa"
        raise ArgoLoginError(f"Argo ha rifiutato lo scambio del codice ({motivo})")
    nota("scambio del codice riuscito (token ottenuto)")

    dati = profili(tokens["access_token"], timeout=timeout)
    nota(f"profilo ottenuto da {_percorso(_endpoint_attivo)} (token non mostrato)")
    return dati[0]["token"], tokens


def endpoint_attivo():
    """Indirizzo dell'API REST di Argo che ha risposto per ultimo (all'inizio quello della libreria)."""
    return _endpoint_attivo


def _applica_endpoint():
    """Le chiamate fatte dalla libreria (dashboard, ...) usano il suo ENDPOINT: lo allineiamo a quello attivo."""
    try:
        import argofamiglia.argofamiglia as _lib
        _lib.ENDPOINT = _endpoint_attivo
    except Exception:  # libreria assente: ci pensa il nostro codice
        pass


def _corpo_login(base):
    """Il portale web chiede il profilo con un corpo vuoto; l'app (indirizzo vecchio) con un identificativo."""
    if base == ENDPOINT_APP:
        return {"clientID": secrets.token_urlsafe(64), "lista-x-auth-token": "[]",
                "x-auth-token-corrente": "null", "lista-opzioni-notifiche": "{}"}
    return {}


def _percorso(base):
    p = urlsplit(base)
    return f"{p.netloc}{p.path}"


def profili(access_token, timeout=30):
    """Chiede ad Argo i profili dell'account (uno per figlio: la schermata «Scelta profilo» di DiDUP).

    Prova prima l'indirizzo che ha funzionato l'ultima volta (all'inizio quello del portale web «Famiglia»;
    da meta' novembre 2026 quello dell'app risponde 503) e, se Argo risponde con un errore, gli altri indirizzi
    noti. Un errore del server (5xx) sul primo indirizzo viene riprovato una volta dopo una breve pausa.
    Ritorna la lista `data` della risposta. Se nessun indirizzo risponde, il messaggio dice cosa ha risposto
    Argo (mai il token)."""
    global _endpoint_attivo
    errori = []
    for posizione, base in enumerate(_indirizzi_api()):
        for tentativo in ((1, 2) if posizione == 0 else (1,)):
            try:
                r = requests.post(base + "login", timeout=timeout, headers=intestazioni_api(access_token),
                                  json=_corpo_login(base))
            except requests.RequestException as e:
                errori.append(f"{_percorso(base)}: {type(e).__name__}")
                break
            try:
                dati = r.json()["data"]
                dati[0]["token"]
            except Exception:
                errori.append(f"{_percorso(base)}: {_descrivi(r)}")
                if 500 <= r.status_code < 600 and tentativo == 1:
                    time.sleep(PAUSA_RIPROVA)
                    continue
                break
            if base != _endpoint_attivo:
                print(f"[ARGO] L'API di Argo ora risponde su {_percorso(base)} (prima {_percorso(_endpoint_attivo)})")
            _endpoint_attivo = base
            _applica_endpoint()
            for profilo in dati:
                if isinstance(profilo, dict) and profilo.get("token") and profilo.get("codMin"):
                    _cod_min_profili[profilo["token"]] = profilo["codMin"]
            return dati
    raise ArgoLoginError("Argo non ha restituito il profilo dopo il login (" + " | ".join(errori) + ")")
