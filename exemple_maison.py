"""Exemple : une petite maison en bois 9x8x7 avec toit en escaliers.
Lance :  python exemple_maison.py   -> sortie/maison.schem / .litematic / .nbt
"""
from mcbuild import Build

b = Build("maison", author="mcbuild")

W, L = 9, 7          # largeur (x), profondeur (z)
H = 4                # hauteur des murs au-dessus du sol

# Sol + fondations
b.fill(0, 0, 0, W - 1, 0, L - 1, "cobblestone")
b.fill(1, 0, 1, W - 2, 0, L - 2, "oak_planks")

# Murs en planches, piliers en rondins
b.walls(0, 1, 0, W - 1, H, L - 1, "oak_planks")
for x, z in [(0, 0), (W - 1, 0), (0, L - 1), (W - 1, L - 1)]:
    b.fill(x, 1, z, x, H, z, "oak_log[axis=y]")
b.fill(0, H, 0, W - 1, H, 0, "stripped_oak_log[axis=x]")
b.fill(0, H, L - 1, W - 1, H, L - 1, "stripped_oak_log[axis=x]")

# Porte (façade z=0) et fenêtres
mid = W // 2
b.set(mid, 1, 0, "oak_door[facing=south,half=lower,hinge=left,open=false,powered=false]")
b.set(mid, 2, 0, "oak_door[facing=south,half=upper,hinge=left,open=false,powered=false]")
for x in (2, W - 3):
    b.set(x, 2, 0, "glass_pane[east=true,west=true]")
    b.set(x, 2, L - 1, "glass_pane[east=true,west=true]")
b.set(0, 2, L // 2, "glass_pane[north=true,south=true]")
b.set(W - 1, 2, L // 2, "glass_pane[north=true,south=true]")

# Toit à deux pans (pente le long de z), pignons en planches
for i in range((L + 1) // 2 + 1):
    y = H + i            # i=0 : débord au ras du haut des murs
    z_front, z_back = i - 1, L - i
    if z_front > z_back:
        break
    if z_front == z_back:
        b.fill(-1, y, z_front, W, y, z_front, "spruce_slab[type=bottom]")
        break
    b.fill(-1, y, z_front, W, y, z_front, "spruce_stairs[facing=south,half=bottom,shape=straight]")
    b.fill(-1, y, z_back, W, y, z_back, "spruce_stairs[facing=north,half=bottom,shape=straight]")
    if i >= 1 and z_back - z_front > 1:   # pignons
        b.fill(0, y, z_front + 1, 0, y, z_back - 1, "oak_planks")
        b.fill(W - 1, y, z_front + 1, W - 1, y, z_back - 1, "oak_planks")

# Intérieur : lit, établi, lanterne
b.set(1, 1, L - 2, "red_bed[facing=west,part=head,occupied=false]")
b.set(2, 1, L - 2, "red_bed[facing=west,part=foot,occupied=false]")
b.set(W - 2, 1, L - 2, "crafting_table")
b.set(W - 2, 1, 1, "furnace[facing=south,lit=false]")
b.set(mid, H + 3, L // 2, "lantern[hanging=true,waterlogged=false]")  # pend sous le faîtage

b.save_all("sortie/maison")
