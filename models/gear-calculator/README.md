# Gear calculator

**Status:** designing, ready for a first test print · started 2026-12-23
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`

## Purpose

A 3-digit adding machine (000–999) for the kids (4 and 7) to print and build together.
Each column has a dial with ten finger holes, like an old phone: put a finger in the
hole showing a number and turn until the finger hits the stop, and that number is
added. When the ones dial goes past 9, a pin under it kicks the tens wheel on by one
(the carry). The tens wheel does the same for the hundreds, so 999 + 1 rolls over to 000.

- **4-year-old:** dial a number, hear the clicks, watch the answer change. Big holes, a
  stop to turn against, a click for every number.
- **7-year-old:** real sums with carrying (38 + 47 = dial 8 then 7 on the ones, 3 then 4
  on the tens). Subtraction and borrowing work by turning backwards, see below.

## How it works

```
              hundreds          tens              ones
dials           ↻ adds         ↺ adds           ↻ adds        (seen from above)
under deck     star  ◄─────  star + pin  ◄─────  pin           (carry goes right to left)
```

- **Dial** (one per column): ten finger holes, and the result digits 0–9 engraved round
  the middle. The answer is read in the little frame at the top of each dial.
- **Deck:** fixed plate under the dials. The numbers 1–9 printed on it show through the
  holes: the hole over "3" is always 3 steps from the stop.
- **Stop:** fixed arm over each dial, between two holes. A dialled hole comes to rest
  next to it. It also frames the answer digit and holds the dial on.
- **Detent:** a spring cut into the deck, with a ridge that clicks into 10 grooves under
  each dial. It sets the digit positions and finishes each carry.
- **Carry:** under the deck, the ones wheel has one pin and the tens wheel has a star with
  ten notches. As the ones dial goes from 9 to 0 the pin pushes the star 32° on its own.
  The detent pulls it the last 4° into place ("clack"). The tens wheel carries into the
  hundreds the same way.
- Wheels that drive each other turn opposite ways. So **ones and hundreds add
  clockwise and tens adds anticlockwise**. Each dial has its own stop and its own numbers,
  so the rule is always: *finger in the number, turn until it stops*.

`model.py` checks the carry before it exports anything. In 2D it sweeps the real pin
past the real star and fails if any of these goes wrong:

- the carry jams;
- the star doesn't end exactly one digit on;
- the pin alone doesn't push the star clearly past half a digit;
- the waiting pin blocks the next dial (the tens dial must turn freely while the ones
  dial shows 9 or 0).

The carry still works with the star out of place by ±3° and with clearances from 0.2 to
0.6 mm. The script also checks that no two parts overlap at six different dial readings.

## Using it

| To do | How |
|-------|-----|
| Add 5 | finger in the hole showing **5**, turn until the finger hits the stop |
| Add 37 | dial **7** on the ones, then **3** on the tens |
| Clear | turn each dial **backwards** until it shows 0 (backwards from 1–9 never borrows) |
| Take away 3 | finger in the hole showing **6** (3 + 6 = 9), turn **backwards** until it hits the other side of the stop |

To take away *n*, use the hole showing 9 − *n* and turn the other way. Borrowing
happens by itself (100 − 1 = 099), the same way the carry does going forwards.

## Requirements and measurements

Nothing to measure: it is free-standing. Design numbers (all in `model.py`):

| What | Value |
|------|-------|
| Footprint | 248 × 107 mm, 36 mm tall (fits the P2S plate with 1 mm to spare) |
| Dials | Ø 74 mm, 6 mm thick, finger holes Ø 13 mm |
| Column spacing | 78 mm |
| Carry | pin Ø 8 on a 46 mm radius, star Ø 64 with 10 notches R 4.8 |
| Axles | Ø 10 mm posts in the base; the dial turns on the post (0.25 mm play) |
| Dial to carry wheel | keyed "D" tube, 0.15 mm play: only fits one way, so the phase is always right |
| Stop on post | press fit (0.10 mm); the stop's leg plugs into the deck |
| Detent spring | 9 × 2 mm, 28.5 mm long; 0.7 mm grooves, about 4 N at the peak |

Clearances are the starting values in `printkit/p2s.py`; print
[tolerance-test](../tolerance-test/) first if you haven't.

## Parts and plates

| Plate (`out/*.gcode.3mf`) | Parts | Notes |
|---------------------------|-------|-------|
| `base` | base | floor, walls, the three posts. Front is open so you can watch the wheels |
| `deck` | deck | numbers on top; the three spring tongues are cut into it |
| `hands` | the three stops | all three on one plate |
| `gears` | the three carry gears | each engraved with its column (100, 10, 1) |
| `dials` | the three dials | own plate, so a colour change for the digits can't stripe the gears |

Plates are grouped by colour, so none of them needs a filament swap.

All parts print flat as exported, without supports. Dials print face down (the textured
plate gives the face its texture) and stops print upside down. The only overhang the
check reports is on the dials: 207 mm² of roof over the engraved digits. These are short
bridges (< 6 mm) and print fine.

Colours (orange, white and black on hand): base and deck **white**, hands **black**, gears
and dials **orange**. In one colour the three dials look alike but are not the same (the
tens digits run the other way, the ones tube is shorter), so each dial has **dots under
it**: 1 dot = ones, 2 = tens, 3 = hundreds. The hands need no mark: the hundreds and ones
stops are identical, and the tens stop's leg only fits its own hole in the deck.

- **Deck numbers:** add a filament change at **3.0 mm** in Bambu Studio (layer view,
  right-click the slider → add pause / change filament) to print the raised numbers black. Optional, but white-on-white numbers are hard to read.
- **Dial digits:** fill the engraved digits with a paint marker. Or print the face in the
  dial colour, then change to white at 0.8 mm and back to the dial colour at 1.4 mm.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic (PETG also fine; the springs like it better) |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | 2 / 15% (default); 3 walls on the deck makes the springs last longer |
| Supports | none |
| Orientation | as exported |
| Time / weight | see table below |

| Plate | Time | Filament |
|-------|------|----------|
| base | 2 h 06 min | 89 g |
| deck | 1 h 30 min | 62 g |
| hands | 0 h 28 min | 8 g |
| gears | 1 h 17 min | 54 g |
| dials | 1 h 39 min | 40 g |
| **total** | **about 7 h** | **253 g** |

Times are Bambu Studio's estimates, including the printer's start routine.

## Assembly (good job for the kids)

1. **Gears onto the posts:** each gear has its column engraved on top: **100** on the
   left post, **10** in the middle, **1** on the right, engraved side up. They sit on
   the round collars. Upside down they still fit, but the carry would happen at the
   wrong number.
2. **Deck on:** lay it over the walls so the 8 pegs go into its holes, numbers up.
3. **Dials:** push each dial's tube through the deck and into its gear. The flat on the
   tube only fits one way; turn the gear underneath until it drops in. Count the dots
   under each dial: 3 dots on the left (100), 2 in the middle (10), 1 on the right (1).
4. **Stops:** push each stop down onto the top of the post, leg into the small hole in
   the deck outside the dial. It is a press fit. Once everything works, a drop of
   superglue on the post keeps small hands from pulling it off.
5. Turn each dial backwards to 0 and try 9 + 1 on the ones dial: the tens should click
   over to 1.

## Before printing, know that

- **First print is a test.** The carry needs the gears to turn freely. If a dial is
  stiff, check the collars and the tube in the deck hole for strings or elephant's foot.
- **The detent springs are the wear part.** They flex about 1 mm on every click. If one
  cracks, only the deck needs reprinting. PETG would last longer than PLA.
- **Small parts:** the stops are 64 mm long and the rest are bigger, but supervise the
  4-year-old during assembly anyway.
- The posts are printed upright, so the dials turn along the layer lines (smooth), not
  across them.
- Rebuild after changing a number: `python models/gear-calculator/model.py`
  (`--no-slice` to skip slicing, `--no-check` to skip the carry and collision checks).

## 3D preview

`python preview.py` (after `model.py`) writes `out/preview/`: the assembled parts as a
GLB, the carry curve from `carry_check`, and `preview.html` as the page. The page drops
the parts in, then dials 7, +5 (carry), +80, +9 (double carry), −3 (borrow) and clears.
Add `?at=step,seconds` to the URL to freeze one moment. Serve the folder over HTTP
(`python -m http.server`): the page fetches its files, so opening it from disk fails.
Hosted copy: https://claude.ai/artifact/DhpjDm3rXL4teZDGybPUs2

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
|      |         |        |       |
