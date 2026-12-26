# Gear calculator

**Status:** test print · v1 2026-12-24, v2 2026-12-25 (no springs: failed), v3 2026-12-25 (deck springs: stuck), v4 ready (flat v2 deck, spring blade on each stop, scalloped dial rims) · started 2026-12-23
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
- **Deck:** fixed plate under the dials. The numbers 1–9 engraved in it show through the
  holes: the hole over "3" is always 3 steps from the stop.
- **Stop:** fixed arm over each dial, between two holes. A dialled hole comes to rest
  next to it. It also frames the answer digit and holds the dial on.
- **Detent (v4):** a thin blade on each stop runs round the outside of its dial, one digit
  past the stop arm, and presses a round nose into ten scallops in the dial's rim. It is
  essential, not decoration: it holds every wheel exactly on a digit so the next carry can
  engage, stops a carried wheel from overshooting, and holds a wheel still when a
  neighbour rubs on it. (v2 tried without a detent: the wheels drifted, jammed and
  overshot.) The blade bends sideways and the nose slides along the layer lines of smooth
  vertical walls. v3's springs in the deck pushed a ridge across 40° printed slopes (layer
  staircases that catch on each other) and tilted the dial up against the stop: they stuck.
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
- the star doesn't end exactly one digit on (with no detent at all it checks instead
  that the star ends within 6° and a double carry completes);
- the rim detent can't pull the carried dial home from where the pin leaves it.
- the pin alone doesn't push the star clearly past half a digit;
- the waiting pin blocks the next dial (the tens dial must turn freely while the ones
  dial shows 9 or 0).

The carry still works with the star out of place by ±3° and with clearances from 0.2 to
0.6 mm. The script also checks that no two parts overlap at six different dial readings.

`rim_check` works out the detent from the blade and scallop as built (PLA stiffness
3 GPa, friction 0.25 at the nose and on the post). The blade pulls a dial home from
anywhere between 0.8° and 6.4° off a digit: a carry leaves it 4° short. Clicking past a
digit takes about 37 N·mm, a bit over half what the v3 deck springs needed (about 65,
plus their staircase catching). It fails if the blade is too stiff, too highly stressed,
or leaves the dial resting more than 1.5° off.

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
| Dial to deck | 1.4 mm to the flat v2 deck (numbers engraved 1 mm deep, `DETENT = False`) |
| Ones gear over tens gear | 1.8 mm where they overlap (1.2 mm step on the tens pin disc, v3); 0.6 mm elsewhere |
| Detent blade | 0.9 mm thick (2 printed lines), 13.8 mm tall, 21 mm long, 0.6 mm above the deck and 1.2 mm outside the dial; about 0.8 N/mm |
| Detent nose and scallops | nose R 2, pressed 0.3 mm into a scallop (0.2 N); scallops 2 mm deep, ±9° wide, half way between the finger holes; 1.8 N on the rim between digits |

Clearances are the starting values in `printkit/p2s.py`; print
[tolerance-test](../tolerance-test/) first if you haven't.

## Parts and plates

| Plate (`out/*.gcode.3mf`) | Parts | Notes |
|---------------------------|-------|-------|
| `base` | base | floor, walls, the three posts. Front is open so you can watch the wheels |
| `deck` | deck | the flat v2 deck: engraved two-colour numbers, prints face down. **Keep the one you have**, nothing changed |
| `hands` | the three stops | all three on one plate, each with its detent blade (v4) |
| `gears` | the three carry gears | each engraved with its column (100, 10, 1) |
| `dials` | the three dials | own plate, so a colour change for the digits can't stripe the gears |
| `gear-tens` | tens gear only | optional: the v3 tens gear, with a 1.2 mm step where the ones gear overlaps it. Only if the tens still gets dragged along |
| `dial-tens`, `stop-tens` | one dial, one stop | v4 test pair: print these first and try the ones-to-tens carry before printing the rest |

Plates are grouped by colour, so none of them needs a filament swap.

All parts print flat as exported, without supports. Dials print face down (the textured
plate gives the face its texture) and stops print upside down. The only overhang the
check reports is on the dials: 207 mm² of roof over the engraved digits. These are short
bridges (< 6 mm) and print fine. (The deck prints face down, so its engraved numbers are
roofed the same way.) The stop's blade starts on the plate and stands straight up, so it
needs no support.

Colours (orange, white and black on hand): base and deck **white**, hands **black**, gears
and dials **orange**. In one colour the three dials look alike but are not the same (the
tens digits run the other way, the ones tube is shorter), so each dial has **dots under
it**: 1 dot = ones, 2 = tens, 3 = hundreds. The hands need no mark: the hundreds and ones
stops are identical, and the tens stop's leg only fits its own hole in the deck.

- **Deck numbers:** `deck.gcode.3mf` is a two-colour AMS print, face down: the numbers
  are cut 1 mm into the face, black from 1.2 to 1.6 mm (the floor of every number), white
  elsewhere. When you start it, map **filament 1 to the white AMS slot and filament 2 to
  black**.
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
| deck | 1 h 47 min | 73 g (white + black, purge included) |
| hands | 0 h 32 min | 10 g |
| gears | 1 h 18 min | 53 g |
| dials | 1 h 34 min | 39 g |
| **total** | **about 7 h 15 min** | **265 g** |
| *v4 test pair:* dial-tens / stop-tens | 39 min / 17 min | 13 g / 3 g |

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
   the deck outside the dial. It is a press fit. The blade's nose has a slope at the
   bottom that rides over the dial's edge; if it catches, push the blade outwards with a
   fingertip as the stop goes down. Then turn the dial a little: it should click into
   place on a digit. Once everything works, a drop of superglue on the post keeps small
   hands from pulling it off.
5. Turn each dial backwards to 0 and try 9 + 1 on the ones dial: the tens should click
   over to 1.

## Before printing, know that

- **First print is a test.** The carry needs the gears to turn freely. If a dial is
  stiff, check the collars and the tube in the deck hole for strings or elephant's foot.
- **The blades are the wear part.** Each flexes 2 mm on every click. If one cracks,
  reprint that stop (black, 10 minutes). PETG would last longer than PLA.
- **Too stiff or too soft?** `BLADE_T` sets the click: 0.9 mm now. At 0.84 it clicks about
  20% lighter, at 1.0 about 35% harder. Only the stops need reprinting.
- **Don't pull the blades:** they are 0.9 mm thick. They sit outside the dial, past the
  stop where fingers don't go, but a curious 4-year-old can still snap one off.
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
| 2026-12-25 | v2: springless deck with engraved two-colour numbers, stops fitted | works, but unreliable | (1) a carry jams when the next wheel isn't lined up; (2) a carried wheel can turn more than one digit; (3) same on the hundreds; (4) the ones gear drags the tens along by friction where they overlap. All from leaving out the detent. v3 brings back the spring deck and adds a 1.2 mm step on the tens gear's outer ring (1.8 mm gap to the ones gear instead of 0.6). |
| 2026-12-25 | v3: spring deck with engraved numbers | stuck a lot; went back to the v2 deck | The deck springs' ridge and the dial grooves are 40° slopes printed as layer staircases, and the spring tilts the dial up against the stop. v4 keeps the flat v2 deck and moves the detent onto the stops: a sideways blade with a round nose in scallops on the dial rim. Reprint the stops and dials (test the tens pair first). |
