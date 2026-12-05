/* NOBODY - the adventure engine: parser, world, rules.
 *
 * Everything the story needs (rooms, objects, words, rules, texts and
 * pictures) comes from nobody.dat; the engine only knows the built-in
 * verbs below and the rule byte codes, shared with nobodygen.py.
 */
#ifndef ENGINE_H
#define ENGINE_H

/* built-in verbs */
#define V_GO       1
#define V_LOOK     2
#define V_INV      3
#define V_EXAMINE  4
#define V_TAKE     5
#define V_DROP     6
#define V_WAIT     7
#define V_SAVE     8
#define V_RESTORE  9
#define V_RESTART 10
#define V_HINT    11
#define V_AGAIN   12
#define V_MENU    13            /* back to the chapter menu */
#define V_TURN  0xFE            /* pseudo-verb of the every-turn rules */
#define V_NOUN  0xFD            /* pseudo-verb of a command with no verb ("nobody") */

/* word types in the vocabulary */
#define W_VERB  1
#define W_NOUN  2
#define W_DIR   3               /* noun 1..12, also a verb on its own */
#define W_PREP  4
#define W_NOISE 5

/* object locations */
#define L_NOWHERE 0
#define L_CARRIED 0xFF

/* object flags */
#define OF_PORTABLE 1
#define OF_SCENERY  2           /* not listed in the room */

/* rule conditions */
#define C_IN       0x01
#define C_NOTIN    0x02
#define C_HERE     0x03
#define C_NOTHERE  0x04
#define C_CARRY    0x05
#define C_NOTCARRY 0x06
#define C_AT       0x07
#define C_FLAG     0x08
#define C_NOFLAG   0x09
#define C_CNTEQ    0x0A
#define C_CNTGT    0x0B
#define C_CNTLT    0x0C
#define C_CHANCE   0x0D
/* rule actions */
#define A_MSG      0x40         /* string (2) */
#define A_GOTO     0x41         /* room: move and describe */
#define A_PUT      0x42         /* object, location (0xFE = here) */
#define A_SET      0x43
#define A_CLR      0x44
#define A_CNT      0x45         /* counter, value */
#define A_INC      0x46
#define A_DEC      0x47
#define A_PIC      0x48
#define A_LOOK     0x49
#define A_SCORE    0x4A         /* points */
#define A_DIE      0x4B         /* string (2) */
#define A_EPISODE  0x4C         /* chapter: load it and start it */
#define A_WIN      0x4D         /* string (2) */
#define A_CONT     0x4E         /* keep looking for rules / built-ins */
#define A_PAUSE    0x4F         /* wait for RETURN */
#define A_MOVE     0x50         /* room: move silently */
#define A_ROOMPIC  0x51         /* room, picture: the room shows another picture */

void engine_init(void);
void engine_run(void);

#endif
