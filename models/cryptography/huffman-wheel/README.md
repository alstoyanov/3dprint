# Secret Huffman wheel

**Status:** ready for the first print (English wheel) · started 2026-12-28
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`; `preview.py` encodes and decodes messages by reading the printed
shapes, checks the fits, and draws `out/wheels.png` and `out/section.png`

**Simulator:** https://claude.ai/artifact/M39DyA8EkB1L7UwFmaW67q (private) has the same trees and key pattern

**Instructions to print:** `instructions.pdf`, A4, pages 1–2 in English and 3–4 in Bulgarian, each with an
example and a puzzle. Print it double-sided for one sheet per language. `instructions.py` makes it from the model; run it again after changing `SEED`.

## Purpose

Turns letters into 0s and 1s and back with a Huffman tree: common letters get short codes. A key disc
under the tree changes which side of each fork is 0 and which is 1, so the bits are secret. The lengths
of the codes never change, so the messages stay short: about 4.2 bits per letter.

There is one wheel for English and one for Bulgarian, both with a space. Each works on its own, or
three pegs join them back to back into one two-sided wheel.

## How to use it

**Set the key:** hold the white rim and turn the knob until the arrow points at the first letter of the
key word. Before every new letter of the message, turn to the next letter of the key word. After the
last one start the key word again.

**Encode:** follow the raised line from the knob to your letter. At each window write down the colour on
the side you take: white is 0, black is 1.

**Decode:** start at the knob. At each window take the side with the colour of the next bit, until you
arrive at a letter. Then turn to the next key letter and start again at the knob.

To try it: HELLO WORLD with the key word OAK is

`0100 001 01100 11000 1000 111 111000 1000 0000 11000 11001`

Write the real message without the gaps. The open box sign is the space, also in the key.

**Double secret:** encode with one key word, decode the bits with a second one, and send the letters that
come out; the reader goes back the same way. If the bits run out inside a letter, add any bits to finish it.
The key words must start with different letters: the same key word twice gives the message itself.
HELLO with OAK and SUN is TESRED. Tested on 1000 random messages per alphabet.

**Your own secret disc:** change `SEED` in `model.py` to another number and build again. Messages only
work between key discs with the same number. The simulator and the example above are for 20261228, and
`preview.py` compares with that example, so it stops at that check for another number.

## Requirements and measurements

| What | Value |
|------|-------|
| One wheel | 91 mm across, 8.8 mm thick at the knob, 5.4 mm elsewhere |
| Both wheels back to back | 91 mm across, 17.6 mm at the knobs |
| Smallest window | 2.9 × 1.9 mm English, 2.6 × 1.8 mm Bulgarian, half white and half black |
| Letters on the tree | 4.6 mm English, 4.2 mm Bulgarian |
| Letters on the rim | 4.0 mm |

## Design decisions

- **A window at every fork:** there is exactly one fork for every gap between two neighbouring letters, so
  all windows are at different angles and each click puts a new cell under each window.
- **Clicks:** three springs in the edge of the tree disc press into notches in the black ring.
- **Gap over the pattern:** the tree disc runs on two smooth rings, 0.4 mm above the black cells, so a small
  blob or a slight warp does not make it scrape.
- **Codes of 7 bits at most:** a true Huffman tree needs 10 bits for rare letters. The limit makes messages
  less than 1 % longer. The letter frequencies are approximate.

## Assembly

1. Lay the tree disc into the black ring of the key disc of the same alphabet. Press the three springs in a
   little with a fingernail.
2. Push a pin through the back of the key disc into the knob until its head is flush. If it sits loosely, put a
   small drop of glue **into the knob**, not on the pin's smooth part: that has to turn in the key disc.
3. Optional: press the three pegs into the back of one wheel and push the other wheel onto them.

## Check on the first print

Print files 1 to 3, which make a complete English wheel, before the Bulgarian one.

| Result | Change in `model.py` |
|--------|----------------------|
| Colours in the windows hard to tell apart | `WINDOW_IN` 0.3 → 0.2, `RING_W` 2.4 → 2.5 |
| Clicks too weak | `NOTCH` 0.6 → 0.7 |
| Hard to turn | `ARM_T` 1.4 → 1.2 |
| Pin won't go in / falls out | `PIN_R + 0.1` in `make_pin` → `+ 0.0` / `+ 0.2` |

Rebuild with `python models/cryptography/huffman-wheel/model.py --slice`, then run `preview.py`.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Supports | none |
| Orientation | as modelled |

| File in `out/` | AMS filament 1 | AMS filament 2 | Time | Weight |
|----------------|----------------|----------------|------|--------|
| `1-tree-en.gcode.3mf` | orange | black from z 1.8 | 28 min | 10 g |
| `2-key-en.gcode.3mf` | white | black from z 2.6 | 40 min | 17 g |
| `3-pins-and-pegs.gcode.3mf` (for both wheels) | any | – | 12 min | 1 g |
| `4-tree-bg.gcode.3mf` | orange | black from z 1.8 | 28 min | 10 g |
| `5-key-bg.gcode.3mf` | white | black from z 2.6 | 41 min | 17 g |

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
