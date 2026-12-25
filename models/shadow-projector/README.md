# Shadow projector

**Status:** test print · back door and phone bay printed and approved 2026-12-24 · started 2026-12-21
<!-- idea → designing → test print → done -->

**Source:** parametric, `model.py`; the pictures are in `pictures.py`; the moving plates are `bat_plate.py` and `animals.py`; the phone dock is `dock.py`; story plates are in `stories.py`, their texts in `texts/`

## Purpose

A box that throws a picture onto the wall of a dark room. A phone stands behind it with
its flash on, and a plate with a cut-out picture sits in a slot at the front. Plates are
swapped from above.

| Part | Size | What it is |
|------|------|------------|
| `box` | 94.7 × 94.7 × 121.6 mm | square tube with the plate slot |
| `phone-holder` | 150 × 29.2 × 94.7 mm | first holder: clicks into the back of the box, holds the phone |
| `back-door` | 98.5 × 52.5 × 94.7 mm | closes the box's back end, window, shelf + rail for the bay |
| `phone-bay` | 88 × 31.6 × 72 mm | phone holder with a spring, slides onto the door; stores inside the box |
| `plate-...` | 90 × 99 × 1.6 mm | still pictures, see below |
| `bat-...`, `elephant-...`, `giraffe-...`, `dog-...`, `crocodile-...` | same plate, 12 mm thick at the pin | moving pictures |

Still pictures: moon, cat, dinosaur, rocket (`plates`); Christmas tree, snowman, owl,
butterfly (`plates-2`); whale, sailboat, castle, rabbit (`plates-3`); fish, octopus, horse,
stegosaurus (`plates-4`).

## Requirements and measurements

| What | Value |
|------|-------|
| Phone | Moto G54 5G, 161.6 × 73.8 × 8.0 mm (published specs, not measured) |
| Second phone | Sony Xperia 10 IV, 153 × 67 × 8.3 mm (published specs); flash above the cameras near the corner |
| Flash height that works | 35–63 mm above the phone's lower long edge (light path checked in CAD) |
| iPhones | 14 to 18, including Plus, Pro, Pro Max and Air: specs say they fit (not tried). Measure the flash height. 17 Pro / 18 Pro: about 13.5 mm thick across the camera plateau, so they set the channel width |
| Channel for the phone | 18 mm wide: an iPhone 17/18 Pro's camera plateau + a thin case |
| LED position | not published, not measured; the window is tall enough for any likely position |
| LED to plate | 120 mm |
| Picture area on the plate | 80 × 80 mm |

If the phone in its case is thicker than about 17 mm at the bottom edge, change `PHONE_CHANNEL`.
The storage box's holder bay follows it automatically.

iPhone 17 Pro / 18 Pro: the flash is on the side away from the lenses, so with the flash up
the plateau and the power and Camera Control buttons are at the bottom. If the torch switches
off when you stand the phone up, the phone's weight is pressing a button; turn it on again.

## How to use

1. Push the phone holder's two ribs into the back of the box until they click. The back
   is the end without the slot.
2. Turn the flash on. Stand the phone on its **long side** in the channel, flash facing
   the box and **camera end up**. Slide it sideways until the flash is in the middle of
   the window, and lean it against the panel. Push its bottom edge back against the panel too:
a thin phone has room to slide forward in the wide channel.
3. Drop a plate into the slot. If the picture is mirrored, turn the plate around.

Picture size on the wall = 80 mm × (LED to wall ÷ 120 mm):

| LED to wall | Picture area |
|-------------|--------------|
| 1 m | 0.67 m |
| 1.5 m | 1.0 m |
| 2 m | 1.3 m |
| 3 m | 2.0 m (dimmer) |

## Phone dock: back door + phone bay

`dock.py` makes two parts that replace `phone-holder` (kept, still works). They fix the first
holder's problems: the phone fell over, light leaked round the open sides, and the holder fell
off the box. Put away, everything fits in the projector: plates and phone bay inside, door on.

**`back-door`** covers the box's back end and has the window for the flash.
- A plug goes 10 mm into the box and fits the inside closely (0.15 mm gap), so it doesn't
  wobble. Two springy flanges outside press a 0.5 mm bump onto each side wall, clamping the
  wall between flange and plug. Push the door straight on until the box touches it.
- It does not use the box's click grooves, so it fits the box already printed.
- A 32 mm shelf at its foot is the phone's floor (2 mm, the same height as the first holder,
  so the same flash heights work). A rail runs along the shelf's back edge, with a stop at its
  left end.
- Printed and approved with `BUMP` 0.5 mm (2026-12-24). If a different filament makes the grip
  too tight or too loose, change `BUMP` in `dock.py` by 0.1–0.2 mm.
- **Grip test first** (`out/grip-test.gcode.3mf`, 20 min, 12 g; same filament as the door):
  three 60 mm strips cut from the door's edge, with a plug side and a flange each, and bumps of
  0.3, 0.5 and 0.7 mm (1, 2, 3 dots on the tab). Push each onto one side wall of the box's back
  end, about halfway up, until the wall touches the strip. Pick the one that goes on with a
  firm push and doesn't come off when you shake the box; the door has two flanges, so it holds
  twice as hard as one strip. Set `BUMP` to that value and re-slice: `python dock.py --slice`.
  Rebuild the strips: `python dock.py grip-test --slice`.

**`phone-bay`** (88 × 32 × 72 mm): tall back wall, closed left end, curved spring; open at the
top and on the right.
- Slide it onto the rail from the right until it touches the stop. Seated, it can only slide
  back off to the right (0.3 mm sliding gap, about 1 mm play upwards).
- Drop the phone in on its long side, camera end up, back to the window. The camera end goes
  to the left (seen from behind). Slide the phone sideways until the picture is complete.
  A long phone sticks out to the right and its far end tips about 1° down off the shelf. That
  doesn't matter: only where the flash is counts, not how the phone is turned.
- The spring is fixed at its left end; its right end slides on the back wall, so it pushes
  straight forward and the phone still slides sideways both ways. Phones 5–17 mm thick, with
  or without a case.
- Spring printed and approved as is (2026-12-24). If another filament makes it too weak or too stiff, change `SPRING_T`
  (2 lines, 0.84 mm) or `SPRING_REACH` (15 mm) in `dock.py`.

**Putting it away:** take the plates out of the slot, stack them inside the box, lay the
phone bay on top on its back (back wall down, open side up), and push the door on. The bay
is 88 mm across, so the slot rails at the front stop it as they stop the plates. Room for
36 still plates under it.

Checked in CAD: door and bay don't touch the box or each other; the bay is locked in every
direction except off to the right; an 8 mm and a 17 mm phone only touch the spring; nothing
blocks the light for a flash 35–63 mm up and 12 mm to either side; the stored bay doesn't
touch the box or the door. The window, door thickness and LED distance are the same as
`phone-holder`, so pictures are the same size.

Print both in black or a dark colour: thin white PLA glows when the flash shines on it, and
so does a white box. Both print upright, no supports (the window top is a 16 mm bridge, the
bay's rail channel a 6.6 mm bridge).

iPhone 17 Pro / 18 Pro: their flash only reaches the window when the phone stands flash-side
up, which puts the phone's long end to the left, past the bay's closed end. Use the first holder.

## Moving plate: bat over the moon

`bat_plate.py` makes a plate with a round moon and a pivot pin (`bat-moon`), a dark bat
on a thin arm (`bat-lever`) and a cap that keeps it on (`bat-cap`, printed twice, one is
a spare). The bat hangs from the pin like a pendulum.

1. Lay the plate down with the pin upwards. Put the lever on the pin, bat towards the moon.
2. Press a cap onto the thin end of the pin until it stops. The lever must still swing
   freely (0.4 mm play). If the cap is loose, fix it with a tiny drop of superglue on
   top of the pin, not near the lever.
3. Drop the plate into the slot with the **bat facing the wall**. It only fits this way.
4. Flick the knob above the box. The bat moves the opposite way to the knob and
   disappears beside the moon at both ends (49° each way, stopped by the two posts).

Rebuild and slice: `python models/shadow-projector/bat_plate.py --slice`

## Moving plates: animals

| Animal | What moves |
|--------|------------|
| elephant | lifts its trunk (36°) |
| giraffe | lowers and raises its neck (46°) |
| dog | wags its tail (40°) |
| crocodile | opens and shuts its mouth (28°) |

Each has a plate (`-scene`), a moving part (`-lever`) and two caps (one is a spare).
Assemble them like the bat: lever on the pin with its knob sticking out sideways past
the plate and its arm **between the two posts**, then press the cap on. The pin side
faces the wall. Move the knob beside the box up and down. The arm is hidden behind the
animal's body. Seen from behind the box the knob is on the left and the animal looks right.

Rebuild and slice: `python models/shadow-projector/animals.py elephant --slice`

## Story plates

A story is a row of pictures you show one after another while reading the story aloud.
`stories.py` holds the pictures; `texts/<story>.md` holds what to read for each plate, in
Bulgarian. They are the same size as the other plates and fit the same slot and storage boxes.

| Story | Plates | Text |
|-------|--------|------|
| Синдбад Мореплавателя (first and second voyage: the whale island, the Roc, the valley of diamonds) | `sinbad-1` … `sinbad-8` | [texts/sinbad.md](texts/sinbad.md) |

The tab tells you which plate it is, without making the plate thicker:
- **Story name** cut 0.6 mm into the tab (bold, 4.2 mm letters). It is on the side that looks at
  the phone: when you can read the name from behind the projector, the plate is the right way
  round and the picture is not mirrored.
- **Page number** as holes through the tab: top row 1–4, bottom row 5–8 (page 6 = four on top,
  two below). You can feel them in the dark.
- The tab is wider than on the other plates (49 mm for СИНДБАД), so story plates stand out in a pile.
  Names and dots are above the top of the box and never show on the wall.

Tip: print each story in its own dark colour (black, dark blue, dark green) to sort them at a glance.

New story: add its pictures to `stories.py` and an entry to `STORIES` (name for the tab,
pictures in order, up to 8). `model.py` makes the sets of four by itself (`<story>-1-4`, `<story>-5-8`)
and puts each story's files in its own folder, `out/<story>/`.
The tab grows with the name; about 12 letters fit (ДЯДО И РЯПА does, ЖИТЕНАТА ПИТКА is too long: use ПИТКАТА).

## Storage boxes

`storage.py` makes two open boxes with the same outer size (131.8 × 177.2 × 61.6 mm) and
the same slots. Plates drop in from above and stick out about 39 mm at the tab.

| Box | Holds |
|-----|-------|
| `storage-pictures` | 16 still plates, the projector box standing on its back end, the phone holder on its base |
| `storage-moving` | 10 moving plates with levers attached; pins face the front (label side), side knobs point right |
| `storage-clip` (2×) | pushes over the rims of two boxes standing side by side |

- Pull the phone holder off the projector box before storing it. Put it in the long bay
  with its ribs towards the projector box.
- Between uses the projector box is 121.6 mm tall, so it is the highest part.
- Put clips between the slot ribs, not on top of them.
- More plates later: print another box; it clips on.

Rebuild and slice: `python models/shadow-projector/storage.py pictures --slice` (or `moving`)

## Making new pictures

Add a function to `pictures.py` and to a group in `SETS` (four per group). The cut-out is the bright part.
Keep details of the hole at 3 mm or more, because anything smaller than the LED blurs
away. Keep the plastic between holes at 1.6 mm or more. `model.py` refuses loose islands.

A dark shape inside a bright area must touch the plate somewhere: the octopus holds on with
four arms, the fish's eye hangs on its gill line.
That is also why the horse has no bright ground line: its hooves would close off the dark
between its legs.

## Print settings

| Setting | Value |
|---------|-------|
| Filament | Bambu PLA Basic, black or another dark colour (light colours glow and reflect) |
| Plate | Textured PEI |
| Process | 0.20mm Standard @BBL P2S |
| Supports | none; the top of the holder's window is a 16 mm bridge |
| Orientation | as modelled: box on its back end, holder upright, plates flat |
| `out/projector.gcode.3mf` | box + holder, 2 h 46 min, 152 g |
| `out/phone-dock.gcode.3mf` | back door + phone bay, 1 h 36 min, 61 g; dark colour; no supports |
| `out/plates.gcode.3mf` | moon, cat, dinosaur, rocket, 1 h 15 min, 52 g |
| `out/plates-2.gcode.3mf` | Christmas tree, snowman, owl, butterfly, 1 h 21 min, 49 g |
| `out/plates-3.gcode.3mf` | whale, sailboat, castle, rabbit, 1 h 19 min, 49 g |
| `out/plates-4.gcode.3mf` | fish, octopus, horse, stegosaurus, 1 h 21 min, 50 g |
| `out/sinbad/sinbad-1-4.gcode.3mf` | Sinbad pages 1–4, 1 h 22 min, 53 g |
| `out/sinbad/sinbad-5-8.gcode.3mf` | Sinbad pages 5–8, 1 h 22 min, 51 g |
| `out/elephant`, `giraffe`, `dog`, `crocodile` `.gcode.3mf` | one animal each, 30–33 min, 12–14 g |
| `out/storage-pictures.gcode.3mf` | 3 h 54 min, 178 g; any colour |
| `out/storage-moving.gcode.3mf` | with two clips, 3 h 2 min, 155 g; any colour |
| `out/bat.gcode.3mf` | bat plate, lever, two caps, 33 min, 15 g |

**Getting plates off the bed.** Wide thin PLA plates stick hard while the bed is warm, and
bend for good if pried off warm (a bent plate jams in the slot). Let the sheet cool to room
temperature, take it out and flex it. If a plate still holds, every plate (still and moving)
has a scraper notch: a 1 × 0.8 mm chamfer under the top edge of its grip tab. Slide a plastic
scraper or a fingernail in there and twist; never use a metal blade on textured PEI.

Rebuild and slice: `python models/shadow-projector/model.py --slice`

## Print log

| Date | Version | Result | Notes |
|------|---------|--------|-------|
| 2026-12-24 | `phone-dock` (back door + phone bay) | works, no changes needed | `BUMP` 0.5 mm and the spring kept as designed |
| before 2026-12-23 | `plates` | dinosaur printed badly | details not recorded; it also looks too much like the horse, so `plates-4` has a stegosaurus instead |
