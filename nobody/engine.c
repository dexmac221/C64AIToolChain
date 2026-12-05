/* NOBODY - adventure engine (see engine.h).
 *
 * The engine plays whatever the data files say: at start-up it loads
 * "menu" (title and chapter list), then one chapter file "chN" at a time.
 * Every chapter is complete in itself, so they can be played in any order,
 * and another adventure is just another set of files. */
#include <string.h>
#include "engine.h"
#include "data.h"
#include "term.h"
#include "gfx.h"
#include "msg.h"                        /* the engine's message ids */

#define MAX_OBJS 255

/* world tables, copied out of bank 1: the vocabulary into the program's
 * BSS, the rest into the free RAM between the colour matrix ($8000-$83E7)
 * and the bitmap ($A000). The sizes match the limits in nb.py. */
static unsigned char VOCAB[0x1000];
#define ROOMS  ((unsigned char*)0x8400)     /* 64 rooms x 17 */
#define OBJS   ((unsigned char*)0x8840)     /* 254 objects x 7 */
#define RULES  ((unsigned char*)0x8F40)     /* the chapter's rules */
#define RULES_END 0xA000

#define ROOM_SIZE 17                    /* name(2) desc(2) pic(1) exits[12] */
#define OBJ_SIZE  7                     /* noun(1) name(2) desc(2) loc(1) flags(1) */
#define NDIRS     12

typedef struct {
    unsigned char room, episode, dead, won;
    unsigned turns;
    unsigned char score;
    unsigned char flags[32];
    unsigned char cnt[16];
    unsigned char loc[MAX_OBJS];
    unsigned char rpic[64];             /* 0, or a room's new picture + 1 */
} State;

static State st, saved, epstart;
static unsigned char have_save;
static unsigned char nobjs, nrooms, cur_pic = 0xFF;
static unsigned char loaded = 0xFF;     /* file in bank 1: 0 menu, N chapter */
static unsigned char start_room, card_pic, fresh;
static unsigned ch_name, ch_intro;
static unsigned char line[72], last[72];
static unsigned char verb, n1, n2;
static unsigned char status_l[40], status_r[40];

/* ------------------------------------------------------------- helpers */

static unsigned char* room_rec(unsigned char r) { return ROOMS + (unsigned)(r - 1) * ROOM_SIZE; }
static unsigned char* obj_rec(unsigned char o)  { return OBJS + (unsigned)(o - 1) * OBJ_SIZE; }
static unsigned w16(const unsigned char* p)     { return p[0] | (p[1] << 8); }

static unsigned char flag(unsigned char f)
{
    return st.flags[f >> 3] & (1 << (f & 7));
}

static void say(unsigned id)
{
    print_str(id);
}

static unsigned char present(unsigned char o)
{
    return st.loc[o] == L_CARRIED || st.loc[o] == st.room;
}

/* the object a noun means: carried first, then here, then any */
static unsigned char find_obj(unsigned char noun)
{
    unsigned char o, any = 0;
    for (o = 1; o <= nobjs; ++o) {
        if (obj_rec(o)[0] != noun)
            continue;
        if (st.loc[o] == L_CARRIED)
            return o;
        if (st.loc[o] == st.room)
            any = o | 0x80;
        else if (!any)
            any = o;
    }
    return any & 0x7F;
}

static void status(void)
{
    static const unsigned char sep[] = { 32, 32, 47, 47, 32, 32 };    /* "  //  " */
    unsigned char ll, rl;
    ll = str_decode(M_GAMENAME, status_l, 12);
    memcpy(status_l + ll, sep, sizeof sep);
    ll += sizeof sep;
    ll += str_decode(ch_name, status_l + ll, 30);
    rl = str_decode(w16(room_rec(st.room)), status_r, 38);
    term_status(status_l, ll, status_r, rl);
}

static void list_objects(unsigned char where, unsigned head, unsigned none)
{
    unsigned char o, n = 0, prev = 0;
    for (o = 1; o <= nobjs; ++o) {
        if (st.loc[o] != where || (obj_rec(o)[6] & OF_SCENERY))
            continue;
        if (!n)
            say(head);
        if (prev) {
            if (n > 1)
                say(M_COMMA);
            say(w16(obj_rec(prev) + 1));
        }
        prev = o;
        ++n;
    }
    if (!n) {
        if (none)
            say(none);
        return;
    }
    if (n > 1)
        say(M_AND);
    say(w16(obj_rec(prev) + 1));
    say(M_PERIOD);
}

static void look(void)
{
    unsigned char* r = room_rec(st.room);
    unsigned char d, n = 0, pic;
    term_break();
    term_putc(T_ROOM);
    say(w16(r));
    term_putc(T_LO);
    term_putc(T_NL);
    say(w16(r + 2));
    term_putc(' ');
    list_objects(st.room, M_YOUSEE, 0);
    term_putc(T_NL);
    term_putc(T_DIM);
    say(M_EXITS);
    for (d = 0; d < NDIRS; ++d) {
        if (!r[5 + d])
            continue;
        if (n++)
            say(M_COMMA);
        say(M_DIR + d);
    }
    if (!n)
        say(M_NONE);
    say(M_PERIOD);
    term_putc(T_LO);
    term_putc(T_NL);
    status();
    pic = st.rpic[st.room - 1] ? st.rpic[st.room - 1] - 1 : r[4];
    if (pic != cur_pic) {
        cur_pic = pic;
        show_pic(cur_pic);
    }
}

static void wait_return(void)
{
    say(M_PRESSKEY);
    term_input((char*)line, 0);
}

static void fail(void)
{
    static const unsigned char msg[] = { 4, 9, 19, 11, 32, 5, 18, 18, 15, 18 };  /* disk error */
    unsigned char i;
    term_break();
    for (i = 0; i < sizeof msg; ++i)
        term_putc(msg[i]);
    term_flush();
    for (;;);
}

/* load the menu (0) or chapter n into bank 1, and its tables into bank 0 */
static void load(unsigned char n)
{
    static char menu_name[] = "menu";
    static char ch_file[] = "ch0";
    unsigned w;
    if (n == loaded)
        return;
    ch_file[2] = '0' + n;
    if (data_load(n ? ch_file : menu_name))
        fail();
    loaded = n;
    cur_pic = 0xFF;                     /* picture ids belong to the file */
    if (!n)
        return;
    w = info_off;
    data_read(VOCAB, data_word(w), data_word(w + 2));
    nrooms = data_word(w + 6);
    data_read(ROOMS, data_word(w + 4), nrooms * ROOM_SIZE);
    nobjs = data_word(w + 10);
    data_read(OBJS, data_word(w + 8), nobjs * OBJ_SIZE);
    data_read(RULES, data_word(w + 12), data_word(w + 14));
    w = data_word(w + 16);
    start_room = w >> 8;
    card_pic = data_word(info_off + 18);
    ch_name = data_word(info_off + 20);
    ch_intro = data_word(info_off + 22);
}

/* start chapter n from the beginning: only the score comes along */
static void start_chapter(unsigned char n)
{
    unsigned char o, score = st.score;
    term_break();
    say(M_LOADING);
    load(n);
    memset(&st, 0, sizeof st);
    for (o = 1; o <= nobjs; ++o)
        st.loc[o] = obj_rec(o)[5];
    st.episode = n;
    st.room = start_room;
    st.score = score;
    status();
    term_putc(T_PARA);
    term_putc(T_HI);
    say(ch_name);
    term_putc(T_LO);
    term_putc(T_PARA);
    if (card_pic != 0xFF) {
        say(ch_intro);
        term_putc(T_PARA);
        cur_pic = card_pic;
        show_pic(cur_pic);
        wait_return();
    }
    look();
    epstart = st;
    fresh = 1;
}

/* go back to a saved state, loading its chapter if it is another one */
static void resume(State* s)
{
    load(s->episode);
    st = *s;
    look();
}

/* the title (first time only) and the chapter list; start the one chosen */
static void menu(unsigned char first)
{
    unsigned char n, i, k;
    unsigned char sl[12];
    load(0);
    term_break();
    i = str_decode(M_GAMENAME, sl, 12);
    term_status(sl, i, sl, 0);
    if (first)
        say(data_word(info_off + 2));
    else
        term_putc(T_PARA);
    n = data_word(info_off) >> 8;
    say(M_MENU);
    term_putc(T_NL);
    for (i = 1; i <= n; ++i) {
        term_putc(' ');
        term_putc(T_HI);
        term_putc('0' + i);
        term_putc(T_LO);
        term_putc(' ');
        term_putc(' ');
        say(data_word(info_off + 2 + i * 2));
        term_putc(T_NL);
    }
    show_pic(data_word(info_off) & 0xFF);
    for (;;) {
        term_input((char*)line, 2);
        k = line[0] ? line[0] - '0' : 1;
        if (k >= 1 && k <= n)
            break;
        say(M_HUH);
    }
    start_chapter(k);
}

/* --------------------------------------------------------------- rules */

static unsigned char cond_ok(unsigned char** pp)
{
    unsigned char* p = *pp;
    unsigned char ok = 1;
    for (;;) {
        switch (*p) {
        case C_IN:       ok &= st.room == p[1];          p += 2; break;
        case C_NOTIN:    ok &= st.room != p[1];          p += 2; break;
        case C_HERE:     ok &= present(p[1]);            p += 2; break;
        case C_NOTHERE:  ok &= !present(p[1]);           p += 2; break;
        case C_CARRY:    ok &= st.loc[p[1]] == L_CARRIED; p += 2; break;
        case C_NOTCARRY: ok &= st.loc[p[1]] != L_CARRIED; p += 2; break;
        case C_AT:       ok &= st.loc[p[1]] == p[2];     p += 3; break;
        case C_FLAG:     ok &= flag(p[1]) != 0;          p += 2; break;
        case C_NOFLAG:   ok &= flag(p[1]) == 0;          p += 2; break;
        case C_CNTEQ:    ok &= st.cnt[p[1]] == p[2];     p += 3; break;
        case C_CNTGT:    ok &= st.cnt[p[1]] > p[2];      p += 3; break;
        case C_CNTLT:    ok &= st.cnt[p[1]] < p[2];      p += 3; break;
        case C_CHANCE:   ok &= (unsigned char)(st.turns * 73 + p[1] * 31 + st.cnt[15]++) % 100 < p[1]; p += 2; break;
        default:
            *pp = p;
            return ok;
        }
    }
}

/* run the actions; returns 1 if the command is finished */
static unsigned char act(unsigned char* p, unsigned char* end)
{
    unsigned char done = 1;
    while (p < end) {
        switch (*p) {
        case A_MSG:   say(w16(p + 1)); p += 3; break;
        case A_GOTO:  st.room = p[1]; look(); p += 2; break;
        case A_MOVE:  st.room = p[1]; p += 2; break;
        case A_ROOMPIC: st.rpic[p[1] - 1] = p[2] + 1; p += 3; break;
        case A_PUT:   st.loc[p[1]] = p[2] == 0xFE ? st.room : p[2]; p += 3; break;
        case A_SET:   st.flags[p[1] >> 3] |= 1 << (p[1] & 7); p += 2; break;
        case A_CLR:   st.flags[p[1] >> 3] &= ~(1 << (p[1] & 7)); p += 2; break;
        case A_CNT:   st.cnt[p[1]] = p[2]; p += 3; break;
        case A_INC:   ++st.cnt[p[1]]; p += 2; break;
        case A_DEC:   if (st.cnt[p[1]]) --st.cnt[p[1]]; p += 2; break;
        case A_PIC:   cur_pic = p[1]; show_pic(cur_pic); p += 2; break;
        case A_LOOK:  look(); p += 1; break;
        case A_SCORE: st.score += p[1]; p += 2; break;
        case A_DIE:
            say(w16(p + 1));
            term_putc(T_PARA);
            say(M_DEAD);
            st.dead = 1;
            return 1;
        case A_WIN:
            say(w16(p + 1));
            term_putc(T_PARA);
            say(M_THEEND);
            st.won = 1;
            return 1;
        case A_EPISODE:
            term_putc(T_PARA);
            wait_return();
            start_chapter(p[1]);
            return 1;
        case A_CONT:  done = 0; p += 1; break;
        case A_PAUSE: term_putc(T_PARA); wait_return(); p += 1; break;
        default:      return done;
        }
    }
    return done;
}

static unsigned char word_ok(unsigned char want, unsigned char got)
{
    return want == 0 || want == got || (want == 0xFF && got == 0);
}

/* daemon = 0: first matching rule runs; daemon = 1: every matching rule */
static unsigned char run_rules(unsigned char v, unsigned char daemon)
{
    unsigned char* r = RULES;
    unsigned char* p;
    unsigned char hit = 0;
    while (r[0]) {
        if (r[1] == v && word_ok(r[2], n1) && word_ok(r[3], n2)) {
            p = r + 4;
            if (cond_ok(&p)) {
                hit = 1;
                if (act(p, r + r[0]) && !daemon)
                    return 1;
                if (st.dead || st.won)
                    return 1;
            }
        }
        r += r[0];
    }
    return daemon ? hit : 0;
}

/* -------------------------------------------------------------- parser */

static unsigned char lookup(const unsigned char* w, unsigned char len,
                            unsigned char* type)
{
    unsigned char* v = VOCAB;
    unsigned char n;
    if (len > 10)
        len = 10;
    while ((n = v[0]) != 0) {
        if (n == len && !memcmp(v + 1, w, len)) {
            *type = v[n + 2];
            return v[n + 1];
        }
        v += n + 3;
    }
    return 0;
}

static void say_word(const unsigned char* w, unsigned char len)
{
    unsigned char i;
    for (i = 0; i < len; ++i)
        term_putc(w[i] >= 0x41 && w[i] <= 0x5A ? w[i] - 0x40 : w[i]);   /* lower case */
}

/* returns 1 if the line makes a command in verb/n1/n2 */
static unsigned char parse(void)
{
    unsigned char ids[8], types[8], n = 0, i = 0, j, k, id, type, len;
    unsigned char nouns[3], nn = 0;
    verb = n1 = n2 = 0;
    while (line[i] && n < 8) {
        while (line[i] == ' ')
            ++i;
        if (!line[i])
            break;
        for (j = i; line[j] && line[j] != ' '; ++j);
        len = j - i;
        id = lookup(line + i, len, &type);
        if (!id) {
            say(M_DONTKNOW);
            say_word(line + i, len);
            say(M_DONTKNOW2);
            return 0;
        }
        if (type != W_NOISE) {
            ids[n] = id;
            types[n] = type;
            ++n;
        }
        i = j;
    }
    if (!n) {
        say(M_HUH);
        return 0;
    }
    k = 1;
    if (types[0] == W_DIR) {
        verb = V_GO;
        k = 0;
    } else if (types[0] == W_VERB) {
        verb = ids[0];
    } else if (types[0] == W_NOUN) {
        verb = V_NOUN;                  /* rules can answer "nobody" */
        k = 0;
    } else {
        say(M_NOVERB);
        return 0;
    }
    for (; k < n; ++k) {
        /* prepositions, and verbs out of place ("unplug jack") */
        if (types[k] == W_PREP || types[k] == W_VERB)
            continue;
        /* "pick up deck": a direction followed by another word is a particle */
        if (types[k] == W_DIR && verb != V_GO && k + 1 < n)
            continue;
        if (nn < 3)
            nouns[nn++] = ids[k];
    }
    n1 = nn > 0 ? nouns[0] : 0;
    n2 = nn > 1 ? nouns[1] : 0;
    if (verb == V_LOOK && n1)
        verb = V_EXAMINE;
    return 1;
}

/* ------------------------------------------------------------ built-ins */

static void inventory(void)
{
    list_objects(L_CARRIED, M_CARRYING, M_CARRYNONE);
}

/* returns 1 if the action took a turn */
static unsigned char builtin(void)
{
    unsigned char o, *rec;
    switch (verb) {
    case V_GO:
        if (!n1 || n1 > NDIRS) {
            say(M_WHERE);
            return 0;
        }
        o = room_rec(st.room)[4 + n1];
        if (!o) {
            say(M_CANTGO);
            return 0;
        }
        st.room = o;
        look();
        return 1;
    case V_LOOK:
        look();
        return 1;
    case V_INV:
        inventory();
        return 1;
    case V_WAIT:
        say(M_WAIT);
        return 1;
    case V_SAVE:
        saved = st;
        have_save = 1;
        say(M_SAVED);
        return 0;
    case V_RESTORE:
        if (!have_save) {
            say(M_NOSAVE);
            return 0;
        }
        say(M_RESTORED);
        resume(&saved);
        return 0;
    case V_RESTART:
        say(M_RESTARTED);
        if (epstart.episode == st.episode)
            resume(&epstart);
        else
            start_chapter(st.episode);  /* restored into another chapter */
        return 0;
    case V_HINT:
        say(M_NOHINT);
        return 0;
    case V_NOUN:
        say(M_NOVERB);
        return 0;
    }
    if (!n1) {
        say(M_WHAT);
        return 0;
    }
    o = find_obj(n1);
    if (!o || !present(o)) {
        say(M_NOTHERE);
        return 0;
    }
    rec = obj_rec(o);
    switch (verb) {
    case V_EXAMINE:
        say(w16(rec + 3));
        return 1;
    case V_TAKE:
        if (st.loc[o] == L_CARRIED)
            say(M_ALREADY);
        else if (!(rec[6] & OF_PORTABLE))
            say(M_CANTTAKE);
        else {
            st.loc[o] = L_CARRIED;
            say(M_TAKEN);
        }
        return 1;
    case V_DROP:
        if (st.loc[o] != L_CARRIED)
            say(M_DONTHAVE);
        else {
            st.loc[o] = st.room;
            say(M_DROPPED);
        }
        return 1;
    }
    say(M_CANTDO);
    return 0;
}

/* ---------------------------------------------------------------- main */

void engine_init(void)
{
    menu(1);
}

void engine_run(void)
{
    unsigned char took;
    for (;;) {
        term_break();
        term_newline();                         /* a blank line before each prompt */
        if (!term_input((char*)line, 70))
            continue;
        if (!parse())
            continue;
        if (verb == V_AGAIN) {
            memcpy(line, last, sizeof line);
            if (!line[0] || !parse())
                continue;
        } else {
            memcpy(last, line, sizeof line);
        }
        if (verb == V_MENU) {
            menu(0);
            continue;
        }
        if ((st.dead || st.won) && verb != V_RESTORE && verb != V_RESTART) {
            say(st.dead ? M_DEADHINT : M_WONHINT);
            continue;
        }
        if (verb == V_RESTORE || verb == V_RESTART || verb == V_SAVE) {
            st.dead = st.won = 0;
            builtin();
            continue;
        }
        took = 1;
        fresh = 0;
        if (!run_rules(verb, 0))
            took = builtin();
        if (took && !st.dead && !st.won && !fresh && verb != V_HINT) {   /* hints are free */
            ++st.turns;
            n1 = n2 = 0;
            run_rules(V_TURN, 1);
        }
    }
}
