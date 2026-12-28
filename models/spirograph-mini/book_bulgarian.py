"""The shapes books in Bulgarian: every text in book.py and book_pictures.py -> its translation.
What only the second book has is in book2_bulgarian.py.

A text that is missing here stops the build, so nothing stays English by accident.
"""

import re

import book2_bulgarian as second

SHAPES = {"round": "кръгло", "oval": "овално", "triangle": "триъгълно", "square": "квадратно", "egg": "яйцевидно"}

RINGS = {
    "Big round ring": "Голям кръгъл пръстен", "Small round ring": "Малък кръгъл пръстен", "Oval ring": "Овален пръстен",
    "Rounded square ring": "Квадратен пръстен", "Rounded triangle ring": "Триъгълен пръстен",
    "Peanut ring": "Пръстен „Фъстък“",
}

TITLES = {
    "Star Ribbon": "Звездна панделка", "Kite Dance": "Танц на хвърчилата", "Compass Rose": "Роза на ветровете",
    "Dandelion": "Глухарче", "Sunflower": "Слънчоглед", "Snow Flower": "Снежно цвете", "Windmill": "Вятърна мелница",
    "Lace Doily": "Дантела", "Sun Crown": "Слънчева корона", "Spider Web": "Паяжина",
    "Atom": "Атом", "Clover Knot": "Детелина", "Nine Petals": "Девет листенца", "Star Basket": "Звездна кошница",
    "Water Lily": "Водна лилия", "Ice Crystal": "Леден кристал", "Pinwheel": "Въртележка", "Thistle": "Магарешки бодил",
    "Cog Star": "Звездно колело", "Sea Urchin": "Морски таралеж",
    "Dragonfly": "Водно конче", "Bird Nest": "Птиче гнездо", "Fish Scales": "Рибени люспи", "Peacock": "Паун",
    "Galaxy": "Галактика", "Woven Basket": "Плетена кошница", "Starfish": "Морска звезда", "Turtle": "Костенурка",
    "Autumn Leaf": "Есенно листо", "Carnival": "Карнавал",
    "Bathroom Tile": "Шарена плочка", "Quilt": "Пъстро одеяло", "Window": "Прозорец", "Picnic Table": "Маса за пикник",
    "Garden Gate": "Градинска порта", "Gift Wrap": "Опакован подарък", "Cushion": "Възглавничка",
    "Crossroads": "Кръстопът", "Fairground": "Лунапарк", "Fireworks": "Фойерверки",
    "Paper Plane": "Хартиен самолет", "Mountain Tops": "Планински върхове", "Paper Chain": "Хартиена верижка",
    "Origami": "Оригами", "Whirligig": "Пумпал", "Tangled Kites": "Оплетени хвърчила", "Magic Star": "Вълшебна звезда",
    "Bramble": "Къпинов храст", "Ball of Yarn": "Кълбо прежда", "Campfire": "Лагерен огън",
    "Peanut Shell": "Черупка от фъстък", "Bow Tie": "Папийонка", "Infinity": "Безкрайност",
    "Ladybird Path": "Пътека на калинка", "Two Suns": "Две слънца", "Caterpillar": "Гъсеница", "Spectacles": "Очила",
    "Double Star": "Двойна звезда", "Race Track": "Писта", "Butterfly Wings": "Крила на пеперуда",
}

NOTES = {
    "Count the red points. How many are there?": "Преброй червените върхове. Колко са?",
    "The first three lines close after just one lap.": "Първите три линии се затварят само след една обиколка.",
    "Twelve blue points, like the hours on a clock.": "Дванайсет сини върха, колкото са часовете на часовника.",
    "The purple line needs 13 laps. Keep going until the arrows meet.":
        "Лилавата линия иска 13 обиколки. Не спирай, докато стрелките не се срещнат.",
    "32 petals! Each line needs 15 laps.": "32 листенца! Всяка линия иска 15 обиколки.",
    "Hole 10 is in the middle. In a round wheel it would only draw a circle!":
        "Дупка 10 е в средата. В кръгло колелце тя би нарисувала само кръг!",
    "Hole 9 is in the middle of the egg.": "Дупка 9 е в средата на яйцето.",
    "The blue line comes from the middle hole. It looks like a rope.":
        "Синята линия идва от средната дупка. Прилича на въже.",
    "Wheel 36 is half of ring 72. The nearer the edge, the straighter the line.":
        "36 е половината на 72. Колкото по-близо до ръба, толкова по-права е линията.",
    "Nine points in five laps, for every colour.": "Девет върха за пет обиколки с всеки цвят.",
    "Eight petals in five laps.": "Осем листенца за пет обиколки.",
    "Five points in only two laps.": "Пет върха само за две обиколки.",
    "Ten points in three laps.": "Десет върха за три обиколки.",
    "Both lines have 25 points. Can you count them?": "И двете линии имат по 25 върха. Можеш ли да ги преброиш?",
    "Every line has 20 points.": "Всяка линия има 20 върха.",
    "A long one: 15 laps for each colour.": "Тази е дълга: 15 обиколки за всеки цвят.",
    "Every line closes after just one lap.": "Всяка линия се затваря само след една обиколка.",
    "Five points in two laps, for every colour.": "Пет върха за две обиколки с всеки цвят.",
    "Count the pink points. How many are there?": "Преброй розовите върхове. Колко са?",
    "Red, orange and blue need just one lap each.": "Червеното, оранжевото и синьото искат само по една обиколка.",
    "The longest race in the peanut: 30 laps in all.": "Най-дългото състезание във фъстъка: общо 30 обиколки.",
}

TEXTS = {
    "The Shapes Book": "Книга на фигурите",
    "60 pictures to draw with rings and wheels": "60 рисунки с пръстени и колелца",
    "SET 1": "КОМПЛЕКТ 1", "SET 2": "КОМПЛЕКТ 2", "SETS 1 + 2": "КОМПЛЕКТИ 1 + 2",
    "red": "червено", "blue": "синьо", "green": "зелено", "orange": "оранжево", "purple": "лилаво",
    "turquoise": "тюркоазено", "pink": "розово", "brown": "кафяво",
    # picture pages
    "This picture is as big as yours will be.": "Твоята рисунка ще стане точно толкова голяма.",
    "real size: lay yours on top to check": "в реален размер: сравни!",
    # parts
    "What's in set 1": "Какво има в комплект 1", "What's in set 2": "Какво има в комплект 2",
    "a box, a drawing board, 3 rings and 10 wheels": "кутия, дъска за рисуване, 3 пръстена и 10 колелца",
    "a second box and board, 3 rings and 8 wheels": "втора кутия и втора дъска, 3 пръстена и 8 колелца",
    "Rings": "Пръстени", "Wheels": "Колелца",
    "The four wheels with big holes are for markers, crayons and thick pens. The pictures\n"
    "in this book use the wheels with small, numbered holes.":
        "Четирите колелца с големи дупки са за маркери, пастели и дебели химикалки.\n"
        "За рисунките в книгата трябват колелцата с малки номерирани дупки.",
    "The second box clicks on top of the first one. All wheels fit all rings, except the\n"
    "big-holed wheel 60: it doesn't pass the middle of the peanut ring.":
        "Втората кутия щраква върху първата. Всички колелца стават за всички пръстени,\n"
        "освен колелце 60 с големите дупки: то не минава през средата на фъстъка.",
    # how to draw
    "How to draw": "Как се рисува",
    "Ring": "Пръстен", "Lay a ring on the board. Don't press yet.": "Сложи пръстен върху дъската. Още не го натискай.",
    "Paper": "Хартия",
    "Slide an A5 sheet under the ring from the front. An A4 sheet cut in half is two.":
        "Пъхни отпред лист A5 под пръстена. Лист A4, срязан наполовина, прави два.",
    "Click": "Щрак!",
    "Press the ring down next to the four clips until it clicks. It holds the paper.":
        "Натисни пръстена до четирите щипки, докато щракне. Той държи листа.",
    "Wheel": "Колелце",
    "Put the wheel inside, its arrow at the ring's arrow.":
        "Сложи колелцето вътре, така че стрелката му да сочи стрелката на пръстена.",
    "Pen": "Химикалка",
    "Put the pen in the hole. Push gently outwards and roll the wheel round the ring.":
        "Пъхни я в дупката. Натискай леко навън и търкаляй колелцето по пръстена.",
    "Stop": "Край", "The line is finished when the two arrows meet again.":
        "Линията е готова, когато двете стрелки пак се срещнат.",
    "Next colour": "Следващ цвят",
    "Leave the ring and the paper where they are. Take the next pen, hole or wheel\nand start at the arrows again.":
        "Не мести пръстена и листа. Вземи следващия цвят, дупка или колелце\nи пак започни от стрелките.",
    "This is the start: the two arrows together.": "Това е началото: двете стрелки една до друга.",
    "On every page a red circle shows you\nthis place.": "На всяка страница червено кръгче\nти показва това място.",
    "Good to know": "Добре е да знаеш",
    "Two or three spare sheets under your drawing make the lines smoother.\n"
    "If the wheel slips, put its teeth back where the line stopped and go on.\n"
    "To change the paper, push the ring up from below through the notch in the board.":
        "С два-три листа хартия под рисунката линиите стават по-гладки.\n"
        "Ако колелцето се изплъзне, върни го там, където е спряла линията, и продължи.\n"
        "За да смениш листа, избутай пръстена отдолу през изреза в дъската.",
    # how to read
    "How to read the pages": "Как да четеш страниците",
    "Which set do I need?": "Кой комплект ми трябва?",
    "You only need the first box.": "Стига ти само първата кутия.",
    "You need parts from both boxes.": "Трябват ти части от двете кутии.",
    "You only need the second box.": "Стига ти само втората кутия.",
    "How long does it take?": "Колко време отнема?",
    "up to 12 laps": "до 12 обиколки", "13 to 16 laps": "от 13 до 16 обиколки",
    "more than 16 laps: a job for patient hands": "над 16 обиколки: за търпеливи ръце",
    "Which hole?": "Коя дупка?",
    "The number is the hole, the colour is the pen. Of course\nyou can use any colours you like!":
        "Числото е дупката, а цветът е химикалката.\nРазбира се, можеш да избереш и други цветове!",
    "Why does it take so many laps?": "Защо са нужни толкова обиколки?",
    "The number on a ring or a wheel tells you how many teeth it has. The line is finished\n"
    "when the wheel and the ring are both back at their first tooth.\n\n"
    "Ring 96 and wheel 36: the first number that is in both times tables is 288.\n"
    "288 : 36 = 8, so the line has 8 points.\n"
    "288 : 96 = 3, so it takes 3 laps.":
        "Числото върху пръстена или колелцето показва колко зъба има.\n"
        "Линията е готова, когато и колелцето, и пръстенът са отново на първия си зъб.\n\n"
        "Пръстен 96 и колелце 36: най-малкото число, което се дели и на двете, е 288.\n"
        "288 : 36 = 8, значи линията има 8 върха.\n"
        "288 : 96 = 3, значи са нужни 3 обиколки.",
    # index and own pictures
    "All the pictures": "Всички рисунки", "the first box is enough": "стига първата кутия",
    "My own pictures": "Моите рисунки", "Name": "Име", "Hole": "Дупка", "Colour": "Цвят",
}

ALL = {**RINGS, **TITLES, **NOTES, **TEXTS, **second.TITLES, **second.NOTES, **second.TEXTS}
assert len(set(TITLES.values()) | set(second.TITLES.values())) == len(TITLES) + len(second.TITLES), "two pictures with one name"


def wheel(name):
    """round 36 -> кръгло 36"""
    shape, teeth = name.split()
    return f"{SHAPES[shape]} {teeth}"


# Texts with numbers in them.
PATTERNS = [
    (r"(\+?\d+)", lambda m: m[1]),
    (r"((?:round|oval|triangle|square|egg) \d+)", lambda m: wheel(m[1])),
    (r"(\w+ \d+), big holes", lambda m: wheel(m[1]) + "\nголеми дупки"),
    (r"Wheels?: (\w+ \d+)(?: and (\w+ \d+))?",
     lambda m: f"Колелца: {wheel(m[1])} и {wheel(m[2])}" if m[2] else f"Колелце: {wheel(m[1])}"),
    (r"hole (\d+), (\d+) laps?", lambda m: f"дупка {m[1]}\n{m[2]} обиколк{'а' if m[2] == '1' else 'и'}"),
    (r"page (\d+)", lambda m: f"стр. {m[1]}"),
    (r"page (\d+) \u00b7 set 1", lambda m: f"стр. {m[1]} \u00b7 комплект 1"),
    (r"(.+ ring)( +\d+)", lambda m: RINGS[m[1]] + m[2]),
]


def translate(text):
    if text in ALL:
        return ALL[text]
    for pattern, build in PATTERNS:
        if m := re.fullmatch(pattern, text):
            return build(m)
    raise KeyError(f"no Bulgarian for {text!r}")
