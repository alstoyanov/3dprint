"""Write instructions.pdf: two A4 pages in English (the wheel, double secret), two in Bulgarian.

Run:  python models/cryptography/huffman-wheel/instructions.py

The drawing and all example bits are taken from model.py, so run it again after changing
SEED or the trees. Uses Microsoft Edge to turn the page into a PDF.
"""

import subprocess
import tempfile
from pathlib import Path

import model as m
import preview
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

T = {
    "en": dict(
        word="HELLO", key="OAK", puzzle="WELL DONE", puzzle_key="SUN",
        title="Secret Huffman wheel", intro="Turns letters into 0s and 1s, and back again. Only someone with the "
        "same wheel and the same key word can read the message.",
        labels=("Arrow and key letter", "Window", "Knob", "White rim"),
        key_h="Set the key letter",
        key_s=("Agree on a secret key word.", "Hold the white rim and turn the knob until the arrow points at the first "
             "letter of the key word.", "Turn to the <b>next key letter for every letter</b> of the message. After the last "
             "one, start the key word again."),
        enc_h="Write a message", enc=("Set the key letter.", "Follow the black line from the knob to your letter.",
             "At each window, write down the colour on the side you take: <span class='cells'>{w} is <b>0</b>,</span> <span class='cells'>{b} is <b>1</b></span>."),
        dec_h="Read a message", dec=("Set the key letter.", "Start at the knob. At each window, take the side with the colour "
             "of the next bit.", "When you arrive at a letter, write it down. Set the next key letter and start at the knob again."),
        ex="Example: {word} with the key word {key}",
        fig="The drawing shows the first letter. The arrow points at <b>{k}</b>, and the blue line leads to <b>{c}</b>. "
            "The colours on the way are {cells}, so {c} becomes <b>{bits}</b>.",
        rows=("Message", "Key letter", "Bits"), send="Send the bits without gaps:",
        back="To read them, set the arrow to {k} and follow {bits} from the knob. You arrive at {c}. Set the arrow to {k2} for the "
             "next bits, and so on. You don't need gaps: a letter ends when the line reaches it.",
        try_h="Now you", try_t="Read this message. The key word is <b>{key}</b>.", answer="Answer",
        tips_h="Good to know", tips=("{sp} is the space between words. It counts as a letter, so it uses up a key letter too.",
             "One wrong bit can spoil the rest of the message. Check the key letter first.",
             "Use a different key word for each friend, and don't write it next to the message.")),
    "bg": dict(
        word="ТАЙНА", key="ДЪБ", puzzle="БРАВО НА ТЕБ", puzzle_key="КОД",
        title="Тайно колело на Хъфман", intro="Превръща буквите в 0 и 1 и обратно. Съобщението може да прочете само "
        "човек със същото колело и същата ключова дума.",
        labels=("Стрелка и ключова буква", "Прозорче", "Копче", "Бял ръб"),
        key_h="Нагласи ключовата буква",
        key_s=("Уговорете си тайна ключова дума.", "Дръж белия ръб и върти копчето, докато стрелката посочи първата буква "
             "от ключовата дума.", "За <b>всяка буква</b> от съобщението завърти на <b>следващата ключова буква</b>. След "
             "последната започни ключовата дума отначало."),
        enc_h="Напиши съобщение", enc=("Нагласи ключовата буква.", "Проследи черната линия от копчето до твоята буква.",
             "На всяко прозорче запиши цвета от страната, по която минаваш: <span class='cells'>{w} е <b>0</b>,</span> <span class='cells'>{b} е <b>1</b></span>."),
        dec_h="Прочети съобщение", dec=("Нагласи ключовата буква.", "Тръгни от копчето. На всяко прозорче мини от страната с "
             "цвета на следващата цифра.", "Когато стигнеш до буква, запиши я. Нагласи следващата ключова буква и започни пак "
             "от копчето."),
        ex="Пример: {word} с ключова дума {key}",
        fig="Рисунката показва първата буква. Стрелката сочи <b>{k}</b>, а синята линия води до <b>{c}</b>. "
            "Цветовете по пътя са {cells}, затова {c} става <b>{bits}</b>.",
        rows=("Съобщение", "Ключова буква", "Цифри"), send="Изпрати цифрите без интервали:",
        back="За да ги прочетеш, нагласи стрелката на {k} и следвай {bits} от копчето. Стигаш до {c}. За следващите цифри нагласи "
             "{k2} и така нататък. Интервали не са нужни: буквата свършва, когато линията стигне до нея.",
        try_h="Сега ти", try_t="Прочети това съобщение. Ключовата дума е <b>{key}</b>.", answer="Отговор",
        tips_h="Добре е да знаеш", tips=("{sp} е интервалът между думите. Той се брои за буква, затова и за него се ползва "
             "ключова буква.", "Една грешна цифра може да развали останалата част от съобщението. Първо провери ключовата буква.",
             "Ползвай различна ключова дума за всеки приятел и не я пиши до съобщението.")),
}

# Second page: encode with one key word, decode the bits with another, and send the letters that come out.
D = {
    "en": dict(
        key2="SUN", puzzle="GOOD JOB", puzzle_keys=("LION", "TEA"),
        title="Double secret", intro="Hide the 0s and 1s too. With two key words, your message turns into other letters, and "
        "nobody can see that there were bits in between.",
        enc_h="Write a message", enc=("Agree on <b>two</b> key words. They must start with different letters.",
             "Turn your message into bits with the <b>first</b> key word.",
             "Read those bits with the <b>second</b> key word, as if they were a message. You get new letters.",
             "If the bits run out before you reach a letter, add any bits you like until you do.", "Send the new letters."),
        dec_h="Read a message", dec=("Turn the secret letters into bits with the <b>second</b> key word.",
             "Read those bits with the <b>first</b> key word. The message appears.",
             "Bits left over at the end were only added to finish the last letter. Ignore them."),
        ex="Example: {word} with the key words {key} and {key2}",
        fig="Go down the table to write the message, and up to read it. The bits are the same in both halves, but the letters "
            "start and end in different places.",
        rows=("Message", "First key word", "Bits", "Second key word", "Secret letters"),
        send="Send:", back="The blue bits <b class='add'>{pad}</b> were added to finish the last letter, {last}. The reader has them left "
             "over at the end and ignores them.",
        try_t="Read these secret letters. The first key word is <b>{0}</b>, the second is <b>{1}</b>.",
        tips=("Always write the bits down in between. One mistake can spoil the rest.",
              "Key words that start with the same letter give away the start of your message. The same key word twice doesn't hide it at all.",
              "{sp} can turn up in the secret letters, even at the end. Write it down like any other letter.",
              "Sometimes the added bits make one extra letter after the message. Ignore it.")),
    "bg": dict(
        key2="КОД", puzzle="ДОБРЕ ЛИ Е", puzzle_keys=("ЛЪВ", "МЕД"),
        title="Двойна тайна", intro="Скрий и нулите и единиците. С две ключови думи съобщението се превръща в други букви и "
        "никой не вижда, че между тях е имало цифри.",
        enc_h="Напиши съобщение", enc=("Уговорете си <b>две</b> ключови думи. Те трябва да започват с различни букви.",
             "Превърни съобщението в цифри с <b>първата</b> ключова дума.",
             "Прочети тези цифри с <b>втората</b> ключова дума, все едно са съобщение. Получаваш нови букви.",
             "Ако цифрите свършат, преди да стигнеш до буква, добави каквито цифри искаш, докато стигнеш.", "Изпрати новите букви."),
        dec_h="Прочети съобщение", dec=("Превърни тайните букви в цифри с <b>втората</b> ключова дума.",
             "Прочети тези цифри с <b>първата</b> ключова дума. Съобщението се появява.",
             "Цифрите, които остават накрая, са добавени само за да се довърши последната буква. Не им обръщай внимание."),
        ex="Пример: {word} с ключови думи {key} и {key2}",
        fig="За писане върви по таблицата надолу, а за четене – нагоре. Цифрите в двете половини са същите, но буквите започват "
            "и свършват на различни места.",
        rows=("Съобщение", "Първа ключова дума", "Цифри", "Втора ключова дума", "Тайни букви"),
        send="Изпрати:", back="Сините цифри <b class='add'>{pad}</b> са добавени, за да се довърши последната буква, {last}. При четене те "
             "остават накрая и не им се обръща внимание.",
        try_t="Прочети тези тайни букви. Първата ключова дума е <b>{0}</b>, а втората е <b>{1}</b>.",
        tips=("Винаги записвай цифрите по средата. Една грешка може да развали всичко след нея.",
              "Ако ключовите думи започват с една и съща буква, началото на съобщението се издава. Ако са еднакви, то изобщо не е скрито.",
              "{sp} може да се появи и сред тайните букви, дори накрая. Записвай го като всяка друга буква.",
              "Понякога от добавените цифри се получава една буква в повече след съобщението. Не ѝ обръщай внимание.")),
}

SP = '<i class="sp"></i>'
CELL = {"0": '<i class="c"></i>', "1": '<i class="c k"></i>'}


def show(c):
    return SP if c == m.SPACE else c


def svg_path(shape, fill):
    d = ""
    for p in shapely.get_parts(shape):
        if p.geom_type == "Polygon":
            for r in (p.exterior, *p.interiors):
                d += "M" + "L".join(f"{x:.2f} {-y:.2f}" for x, y in r.simplify(0.01).coords[:-1]) + "Z"
    return f'<path fill="{fill}" fill-rule="evenodd" d="{d}"/>'


def route(code, letter):
    """Centre line from the knob to a letter, as in model.tree_lines."""
    path = code.path[letter]
    pts = [m.at(m.HUB_R, code.phi(""))]
    for d in range(len(path)):
        mid, here, there = m.RING_0 + (d + 0.5) * m.RING_W, code.phi(path[:d]), code.phi(path[:d + 1])
        pts += [m.at(mid, here + (there - here) * i / 20) for i in range(21)]
    pts.append(m.at(m.LINE_END + 0.3, code.phi(path)))
    return LineString(pts)


def wheel(code, key, letter, labels):
    back = lambda s: m.turned(s, -code.alphabet.index(key) * code.step)
    holes = unary_union(list(m.windows(code).values()))
    line = route(code, letter).buffer(0.75).difference(holes)
    s = f'<circle r="{m.KEY_R}" fill="#fff" stroke="#777" stroke-width=".3"/>'
    s += "".join(svg_path(back(x), "#111") for x in (m.black_cells(code), m.fence(code), m.key_letters(code)))
    s += svg_path(m.tree_outline(code).difference(holes), "#ffa366")
    s += "".join(svg_path(x, "#111") for x in (m.tree_lines(code), m.tree_letters(code), m.mark(), m.circle(m.HUB_R)))
    s += svg_path(line.buffer(0.35).difference(holes), "#fff") + svg_path(line, "#0a5bd3")
    spot = Point(m.at(m.LETTER_R, code.phi(code.path[letter])))
    s += f'<circle cx="{spot.x:.2f}" cy="{-spot.y:.2f}" r="3.9" fill="none" stroke="#0a5bd3" stroke-width=".9"/>'
    # Pointers run outwards between two letters, so they cover nothing.
    top, window, knob, rim = labels
    fork = min((f for f in code.forks if len(f) > 3), key=lambda f: abs(code.phi(f) - 228))
    gap = (round(132 / code.step - 0.5) + 0.5) * code.step
    lines = ((0, m.KEY_R - 0.6, 48, top, "middle", 0, -1), (code.phi(fork), m.RING_0 + (len(fork) + 0.5) * m.RING_W, 50, window, "start", None, 4),
             (gap, m.KEY_LETTER_R, 50, rim, "end", None, 4))
    for phi, r0, r1, text, anchor, dx, dy in lines:
        (x0, y0), (x1, y1) = m.at(r0, phi), m.at(r1, phi)
        d = f'd="M{x0:.2f} {-y0:.2f}L{x1:.2f} {-y1:.2f}"'
        s += (f'<path {d} stroke="#fff" stroke-width="1.2"/><path {d} stroke="#111" stroke-width=".45"/>'
              f'<circle cx="{x0:.2f}" cy="{-y0:.2f}" r=".9" fill="#111" stroke="#fff" stroke-width=".3"/>'
              f'<text x="{x1 + dx if dx is not None else (-51.5 if anchor == "start" else 51.5):.2f}" y="{-y1 + dy:.2f}" text-anchor="{anchor}">{text}</text>')
    s += f'<text x="0" y="1.2" text-anchor="middle" fill="#fff">{knob}</text>'
    return f'<svg viewBox="-52 -53 104 100">{s}</svg>'


def page(lang):
    t, code = T[lang], m.Code(lang)
    table = preview.read_table(code)
    enc = lambda word, key: [preview.encode(code, table, c, key[i % len(key)]) for i, c in enumerate(word)]
    bits, puzzle = enc(t["word"], t["key"]), "".join(enc(t["puzzle"], t["puzzle_key"]))
    # The PDF must not contain an example that can't be read back.
    assert preview.decode(code, table, "".join(bits), t["key"]) == t["word"]
    assert preview.decode(code, table, puzzle, t["puzzle_key"]) == t["puzzle"]
    f = dict(w=CELL["0"], b=CELL["1"], sp=SP, word=t["word"], key=t["key"], c=t["word"][0], k=t["key"][0], k2=t["key"][1],
             bits=bits[0], cells='<span class="cells">' + "".join(CELL[b] for b in bits[0]) + "</span>")
    steps = lambda xs: "<ol>" + "".join(f"<li>{x.format(**f)}</li>" for x in xs) + "</ol>"
    keys = [t["key"][i % len(t["key"])] for i in range(len(t["word"]))]
    cells = (t["word"], keys, [f'{b}<br><span class="cells">{"".join(CELL[x] for x in b)}</span>' for b in bits])
    rows = "".join(f"<tr><th>{h}</th>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for h, r in zip(t["rows"], cells))
    group = lambda b: "".join(b)
    return f'''<section lang="{lang}"><header><h1>{t["title"]}</h1><p>{t["intro"]}</p></header>
<div class="top"><div>{wheel(code, t["key"][0], t["word"][0], t["labels"])}</div>
<div class="how"><h2>{t["key_h"]}</h2>{steps(t["key_s"])}<h2>{t["enc_h"]}</h2>{steps(t["enc"])}<h2>{t["dec_h"]}</h2>{steps(t["dec"])}</div></div>
<div class="ex"><h2>{t["ex"].format(**f)}</h2><p>{t["fig"].format(**f)}</p><table>{rows}</table>
<p>{t["send"]} <b class="bits">{group(bits)}</b></p><p>{t["back"].format(**f)}</p></div>
<div class="end"><div><h2>{t["try_h"]}</h2><p>{t["try_t"].format(key=t["puzzle_key"])}</p><p class="bits big">{puzzle}</p>
<p class="ans">{t["answer"]}: {t["puzzle"]}</p></div>
<div><h2>{t["tips_h"]}</h2><ul>{"".join(f"<li>{x.format(**f)}</li>" for x in t["tips"])}</ul></div></div></section>'''


def split(code, table, bits, key):
    """Decode bits with key, adding the fewest bits that finish the last letter: [(letter, its bits)]."""
    out = []
    while bits:
        k = key[len(out) % len(key)]
        codes = sorted((preview.encode(code, table, c, k), c) for c in code.alphabet)
        fits = [x for x in codes if bits.startswith(x[0])] or [x for x in codes if x[0].startswith(bits)]
        b, c = min(fits, key=lambda x: len(x[0]))
        out.append((c, b))
        bits = bits[len(b):]
    return out


def double(code, table, word, key, key2):
    """(bits of each letter of word, secret letters with their bits, added bits), checked by reading it back."""
    assert key[0] != key2[0]
    first = [preview.encode(code, table, c, key[i % len(key)]) for i, c in enumerate(word)]
    bits = "".join(first)
    secret = split(code, table, bits, key2)
    sent = preview.encode(code, table, "".join(c for c, _ in secret), key2)
    assert sent.startswith(bits)
    back = split(code, table, sent, key)
    # The added bits must not make an extra letter here; the text says that they are just left over.
    whole = [c for i, (c, b) in enumerate(back) if len("".join(x for _, x in back[:i + 1])) <= len(sent)]
    assert "".join(whole) == word
    return first, secret, sent[len(bits):]


def double_page(lang):
    t, d, code = T[lang], D[lang], m.Code(lang)
    table = preview.read_table(code)
    first, secret, pad = double(code, table, t["word"], t["key"], d["key2"])
    assert pad
    puzzle = double(code, table, d["puzzle"], *d["puzzle_keys"])[1]
    f = dict(word=t["word"], key=t["key"], key2=d["key2"], pad=pad, last=secret[-1][0], sp=SP)
    steps = lambda xs: "<ol>" + "".join(f"<li>{x.format(**f)}</li>" for x in xs) + "</ol>"
    span = lambda xs, cls: "".join(f'<td class="{cls}" colspan="{n}">{show(c)}</td>' for c, n in xs)
    top = [(c, len(b)) for c, b in zip(t["word"], first)]
    low = [(c, len(b)) for c, b in secret]
    keyed = lambda xs, key: [(key[i % len(key)], n) for i, (_, n) in enumerate(xs)]
    rest = f'<td class="none" colspan="{len(pad)}"></td>'
    bits = "".join(f"<td>{b}</td>" for b in "".join(first)) + "".join(f'<td class="add">{b}</td>' for b in pad)
    lines = (("", span(top, "big") + rest), ("", span(keyed(top, t["key"]), "") + rest), ("bitrow", bits),
             ("", span(keyed(low, d["key2"]), "")), ("", span(low, "big secret")))
    rows = "".join(f'<tr class="{cls}"><th>{h}</th>{cells}</tr>' for h, (cls, cells) in zip(d["rows"], lines))
    letters = lambda xs: '<span class="letters">' + "".join(f"<span>{show(c)}</span>" for c, _ in xs) + "</span>"
    return f'''<section lang="{lang}"><header><h1>{d["title"]}</h1><p>{d["intro"]}</p></header>
<div class="two"><div><h2>{d["enc_h"]}</h2>{steps(d["enc"])}</div><div><h2>{d["dec_h"]}</h2>{steps(d["dec"])}</div></div>
<div class="ex"><h2>{d["ex"].format(**f)}</h2><p>{d["fig"]}</p><table class="double">{rows}</table>
<p>{d["send"]} {letters(secret)}</p><p>{d["back"].format(**f)}</p></div>
<div class="end"><div><h2>{t["try_h"]}</h2><p>{d["try_t"].format(*d["puzzle_keys"])}</p><p>{letters(puzzle)}</p>
<p class="ans">{t["answer"]}: {d["puzzle"]}</p></div>
<div><h2>{t["tips_h"]}</h2><ul>{"".join(f"<li>{x.format(**f)}</li>" for x in d["tips"])}</ul></div></div></section>'''


CSS = '''@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:10.2pt/1.33 "Segoe UI",Arial,sans-serif;color:#111;
-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{width:210mm;height:296.5mm;padding:11mm 14mm 9mm;display:flex;flex-direction:column;justify-content:space-between;break-after:page;overflow:hidden}
section:last-child{break-after:auto}h1{font-size:25pt;line-height:1.1;margin:0 0 1.5mm}h2{font-size:12.5pt;line-height:1.2;margin:0 0 1.2mm}p{margin:0 0 2mm}
.top{display:grid;grid-template-columns:92mm 1fr;gap:7mm;align-items:center}svg{width:92mm;display:block}svg text{font:600 3.5px "Segoe UI",Arial}
ol,ul{margin:0 0 2.6mm;padding-left:5mm}li{margin-bottom:.5mm}.how ol:last-child,.end ul{margin-bottom:0}
.ex{border-top:.5mm solid #111;border-bottom:.5mm solid #111;padding:3.5mm 0 1.5mm}
.cells{white-space:nowrap}table{border-collapse:collapse;width:100%;margin:1mm 0 3mm}th{text-align:left;font-weight:600;font-size:10pt;width:31mm}td{text-align:center;font-size:14pt;font-weight:600}
th,td{border-bottom:.2mm solid #999;padding:1.1mm 1mm}
.c{display:inline-block;width:3.4mm;height:3.4mm;border:.35mm solid #111;background:#fff;margin:0 .5mm;vertical-align:-.4mm}.c.k{background:#111}
.sp{display:inline-block;width:3.6mm;height:1.8mm;border:.55mm solid #111;border-top:0;margin:0 .5mm}
.bits{font-family:Consolas,monospace;letter-spacing:.04em;overflow-wrap:anywhere}.big{font-size:14pt;font-weight:700;line-height:1.35}
.end{display:grid;grid-template-columns:1fr 1fr;gap:9mm}.ans{transform:rotate(180deg);font-size:8.5pt;margin:2mm 0 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:9mm}.two li{margin-bottom:1.2mm}.add{color:#0a5bd3}
.double{table-layout:fixed;margin:2mm 0 4mm}.double th{border:0;font-size:9.5pt;line-height:1.15;padding-left:0}.double td{border:.25mm solid #111;padding:1mm 0;font-size:12pt}
.double td.big{font-size:17pt;font-weight:700}.double td.secret{background:#ffd9bd}.double .bitrow td{font:700 12pt Consolas,monospace;padding:2mm 0}.double td.none{border:0}
.letters span{display:inline-block;min-width:7.5mm;text-align:center;border:.25mm solid #111;background:#ffd9bd;font-size:14pt;font-weight:700;line-height:7.5mm;margin:0 .8mm .8mm 0;vertical-align:middle}'''


def main():
    html = f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Secret Huffman wheel: instructions</title><style>{CSS}</style></head><body>{page("en")}{double_page("en")}{page("bg")}{double_page("bg")}</body></html>'
    out = HERE / "instructions.pdf"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(html, encoding="utf-8")
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer",
                        f"--print-to-pdf={out}", src.as_uri()], check=True, capture_output=True, timeout=90)
    print(out)


if __name__ == "__main__":
    main()
