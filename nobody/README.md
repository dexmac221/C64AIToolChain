# NOBODY

An illustrated text adventure for the **Commodore 128** that uses both of
its screens at once:
- **40 columns (VIC-II):** neon line pictures;
- **80 columns (VDC):** the story and the command line, on the hero's terminal.

<p align="center">
  <img src="nobody_demo.gif" alt="NOBODY starting in x128: the title picture drawing on the 40-column screen, then the first room; the title text, the chapter menu and the story on the 80-column screen">
</p>

*Starting up in x128: the 40-column screen on the left, the 80-column screen
on the right.*

It is a cyberpunk retelling of the *Odyssey*. Homer is public domain; every
line of text here is new.

**Status:** all six chapters can be played from start to end: *Troy*, *The
Lotus Den*, *The Cyclops*, *Circe*, *The Archive* and *Ithaca*.
[SOLUZIONE.md](SOLUZIONE.md) is the walkthrough, in Italian.

The program is a **generic adventure engine**: it knows nothing about the
story. The story is in data files on the disk, one per chapter, so:
- after the title, a menu lets you start any chapter;
- finishing one chapter leads into the next;
- another adventure is another set of data files for the same program
  (see [Writing an adventure](#writing-an-adventure)).

## Playing it

- **In VICE:** run `x128 -drive8type 1571 -autostart nobody.d71`. x128 opens
  two windows, one per screen, and typing works with either window focused.
- **On a real C128:**
  1. Write `nobody.d71` to a double-sided disk for a 1571, or put it on an
     SD2IEC. A 1541 reads only one side, and the chapters no longer fit on one.
     The game loads its data files (`menu`, `ch1`, `ch2`...) from device 8
     as it needs them.
  2. Type `RUN"NOBODY"`.
  3. Connect two monitors: composite or S-Video for the 40-column screen,
     RGBI for the 80-column one.

Typical commands:
- `look` (`l`), `examine terminal` (`x terminal`), `inventory` (`i`);
- `take deck`, `drop flare`, `open locker`;
- `go north` or just `n`, also `up`, `down`, `in` and `out`.

Verbs with an object: `wear mask`, `hack panel`, `use deck on panel`,
`light flare`, `throw flare`, `talk to eurylochus`.

Other commands:
- `hint` asks PALLAS, the AI in your ear;
- `save` and `restore` keep a snapshot in memory;
- `restart` goes back to the start of the chapter;
- `menu` goes back to the chapter list;
- `g` repeats the last command.

## How it works

| File | What |
|---|---|
| `main.c` | start-up: VDC terminal, VIC-II bitmap, then the engine |
| `engine.c` | the menu, chapter loading, parser, rooms, objects, rule interpreter, built-in verbs, save/restore |
| `term.c` | VDC 80-column driver: status bar, word-wrapped text, scrolling, input line |
| `gfx.c` | VIC-II multicolour bitmap and the line-picture interpreter |
| `data.c`, `c128.s` | the current data file in bank 1: load with `SETBNK`, read back with `INDFET` |
| `msg.h` | the ids of the engine's messages, the same for every adventure (generated) |
| `nb.py` | the authoring library: text compression, pictures, the world DSL, the file format |
| `story.py` | NOBODY: the chapter list, title, menu, engine messages, shared verbs |
| `ep1.py` ... `ep6.py` | NOBODY's chapters, one module each |
| `nobodygen.py` | builds `disk/menu` and `disk/chN` from a story module, and a PNG preview of every picture |
| `nbsim.py` | plays a chapter in Python with the engine's rules, to test it without the emulator |
| `vicshot.py`, `play.py`, `dualgif.py` | testing and filming in x128 (see below) |

### Memory (bank 0)

| Address | Contents |
|---|---|
| `$1C01-$7FFF` | the program, its 4 KB vocabulary table, then the C stack (linker config `nobody.cfg`) |
| `$8000-$83E7` | VIC-II colour matrix (VIC bank 2, selected through `$DD00`) |
| `$8400-$9FFF` | the chapter's tables copied from bank 1: rooms (64), objects (254), rules |
| `$A000-$BF3F` | the multicolour bitmap |

Bank 1 holds one data file at a time from `$0400`, up to 62 KB: the menu
(4 KB), or one chapter (from 17 KB for chapter I to 43 KB for chapter
III).

Writing `$FF` to `GRAPHM` (`$D8`) stops the KERNAL's interrupt handler from
rewriting the VIC-II registers. The game uses the KERNAL only for loading and
for the keyboard.

### Data files

Every file starts with the same header: the `NB` tag, then the offsets of the
word dictionary, the strings, the pictures and an info block.
- **`menu`:** the info block holds the title picture, the title text and the
  chapter names.
- **`chN`:** a whole chapter. The info block points to its vocabulary, rooms,
  objects and rules, and gives its number, start room, name, and title card.
  The card is an optional picture plus an introduction, then RETURN.

A chapter starts from its own state, not from the previous chapter's: Troy's
deck and respirator are objects of chapter II too, and you start with them.
Only the score carries over.

The engine's own messages ("You can't go that way.") are in every file, at
the fixed ids of `msg.h`, so each adventure can word them its own way.

`save` keeps a snapshot in memory, chapter included: `restore` reloads that
chapter if you have moved to another one since.

The game is on a `.d71`, the double-sided 1571 format: after chapter IV a
`.d64` had only 83 blocks left. With all six chapters there are 462 blocks
free.

### Pictures

Each picture is a small byte program: palette, pen, move, line, filled
rectangle, dithered rectangle and plot. It is drawn in 160×200 multicolour,
streamed from bank 1 while it draws, and the room text appears first.

Each picture has one palette, a background plus three pens, so the lines never
clash inside a cell. A neon tube is the bright core line with a halo line on
either side.

`nobodygen.py --previews DIR` rasterises every picture exactly as `gfx.c`
does, so you can work on the art without the emulator. A pixel is twice as
wide as it is tall: shapes are drawn with x scaled down.

### Text and rules

- **Text:** strings are VDC screen codes, compressed with a 128-word
  dictionary, about 30%. Markup inside a string sets the colours: `{hi}`,
  `{room}`, `{dim}`, `{lo}`. `{p}` starts a new paragraph.
- **Parser:** it reads a verb and up to two nouns, and skips prepositions,
  articles and adjectives. In `pick up deck`, *up* is skipped as a particle. A verb in a noun's place is skipped too, so `unplug jack` doesn't read *jack* as a random object.
- **Rules:** a rule is a verb and two nouns (or wildcards), followed by
  conditions and then actions. The chapter's rules are checked before the
  shared ones; the first rule whose conditions hold runs. Rules on the `TURN`
  pseudo-verb run after every move. When no rule matches, the built-in verbs
  take over: go, look, inventory, examine, take, drop, wait, save, restore,
  restart, hint and menu. `hint` never takes a turn, even when the chapter
  answers it with its own rules, so asking doesn't move the timers on. The action `Episode(n)` ends the chapter and loads
  chapter n.
- **Commands without a verb:** a line that starts with a noun, such as
  `nobody`, runs the rules of the `NOUN` pseudo-verb. If none matches, the
  engine asks for a verb.
- **Pictures that change:** the action `RoomPic(room, picture)` gives a room
  another picture from then on, for example once its eye has been put out.
  The change is part of the saved state.

## Writing an adventure

The engine and `nb.py` are generic; NOBODY is `story.py` plus `ep1.py` to
`ep6.py`. Another adventure needs:
1. **A story module**, like `story.py`, with:
   - `CHAPTERS`: a list of (number, name, module, start room);
   - `menu(W)`: calls `W.engine_texts(...)`, adds the title picture, then
     `W.build_menu(picture, text, names)`;
   - `common(W)`: the engine texts, plus the verbs and default rules every
     chapter shares.
2. **One module per chapter**, with `define(W)`: pictures, nouns, rooms,
   objects and rules, built with the helpers in `nb.py`. `W.card(picture,
   intro)` adds a title card.

Then build its files with `python3 nobodygen.py --story mystory --out disk`,
and put them on a disk next to the engine. `python3 nbsim.py --story mystory 1
"look|take lamp|n"` plays a chapter in Python, so you can test it first.

There are up to 9 chapters per adventure. Each chapter can have 64 rooms, 254
objects, 4 KB of vocabulary, about 4 KB of rules, and a 62 KB file.

## The six chapters

1. **Troy:** done. The arcology falls. You need four things to get out:
   - your deck (unplug it from the terminal);
   - a respirator for the smoke;
   - a hacked lift;
   - a way past the Achaean drones: make the neon Horse rear, or throw a lit
     flare.

   Then the ship.
2. **The Lotus Den:** done. Lotos is a free port where nobody is in a hurry.
   Three of your men went into the Den and stayed. Each one comes out a
   different way:
   - Elpenor drinks the lotus at the bar: give him something bitter;
   - Polites dreams in a chair you must not unplug: its wake cycle needs a
     staff card, and the hostess leaves her desk only when a guest calls her;
   - Perimedes floats in a deep tank: shut its feed in the engine room behind
     the staff door.

   The Den's pink mist is the lotus too, and every port in the building
   dreams, so the respirator from Troy matters and the deck is a trap.
3. **The Cyclops:** done. Out of the fog comes an island: a data fortress
   that taps every cable in the sea and keeps everything that passes through
   it. You go ashore for its charts, and its drones come home behind you. The
   door shuts, and POLYPHEMUS, a security AI with a single eye, starts
   archiving your men two at a time.
   - Give it MARON, a cask of data too strong for any machine to read neat.
     It asks your name: you answer *NOBODY*.
   - While it dreams, heat a ship's mast in its furnace and put out the eye.
     Its neighbours on the cable ask who is hurting it. "Nobody!"
   - Blind, it waits in the doorway and feels the back of every drone that
     goes out at dawn. Tie your men under the drones, and hang under the
     bellwether yourself.
   - Aboard, you can slip away quietly or shout your real name. The name has
     consequences.
4. **Circe:** done. Aiaia is a whole island under glass. Circe, a
   biohacker, gives your men a drink and touches them with her wand, and her
   implants turn them into obedient "swine" in feeding masks.
   - A courier with wings on his shoes gives you *MOLY*, a firmware filter for
     the jack behind your ear, and tells you what to do.
   - When her wand fails, go for her with the blade. Before you trust her,
     make her swear.
   - She frees your men, a year goes by, and she sends you to the Archive to
     ask Tiresias the way home.
   - On the morning you leave, Elpenor falls from the roof, and her implant
     takes his mind to the Archive.
5. **The Archive:** done. North, where the sea goes dark, the Archive keeps
   the minds of the dead in cold storage.
   - Its door admits only the dead: it asks for a name that is on no record.
   - Elpenor came in with Circe's program inside him and was filed as a
     number. Give him back his name.
   - Pour the warmth of Circe's two power cells into the cable trench, and
     the dead come to drink it. A firewall holds them back: nobody drinks
     before Tiresias, not even your mother. Take nothing from the Archive.
   - Then the Sirens' broadcast, in this order: tell your men what to do
     when you beg, mute their implants, and lock your own hands to the
     console.
6. **Ithaca:** done. Home, alone and late, disguised as nobody.
   - **PALLAS** appears in person for once, and gives you a beggar's face:
     every camera on the island works for the suitors.
   - **The suitors** are a hundred and eight corporations bidding for the
     data haven. For three years Penelope has migrated it to the winner by
     day and unpicked the migration by night.
   - **Eumaeus**, the old sysadmin who keeps your backups, has kept one
     thing more: the power brick of your old machine. Tell Telemachus who
     you are, and he takes the suitors' drones out of the house network.
   - **Eurycleia** washes the beggar's feet and knows the scar: stop her
     mouth before she cries your name.
   - **The bow** is an old 8-bit machine that nobody else can even switch
     on: string it with the brick, boot it (`READY.`), and send a signal
     through twelve axes in a row. Then Antinous. The suitors leave as
     nobodies: the bow's master key deletes every name they signed with.
   - **The last test** is the bed, built on the stump of a living olive
     tree. Nobody can move it.

## Testing in x128

x128's monitor answers like x64sc's, with two differences:
- **Send one command at a time** (`../vice_monitor.py` does this). A batch
  of several commands wedged its monitor.
- **`screenshot` captures the VDC window.**

The tools:
- `nbsim.py CHAPTER "cmd|cmd"` plays a chapter without the emulator, with
  the same rules and parser, and prints the transcript. Use it first; keep
  x128 for the final check.
- `vicshot.py PORT OUT.png` rebuilds the VIC-II picture from memory: bitmap,
  colour matrix, colour RAM and `$D021`.
- `x128 -exitscreenshotvicii FILE` saves the real VIC-II output when the
  emulator quits.
- `play.py PORT PREFIX "cmd|cmd" "cmd|..."` types commands through `keybuf`
  and takes a VDC screenshot after each group. `@N` waits N seconds, for
  example after a chapter loads.
- `dualgif.py` films both screens into one GIF, side by side, each at its
  own resolution (the GIF above):
  - `dualgif.py capture PORT DIR --seconds 52 --at '14:keybuf \x0d'` takes a
    VDC screenshot and saves the VIC-II memory with `bsave` every 0.25 s of
    the C128's time, and types at the given times;
  - `dualgif.py build DIR OUT.gif --to 88 --skip 64` draws the VIC-II
    picture again, merges the frames where only the cursor blinked, and
    leaves out the ones taken while a file was loading (the monitor then
    sees another memory bank).
- `x128 +drive8truedrive -virtualdev8` loads files instantly, which helps
  when testing. Warp mode doesn't work for this: autostart fails, and the VDC
  window is not drawn.
