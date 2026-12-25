# Gear calculator

**Status:** test print · v1 printed 2026-12-24, v2 (dial recess, no springs, engraved deck numbers) ready · started 2026-12-23
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`

## Purpose

A 3-digit adding machine (000–999) for the kids (4 and 7) to print and build together.
Each column has a dial with ten finger holes, like an old phone: put a finger in the
hole showing a number and turn until the finger hits the stop, and that number is
added. When the ones dial goes past 9, a pin under it kicks the tens wheel on by one
(the carry). The tens wheel does the same for the hundreds, so 999 + 1 rolls over to 000.

- **4-year-old:** dial a number, watch the answer change. Big holes and a stop to turn
  against.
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
- **Deck:** fixed plate under the dials. The numbers 1–9 engraved in it show through the
  holes: the hole over "3" is always 3 steps from the stop.
- **Stop:** fixed arm over each dial, between two holes. A dialled hole comes to rest
  next to it. It also frames the answer digit and holds the dial on.
- **No detent springs (v2):** the v1 deck had a spring tongue under each dial that
  clicked it onto every digit. v2 leaves them out (`DETENT = False` in `model.py`):
  friction holds the dials, and the stop lines a dial up exactly at the end of every
  turn. The grooves under the dials stay, so the new dials also fit the v1 deck.
- **Carry:** under the deck, the ones wheel has one pin and the tens wheel has a star with
  ten notches. As the ones dial goes from 9 to 0 the pin pushes the star 32° and leaves it
  there, 4° short of a full digit. So a carried digit sits a little off-centre in its
  frame (about 1 mm) until that dial is next turned by hand, which lines it up again at
  the stop. The tens wheel carries into the hundreds the same way.
- Wheels that drive each other turn opposite ways. So **ones and hundreds add
  clockwise and tens adds anticlockwise**. Each dial has its own stop and its own numbers,
  so the rule is always: *finger in the number, turn until it stops*.

`model.py` checks the carry before it exports anything. In 2D it sweeps the real pin
past the real star and fails if any of these goes wrong:

- the carry jams;
- the star ends more than 6° short of one digit (v2 ends 4° short);
- in a double carry (99 + 1) the hundreds would be left half a digit on;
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
| Dial to deck | 0.8 mm, 1.6 mm over the ring of numbers (recess under the dial); the dial rests on the end of its tube |
| Detent spring | none in v2. v1: 9 × 2 mm, 28.5 mm long, 0.7 mm grooves |

Clearances are the starting values in `printkit/p2s.py`; print
[tolerance-test](../tolerance-test/) first if you haven't.

## Parts and plates

| Plate (`out/*.gcode.3mf`) | Parts | Notes |
|---------------------------|-------|-------|
| `base` | base | floor, walls, the three posts. Front is open so you can watch the wheels |
| `deck` | deck | numbers engraved 1 mm deep; prints **face down** (smooth textured top) |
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

- **Deck numbers:** `deck.gcode.3mf` is a two-colour AMS print. It prints face down:
  white up to 1.0 mm (the face, solid, with the engraved numbers), black from 1.2 to
  1.6 mm (the floor of every number), then white. When you start it from the printer,
  map **filament 1 to the white AMS slot and filament 2 to the black slot**. A thin black
  line shows along the deck's edges. Without an AMS, slice `out/deck.stl` yourself and
  fill the numbers with a black marker instead.
- **Dial digits:** fill the engraved digits with a paint marker. Or print the face in the
  dial colour, then change to white at 0.8 mm and back to the dial colour at 1.4 mm.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic (PETG also fine) |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | 2 / 15% (default) |
| Supports | none |
| Orientation | as exported |
| Time / weight | see table below |

| Plate | Time | Filament |
|-------|------|----------|
| base | 2 h 06 min | 89 g |
| deck | 1 h 47 min | 73 g (68 white + 5 black, purge included) |
| hands | 0 h 28 min | 8 g |
| gears | 1 h 17 min | 54 g |
| dials | 1 h 39 min | 40 g |
| **total** | **about 7 h 15 min** | **264 g** |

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
5. Turn each dial backwards to 0 and try 9 + 1 on the ones dial: the tens should move
   over to 1.

## Before printing, know that

- **First print is a test.** The carry needs the gears to turn freely. If a dial is
  stiff, check the collars and the tube in the deck hole for strings or elephant's foot.
- **No springs, so the dials turn freely** and a bump can move one. If you miss the
  click, set `DETENT = True` in `model.py` for the v1 deck (springs, raised numbers,
  printed face up). The v2 dials work with either deck.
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
| 2026-12-24 | v1: base, deck, gears, dials (white / orange; stops not yet printed) | dials hard to turn | The dials dragged on the raised hole numbers of the deck: only 0.8 mm gap, and a dial tilts on its post. v2 engraves the deck numbers (flat deck, reprint the deck only). The printed dials (with the 1/2/3 dots) work on it: 0.8 mm gap to a flat deck. The v2 dials only add a 0.8 mm recess over the number ring, needed only with the v1 deck. |
