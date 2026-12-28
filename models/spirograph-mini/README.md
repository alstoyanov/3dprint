# Spirograph mini

**Status:** test print · full set being printed with the original clip (A) · started 2026-12-26
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py` (rings, wheels) and `case.py` (box, board); `preview.py` rolls
every wheel round every ring, puts the case together to check it, and draws it all

## Purpose

A drawing machine for the kids (4 and 7): slide a sheet of paper into the board, click a ring on top,
put a wheel inside and a pen in a hole, and push the wheel round. The pattern closes only when the wheel's
and the ring's START arrows meet again, which is the least common multiple of their teeth.

The A5 version of [spirograph](../spirograph/), at 70 %: same tooth counts and patterns, but
none of the parts are interchangeable. Everything packs into one flat case,
174 × 166 × 22 mm. The lid is the drawing board.

| Part | Size | What it is |
|------|------|------------|
| `ring-round-96` | 154.5 mm square | big round ring |
| `ring-round-72` | 154.5 mm square | small round ring, easiest for small hands |
| `ring-oval-100` | 154.5 mm square | oval ring, lying diagonally in its plate |
| `case-box` | 174 × 166 × 19 mm | pockets for all the wheels, room for two rings on top |
| `case-board` | 166 × 163 × 6 mm | drawing board and sliding lid, holds one ring |
| `wheel-pencil-24, 30, 36, 40, 45, 52` | 36–76 mm | spiral of small numbered holes; 1 is nearest the edge |
| `wheel-chunky-24, 36, 48, 60` | 36–87 mm | three rows of holes: 4 mm (thick pen), 7 mm (marker), 9 mm (crayon) |
| `case-test` | 76 × 76 mm | one clip, one ring corner and one rail end, to test the fits |
| `pen-gauge` | 125 × 47 mm | hole sizes 3–14 mm, to try your pens |

Every wheel fits every ring. The number on a part is its number of teeth.

## Requirements and measurements

The pens have **not been measured**; these are assumed sizes.

| Hole | Size | Meant for | In `model.py` |
|------|------|-----------|---------------|
| pencil | 3 mm | sharpened pencil, ballpoint, gel pen | `PENCIL_D` |
| thick pen | 4 mm | pens too thick for the pencil holes | `PEN_D` |
| marker | 7 mm, wide countersink | nose of a washable marker | `MARKER_D` |
| crayon | 9 mm | normal 8 mm crayon | `CRAYON_D` |

Paper: A5, 148 mm wide between guides 149 mm apart, short edge first. It sticks out about
24 mm at the front and back. The patterns are at most about 125 mm across (oval: about
146 × 110 mm, diagonal). An A4 sheet cut in half is two sheets of A5.

## Test prints first

**Pens:** print `out/pen-gauge.gcode.3mf`. It is as thick as a wheel. For each pen find the
smallest hole where the tip still draws and the pen doesn't jam. If that differs from the
table above, change the size in `model.py` and run `python models/spirograph-mini/model.py --slice`.

**Case:** print `out/case-test.gcode.3mf`, three pieces cut out of the real parts. Press the
ring corner down onto the board piece: it should rest on the clip, then click down flat. Slide
the board piece's edge into the rail piece: it should run easily and not lift out.

The test has a wall on one side only, so hold the ring corner against the clip. The real board
has clips on both sides that push against each other. `clip-test` has two
other clips, marked B and C, to try with the ring corner of an earlier test: B relaxes completely
once the ring is down, C is the same with a flatter under side that holds harder.

| Result | Change in `case.py` |
|--------|---------------------|
| Click too hard | `BUMP` 0.8 → 0.6 |
| Doesn't click or hold | try `clip-test`, then set `BUMP_Z` and `BUMP_UNDER` to the better clip |
| Rail too tight | `RAIL_GAP` 0.3 → 0.4 |
| Lid won't click shut, or slides open (only seen on the real box) | `RIDGE_H` 0.8 → 0.6 or 1.0 |

The box and board take 3.5 hours, so do this before printing them.

## How to use

1. Pull the board out of the box, towards the front.
2. Lay a ring on the board without pressing: it rests on the clips, 2 mm up.
3. Slide an A5 sheet in under the ring from the front, between the guide ribs.
4. Press the ring down next to the four clips until it clicks. The sheet is now held.
5. Put a wheel in with its arrow at the ring's arrow and the pen in a hole. Push gently
   **outwards**, against the ring, and go round until the two arrows meet again.
6. Same wheel, next hole, other colour: the patterns nest.

To change the ring or paper, push the ring up from below through the notch in the board.

Pencils and ballpoints show the print lines of the board through thin paper. Put two or
three spare sheets under the drawing.

**For the 4-year-old:** wheel 24 or 48 in the big ring, 24 or 36 in the small one. These
close after a single lap (24 makes a square or a triangle).

## Packing up

1. Wheels go in pairs into the pocket with their numbers, the smaller one first. The finger
   holes at the edge are for getting them out.
2. Two rings on top, the third stays clicked into the board.
3. Slide the board in from the front until it clicks.

The pens don't fit inside. The top ring's plate is the top of the closed case.

## The maths

- Teeth until it closes = least common multiple (LCM) of ring and wheel.
- Points = LCM ÷ wheel. Laps = LCM ÷ ring.

Example: ring 96, wheel 36. LCM = 288, so 288 ÷ 36 = 8 points in 288 ÷ 96 = 3 laps.

Points (laps):

| Wheel | Round 96 | Round 72 | Oval 100 |
|-------|----------|----------|----------|
| 24 | 4 (1) | 3 (1) | 25 (6) |
| 30 | 16 (5) | 12 (5) | 10 (3) |
| 36 | 8 (3) | 2 (1) | 25 (9) |
| 40 | 12 (5) | 9 (5) | 5 (2) |
| 45 | 32 (15) | 8 (5) | 20 (9) |
| 48 | 2 (1) | 3 (2) | 25 (12) |
| 52 | 24 (13) | 18 (13) | 25 (13) |
| 60 | 8 (5) | 6 (5) | 5 (3) |

Things to try: guess the points before drawing. Why is 45 so much slower than 48? A wheel
half the size of its ring (48 in 96, 36 in 72) draws a plain ellipse, and the nearer the
hole is to the edge, the closer that gets to a straight line.

`out/patterns.png` shows all 24 combinations.

## Irregular add-on

Wheels and rings that aren't round, with a second box that clicks on top of the first one.
Source: `irregular.py`; checks and pictures: `irregular_preview.py`. Everything is in `out/irregular/`.

| File in `out/irregular/` | What it is | Time (with startup) | Weight |
|------|------|------|------|
| `plate-wheels.gcode.3mf` | all eight wheels: oval, rounded triangle, rounded square and egg, each with 30 and 40 teeth; 3 mm holes | 1h 49m (1h 56m) | 38 g |
| `plate-eggs.gcode.3mf` | only the two eggs, if the other six are already printed | 27m (34m) | 9 g |
| `ring-square-96.gcode.3mf` | rounded square ring | 48m (55m) | 27 g |
| `ring-triangle-90.gcode.3mf` | rounded triangle ring | 51m (58m) | 32 g |
| `ring-peanut-96.gcode.3mf` | peanut ring, diagonal in its plate | 52m (59m) | 32 g |
| `case-box-2.gcode.3mf` | second box, 174 × 166 × 23 mm | 2h 32m (2h 39m) | 114 g |
| `case-board.gcode.3mf` | lid of the second box: the same board as the first box's, printed again | 1h 10m (1h 17m) | 58 g |

- **Compatible:** the new wheels fit all six rings, and the new rings click into the board and take
  all the round wheels. One exception: chunky wheel 60 doesn't pass the peanut's waist ("max 52").
- **Stacking:** the second box's foot is shaped like a ring plate. Take the ring out of the first
  board and press the foot in until it clicks. Stacked and closed: 45 mm high. Only the four clips
  hold the boxes together, so **carry the stack by the lower box**.
- **Packing:** wheels in pairs in the pocket of their shape, 30 below 40. Three rings on top. The
  fourth, displaced from the first board, clicks into the second board.
- **Two boards:** two children can draw at the same time.
- **Holes:** 1 is furthest out, the highest number is the centre. In these wheels the direction of
  a hole matters as well, and even the centre draws a pattern.
- **Same teeth, other shape:** round, oval, triangle, square and egg wheels with 30 teeth make the
  same number of points. Only the shape of the loops changes.
- **For the 4-year-old:** a 30 wheel in the triangle ring closes after a single lap, with 3 points.

| Wheel | Square 96 | Triangle 90 | Peanut 96 |
|-------|-----------|-------------|-----------|
| 30 | 16 points (5 laps) | 3 (1) | 16 (5) |
| 40 | 12 (5) | 9 (4) | 12 (5) |

Print without supports, like the rest. Under the second box are six bridges, 13 mm wide, above the notches
for the board's ribs; they may sag a little, but nothing touches them.

Design: a wheel must bulge everywhere and be less flat than the tightest bend of any ring
(wheel sides 42 mm radius, ring corners 46 mm), which is why the shapes are so rounded. Checked
on the computer: every pair keeps 0.18 mm of clearance, the same as the round set. Not printed yet.

## Shapes books

Two companion books. The first has 60 pictures to draw, ten per ring, each on two facing A5 pages: the finished
picture at real size on the left; the ring with a little story, the real-size wheels with the
holes to use, and the steps on the right. How to draw is explained once, on page 4. `book_pictures.py` is the list of pictures, `book_stories.py` has the stories in both languages, `book.py` makes the pages.

In English and Bulgarian, with the same pictures and page numbers: the Bulgarian files end in `-bg`.
The translation is `book_bulgarian.py`; a text that is missing there stops the build.
`book.py bg` makes only the Bulgarian book.

The second book (`book2_pictures.py`, `book2_stories.py`, `book2_bulgarian.py`) has 60 other pictures,
again ten per ring and 15 that need only the first box. Its files are called `shapes-book-2...`, its
cover is purple. `book.py 2` makes only that one. New in it:

- **Starts further along the ring**: `1+8` in the list is hole 1, starting 8 teeth after the ring's arrow,
  counted anticlockwise. The page shows it as a **+8** mark on the ring and in the step; page 4 explains it.
  Turned copies of one line make rosettes the first book doesn't have.
- Only where the wheel or the ring is round, because there every tooth meets every gap alike. An irregular
  wheel in an irregular ring was only checked for collisions starting at the arrow, so the build refuses it.
- The build also stops if a picture has more than one line in common with one of the first book.

| File in `out/book/` | For |
|------|------|
| `shapes-book.pdf` | 130 single A5 pages in reading order: print on both sides, wire-bind on the left |
| `shapes-cover.pdf` | front and back cover on card, with 3 mm bleed |
| `shapes-book-a4.pdf` | A4 landscape sheets with two facing pages each, for printing at home and folding |

- **Print at 100 % / actual size**, not "fit to page", or wheels and pictures aren't at real size.
- Pictures marked **SET 1** need only the first box: 15 of the 60, five for each of its three rings.
  The other five of each of those rings use irregular wheels. The mark is worked out from the ring
  and the wheels, not typed in.
- Stars: up to 12, up to 16, or more laps in all.
- Only the wheels with numbered 3 mm holes are used; the chunky wheels' holes have no numbers.
- The book doesn't fit inside the boxes (A5 is longer than they are).
- The name on the cover is a placeholder (`BOOKS` in `book.py`, "Книга на фигурите" in Bulgarian). "Spirograph" is a trademark, so the
  book doesn't use it.

## Design decisions

- 2026-12-26: made because the A4 version was too big (user).
- Same tooth counts as the A4 version, teeth module 1.4 instead of 2 (4.4 mm apart). Wheels
  and rings are 1 mm thinner (3 and 4 mm). The holes keep their size because the pens do, so
  each wheel has fewer of them.
- 2026-12-27: after trying the pen gauge, the chunky wheels got 4, 7 and 9 mm holes instead of
  7, 9 and 12 mm (user). Only the wheels changed; rings, box and board are the same.
- 2026-12-27, case test (user): the rail fits very well; the click didn't always
  catch and sometimes let go. Clips
  sticking in 1.0 mm with a gentler slope on top clicked worse (user), so back to 0.8 mm at 45°.
- 2026-12-28: irregular add-on with its own box that clicks onto the first (user). The egg was
  added afterwards, in a fourth pocket (user); a box printed before that has only three.
- The ring teeth are cut by rolling all the wheels round the inside, so the oval works
  with the same wheels. Side play is 0.4 mm along the pitch line (`BACKLASH`).
- The clips push down as well as in, so the ring presses on the paper. The clip grooves and
  the lid's rails are 45° slopes, printed without support.
- The board's spring clips are thinner (1.26 mm) because they are shorter.
- Rings are 1 mm higher than the wheels, so a wheel doesn't climb over the ring.

| If | Change in `model.py` |
|----|----------------------|
| Wheels bind | `BACKLASH` 0.4 → 0.6 (reprint wheels and rings) |
| Wheels rattle or slip | `BACKLASH` 0.4 → 0.25 |

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic; rings and wheels in different colours look good |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Walls / infill | preset defaults |
| Supports | **none**. The overhang warning is only the 0.2 mm steps of the chamfers and 45° slopes, and 2.6 mm wide slots under the board |
| Orientation | as modelled, numbers up |

| File in `out/` | Time (with startup) | Weight |
|------|---------------------|--------|
| `pen-gauge.gcode.3mf` | 24m (31m) | 13 g |
| `case-test.gcode.3mf` | 17m (24m) | 11 g |
| `clip-test.gcode.3mf` | 8m (15m) | 5 g |
| `case-box.gcode.3mf` | 2h 18m (2h 25m) | 104 g |
| `case-board.gcode.3mf` | 1h 9m (1h 17m) | 58 g |
| `ring-round-72.gcode.3mf` | 58m (1h 5m) | 42 g |
| `ring-round-96.gcode.3mf` | 46m (53m) | 27 g |
| `ring-oval-100.gcode.3mf` | 45m (52m) | 25 g |
| `plate-wheels.gcode.3mf` (all 10 wheels) | 2h 25m (2h 32m) | 63 g |

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
| 2026-12-27 | pen gauge | used to choose the holes | chunky wheels changed to 4, 7 and 9 mm |
| 2026-12-27 | case test, clip A | rail fits very well; click holds, but not always on the first try and sometimes lets go | the test has a wall on one side only |
| 2026-12-27 | clip sticking in 1.0 mm, gentler slope | clicks worse than clip A | back to clip A; user prints the real parts without testing clips B and C |
