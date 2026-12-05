# NOBODY: la soluzione

I comandi vanno scritti come sono, in inglese.

Dopo il titolo c'è il menu dei capitoli:
- scrivi il numero e RETURN, oppure solo RETURN per cominciare dal primo;
- ogni capitolo si può giocare da solo, già con gli oggetti che gli servono (dal II in poi hai il deck, e fino al V anche il respiratore).

Alla fine di un episodio il gioco passa da solo al successivo:
1. RETURN per chiudere l'episodio;
2. compare il cartello del nuovo episodio con l'introduzione;
3. RETURN di nuovo, e si comincia.

`restart` ricomincia l'episodio in corso; `menu` torna alla lista dei capitoli.

---

## Episodio I: Troia

### La via più corta (11 comandi)

```
unplug deck
take deck
open locker
wear mask
n
hack panel
d
d
hack horse
e
board ship
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1 | `unplug deck` | Server Hall | Stacchi il deck dal terminale: il trojan HORSE.EXE si ferma a metà riga. Funziona anche `pull cable`. |
| 2 | `take deck` | Server Hall | Prendi il deck. Se lo prendi prima di staccarlo, il gioco te lo impedisce. |
| 3 | `open locker` | Server Hall | Dentro l'armadietto c'è un respiratore. |
| 4 | `wear mask` | Server Hall | Lo indossi: lo prende da solo. Funzionano anche `wear respirator` e `put on mask`. |
| 5 | `n` | → Lift Lobby | Senza maschera il fumo ti ricaccia indietro. |
| 6 | `hack panel` | Lift Lobby | Il deck entra nel pannello di manutenzione e le porte dell'ascensore si aprono. Funziona anche `use deck on panel`. |
| 7 | `d` | → Lift Shaft | Ti aggrappi alla scala di servizio. Funziona anche `climb ladder`. |
| 8 | `d` | → Plaza of the Horse | Quaranta piani di pioli fino alla piazza. |
| 9 | `hack horse` | Plaza | Il cavallo olografico si impenna e tutti i droni puntano i fari su di lui. Funziona anche `use deck on horse`. |
| 10 | `e` | → The Docks | Prima del passo 9 i fari dei droni ti respingono. |
| 11 | `board ship` | The Docks | Fine dell'episodio. Funzionano anche `jump`, `go in` ed `enter ship`. |

Facoltativo, al molo: `talk to eurylochus`.

### Strada alternativa: il razzo di segnalazione

Invece di hackerare il cavallo puoi distrarre i droni con un razzo di segnalazione.

1. Dalla Server Hall vai a est nei tunnel di raffreddamento: `e`.
2. `open crate`, poi `take flare`.
3. Torna indietro con `w` e prosegui come sopra fino alla piazza.
4. Nella piazza: `light flare` e poi `throw flare`.

Accendilo solo quando sei nella piazza: brucia per pochi turni e poi si spegne per sempre.

### Morti da provare

- `jump` nel pozzo dell'ascensore.
- `swim`, `touch water` o `drink` nei tunnel: l'acqua è sotto tensione.

---

## Episodio II: The Lotus Den

Lotos è un porto franco. Tre dei tuoi uomini sono entrati nel Den e non ne sono più usciti: Elpenor, Polites e Perimedes. Ognuno va tirato fuori in un modo diverso.

Le due regole del Den:
- **Non respirare la nebbia rosa.** Senza respiratore, dopo pochi turni ti siedi e non ti alzi più. Il respiratore di Troia ce l'hai ancora in tasca: `wear respirator`.
- **Non collegare niente.** Nel Den ogni porta sogna. La prima volta PALLAS ti salva; la seconda no.

### La via più corta (28 comandi)

```
w
w
talk to cook
take coffee
e
wear respirator
n
e
give coffee to elpenor
w
n
push button
s
open drawer
take card
n
use card on chair
s
u
use card on door
n
turn poppy
s
take perimedes
d
s
e
close hatch
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1-2 | `w`, `w` | → Night Market | Dalla nave al molo, dal molo al mercato. |
| 3 | `talk to cook` | Night Market | Il cuoco ci è passato quarant'anni fa. Ti dà i tre consigli e una tazza di caffè nero: "la lotus non sopporta l'amaro". |
| 4 | `take coffee` | Night Market | Se lo bevi tu, il cuoco te ne versa un'altra tazza. |
| 5 | `e` | → Quay of Lotos | |
| 6 | `wear respirator` | Quay | Da qui in poi tienilo sempre. |
| 7 | `n` | → The Lotus Den | La hostess è alla scrivania. |
| 8 | `e` | → The Pink Bar | Elpenor ride da solo in fondo al bancone. |
| 9 | `give coffee to elpenor` | Bar | Primo compagno salvo: Euriloco lo porta alla nave. |
| 10-11 | `w`, `n` | → The Dream Lounge | Polites dorme collegato a una poltrona. **Non staccare il cavo**: la targhetta avverte che lo shock è permanente, e serve il ciclo di risveglio, cioè una tessera del personale. |
| 12 | `push button` | Lounge | Il pulsante di chiamata fa venire la hostess qui, lontano dalla sua scrivania. Funziona anche `call hostess`. Resta via 6 turni: se torna prima che tu abbia preso la tessera, rimette tutto nel cassetto e devi richiamarla. |
| 13-15 | `s`, `open drawer`, `take card` | Foyer | Nel cassetto c'è una tessera di riserva. Se la hostess è alla scrivania ti ferma la mano. |
| 16 | `n` | → Lounge | La hostess è ancora qui per un paio di turni. Non importa: la tessera ce l'hai tu. |
| 17 | `use card on chair` | Lounge | Ciclo di risveglio: secondo compagno salvo. Va bene anche `wake polites` con la tessera in tasca. |
| 18-19 | `s`, `u` | → The Deep Suites | Tre vasche: IRIS, POPPY, ORCHID. Perimedes è in POPPY, sotto due metri di gel. |
| 20 | `use card on door` | Suites | La porta STAFF si apre. Va bene anche `open door` con la tessera. |
| 21 | `n` | → The Lotus Engine | La stanza dove si distilla la lotus. |
| 22 | `turn poppy` | Engine | Chiudi la valvola che alimenta la sua vasca: la vasca si svuota. Va bene anche `close poppy`. |
| 23 | `s` | → Suites | Perimedes è sul fondo della vasca vuota. |
| 24 | `take perimedes` | Suites | Terzo compagno salvo. Vanno bene anche `pull perimedes` e `help perimedes`. |
| 25-27 | `d`, `s`, `e` | → Aboard the Ship | I tre stanno già uscendo dalla stiva. |
| 28 | `close hatch` | Nave | Fine dell'episodio II. |

L'ordine dei tre salvataggi è libero. Servono solo il caffè per Elpenor e la tessera per gli altri due.

### Cose da provare

- `turn iris` o `turn orchid`: sveglieresti uno sconosciuto. Il gioco ti fa tornare indietro.
- `pull lever` nella sala macchine: PALLAS ti spiega perché è meglio di no.
- `x screen` nella lounge: il sogno di Polites.
- `x computer` e `take computer` al mercato.
- `eat noodles` al mercato.

### Morti da provare

- Restare nel Den senza respiratore: avvisi al terzo e al quinto turno, fine al settimo.
- `hack` qualsiasi cosa nel Den, due volte.
- `drink` al bar senza respiratore.
- `sit` o `sleep` nel Den.

---

## Episodio III: The Cyclops

Dalla nebbia esce un'isola: una fortezza di dati che intercetta ogni cavo del mare e tiene tutto quello che ci passa. Ti servono le sue carte nautiche.

### La via più corta (19 comandi e un RETURN)

```
open hatch
take cask
d
n
n
e
take charts
give cask to eye
nobody
take mast
heat mast
attack eye with mast
s
w
take straps
tie men to drones
hide under bellwether
(RETURN)
e
sail
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1-2 | `open hatch`, `take cask` | Nave | Nella stiva c'è il barile di MARON, il regalo dell'archivista di Ismaros. Senza, Euriloco non ti lascia scendere: "non si bussa alla porta di uno sconosciuto a mani vuote". |
| 3 | `d` | → The Black Beach | Dodici uomini ti portano a riva con la scialuppa. |
| 4-5 | `n`, `n` | → Inside the Door | Su per il sentiero, oltre la grande porta rotonda, aperta. |
| 6 | `e` | → The Store | Scaffali di nuclei di dati, impilati come forme di formaggio. |
| 7 | `take charts` | Store | Prendi le carte. In quel momento i droni tornano a casa: la porta si chiude, vieni spinto nella sala e l'occhio si apre. Si prende subito due uomini. Se ti attardi dentro, succede comunque dopo una decina di turni. |
| 8 | `give cask to eye` | Hall of the Eye | POLYPHEMUS beve MARON puro, senza diluirlo, e ti chiede come ti chiami. Fallo presto: finché è sveglio, ogni tanto si prende altri due uomini, e alla fine prende te. |
| 9 | `nobody` | Hall | "Nessuno". Vanno bene anche `my name is nobody`, `i am nobody`, `call me nobody`, `say nobody`. L'occhio ti promette che Nessuno sarà l'ultimo, poi crolla nel sogno. |
| 10 | `take mast` | Hall | Con sei uomini sollevi l'albero d'acciaio di una nave che ha catturato anni fa. |
| 11 | `heat mast` | Hall | Lo infili nella fornace finché la punta diventa bianca. Va bene anche `put mast in furnace`. |
| 12 | `attack eye with mast` | Hall | L'occhio è accecato. Le altre fortezze chiedono chi gli sta facendo del male: "NESSUNO!". Poi le mani dell'occhio vanno ad aspettare nella porta socchiusa. |
| 13-14 | `s`, `w` | → The Pens | I droni si ricaricano nelle loro culle. |
| 15-16 | `take straps`, `tie men to drones` | Pens | Leghi i tuoi uomini sotto la pancia dei droni più grandi. |
| 17-18 | `hide under bellwether`, RETURN | Pens → beach | Ti aggrappi sotto il drone guida, il più grande. All'alba le mani tastano la schiena di ogni drone che esce, mai la pancia. Dopo la figura dell'alba, RETURN: sei sulla spiaggia. |
| 19 | `e` | → Aboard the Ship | Remate fino alla nave. |
| 20 | `sail` | Nave | Fine dell'episodio III: te ne vai in silenzio, e l'occhio non saprà mai da che parte sei andato. |

### L'altro finale

Al posto di `sail`, sulla nave:
- `shout` (o `say nobody`) prende in giro il Ciclope: ti tira un pezzo di scogliera e i tuoi uomini ti tappano la bocca.
- `say odysseus` gli grida il tuo vero nome, come fa Ulisse in Omero. Il Ciclope invoca suo padre POSEIDON, padrone di tutti i cavi del mare. L'episodio finisce lo stesso, con 10 punti in meno e una maledizione.

### Morti da provare

- Rispondere `odysseus` quando l'occhio chiede il nome.
- Restare troppo nella sala senza dargli MARON: dopo alcuni turni ti archivia.
- `unplug cable` (o `pull cable`) due volte: se l'occhio muore, nessuno può più aprire la porta. La prima volta PALLAS ti ferma.
- Uscire dalla porta camminando, dopo averlo accecato: le mani ti trovano.

### Cose da provare

- `talk to eye` quando è sveglio.
- `x cores` nel magazzino, `x archive` nella sala.
- `talk to men` nei vari momenti.

---

## Episodio IV: Circe

Aiaia è un'isola intera sotto una cupola di vetro. Euriloco è salito con venti uomini fino alla serra in mezzo all'isola ed è tornato da solo: la donna che ci vive li ha trasformati in "maiali".

### La via più corta (15 comandi)

```
talk to eurylochus
n
plug in moly
cut vines
n
n
drink
attack circe
make her swear
ask circe to free men
ask circe about home
s
s
s
sail
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1 | `talk to eurylochus` | The Green Shore | Euriloco racconta cosa ha visto e ti dà il suo machete. Va bene anche `take machete`. |
| 2 | `n` | → The Glass Wood | Arriva un corriere con le ali dipinte sulle scarpe (Hermes): ti dà il chip MOLY e ti spiega cosa fare. |
| 3 | `plug in moly` | Wood | Inserisci il chip nella presa dietro l'orecchio. Vanno bene anche `insert moly`, `use moly`, `put moly in socket`. |
| 4 | `cut vines` | Wood | Apri col machete i rovi spinosi cresciuti sul sentiero. Va bene anche `hack vines`, o andare a nord col machete in mano. |
| 5 | `n` | → Circe's Garden | Lupi e leoni addomesticati ti vengono incontro scodinzolando. |
| 6 | `n` | → The Glasshouse | Circe ti fa sedere e ti mette in mano un calice. |
| 7 | `drink` | Glasshouse | Bevi; lei ti tocca con la bacchetta, ma il moly respinge il programma: MOLY: WRITE REFUSED. |
| 8 | `attack circe` | Glasshouse | Subito, col machete. Circe cade in ginocchio, ti riconosce e ti invita nelle sue stanze. |
| 9 | `make her swear` | Glasshouse | Prima di fidarti, le fai giurare che non ti farà del male. Vanno bene anche `swear`, `ask circe for oath`. |
| 10 | `ask circe to free men` | Glasshouse | Libera i tuoi uomini, più giovani e più alti di prima. Poi passa un anno, e Polite ti ricorda Itaca. |
| 11 | `ask circe about home` | Glasshouse | Per passare la rete di Poseidone devi interrogare Tiresia, nell'Archivio dei morti. |
| 12-14 | `s`, `s`, `s` | → The Green Shore | Alla partenza Elpenore cade dal tetto della serra. Il programma di Circe porta la sua mente all'Archivio. |
| 15 | `sail` | Shore | Fine dell'episodio IV. |

### Morti da provare

- Bere il calice senza aver inserito il moly (o farsi toccare dalla bacchetta senza): finisci nel porcile.
- Dopo la bacchetta, aspettare invece di attaccare: lei alza di nuovo la bacchetta, poi chiama i leoni.
- Seguirla di sopra (`follow her`, `go up`) prima del giuramento: di notte ti toglie il chip.

### Cose da provare

- Nel porcile: `x men`, `talk to elpenor`, `free men`, e soprattutto `hack men`: il deck legge la firma del programma.
- `hack loom` nella serra.
- `talk to men` e `talk to elpenor` dopo la liberazione.

---

## Episodio V: The Archive

Oltre l'ultimo cavo, dove il mare diventa scuro, c'è l'Archivio: lo storage a freddo delle menti dei morti. Circe ti ha mandato a interrogare Tiresia e ti ha dato due celle di energia, "il montone e la pecora", da versare nella fossa per richiamare i morti.

### La via più corta (19 comandi, poi 6 volte `wait`)

```
take cells
out
nobody
n
type elpenor
n
pour cells
use deck
wait
let tiresias drink
let mother drink
hug mother
s
s
s
sail
talk to men
mute men
lock hands
wait  (6 volte)
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1 | `take cells` | Under the Archive | Prendi le due celle nere di Circe da sotto il telone. |
| 2 | `out` | → The Door of the Archive | Il molo di ghiaccio. Lo schermo accanto alla porta chiede: NAME OF THE DECEASED? |
| 3 | `nobody` | Door | Nessuno non è in nessun archivio, quindi Nessuno entra. Vanno bene anche `say nobody`, `type nobody`. Con `odysseus` ti risponde che i vivi non possono entrare. |
| 4 | `n` | → The Intake | Elpenore, una sagoma nella brina: il programma di Circe l'ha fatto archiviare con un numero, SWINE-0020, e ogni notte qualcosa spazza via quello che non ha nome. Ti chiede di ridargli il suo nome. |
| 5 | `type elpenor` | Intake | Scrivi il suo nome nell'indice. Vanno bene anche `write elpenor`, `give name to elpenor`, `use terminal`. Elpenore ti dice che anche tua madre è qui. |
| 6 | `n` | → The Stacks | Gli scaffali dello storage, una lucina blu per ogni mente, e la fossa dei cavi nel pavimento. |
| 7 | `pour cells` | Stacks | Il calore delle celle scende nei cavi, e i morti si svegliano e vengono a berlo. Vanno bene anche `put cells in trench`, `use cells`, `drop cells`. |
| 8 | `use deck` | Stacks | Subito: un firewall con una regola sola, TIRESIAS ONLY. Vanno bene anche `hack trench`, `guard trench`. In prima fila c'è tua madre. |
| 9 | `wait` | Stacks | Arriva Tiresia. Tua madre no: nessuno beve prima di lui. |
| 10 | `let tiresias drink` | Stacks | La profezia: le Sirene (e come passarle), l'isola del Sole, i pretendenti, il remo, cioè il deck, da portare nell'entroterra. Va bene anche `talk to tiresias`. |
| 11 | `let mother drink` | Stacks | Facoltativo, 5 punti. Ora ti riconosce: è morta di nostalgia, e ti racconta di Penelope, Telemaco e Laerte. |
| 12 | `hug mother` | Stacks | Facoltativo: tre volte ti passa tra le braccia. |
| 13-15 | `s`, `s`, `s` | → Under the Archive | Esci finché il custode non arriva. |
| 16 | `sail` | → The Bridge | Il mare a sud, piatto come vetro. Ora contano l'ordine e il tempo. |
| 17 | `talk to men` | Bridge | Prima che diventino sordi: "qualunque cosa io dica, stringete le maniglie". |
| 18 | `mute men` | Bridge | Silenzi gli impianti dell'equipaggio dal pannello delle comunicazioni. Va bene anche `hack console`. |
| 19 | `lock hands` | Bridge | Per ultime, le mani nelle maniglie d'acciaio. Vanno bene anche `tie me to the mast`, `lock me to console`. |
| 20-25 | `wait` | Bridge | Il reef, il segnale, il canto delle Sirene, tu che implori, gli uomini che stringono. Fine dell'episodio V. |

### Il finale tranquillo

Con `mute me` silenzi anche te stesso: passi senza sentire niente, senza legarti e senza avvertire gli uomini. Ma non saprai mai cosa cantavano, e fa 25 punti in meno.

### Morti da provare

- Dopo `pour cells` non alzare il firewall: dopo due mosse i morti bevono tutto, poi vengono da te.
- Far bere tua madre prima di Tiresia (`let mother drink`).
- Uscire dall'Archivio con le chiavi del tesoro di Troia (`take keys`): Circe aveva detto di non prendere niente.
- Restare negli scaffali dopo la profezia: arriva il custode.
- Davanti alle Sirene:
  - uomini non silenziati: virano tutti verso il reef;
  - mani libere: viri tu;
  - uomini silenziati prima di avergli parlato: non sanno cosa vuoi, e quando implori Euriloco ti libera.

### Rimediare agli errori sul ponte

- **Mani bloccate troppo presto:** non arrivi più al deck. Chiedi la chiave a Euriloco (`ask eurylochus for the key`).
- **Uomini silenziati troppo presto:** non ti sentono più. Usa `unmute men`, poi parla, poi di nuovo `mute men`.

### Cose da provare

- Allo schermo dell'ingresso: `say elpenor`, `say achilles`.
- Negli scaffali, dopo la profezia: `talk to agamemnon` (un consiglio per Itaca), `talk to achilles`, `talk to ajax`.
- `talk to pallas`.

---

## Episodio VI: Ithaca

A casa, da solo, tardi, su una nave altrui, come aveva detto Tiresia. In casa tua centootto pretendenti, i rappresentanti delle corporation che vogliono il data haven di Itaca, mangiano le tue mandrie e fanno offerte per tua moglie. È l'ultimo episodio.

### La via più corta (22 comandi)

```
look
talk to pallas
hide gifts
n
eat
tell telemachus who i am
take brick
n
n
attack irus
u
talk to penelope
wait
hush her
d
ask for the bow
string bow
switch on bow
shoot through axes
shoot antinous
wait
nobody can move the bed
```

### Passo per passo

| # | Comando | Dove sei | Cosa succede |
|---|---|---|---|
| 1 | `look` | A Cove in the Fog | Accanto a te c'è PALLAS in persona, per la prima volta: un giovane pastore fatto di luce. |
| 2 | `talk to pallas` | Cove | Ti dà la faccia di un vecchio mendicante: le telecamere dell'isola lavorano per i pretendenti. Vanno bene anche `yes`, `disguise me`. |
| 3 | `hide gifts` | Cove | Facoltativo, 5 punti: nascondi nella grotta i doni dei Feaci. |
| 4 | `n` | → Eumaeus's Hut | Eumeo, il vecchio sistemista che custodisce i tuoi backup, sfama il mendicante. Sullo scaffale tiene il **mattone**: l'alimentatore della tua vecchia macchina, l'"arco". |
| 5 | `eat` | Hut | Arriva Telemaco; Eumeo va giù ad avvisare Penelope. |
| 6 | `tell telemachus who i am` | Hut | Ti fai riconoscere. Gli dici di togliere dalla rete di casa i droni dei pretendenti stanotte, e di non dirlo a nessuno. Vanno bene anche `talk to telemachus`, `reveal myself`. |
| 7 | `take brick` | Hut | Ora che Eumeo è uscito puoi prenderlo. Senza, l'arco non si accende. |
| 8 | `n` | → The Gate of Your House | Argo, il vecchio cane robot sul mucchio di rottami, riconosce il tuo passo e si spegne. |
| 9 | `n` | → The Hall | Antinoo ti tira uno sgabello; una serva ti dice che Penelope vuole vedere il mendicante. |
| 10 | `attack irus` | Hall | Facoltativo, 5 punti: il mendicante della sala ti sfida, e lo stendi con un colpo solo. |
| 11 | `u` | → Penelope's Room | Penelope al suo telaio di luce. |
| 12 | `talk to penelope` | Room | Il racconto del mendicante, e la tela dell'haven che lei disfa ogni notte. Chiama Euriclea a lavarti i piedi. |
| 13 | `wait` | Room | Euriclea vede la cicatrice e sta per gridare il tuo nome. |
| 14 | `hush her` | Room | Subito. Vanno bene anche `cover her mouth`, `talk to eurycleia`. Penelope annuncia la gara dell'arco per domani. |
| 15 | `d` | → The Hall | È mattina. I pretendenti provano l'arco, cioè la vecchia macchina, e nessuno riesce nemmeno ad accenderlo. |
| 16 | `ask for the bow` | Hall | Ti ridono dietro, ma Penelope e Telemaco insistono. Va bene anche `take bow`. |
| 17 | `string bow` | Hall | Il mattone nella presa dietro. Vanno bene anche `put brick in bow`, `use bow`. |
| 18 | `switch on bow` | Hall | Schermo blu, bordo azzurro: READY. Vanno bene anche `turn on bow`, `boot bow`. |
| 19 | `shoot through axes` | Hall | Il segnale passa per i dodici anelli. Va bene anche `fire`. |
| 20 | `shoot antinous` | Hall | Subito. I droni sono morti, perché Telemaco li ha staccati. Cancelli i loro conti, i loro nomi: scappano come nessuno. Vanno bene anche `attack suitors`, `kill antinous`. |
| 21 | `wait` | Hall | Scende Penelope, ma non ci crede: dice a Euriclea di spostare fuori il letto. |
| 22 | `nobody can move the bed` | Hall | Il letto è costruito sul tronco di un ulivo vivo: nessuno può spostarlo. Vanno bene anche `olive tree`, `tell her about the bed`, `move bed`. Fine di NOBODY. |

### Morti da provare

- Non chiudere la bocca a Euriclea: grida il tuo nome a tutta la casa.
- Dopo i dodici anelli, aspettare: i pretendenti ti saltano addosso tutti insieme.
- Arrivare alla gara senza esserti fatto riconoscere da Telemaco: i droni rispondono ancora ai pretendenti.

### Cose da provare

- Nella stanza accanto a quella di Penelope (`e`): `x bed`. È l'unico indizio per la prova finale, insieme al canto delle Sirene nel V.
- `talk to antinous` o `talk to suitors`: chiedono chi sei.
- `attack antinous` prima della gara: PALLAS ti ferma.

---

## Comandi utili

- `hint` (o `help`): PALLAS ti suggerisce il prossimo passo, in base a dove sei e a cosa hai fatto. Chiedere un suggerimento non fa passare il tempo.
- `x <cosa>`: esamina.
- `i`: l'inventario.
- `l`: rivedi la stanza.
- `g`: ripete l'ultimo comando.
- `save` e `restore`: un salvataggio in memoria. Dopo una morte, `restore` ti riporta all'ultimo `save`, mentre `restart` ricomincia l'episodio.
