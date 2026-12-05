"""NOBODY - the parts of the story every episode shares: the engine's
messages, the common vocabulary, the title, and the episode list."""
from art import ellipse, neon_text, text_width
from nb import World, Pic, BLACK, PURPLE, PINK, CYAN, Msg

# the chapters: number, name (status bar and menu), the module that
# defines it (with a define(W) function), the room it starts in
CHAPTERS = [
    (1, "I. Troy", "ep1", "server_hall"),
    (2, "II. The Lotus Den", "ep2", "aboard"),
    (3, "III. The Cyclops", "ep3", "aboard"),
    (4, "IV. Circe", "ep4", "shore"),
    (5, "V. The Archive", "ep5", "aboard"),
    (6, "VI. Ithaca", "ep6", "cove"),
]

TITLE_TEXT = (
    "{hi}N O B O D Y{lo}{p}"
    "An odyssey for the Commodore 128.{p}"
    "Ten years the corporations fought over Troy, and ten years Troy held. "
    "Then you wrote a program and called it a gift. Tonight the arcology "
    "burns, and all you want is to go home.{p}"
    "{dim}Type commands like {hi}look{dim}, {hi}examine terminal{dim}, "
    "{hi}take deck{dim}, {hi}go north{dim} (or just {hi}n{dim}), "
    "{hi}inventory{dim}. {hi}hint{dim} asks PALLAS for help; {hi}save{dim} "
    "and {hi}restore{dim} keep you alive; {hi}menu{dim} comes back here.{lo}{p}")

ENGINE_TEXT = {
    "M_GAMENAME": "NOBODY",
    "M_DONTKNOW": 'I don\'t know the word "',
    "M_DONTKNOW2": '".',
    "M_HUH": "Say that again?",
    "M_NOVERB": "Start with what you want to do: {hi}take{lo}, {hi}open{lo}, {hi}go north{lo}...",
    "M_WHERE": "Go where?",
    "M_CANTGO": "You can't go that way.",
    "M_WAIT": "Time passes.",
    "M_SAVED": "Your deck stores the moment. ({hi}restore{lo} to come back to it.)",
    "M_NOSAVE": "There is no saved moment yet. Type {hi}save{lo} first.",
    "M_RESTORED": "The world rewinds to the moment you saved.\n",
    "M_RESTARTED": "You start the chapter again.\n",
    "M_NOHINT": "PALLAS is silent. Look around: {hi}examine{lo} what the room describes.",
    "M_WHAT": "What do you want to do that to?",
    "M_NOTHERE": "You can't see that here.",
    "M_ALREADY": "You already have it.",
    "M_CANTTAKE": "That isn't going anywhere.",
    "M_TAKEN": "Taken.",
    "M_DONTHAVE": "You aren't carrying that.",
    "M_DROPPED": "Dropped.",
    "M_CANTDO": "That doesn't get you anywhere.",
    "M_CARRYING": "You are carrying ",
    "M_CARRYNONE": "You are carrying nothing but ten years of war.",
    "M_YOUSEE": "You can see ",
    "M_COMMA": ", ",
    "M_AND": " and ",
    "M_PERIOD": ".",
    "M_EXITS": "Exits: ",
    "M_NONE": "none",
    **{f"M_DIR{i}": d for i, d in enumerate(
        ["north", "south", "east", "west", "northeast", "northwest",
         "southeast", "southwest", "up", "down", "in", "out"])},
    "M_PRESSKEY": "{dim}[press RETURN]{lo}",
    "M_DEAD": "{hi}*** Your odyssey ends here. ***{lo} Type {hi}restore{lo} or {hi}restart{lo}.",
    "M_THEEND": "{hi}*** THE END ***{lo}",
    "M_DEADHINT": "Your odyssey has ended. Type {hi}restore{lo} or {hi}restart{lo}.",
    "M_WONHINT": "This chapter is over. Type {hi}restart{lo} to play it again, or {hi}menu{lo} to "
                 "choose another.",
    "M_MENU": "{room}Chapters{lo}  {dim}(type a number, or just RETURN for the first){lo}",
    "M_LOADING": "{dim}Loading...{lo}",
}


def title_pic():
    p = Pic("title").pal(BLACK, PURPLE, PINK, CYAN)
    # a sun (or an eye) sinking into the grid
    for i in range(0, 13, 3):
        r = 28 - i
        p.glow(ellipse(80, 118, r * 0.95, r * 1.15, 20, 3.14159, 6.28318), core=2, halo=1)
    for y in (96, 103, 109, 114):
        p.seg(50, y, 110, y, pen=0)
    # the perspective grid
    vp = (80, 112)
    for x in range(-160, 321, 24):
        p.seg(vp[0] + (x - vp[0]) * 0.08, 120, x, 199, pen=1)
    y, step = 121, 2
    while y < 200:
        p.seg(0, y, 159, y, pen=1)
        y += step
        step += 2
    p.seg(0, 120, 159, 120, pen=2)
    # the name
    sx, sy, gap = 5, 7, 4
    x0 = (160 - text_width("NOBODY", sx, gap)) // 2
    neon_text(p, "NOBODY", x0, 22, sx, sy, gap, core=3, halo=1)
    return p


def menu(W: World):
    """The menu file: the title, and the list of chapters."""
    W.engine_texts(ENGINE_TEXT)
    W.pic(title_pic())
    return W.build_menu("title", TITLE_TEXT, [c[1] for c in CHAPTERS])


def common(W: World):
    """What every chapter shares: engine messages, verbs, default rules."""
    W.engine_texts(ENGINE_TEXT)
    W.noun("pallas", "voice")

    # verbs every episode understands (rules give them meaning)
    W.verb("use", "operate")
    W.verb("open", "unlock", "pry")
    W.verb("close", "shut", "lock", "bolt")
    W.verb("hack", "jack", "plug", "connect", "interface")
    W.verb("unplug", "disconnect", "unjack")
    W.verb("wear", "don")
    W.verb("remove", "doff")
    W.verb("put", "place", "insert")
    W.verb("light", "ignite", "strike", "activate")
    W.verb("throw", "toss", "hurl")
    W.verb("climb", "descend", "ascend")
    W.verb("board", "embark")
    W.verb("talk", "speak", "ask", "tell")
    W.verb("say", "shout", "yell", "answer", "type")
    W.verb("push", "press")
    W.verb("pull", "yank", "tug")
    W.verb("attack", "hit", "kill", "punch", "kick", "break", "smash")
    W.verb("listen", "hear")
    W.verb("smell", "sniff")
    W.verb("swim", "wade", "dive")
    W.verb("sleep", "rest")
    W.verb("drink")
    W.verb("eat")
    W.verb("give", "offer", "show")
    W.verb("jump", "leap")
    W.verb("touch", "feel")
    W.verb("wake", "waken", "rouse", "shake")
    W.verb("turn", "twist", "rotate", "crank", "drain")
    W.verb("call", "summon", "ring")
    W.verb("sit", "lie", "recline")

    W.rule(0, "attack", do=[Msg("You have done enough damage for one war.")])
    W.rule(0, "sleep", do=[Msg("Sleep is for people who are already home.")])
    W.rule(0, "jump", do=[Msg("You jump. Nothing changes, but you feel slightly better.")])
    W.rule(0, "swim", do=[Msg("There's nowhere to swim here.")])
    W.rule(0, "eat", do=[Msg("You're not hungry. You haven't been hungry since the war started.")])
    W.rule(0, "drink", do=[Msg("Better not.")])
    W.rule(0, "listen", do=[Msg("Nothing you didn't expect to hear.")])
    W.rule(0, "smell", do=[Msg("Nothing you can put a name to.")])
    W.rule(0, "talk", do=[Msg("Nobody answers.")])
    W.rule(0, "say", do=[Msg("Your words go nowhere.")])
    W.rule(0, "touch", do=[Msg("It feels about as you'd expect.")])
    W.rule(0, "wake", do=[Msg("Nobody here is asleep.")])
    W.rule(0, "sit", do=[Msg("There's no time to sit.")])
    W.rule(0, "turn", do=[Msg("Nothing here turns.")])
    W.rule(0, "call", do=[Msg("You call. Nobody comes.")])
