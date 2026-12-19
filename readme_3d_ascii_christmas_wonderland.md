# 🎄 3D ASCII Christmas Wonderland (v8)

An interactive, high-density **pure-ASCII winter wonderland** built with **Python** and **Pygame**. Everything—from the parting clouds, aurora borealis, cratered full moon, and Polar Express train to the glowing village, Santa's sleigh, wildlife, and rotating 3D Christmas tree—is rendered using colored monospaced text characters with soft two-pass optical bloom.

---

## ✨ Features

### Interactive 3D Particle Christmas Tree
* **Layered 3D Geometry:** 11 scalloped drooping evergreen tiers with frosted tips, directional needle shading, counter-spiraling **golden tinsel** and **crimson velvet ribbons**, hanging **cyan icicles**, glossy **ornaments**, and a rotating **golden star topper**.
* **Cursor & Touch Physics:** Brush your mouse cursor, laptop trackpad, or phone finger across the tree to swirl and scatter the particles; a damped spring pulls them smoothly back into place.
* **4 Live Light-Show Modes:**
  1. `Classic Twinkle`
  2. `Spiral Chase`
  3. `Aurora Shimmer`
  4. `Grand Finale Pulse`
* **Click Shockwaves:** Click/tap the tree or press `Space` to send an expanding golden sparkle ring upward through the branches.

### Intro & Living Sky
* **Parting Clouds & Moonrise:** Thick moonlit cloud banks part smoothly during the intro to reveal the clear night sky, twinkling stars, rippling **aurora borealis curtains**, and a cratered white full moon.
* **Continuous Drifting Clouds:** 7 layered translucent ASCII clouds glide steadily across the sky at varying speeds, pushed by dynamic winter wind gusts.
* **Santa Claus & Reindeer Flyby:** Santa and 4 galloping reindeer (with Rudolph's glowing red nose and a stardust trail) arc across the moon, parachuting **7 distinct compact gift shapes** across **10 color palettes** beneath the tree.
* **Weather & Sky Events:** Periodic shooting stars, celebratory sky fireworks, and wind-driven 3-layer snowfall.

### Bustling Living Village
* **Polar Express Alpine Train:** A miniature steam train with a sweeping golden headlight beam and wind-blown steam puffs chugging across an arched stone viaduct behind the tree.
* **Village Bakery:** Glowing `BAKERY` sign, red-and-cream striped awning, bread/pastry counter, a baker in a chef hat, and 3 shoppers queuing, paying (`$`), and strolling away with warm bags.
* **Snowball / Ice-Ball Fight:** Two villagers crouched behind snow mounds hurling arcing ice balls at each other with trails, splashes, and ducking dodges.
* **Hillside Sledding Run:** A kid drags a wooden sled up the slope near the windmill, rockets down into a powder burst, and climbs back up.
* **Traveling Carolers & Doorstep Visits:** A lantern-holding trio of carolers walks between the campfire, Cabin 1, and the Bakery, releasing floating music notes (`d`, `b`) that prompt the Cabin 1 host to open the door and wave.
* **Full-Scene Running Kids & Bunny Chase:** One pair of kids (and a trotting puppy) loops continuously around the entire village while swapping who is in the lead each lap; a second pair actively chases zig-zagging snow bunnies across the right meadow.
* **Additional Details:** Spinning alpine windmill, 3 cottages with curling chimney smoke & flickering hearth glow, crackling campfire with rising embers, waving blinking snowman, swaying fence lights & bunting, and rattling surprise pop-up gifts.

### Properly Scaled Woodland Animals
* **Red Fox:** Bright orange coat, dark-tipped ears, white chest ruff, wagging white-tipped tail, and black-socked trotting paws.
* **Winter Stag / Deer:** Alternates between looking toward the glowing tree and dipping its head to graze.
* **Snow Bunnies (×2):** Hopping in the Cabin 1 yard and zig-zagging away from the chasing kids.
* **Fluffy Puppy:** Trotting behind the looping kids with a wagging tail.
* **Gliding Snowy Owl:** Soaring smoothly across the moonlit mid-sky.
* **Red Robins (×3):** Perched and chirping along the wooden fences.

---

## 🚀 Requirements & Installation

* **Python 3.8+**
* **Pygame**

Install Pygame via pip:

```bash
pip install pygame
```

---

## ▶️ How to Run

Save the script as `christmas_wonderland_ascii_v8.py` and run:

* **Windows:**
  ```bash
  python christmas_wonderland_ascii_v8.py
  ```
* **macOS / Linux:**
  ```bash
  python3 christmas_wonderland_ascii_v8.py
  ```

---

## 🎮 Controls

| Input | Action |
| :--- | :--- |
| **Hover / Drag Cursor** *(or Touch)* | Swirl and scatter the 3D tree particles (hold click for a stronger burst) |
| **Click / Tap Tree** *(or `Space`)* | Launch an expanding golden shockwave ring up the tree |
| **`L`** | Cycle through the 4 tree light-show modes |
| **`F`** | Launch celebratory ASCII fireworks across both sides of the sky |
| **`R`** | Replay the full cloud-parting intro, Santa flyby, and village cycles |
| **`Esc`** | Quit the application |

---

## ⚙️ Customization Tips

* **Adjusting Performance:** If frame rate dips on an older laptop, lower `FPS = 60` to `45`, reduce `snowflakes` from `215` to `130`, or remove a couple of entries from `drifting_clouds`.
* **ASCII Density / Sharpness:** Changing `FONT_SIZE = 10, CELL_W = 6, CELL_H = 8` down to `8 / 5 × 6` produces an even finer, painterly look; bumping up to `12 / 7 × 10` gives a bolder retro terminal feel.
* **More Gifts Under the Tree:** Append extra tuples to `base_gifts` using any combination of `GIFT_SHAPES` (`"cube"`, `"tall"`, `"wide"`, `"striped"`, `"round"`, `"sack"`, `"polka"`) and `GIFT_PALETTES[0..9]`.
* **Font Choice:** Uses bold `Consolas`, `DejaVu Sans Mono`, `Menlo`, or `Courier New` automatically, falling back to the system monospace font.