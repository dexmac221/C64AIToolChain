# Diario di sviluppo — Codex / C64AIToolChain

## 2026-09-05 — Accordo e punto di partenza

Obiettivo concordato: consolidare la toolchain, quindi sviluppare da zero un
gioco paragonabile a IRON VEIN. Il diario serve come materiale verificabile
per un futuro articolo su Towards AI. Non è una dichiarazione di superiorità:
il confronto richiederà misure e valutazione del giocatore.

### Analisi iniziale

- Sintassi Python: 26 file validi.
- Build isolate in `/tmp/c64-analysis-4l18oo66`: Snake, Dreadline, ION RIFT,
  IRON VEIN compilano. Non è stata verificata la giocabilità.
- Sei PRG campionati dichiarano SYS 2061 ($080D); il reload usa $0810.
- Un monitor simulato con risposte vuote produce un falso successo del reload.
- Il parser converte risposte vuote in zeri; il caricatore di policy accetta
  una stringa in un campo numerico; System 1 non rilegge le policy nel loop.
- Esistono modifiche dell'utente e file non tracciati, inclusi i controller:
  conservarli e non attribuirli a questo lavoro.

### Piano autorizzato

1. Correggere reload, acquisizione e policy con test di regressione.
2. Consolidare il trasporto VICE dove necessario, documentare dipendenze.
3. Registrare esattamente verifiche effettuate e limiti ancora aperti.
4. Progettare il nuovo gioco senza copiare motore, livelli o asset di IRON VEIN.

### Criteri del successivo confronto

Stessa configurazione PAL/VICE, velocità 100%, warp disattivato; distinguere
frame del gioco da campioni del monitor e tempo emulato da tempo reale.
Misurare frame persi, costo massimo per frame, carico di nemici e proiettili,
latenza dei comandi, memoria e comportamento agli inversioni dello scrolling.
Valutare separatamente leggibilità, controlli, difficoltà e divertimento.
Le misure iniziali di IRON VEIN vanno ripetute con lo stesso protocollo prima
di qualsiasi confronto quantitativo. I numeri nel suo diario sono storici.

Il nuovo gioco non è ancora implementato. Nome e ambientazione sono aperti;
il primo traguardo sarà un prototipo misurabile di scrolling in otto direzioni.


## 2026-09-05 — Toolchain, primo intervento e regressione del monitor

### Modifiche effettuate

- `reload_game.py`: riconoscimento del SYS letterale del PRG, override esplicito
  per altri formati, controllo dei confini, confronto completo dei byte caricati
  in RAM. Nessun successo su risposta vuota. L'avvio dichiara una richiesta di
  esecuzione, non certifica che il gioco funzioni. Errori nella transazione di
  reload causano un reset di recupero, non l'avvio di byte non verificati.
- `ai_toolchain.py`: riuso del loader verificato; avvio con limite 100% e warp off.
- `vice_monitor.py`: client condiviso da reload e controller; errori per dump
  incompleti; timeout e buffer limitati; handshake esplicito per distinguere il
  prompt iniziale dalla risposta al comando.
- `policy_io.py`, System 1/2: validazione dei tipi/intervalli, pubblicazione JSON
  atomica, adozione delle policy nel loop e conservazione dell'ultima valida
  durante modifiche errate. PyTorch separato in una dipendenza opzionale.
- Rilascio dei comandi: azzeramento reale del byte $033C all'uscita del controller.
- Launcher: opzioni anti-warp applicate dopo gli argomenti extra; `VICE_SPEED=0`
  rifiutato perché significa velocità illimitata. Ripulita anche la variabile GTK
  relativa ai pixbuf. Un VICE_SPEED positivo diverso da 100 resta un override esplicito.
- Test standard-library e workflow CI predisposti; guide aggiornate. Il workflow
  GitHub non è stato eseguito sul servizio né pubblicato durante questa sessione.

### Errore introdotto da Codex e segnalato dall'utente

La prima versione della correzione separava caricamento/verifica e avvio in due
connessioni TCP. La prima veniva chiusa mentre VICE era ancora nel monitor.
I test unitari passavano; il primo test reale verificava i byte e inviava l'avvio,
ma NON controllava che il monitor tornasse a rispondere. Quel test era insufficiente.

L'utente ha osservato VICE impazzire e andare velocissimo. I log dei test mostrano
un ciclo di `vice_network_send: internal error` e `Sync reset`. Sono conservati
conteggi in [incident-before-fix.json](articles/codex-evidence/incident-before-fix.json).
Non ho misurato la velocità emulata durante il guasto: non posso attribuire
l'accelerazione percepita all'attivazione di warp. Il ciclo di errori è confermato.

Un test controllato ha mantenuto la stessa connessione fino a `g 080d`: il monitor
ha continuato a rispondere, senza errori di rete. La correzione definitiva usa
una transazione con vita esplicita: carica, verifica e avvia sulla stessa socket.
In uscita esegue x/g/reset prima della chiusura e drena la risposta finale.
È stato corretto anche un prompt iniziale ritardato che poteva essere scambiato
per conferma del primo comando, facendo slittare le risposte successive.

Conseguenza deliberata: `--once` e gli interrupt `stop` non lasciano più VICE
pausato dopo la terminazione del controller. Lo stato viene catturato in pausa,
poi VICE riprende prima che si chiuda la connessione. Si ispeziona la cattura.

### Verifiche dopo la correzione

- Suite: 18 test passati, inclusi connessione unica, prompt ritardato, cleanup
  dopo errore, mancato avvio su dati incompleti, policy nel loop e rilascio input.
- VICE 3.7.1, PAL, speed 100, warp off, autostart-warp off, porta isolata 6521.
- Reload sequenziali di Snake, Dreadline, ION RIFT, IRON VEIN: byte verificati,
  monitor reattivo dopo l'avvio, quattro screenshot prodotti.
- Velocità da delta STOPWATCH / tempo monotono, rispetto a 985248 cicli/s PAL:
  test brevi 102,26–102,90%; prova di 10,0201 s su IRON VEIN: 100,55%.
  I campioni brevi includono l'effetto della sincronizzazione del monitor;
  non sono misure di frame rate o prestazioni del motore del gioco.
- Test espliciti di uscita da cattura pausata e reset dopo errore: monitor
  nuovamente raggiungibile. Zero errori `vice_network_send` nel test completo.
- VLM locale `gemma4:e4b-it-qat`: nessuna corruzione/crash evidente nelle quattro
  immagini secondo la risposta salvata. È un controllo visivo limitato: la
  descrizione di Snake è molto scarna e non dimostra la giocabilità. Nessuna
  conclusione su fluidità, animazione o qualità del gioco da questi screenshot.
- Le istanze VICE di test sono state terminate tramite i rispettivi processi;
  nessun `pkill` globale. I binari dei giochi dell'utente non sono stati riscritti.

Prove: [smoke test](articles/codex-evidence/vice-smoke.json),
[campione lungo](articles/codex-evidence/speed-long.json),
[analisi VLM](articles/codex-evidence/vlm-reload-review.json).

### Limiti e prossimo traguardo

Il client condiviso copre reload e controller; i vecchi strumenti di screenshot
hanno ancora il proprio trasporto. Non è stata certificata ogni combinazione
VICE/ROM/gioco. Il controllo neurale non è stato addestrato né valutato; la
validazione delle policy non prova la qualità strategica di System 2.

A questo punto della cronologia il nuovo gioco non era ancora iniziato. Prima del confronto vanno definiti e
misurati scenario, percorso e carico uguali per entrambi i motori. Per l'articolo,
questo episodio va incluso: un agente può introdurre un guasto proprio mentre
rende più rigorosa la verifica, e il feedback dell'utente può rivelare un test
che non copriva il comportamento reale.


## 2026-09-05 — DEEP SIGNAL, nuovo gioco da zero

Realizzato un primo livello giocabile in `deep_signal/`: motore C/6502,
charset e sprite originali generati da Python, scrolling hardware X/Y,
piattaforme, droni, sparo, tre ripetitori, checkpoint, sconfitta e vittoria.
Nessun codice del motore IRON VEIN riutilizzato. Si riusano gli strumenti
cc65, VICE e monitor consolidati in questa sessione.

Il primo tentativo era fuori budget (37.745 cicli nel tratto profilato) e la
demo non riusciva a finire. Il diario specifico conserva le iterazioni:
porting delle routine critiche in Assembly, correzione di un input GIÙ
anticipato che faceva cadere il bot dalla piattaforma, sincronizzazione
tra main e IRQ e rifinitura grafica dopo controllo visivo.

La versione misurata completa la missione con tre ripetitori, 450 aggiornamenti,
163 redraw, zero scadenze IRQ mancate e massimo profilato di 18.057 cicli.
Il tratto cronometrato esclude telemetria e commit IRQ; il budget PAL completo
è 19.656 cicli. Caricamento, schermate e otto aggiornamenti iniziali sono
esclusi dalla misura. La scansione indipendente della camera ha coperto otto
direzioni e 24 campioni, senza differenze di schermo/mappa o fine scrolling.

Questi risultati non stabiliscono superiorità rispetto a IRON VEIN: qui ci
sono quattro droni, un proiettile e un HUD a due sprite, senza boss o
multiplexer. È un compromesso deliberato da confrontare con criteri uguali.

[Gioco e istruzioni](deep_signal/README.md) ·
[Diario dettagliato](deep_signal/DEVLOG.md) ·
[Misure finali](deep_signal/evidence/final/results.json) ·
[Otto direzioni](deep_signal/evidence/directions/results.json) ·
[Controllo visivo](deep_signal/evidence/final/vision.json).

La prova delle regole via input diagnostici ha verificato movimento, salto,
proiettile, sconfitta provocata e restart. L'automazione della tastiera GUI
con xdotool è risultata inconcludente: non viene dichiarata verificata la
tastiera fisica. Esiti in [controls/results.json](deep_signal/evidence/controls/results.json).
Prodotta anche una [GIF della missione](deep_signal/deep_signal.gif), campionata
a 8 Hz nominali, con pause del monitor: è materiale illustrativo per l'articolo.
