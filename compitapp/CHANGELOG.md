# Changelog

## 2.1.5

- **Di nuovo i dati dal registro: passaggio all'API del portale web «Famiglia».** Dal 17 novembre 2026 Argo risponde `HTTP 503` («Service Temporarily Unavailable») a chi chiede il profilo all'indirizzo dell'app DiDUP (`www.portaleargo.it/appfamiglia/api/rest/`, quello usato dalla libreria `argofamiglia`) e non è l'app ufficiale, qualunque intestazione si mandi. Il portale web didUP Famiglia serve gli stessi dati con gli stessi percorsi e lo stesso token di accesso: ora CompitAPP usa `didattica.portaleargo.it/famiglia/api/` con le intestazioni che manda il portale (`argo-client-version`, `os-type`) e con il codice scuola (`x-cod-min`) che Argo indica nel profilo. Lo stesso indirizzo vale per compiti, voti, assenze, bacheca, orario e allegati, e per l'accesso con SPID/CIE.
- L'indirizzo dell'app resta come ultima possibilità, se un giorno quello del portale non rispondesse.
- **Meno richieste quando Argo rifiuta il login.** Dopo un login fallito CompitAPP aspetta 5 minuti prima di riprovare, invece di tentare di nuovo a ogni sincronizzazione (compiti, voti, assenze, bacheca): tante richieste ravvicinate a un Argo che già rifiuta non aiutano. Il messaggio nel registro dice quando si riprova.
- Se nessun indirizzo risponde, nel registro compare cosa ha risposto Argo (codice, titolo e inizio pagina), senza mai scrivere password, codici o token.
- **Verificato su un account reale il 1° dicembre 2026**: dopo l'aggiornamento il login riesce e i dati tornano a essere letti (i sensori dei compiti di oggi e di domani si aggiornano di nuovo). Se in futuro Argo cambiasse ancora qualcosa, il registro dice quale indirizzo ha risposto e come.
- Grazie ai progetti [didupAPI-wrapper](https://github.com/Rocciadura/didupAPI-wrapper), [portaleargo-api](https://github.com/DanielVd/portaleargo-api) e [minerva-android](https://github.com/lpaladini1980/minerva-android), che hanno incontrato lo stesso blocco dal 17 novembre e hanno documentato il passaggio all'API del portale web «Famiglia»: da lì vengono l'indirizzo, le intestazioni e il codice scuola del profilo usati in questa versione.

## 2.1.4

- **Nessun dato dal registro: Argo rispondeva errore 503 alla richiesta del profilo.** Dalla metà di novembre il login andava a buon fine, ma subito dopo Argo rispondeva `HTTP 503` all'indirizzo dell'API usato dalla libreria (`/appfamiglia/`), così non arrivavano più compiti, voti, bacheca e orario e nel registro compariva `Argo non ha restituito il profilo dopo il login (HTTP 503)`. Ora l'app, se l'indirizzo che usa risponde con un errore, prova anche quello del portale web «Famiglia» (`/famiglia/`) e da quel momento usa quello che funziona, anche per le richieste della dashboard.
- Un errore passeggero del server di Argo (5xx) viene riprovato una volta dopo due secondi prima di passare all'indirizzo successivo.
- Se nessun indirizzo risponde, nel registro compare cosa ha risposto Argo (codice, titolo e inizio della pagina) per ciascun indirizzo provato, senza mai scrivere password, codici o token. Così, se Argo cambia ancora qualcosa, si capisce subito dove.
- Vale anche per l'accesso con SPID/CIE e per la scelta del profilo con più figli.

## 2.1.3

- **Corretto il login con utente e password, che da fine ottobre non funzionava più** (nel registro compariva `Errore sessione ...: 'location'` e non arrivava più nessun dato). Argo ha aggiunto, alla fine dell'accesso, una pagina intermedia «Accesso completato ... Continua» al posto del reindirizzamento diretto, e la libreria usata finora non la sa seguire. CompitAPP ora fa il login da solo e segue anche quella pagina.
- Se Argo rifiuta il login, nel registro compare un messaggio chiaro (credenziali rifiutate, pagina inattesa, ...) al posto di `'location'`, senza mai scrivere password, codici o token.
- Non cambia niente nella configurazione: stessi campi, stesso accesso con SPID.

## 2.1.2

- **Corretti i promemoria (e altre voci) che arrivavano ripetuti su Telegram ogni 30 minuti.** Un promemoria, una nota o un argomento con un testo lungo (oltre 200 caratteri) non veniva riconosciuto come già salvato, quindi a ogni sincronizzazione ne nasceva una copia e, per promemoria e note, partiva una nuova notifica. Lo stesso valeva per compiti molto lunghi (oltre 500 caratteri). Ora il controllo usa lo stesso testo che viene salvato.
- Al primo avvio con questa versione le copie già accumulate vengono cancellate (si tiene la più vecchia, quella già notificata): niente notifiche in più.
- Grazie a @JackMorens per la segnalazione e per aver individuato la causa nel codice.

## 2.1.1

- Riorganizzazione interna del codice: la parte che parla con Argo è ora un «connettore» separato, così in futuro si potranno aggiungere altri registri elettronici. Per te non cambia niente: accesso con password, accesso con SPID, più figli sullo stesso account, medie e pulizia dei dati funzionano come prima.
- Grazie a @Gianlu1107 per la riorganizzazione.

## 2.1.0

- **Accesso con SPID/CIE (sperimentale).** Per le scuole che hanno tolto l'accesso con utente e password. Nella configurazione dello studente scegli `accesso: spid` (username e password non servono), poi apri la pagina **Configurazione → Collega con SPID**: l'app genera un link, tu accedi con SPID da un computer, copi l'indirizzo finale e lo incolli. Da lì in poi l'app rinnova da sola l'accesso e salva ogni nuovo token di rinnovo subito, in uno spazio privato dell'add-on. Se Argo rifiuta il rinnovo, lo studente risulta «da ricollegare» e i genitori ricevono un solo avviso su Telegram. Non ancora provato a lungo su un account reale: per ora è sperimentale e non si sa quanto duri la catena di rinnovi oltre i 4 giorni circa verificati.

## 2.0.5

- Più figli con lo stesso accesso: pulizia una tantum dei dati del secondo figlio (e successivi). Chi aveva già usato una versione precedente con `alunno` 2 poteva avere nel database compiti, voti e lezioni del primo figlio mescolati a quelli giusti (compiti doppi, orario sbagliato) e nessuna versione li ripuliva. Al primo avvio con questa versione i dati vengono cancellati e riletti da capo; i compiti non ancora scaduti possono arrivare di nuovo una volta su Telegram.

## 2.0.4

- Più figli con lo stesso accesso: se per un figlio (alunno 2, 3…) l'app aveva già salvato dati prima di conoscere il profilo giusto, quei dati erano del primo figlio e restavano a video anche dopo aver impostato `alunno`. Al primo avvio con questa versione vengono cancellati e riletti da capo, senza notifiche.

## 2.0.3

- **Media dei voti uguale a quella di DiDUP.** L'app ora usa le medie calcolate da Argo (generale e per materia), che escludono i voti «non fa media», invece di calcolarle da sola. Se Argo non le manda, si usa il calcolo di prima. Le medie mostrano due decimali (es. 8,15). Contributo di [@CGCM2025](https://github.com/CGCM2025), grazie!
- Cambiando il campo `alunno` di uno studente, i dati salvati del profilo precedente vengono cancellati e l'anno scolastico viene riletto da capo senza notifiche (prima restavano i dati dell'altro bambino).
- Il pulsante di azzeramento del database ora azzera anche i segni di «storico già caricato», quindi dopo lo svuotamento viene riletto tutto l'anno e non solo gli ultimi 7 giorni.
- Nei registri, una volta per studente, compaiono i campi di un voto come arrivano da Argo: aiuta a capire come vengono segnati i voti «non fa media».

## 2.0.2

- Più figli con lo stesso accesso DiDUP (quello in cui, dopo il login, compare la schermata «Scelta profilo»): il campo `alunno` ora sceglie davvero il profilo. Prima l'app usava sempre il primo profilo, quindi entrambi i figli mostravano gli stessi dati. Nei registri, all'avvio, compare l'elenco dei profili trovati (`profilo 1: …`, `profilo 2: …`) e quale viene usato.

## 2.0.1

- Card: il popup ora si apre al centro dello schermo anche con i temi «a vetro» (prima restava tagliato dentro la card). Si chiude toccando fuori, con la X o con Esc.
- Card: il nome dello studente può essere anche solo il primo (es. `Luigi` per `Luigi di Grazia`) se è l'unico a cominciare così; in alternativa si può indicare il nome esatto del sensore con `entity_slug`.

## 2.0.0

- **Nuova card per la dashboard di Home Assistant** (`custom:compitapp-card`), inclusa nell'app e senza dipendenze da HACS: tessere per compiti di oggi e domani, ultimo voto, media, assenze e bacheca. **Toccando una tessera si apre un popup** con il dettaglio: compiti materia per materia, voti con commento, media per materia, assenze da giustificare, comunicazioni. Con più figli ci sono i pulsanti per passare dall'uno all'altro.
- All'avvio l'app copia la card in `/config/www/compitapp/`. Una sola volta devi aggiungerla come risorsa (`/local/compitapp/compitapp-card.js`, tipo «Modulo JavaScript»): istruzioni complete nel README.
- I sensori ora hanno gli elenchi come attributi (`elenco`, `medie`): utili anche per automazioni, notifiche e card tue.
- README riscritto: panoramica, installazione della card, più figli con lo stesso account, esempi di automazioni, FAQ.

## 1.0.14

- Più figli con lo stesso account DiDUP: nuovo campo facoltativo `alunno` dentro ogni studente (1 = primo figlio, 2 = secondo, come nell'app DiDUP). Prima i dati dei figli si mescolavano e su Telegram arrivavano gli stessi compiti. Nei registri l'app avvisa se l'account contiene più alunni e il campo non è compilato.
- I registri non stampano più le password degli studenti all'avvio.

## 1.0.13

- Corretto il problema per cui voti, assenze e media risultavano sempre a zero / N/D: l'app leggeva i nomi dei campi di una vecchia versione di Argo. Ora legge `voti` e `appello` (assenze, ritardi, uscite) e, per sicurezza, anche i vecchi nomi.
- Le annotazioni dei docenti senza voto (valore 0) non vengono più contate come voti: non abbassano più la media e non fanno scattare avvisi di voto basso. Quelle già salvate vengono ripulite in automatico.
- Le comunicazioni in bacheca senza titolo non vengono più scartate (come titolo si usa la categoria).
- Grazie a chi ha segnalato il problema e passato i nomi dei campi reali.

## 1.0.12

- Nei registri dell'app compare sempre quanti voti, assenze e comunicazioni arrivano da Argo e per quanti giorni (es. "Voti Nome: 5 ricevuti da Argo (ultimi 7 giorni)"), così si capisce subito se i dati arrivano o no.

## 1.0.11

- **Voti, assenze e comunicazioni di bacheca ora si caricano anche se precedenti all'installazione**: la richiesta ad Argo restituiva solo le novità di "oggi", quindi un voto o un'assenza compariva soltanto se inserito dopo l'avvio dell'app. Per questo molti vedevano sempre "N/D" e "0" nei sensori. Ora al primo avvio viene letto tutto l'anno scolastico e poi gli ultimi 7 giorni.
- **Nessuna notifica per lo storico**: il primo caricamento è silenzioso, quindi Telegram non viene riempito di voti e assenze vecchi. Le notifiche partono solo per le novità successive.
- **Sensori di Home Assistant aggiornati a fine sincronizzazione** (prima venivano aggiornati solo dopo i compiti, e non se quel giorno non c'erano compiti): ultimo voto, media, assenze e bacheca ora riflettono i dati più recenti.
- Il sensore "avvisi in bacheca" conta le comunicazioni degli ultimi 30 giorni.
- Letture da Argo più leggere: i dati ricevuti vengono riutilizzati per qualche secondo durante lo stesso ciclo.
- Nuova tabella `meta` nel database, creata in automatico (nessuna azione richiesta).

## 1.0.10

- Il recupero dello storico del registro parte subito (al primo controllo dopo l'avvio) invece di attendere fino a un'ora, e si ripete a ogni controllo finché l'archivio delle lezioni non ha almeno 10 giorni.
- Nei registri dell'app compare quanti giorni di lezioni restituisce Argo quando si chiede lo storico.

## 1.0.9

- **Orario completo fin dal primo avvio (tentativo)**: la lettura del registro chiedeva ad Argo solo le novità di oggi, quindi arrivava un solo giorno alla volta. Ora CompitAPP chiede anche i giorni passati (fino a 60 giorni, la prima volta) e ricostruisce subito l'orario completo. Se Argo non risponde in questo modo, usa il metodo precedente, che accumula un giorno alla volta.
- Dopo il primo recupero basta controllare gli ultimi giorni, così le richieste restano leggere.
- Nei registri dell'app compare quanti giorni di lezioni ha ricevuto da Argo.

## 1.0.8

- **Orario che si completa giorno dopo giorno**: Argo restituisce soltanto le lezioni degli ultimi giorni, quindi prima l'orario poteva mostrare un solo giorno e, aggiornandosi, perdere i precedenti. Ora CompitAPP conserva le lezioni viste e ricostruisce l'orario da tutto lo storico: ogni giorno di scuola ne aggiunge uno, e dopo circa una settimana è completo.
- Aggiornamento dell'orario più frequente (ogni ora invece che ogni 6) per non perdere le lezioni del giorno.
- Nei registri dell'app compare un riepilogo per capire cosa restituisce Argo (quante lezioni e di quali giorni).
- Nuova tabella `lezioni_registro` nel database, creata in automatico all'avvio (nessuna azione richiesta).

## 1.0.7

- **Descrizioni chiare nella configurazione**: ogni campo ora ha un nome comprensibile e una spiegazione con esempi (in particolare le frasi personalizzate del riepilogo serale, `reminder_testo_vuoto` e `reminder_testo_chiusura`).
- **Corretta l'opzione `reminder_mostra_orario`** (e `reminder_modalita`): tornava spenta dopo il riavvio perché era dichiarata facoltativa pur avendo un valore predefinito. Ora il valore scelto viene salvato. Se l'avevi attivata prima dell'aggiornamento, controllala e riattivala.
- Allineato lo stesso difetto anche al `chat_id` dello studente.

## 1.0.6

- **Chat ID Telegram per ogni studente**: nella lista `studenti` ogni figlio ha ora il campo facoltativo `chat_id`. Ogni ragazzo riceve solo le proprie notifiche (compiti, riepilogo serale, bacheca, promemoria), mai voti, assenze o note.
- **Corretto l'invio allo studente**: prima il chat ID dello studente veniva mostrato in configurazione ma i messaggi partivano solo verso i genitori. Ora arrivano anche allo studente, come descritto nel README.
- Il vecchio campo `studente_chat_id` continua a funzionare, ma solo se è configurato **un solo** studente.
- La pagina Configurazione mostra nome e chat ID dello studente selezionato.

## 1.0.5

- **Voti con la virgola** (es. 7,5): ora il colore (verde/giallo/rosso) viene calcolato correttamente, prima venivano sempre segnati come insufficienti.
- **Pagina Configurazione**: le "Statistiche database" ora mostrano i dati dello studente selezionato (prima erano sempre a zero).
- Aggiunti gli screenshot nel README.

## 1.0.4

- **Corretto il cambio tra più figli**: con due o più studenti configurati, toccare il nome del figlio faceva uscire dalla PWA e riapriva Home Assistant. Ora il cambio resta dentro CompitAPP e mantiene la pagina in cui ti trovi.
- I comandi Telegram `/resoconto` e `/voti` ora sono separati per studente (un messaggio per ciascun figlio, con il nome giusto).
- Rimosso un nome di studente scritto nel codice nel comando `/voti`.

## 1.0.3

- **Riepilogo serale intelligente**: in modalità `auto` (predefinita) il messaggio "Nessun compito per domani" non viene più inviato quando domani non è giorno di scuola. I giorni di scuola sono riconosciuti dalle lezioni del registro, quindi chi ha lezione il sabato continua a riceverlo; se ci sono compiti, il riepilogo parte sempre.
- **Riepilogo personalizzabile** dalla configurazione: `reminder_modalita` (auto / sempre / solo_con_compiti), `reminder_mostra_orario` (aggiunge l'orario di domani), `reminder_testo_vuoto` e `reminder_testo_chiusura` (frasi tue).
- **Sabato nell'orario**: se lo studente ha lezioni il sabato, compare nella pagina Orario e nel comando `/orario sab`.
- Le nuove opzioni sono facoltative: se non le tocchi, tutto funziona come prima (con il riepilogo `auto`).

## 1.0.2

- **Orario scolastico dinamico**: Argo non espone l'orario nella dashboard, quindi CompitAPP lo ricostruisce dalle lezioni del registro (ultime 3 settimane) e lo aggiorna da solo, anche a inizio anno scolastico.
- Pagina **Orario** e comando Telegram `/orario` leggono i dati dal database invece di un orario scritto nel codice.
- Anno scolastico e nome dello studente calcolati in automatico: niente più "2025/2026" e "Classe 3B" fissi.
- Gestione corretta di righe doppie, giornate corte (es. primi giorni di scuola) e supplenze isolate.
- Nuova tabella `orario` nel database (creata in automatico all'avvio, nessuna azione richiesta).
- Il campo `anno_scolastico` della configurazione non viene più usato.

## 1.0.1

- Versione precedente.
