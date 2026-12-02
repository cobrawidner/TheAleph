# Writes the Kessler's Reach map into data/town.json (GDD: prefab habitat
# domes around the lift shaft, under a black sky). An open regolith shelf with
# the station wall behind it (the top edges on screen) and the void in front;
# the shaft headframe in the middle; habitat domes and modules around it; every
# townsperson at their own station with their props; the bunk locker against
# the dormitory hut's wall. Plating decks under the work areas.
# Run: python tools/make_town.py
import json

W, H = 33, 27

# Last floor row per column: the shelf's front edge crumbles into the void.
FRONT_ROW = [0, 23, 24, 24, 24, 24, 24, 24, 24, 24, 24, 23, 24, 24, 24, 24, 23, 23, 22, 22,
             21, 21, 21, 20, 20, 19, 19, 18, 18, 17, 16, 15, 0]
LAST_COL = 30
BITES = [(30, 2), (30, 3), (30, 7), (29, 7), (30, 8), (30, 12), (29, 12), (30, 13)]

grid = [['~'] * W for _ in range(H)]
floor = [['r'] * W for _ in range(H)]  # r regolith, p plating
for x in range(1, LAST_COL + 1):
    for y in range(1, FRONT_ROW[x] + 1):
        grid[y][x] = '.'
for x, y in BITES:
    grid[y][x] = '~'
for x in range(1, LAST_COL + 1):
    grid[1][x] = '#'
for y in range(1, FRONT_ROW[1] + 1):
    grid[y][1] = '#'


def put(x, y, c):
    assert grid[y][x] == '.', (x, y, grid[y][x], c)
    grid[y][x] = c


def wall(x0, y0, x1, y1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            grid[y][x] = '#'


def deck(x0, y0, x1, y1, kind='p'):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            floor[y][x] = kind


def block(x0, y0, w, h, c):
    """A multi-tile prop: its letter on the footprint's first tile, '=' on the rest."""
    for dx in range(w):
        for dy in range(h):
            put(x0 + dx, y0 + dy, c if dx == 0 and dy == 0 else '=')


# --- The bunkhouse corner: no walk-in room (it dwarfed the real buildings
# on the same screen). The dormitory hut is the bunkhouse; the bunk locker
# stands against its long front wall; Mags serves from a counter against the
# station wall beside it, with benches out in the open.
deck(6, 2, 9, 6)
block(2, 2, 4, 2, '3')   # the dormitory hut (its door at the end facing the mess)
put(4, 4, 'K')        # the bunk locker, back to the hut's wall
put(2, 4, 'x')
put(8, 2, 'c')        # the canteen counter against the station wall
put(8, 4, 'G')        # Mags in front of her counter
put(7, 5, 'e')
put(9, 5, 'e')
put(9, 2, 'd')
put(2, 7, 'l')

# --- The back deck: clinic, generator, ARCHIVE, comms.
deck(10, 2, 28, 4)
put(12, 2, 'm')       # Dr. Reyes's bay against the wall
put(13, 3, 'M')
put(11, 4, 'l')
put(14, 2, 'o')
put(16, 2, '5')       # the colony generator
put(17, 2, '6')
put(19, 2, 'A')       # ARCHIVE, against the wall
put(20, 2, 'i')
put(18, 4, 'h')
put(23, 2, 'n')       # comms: the mast and the dish
put(26, 2, 's')
put(24, 3, 'E')
put(25, 4, 'e')
put(28, 2, 'o')

# --- Habitat buildings around the shaft.
block(20, 6, 3, 3, '1')    # a dome off the back deck, clear of the transit pad
block(10, 6, 3, 2, '2')    # a hab block by the bunkhouse door
block(9, 18, 3, 3, '8')    # a second, different dome toward Crane's corner
put(21, 13, 'x')           # stores by the shaft yard
put(22, 13, 'o')

# --- The shaft head in the middle (3 x 3; the lift is its front corner tile).
deck(13, 9, 20, 16)
block(15, 10, 3, 3, '=')
grid[12][17] = 'L'
put(18, 14, 'P')
put(14, 13, 'j')
put(19, 10, 'x')
put(13, 10, 'h')
put(20, 11, 'h')
put(16, 15, 'W')      # the dying miner, where they carried him off the landing
put(14, 15, 'b')

# --- The Fabricator's workshop along the left wall.
deck(2, 11, 6, 17)
put(2, 12, 'f')
put(3, 13, 'F')
put(2, 14, 'd')
put(2, 16, 'u')
put(2, 11, 'x')
put(5, 11, 'l')
put(4, 16, '6')
put(6, 14, '5')

# --- The transit lift: its own cage on its own pad (2 x 2).
deck(25, 8, 29, 11)
block(26, 9, 2, 2, '=')
grid[10][27] = 'T'
put(29, 9, 'd')
put(25, 11, 'o')

# --- Corporal Dunn at the fire by the sandbags, watching the dark.
put(24, 17, 'b')
put(25, 17, 'b')
put(23, 16, 'D')
put(22, 17, '7')
put(26, 16, 'h')

# --- Professor Crane's tent, apart, near the edge.
put(5, 21, 't')
put(6, 20, 'C')
put(4, 20, 'l')
put(7, 22, 'o')
put(3, 22, 'x')

# --- The square, its fire, and lamps along the paths.
put(16, 18, 'R')
put(14, 19, '7')
put(10, 10, 'l')
put(24, 6, 'l')
put(12, 16, 'l')
put(19, 17, 'l')
put(18, 21, 'j')
put(13, 22, 'u')

rows = [''.join(r) for r in grid]
floor_rows = []
for y in range(H):
    floor_rows.append(''.join(floor[y][x] if grid[y][x] != '~' else '~' for x in range(W)))

PROPS = {
    "c": "canteen", "f": "fabricator_bench", "m": "medic_bay", "t": "crane_tent",
    "l": "lamp_post", "h": "floodlight", "n": "antenna_mast", "s": "sat_dish",
    "x": "crate_stack", "o": "crate", "d": "oil_drums", "u": "fuel_tank",
    "b": "sandbags", "j": "mine_cart", "i": "pipe_stack", "e": "crate_bench",
    "1": {"id": "hab_dome", "footprint": [3, 3]},
    "2": {"id": "hab_module", "footprint": [3, 2]},
    "3": {"id": "hab_module_long", "footprint": [4, 2]},
    "8": {"id": "hab_dome_2", "footprint": [3, 3]},
    "5": "generator", "6": "cable_spool", "7": "burn_barrel",
}

p = "data/town.json"
raw = open(p, encoding="utf8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
town = json.loads(raw)
town["map"] = rows
town["floor_map"] = floor_rows
town["props"] = PROPS
town["art"]["floor_overrides"] = {"p": "floor_plating_set.json"}
town["_source"] = ("Kessler's Reach, the only safe place (GDD: prefab habitat domes around the lift shaft, under a black sky). "
                   "Hand-built by tools/make_town.py. Legend: # wall, . floor, ~ void, L the shaft lift down to the Workings "
                   "(the front corner of its headframe), P arrival from it, T the transit lift, = the rest of a big prop or "
                   "lift frame (solid), R where recall beacons open, K the bunk locker (the stash), capital letters = townsfolk "
                   "(see npcs), lowercase letters and digits = props (see props: solid set dressing from world/town/props; a "
                   "footprint's letter sits on its first tile). floor_map: r regolith, p plating (art floor_overrides).")
open(p, "w", encoding="utf8", newline="").write(json.dumps(town, indent="\t", ensure_ascii=False).replace("\n", nl) + nl)
print("\n".join("%2d %s   %s" % (i, r, f) for i, (r, f) in enumerate(zip(rows, floor_rows))))
