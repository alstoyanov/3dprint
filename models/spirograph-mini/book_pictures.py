"""The 60 pictures of the shapes book, ten per ring.

One line each: title | wheel: hole colour, hole colour; wheel: ... | note (may be left out)
A wheel is its number of teeth; o, t, s and e in front mean oval, triangle, square and egg.
Which set a picture needs and how hard it is follow from its ring and wheels.
"""

PICTURES = {
    "round-96": """
        Star Ribbon | 36: 1 red, 2 orange, 3 green, 4 blue | Count the red points. How many are there?
        Kite Dance | 24: 1 red, 2 orange, 3 purple; 36: 1 turquoise | The first three lines close after just one lap.
        Compass Rose | 40: 1 blue, 3 turquoise, 5 orange, 7 red | Twelve blue points, like the hours on a clock.
        Dandelion | 52: 2 purple; 30: 1 red, 4 orange | The purple line needs 13 laps. Keep going until the arrows meet.
        Sunflower | 45: 1 orange, 5 brown | 32 petals! Each line needs 15 laps.
        Snow Flower | o40: 1 purple, 4 turquoise, 10 orange | Hole 10 is in the middle. In a round wheel it would only draw a circle!
        Windmill | e40: 1 red, 4 blue, 9 orange | Hole 9 is in the middle of the egg.
        Lace Doily | t40: 1 purple; o30: 1 turquoise, 7 orange
        Sun Crown | s40: 1 red, 12 blue; o30: 4 orange | The blue line comes from the middle hole. It looks like a rope.
        Spider Web | o40: 1 blue, 5 pink; 30: 2 orange
    """,
    "round-72": """
        Atom | 36: 1 red, 2 orange, 4 green, 6 blue | Wheel 36 is half of ring 72. The nearer the edge, the straighter the line.
        Clover Knot | 24: 1 green, 2 turquoise, 3 blue; 45: 1 orange
        Nine Petals | 40: 1 pink, 3 purple, 5 blue, 7 turquoise | Nine points in five laps, for every colour.
        Star Basket | 30: 1 red, 2 orange, 4 brown; 24: 1 blue
        Water Lily | 45: 1 pink, 4 purple, 7 green | Eight petals in five laps.
        Ice Crystal | o40: 1 blue, 5 turquoise, 10 purple
        Pinwheel | e40: 1 red, 4 orange, 9 blue
        Thistle | t40: 1 purple, 4 pink, 10 green
        Cog Star | s40: 1 blue, 5 orange, 12 red
        Sea Urchin | o30: 1 orange, 4 red, 7 turquoise
    """,
    "oval-100": """
        Dragonfly | 40: 1 blue, 3 turquoise, 5 green, 7 orange | Five points in only two laps.
        Bird Nest | 30: 1 brown, 2 orange, 4 green | Ten points in three laps.
        Fish Scales | 45: 1 blue, 4 turquoise, 8 orange | Every line has 20 points.
        Peacock | 30: 1 purple, 3 blue; 40: 1 green, 4 turquoise
        Galaxy | 52: 2 purple; 24: 1 pink | Both lines have 25 points. Can you count them?
        Woven Basket | o40: 1 green, 4 brown, 10 orange
        Starfish | t40: 1 purple, 4 pink, 10 orange
        Turtle | s40: 1 green, 6 brown, 12 orange
        Autumn Leaf | e40: 1 blue, 4 purple, 9 red
        Carnival | o30: 1 red, 7 orange; 40: 1 blue
    """,
    "square": """
        Bathroom Tile | o40: 1 blue, 4 turquoise, 10 orange
        Quilt | s30: 1 red, 5 orange, 8 blue
        Window | t40: 1 purple, 5 pink, 10 blue
        Picnic Table | e40: 1 red, 4 green, 9 orange
        Garden Gate | 24: 1 green, 3 brown; o30: 1 orange
        Gift Wrap | 36: 1 red, 3 pink; o30: 7 purple
        Cushion | s40: 1 purple, 6 turquoise, 12 orange
        Crossroads | 45: 1 blue, 6 orange | A long one: 15 laps for each colour.
        Fairground | 52: 3 blue; 30: 1 orange, 4 red
        Fireworks | 40: 1 orange, 4 red, 7 purple
    """,
    "triangle": """
        Paper Plane | 30: 1 red, 2 orange, 3 green, 4 blue | Every line closes after just one lap.
        Mountain Tops | t30: 1 blue, 3 turquoise, 5 green, 7 brown | Every line closes after just one lap.
        Paper Chain | o30: 1 green, 3 brown, 5 orange, 7 red | Every line closes after just one lap.
        Origami | s30: 1 purple, 2 pink, 5 orange, 8 blue | Every line closes after just one lap.
        Whirligig | 36: 1 red, 2 orange, 4 purple, 6 blue | Five points in two laps, for every colour.
        Tangled Kites | o40: 1 blue, 4 turquoise, 10 orange
        Magic Star | e40: 1 pink, 4 purple, 9 orange | Count the pink points. How many are there?
        Bramble | t40: 1 red, 4 pink, 10 green
        Ball of Yarn | 40: 1 blue, 3 turquoise, 5 green, 7 orange
        Campfire | 24: 1 red, 3 orange; s40: 1 purple
    """,
    "peanut": """
        Peanut Shell | 30: 1 brown, 4 orange; 24: 2 red
        Bow Tie | 36: 1 red, 3 orange, 5 blue
        Infinity | o40: 1 purple, 4 turquoise, 10 orange
        Ladybird Path | s30: 1 red, 5 orange, 8 brown
        Two Suns | o30: 1 orange, 4 red, 7 blue
        Caterpillar | t30: 1 green, 4 turquoise, 7 brown
        Spectacles | e40: 1 blue, 4 purple, 9 pink
        Double Star | t40: 1 purple, 5 blue, 10 orange
        Race Track | 24: 1 red, 2 orange, 3 blue; 36: 1 purple | Red, orange and blue need just one lap each.
        Butterfly Wings | 45: 1 blue, 7 orange | The longest race in the peanut: 30 laps in all.
    """,
}
