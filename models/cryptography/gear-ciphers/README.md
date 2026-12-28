# Gear ciphers

**Status:** ready for the test print · started 2026-12-28
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`; `preview.py` puts the parts together, checks teeth, fits and
coding for all four wheel sets, and draws `out/wheels.png` and `out/assembly.png`

## Purpose

A box that encodes and decodes messages with two gears, and holds all its own parts. The lid hides the wheels and its window
shows one pair of letters. Changing the wheels changes the cipher and the alphabet.

| Wheel set | White wheel | Orange gear and dial | How it codes |
|-----------|-------------|----------------------|--------------|
| English twin | `white-en`, 27 | `en-twin`, 27 | fixed pairs, the same action codes and decodes |
| English drift | `white-en`, 27 | `en-drift`, 26 | the pairs move on by one every turn |
| Bulgarian twin | `white-bg`, 31 | `bg-twin`, 31 | as English twin |
| Bulgarian drift | `white-bg`, 31 | `bg-drift`, 30 | as English drift |

One white wheel per alphabet is enough, because with the space it has the same letters for both ciphers.
The open box sign is the space. Each dial fits only the gear with the same number of teeth; the gears
are marked, for example `EN 27`.

## How to use it

**What goes where:** the wheels in use sit on the two pillars of the deck. The other white wheel and
three orange wheels lie under the deck in two stacks of two. The two knobs fit every wheel.

**Take it out of the drawer:** lift the lid at the notches on the short sides. Take the two knobs off their
pegs, front and back, gripping them through the openings in the long walls. Close the lid and push
the knobs through its round holes into the wheels; turn them a little until the six-sided ends drop in.

**Put it away:** pull out both knobs, lift the lid, stand the knobs on their pegs with the wide end up, and
close the lid.

**Change the wheels:**
1. Pull out the knobs and lift the lid. The lid can't come off while the knobs are in.
2. Take off the wheels. Pull the deck out by its pillars and swap the wheels with the ones underneath.
   Any wheel can go in any place, letters up. Keep each orange dial pressed onto its own gear.
3. Put the deck back, then the white wheel on the left pillar and the orange one on the right, gear
   down. Close the lid and push in the knobs.

**Set the key:** turn the white knob until the space shows. Hold it still and turn the orange knob,
click by click, until the key letter shows next to the space. Both people need the same key letter.
After that use only the white knob.

**Twin:**
1. Turn the white knob until your letter is on the white side and write down the orange one.
   If that is the space sign, write `_`.
2. To decode, do exactly the same with the coded letters.
3. For a stronger code use a key word: set the key to its next letter before every letter.

**Drift:**
1. Start with the space in the window. Always turn the white knob the way the arrow points.
2. Turn to the next letter of the message on the white side and write down the orange one.
3. Put an X (Bulgarian: Х) between double letters: MEET becomes MEXET.
4. To decode, set the same key, start at the space and turn the same way until the coded letter is on
   the **orange** side. Read the white one.
5. If you turn past a letter, go back to the last letter you wrote and go on from there.

## Requirements and measurements

| What | Value |
|------|-------|
| Closed box with all parts inside | 147 × 77 × 34.6 mm |
| Height in use, with the knobs | 39 mm |
| Between the pillars | 66 mm for every set |
| Letters | 4.8 mm English, 4.2 mm Bulgarian |
| Window | 15.2 × 6.6 mm |
| Gear play | 0.35 mm at the teeth (calculated) |

## Design decisions

- **Same pillar distance for all sets:** the English gears have bigger teeth than the Bulgarian ones, so
  they only work with their own alphabet. The drift gears have one tooth less and a corrected tooth
  shape (profile shift) to fit the same distance.
- **Key without opening the lid:** two springs in the orange gear click into a wavy wall in the dial.
  They bend along the layers.
- **Everything in one box:** the knobs come off, so every wheel is a disc 9 mm high and the spares stack
  flat under the deck. The spare stacks are 71.4 mm apart, so their teeth can't meet.
- **Knobs stored inside:** they stand in the gaps between the two round wheels. A narrow neck passes the
  gear teeth and the lid, and the 18 mm cap sits above both. Tabs on the lid close the openings in the walls.
- Letters are black, from one filament change per plate.

## Test print first

`plate-1-test` is the English twin gear, its dial, a knob and a post on a round foot. Put the
gear on the post, press the dial on, push the knob in and turn it while you hold the gear.

| Result | Change in `model.py` |
|--------|----------------------|
| Clicks too weak, key slips | `PRELOAD` 0.15 → 0.4 |
| Too hard to turn | `ARM_T` 1.4 → 1.2 |
| Knob too tight or too loose in the dial | `hexagon()` in `make_knob` → `hexagon(-0.1)` / `hexagon(0.05)`; reprint only the knobs |
| Wheel tight on the post | `CLEARANCE_SLIDE` in `printkit/p2s.py` (used by other models too) |

If it works, keep the gear and dial: they are the real parts. The post and the two-coloured knob are only
for the test. It does not test the lid. If the lid is too tight, sand the two ridges on its long sides.

Rebuild with `python models/cryptography/gear-ciphers/model.py --slice`, then run `preview.py`.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Supports | none |
| Orientation | as modelled; the lid lies on its top |

| File in `out/` | AMS filament 1 | AMS filament 2 | Time | Weight |
|----------------|----------------|----------------|------|--------|
| `plate-1-test.gcode.3mf` | orange | black from z 3.8 | 53 min | 23 g |
| `plate-2-gears.gcode.3mf` (with both knobs) | black | – | 1 h 35 min | 38 g |
| `plate-3-box.gcode.3mf` (box, deck, lid) | black | – | 2 h 21 min | 107 g |
| `plate-4-orange-dials.gcode.3mf` | orange | black from z 3.8 | 1 h 2 min | 31 g |
| `plate-5-white-wheels.gcode.3mf` | white | black from z 8.6 | 57 min | 29 g |

**If a part fails:** `out/single/` has a print file for every part on its own, with
the same AMS slots as in the table. On plates 2 and 3 the parts are separate objects, so a failed one can be
skipped on the printer while the others go on. On plates 1, 4 and 5 the parts are one object, because of
the colour change.

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
