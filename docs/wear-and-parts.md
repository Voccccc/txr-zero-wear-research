# Tokyo Xtreme Racer Zero (USA, SLUS-20189) — wear, part unlocks, notes

All addresses are EE (Emotion Engine) virtual addresses for the USA build.
ELF: `SLUS_201.89` (2,580,016 bytes, loaded at `0x00100000`, stripped);
PCSX2 game CRC `C1760287`. File offset = VA − 0xFFF80.

Everything below was read out of the decompiled code (Ghidra, imported as
`MIPS:LE:64:default`) and confirmed in a live PCSX2 memory session through
PINE. Nothing in the game exposes these values to the player: there is no
wear meter and no wear rating in the UI. (The garage "battle name" label is a
driving-style rating, not wear.)

---

## 1. Wear system

Both wear states accumulate with **distance driven since the current
session started**, in metres, stored in the player car struct. For a given
build, distance determines accumulated wear; tire configuration sets grip
and tire wear rate, while the torque-ratio tier sets the engine wear cap
and fractional loss per kilometre.

### Session distance

| field | type | meaning |
|---|---|---|
| `car+0x7E4` | f32 | metre remainder |
| `car+0x7E8` | u32 | distance this session, whole metres (= index `0x1FA`) |

`FUN_00182D60` (assembly at `0x182E20`..`0x182E50`) does, per frame:

```
car+0x7E4 += speed(m/s) / 60
car+0x7E8 += (int) car+0x7E4
```

`FUN_00160C50` zeroes `+0x7E4`, `+0x7E8` and friends when the session resets
(returning to the garage), so wear is per night / per session and is not
stored in the save file. `FUN_00182D60` also adds the same delta to globals
`0x37DC60` (odometer, metres) and `0x37DDB8` (second mileage counter) — those
two are the persistent/unlock mileages (see §2).

### Tires

Set up by `FUN_0015E210`, recomputed every frame by `FUN_0015E910`:

| field | meaning |
|---|---|
| `car+0x394..+0x3A0` | base grip per wheel = `short[car+0x300..0x306] * 0.029838707 + 1.7` |
| `car+0x3A4..+0x3B0` | wear rate per wheel = `0x277EB0[row][tire_class] * 0.925/31` |
| `car+0x334..+0x340` | live grip (read by `FUN_0015CFB0`, lateral limit) |
| `car+0x300..+0x306` | grip grade per wheel (shorts) |

```
grip_i = base_i − rate_i * dist / 10000        (clamped to a floor of 1.7)
```

Wear-rate table at `0x277EB0` (byte rows: chassis layout × tire class):

```
1 1 2 2 3 4 5
1 1 2 2 3 4 5
1 2 3 3 4 5 6
2 3 3 4 5 6 8
3 4 4 5 6 8 10
```

Each unit = 0.0298387. Tested car (Skyline, grade 35 ×4): base 2.7444, rate
0.14919 per wheel → −0.14919 grip per 10 km, floor 1.7 after ~70 km.

### Engine / "performance" wear

| field | meaning |
|---|---|
| `car+0x3B4` | wear fraction, 0 .. max |
| `car+0x3B8` | max wear for this car |
| `car+0x064` | power index used for the max-wear tier lookup |
| `car+0x044 / +0x046` | redline rpm / min rpm |
| `car+0x048..` | torque curve, 129 floats (read by `FUN_0015CED0`) |

```
wear  = maxWear * dist / 30000        (clamped at maxWear for dist >= 30,000 m)
output+0x14 = (1 − wear) * torque(rpm) * [1.3 if car+8 & 2]
```

Applied in `FUN_0015A5C0` (assembly `0x15A604`..`0x15A644`), called per frame
from `FUN_0015F160`.

`maxWear` comes from `FUN_0015E210`: a 7-tier table. **Tiers are selected on
the car's torque expressed as a percentage of the model's stock torque**
(100 % = stock).

* thresholds (bytes at `0x3758D8`, sentinel `0xFF` last):
  `100, 110, 125, 140, 160, 180, 0xFF`
* tier values (bytes at `0x3758E0`, ASCII `"[YUSOMG"` →
  `0x5B,0x59,0x55,0x53,0x4F,0x4D,0x47`): `maxWear = (100 − v) / 100`
  → **9 %, 11 %, 15 %, 17 %, 21 %, 23 %, 29 %**

```
ratio = (car+0x64 / *(float *)(model_table + 0x3C)) * 100
i = 0;
while (table[i] != 0xFF && table[i] < ratio) i++;
maxWear = (100 - yusomg[i]) / 100.0
```

| ratio (torque index vs model stock torque) | maxWear |
|---|---|
| ≤ 100 % | 9 % |
| > 100 – 110 % | 11 % |
| > 110 – 125 % | 15 % |
| > 125 – 140 % | 17 % |
| > 140 – 160 % | 21 % |
| > 160 – 180 % | 23 % |
| > 180 % | 29 % |

`model_table = 0x2D8EA0 + model_index * 0x30C` — 176 entries, each with the
model's stock torque (kgf·m) at `+0x3C` (values 6.1 .. 125.0); `model_index`
for the player car is the halfword at `0x375C0C + slot*2` (slot 0 = player).
`car+0x64` is the current torque index in the same unit (the spec sheet
shows it as "MAX TORQUE ... lbs" without converting — the US build leaves
the metric numbers under an imperial label). It is not a separate hidden
stat: the car struct embeds a copy of the 0x30C-byte spec block at
`car+0x28` (first words 0x6A0001, 0x04000A04, "R32R"… identical to the
model table entry), so `car+0x64` = spec block `+0x3C` = the MAX TORQUE
field that `FUN_001627C0` fills as the max of the 130-sample torque curve,
and `car+0x5C` = spec `+0x34` = MAX POWER (reads 1004.99 PS = the spec
screen's "1004 HP" on the tuned Skyline). The garage spec screen
(`FUN_001D1FC0`) prints the same fields: "MAX TORQUE %3.1f lbs/%d rpm" and
"MAX POWER %d HP/rpm". The stock denominator is the same field in the
model table (the stock car's MAX TORQUE), so the tier is literally
"spec-sheet torque vs stock spec-sheet torque".

So the wear cap scales with how heavily the engine is tuned:

* a stock car (`torque == model stock`) → ratio 100 → tier 0 → **9 %**;
* the tuned test Skyline (model 29, stock 36.0, current 113.7 → 316 %) →
  tier 6 → **29 %**;
* the Class C test car (model 82, stock 16.0, current 32.18 → 201 %) →
  tier 6 → **29 %**;
* a stock test car (model 0, stock 13.4, current 13.4 → 100.0 %) →
  tier 0 → **0.09 read live from `car+0x3B8`** (tire grade 5 → base grip
  1.8492, rate 0.02984/wheel → grip floor 1.7 after 50,000 m).

The seven wear tiers are not a direct mapping to engine upgrade levels.
The PARTS SHOP has engine levels 0–7, but the wear lookup uses the torque
ratio, not the installed engine level. The measured engine-level-1 build
already lands in tier 2. All tiers saturate at the same 30 km distance;
higher tiers have a steeper fractional wear slope.

Because the ratio compares **total torque** (`car+0x64`, which includes every
power part), other upgrades shift it too — a non-engine part can push a car
up a tier. Measured on the Skyline (model 29, stock 36.0):

| build | torque `car+0x64` | ratio | tier | `car+0x3B8` live |
|---|---|---|---|---|
| stock (model reference) | 36.0 | 100.0 % | 0 | 0.09 |
| engine level 1, stock exhaust | 41.4 | 115.0 % | 2 | 0.15 |
| engine level 1 + exhaust level 8 | 46.33 | 128.7 % | 3 | 0.17 |
| fully tuned | 113.7 | 315.9 % | 6 | 0.29 |

(The stock row is the model's reference torque; tier 0 → 0.09 was verified
live on the stock test car, model 0: 13.4 → 100.0 % → 0.09.)

The exhaust level 8 adds 4.93 of torque on top of the engine-1 build
(46.33 − 41.4), which is what moves it from 15 % to 17 %. Tire rate on the
engine-1 build is 0.05968/wheel → grip floor 1.7 at ~175 km. (Grip reads
2× base for the first few dozen metres of a race — e.g. 5.4887 vs base
2.7444 — then settles to base/worn; the 30 km wear still applies from the
real base.)

The race path is `FUN_00129530` → `FUN_00161820(car_slot, model_idx, ...)` →
`FUN_0015E210(car, 0x2D8EA0 + model_idx*0x30C, ...)`. A second caller,
`FUN_00196BC0` (called from `FUN_00197110` in garage/spec-sheet scenes 1
and 3), passes `car+0x28` as the reference struct — that makes the
denominator `car+0x64` itself (ratio exactly 100 → 9 %); it is the
garage dyno/spec display path, not the in-race value.

`maxWear` is reached at 30,000 m ≈ 18.6 mi of driving in one session (the
30,000 m divisor is the same one the "no engine wear" cheat replaces).

### Verified live (unpatched, 29 % engine wear tier)

| dist | grip ×4 | engine wear |
|---|---|---|
| 343 m | 2.7392 | 0.00332 |
| 2,053 m | 2.71374 | 0.01984 |

(2.7444 − 0.14919·343/10000 = 2.73923 ; 0.29·343/30000 = 0.003316.)

### Turbo boost and wear

There is **no boost term in the wear code**: `FUN_0015E910` / `FUN_0015E210`
never read the slider. Boost is applied in `FUN_00164080` / `FUN_001627C0`
when the torque curve is built:

```
f34 = ((engine_tbl[+6] − 100) + (exhaust_tbl[+0x276] − 100)
       + engine_tbl[+8] · slider / 30) / 100 + 1) · turbo_tbl[...] / 100 − 1
```

* `slider` = the boost setting (`settings+0x29`, 0..30). The slider term is
  `engine_tbl[+8] · slider / 30`; for the Skyline that coefficient is
  0 / 8 / 20 / 24 at engine level 1 / 2 / 3–5 / 6–7.
* `f34` multiplies the **top-end** torque (`f34·(1 − t⁴) + 1`, i.e. up to
  `1 + f34` — this is *not* capped, it reaches 2.1 on the fully tuned
  Skyline), while a copy clamped to ≤ 0.5 forms the mid-range dip
  (`f34·(…)`, the "turbo lag" shape).
* Measured: `car+0x64 / stock_torque` equals `1 + f34` on every tested build
  (engine 1 → 115.0 %, engine 1 + exhaust 8 → 128.7 %, engine 7 + exhaust 8:
  boost 1.0 → 310 %, boost 6 → 315.9 %).

Because the wear tier is computed at spawn from `car+0x64`, the boost slider
**can** change the tier — but only when the ratio sits next to a threshold.
Computed from the tables for the Skyline with stock exhaust (live-validated):

| engine level | boost 1.0 | boost max (30) | tier change |
|---|---|---|---|
| 1 | 115.0 % → 15 % | 115.0 % → 15 % | none (slider coeff 0) |
| 2 | 124.3 % → 15 % | 132.0 % → 17 % | 15 → 17 (crosses 125) |
| 3 | 136.7 % → 17 % | 156.0 % → 21 % | 17 → 21 (crosses 140) |
| 4 | 152.7 % → 21 % | 172.0 % → 23 % | 21 → 23 (crosses 160) |
| 5 | 164.7 % → 23 % | 184.0 % → 29 % | 23 → 29 (crosses 180) |
| 6–7 | 190.8 %+ → 29 % | 214 %+ → 29 % | none (already top tier) |

With exhaust level 8: engine 3 154.8 → 173.0 % (21 → 23 %), engine 4
177.1 → 196.0 % (23 → 29 %); engine 2 stays at 21 %, engine 5–7 stay at 29 %.

So: at max parts (engine 7 + exhaust 8) the minimum boost still gives
310 % → 29 %, and the slider cannot lower the tier; at engine level ≤ 1 the
slider term is 0; in the middle levels it can move the cap up one tier. That
narrow effect is the only real link to the in-game TURBO BOOST help text
("higher boost → performance degrades faster") — higher boost slightly
increases torque, which can push the car across a wear-tier threshold. For a
fully built car it changes nothing.

The 1.3× multiplier in `FUN_0015A5C0` is gated by `car+8 & 2`; that flag is
clear while driving/revving and set in the garage screen state, so it is not
the boost either.

---

## 2. Parts availability (PARTS SHOP unlock gating)

`FUN_00212600` (`0x212600`) runs when the PARTS SHOP opens and fills the shop
state's "max purchasable level per category" array at `state+0xE0..+0xF0` from
progress bytes at `0x37FD64..0x37FD6F`, each clamped to a hard cap:

| state off | progress byte | cap | category |
|---|---|---|---|
| +0xE0 | 0x37FD64 | 7 | engine |
| +0xE1 | 0x37FD65 | 8 | exhaust / muffler |
| +0xE2 | 0x37FD66 | 4 | transmission |
| +0xE3 | 0x37FD67 | 4 | clutch / differential |
| +0xE4 | 0x37FD69 | 9 | tire / brake / wheel |
| +0xE5 | 0x37FD68 | 5 | suspension |
| +0xE6 | 0x37FD6A | 5 | body / roll cage |
| +0xE7 | 0x37FD6B | 5 | aero / dress-up category |
| +0xE8 | 0x37FD6B | 2 | " |
| +0xE9 | 0x37FD6D | 2 | " |
| +0xEA | 0x37FD6B | 5 | " |
| +0xEB | 0x37FD6B | 5 | " |
| +0xEC | 0x37FD6B | 5 | " |
| +0xED | 0x37FD6E | 2 | " |
| +0xEE | 0x37FD6F | 1 | " |
| +0xEF | 0x37FD6B | 1 | " |
| +0xF0 | (constant 6) | — | — |

The same function has the **mileage bonus**: if the saved per-car odometer
(`*(DAT_0030566c*0xa0 + DAT_00305670*8000 + 0x305838)`) is greater than
**2,999,999 m (= 3,000 km ≈ 1,864 mi)**, it forces engine 7, exhaust 8 and
body 5 — exactly those category caps. The progress bytes advance as rival
bosses are beaten, which is why aero/dress-up parts are boss-gated and the
top power parts are mileage-gated.

The test save (52 days, 3,624 mi) had `0x37FD64..` =
`[5,5,3,4,3,8,3,3,2,2,2,1,…]` → engine 5/7, exhaust 5/8, transmission 3/4,
clutch 4/4, tire 8/9, suspension 3/5, body 3/5.

### The cheat

Replace the 16 `lbu a0,ofs(s0)` loads at `0x21265C`..`0x21292C` with
`addiu a0,zero,0xFF` (`0x240400FF`). Every read returns 0xFF and gets clamped
to the category cap, so all categories sit at their maximum. It is a pure
code patch: the progress bytes are never written, so the save image and the
load-time validation are untouched and nothing is written to the memory card.

Do **not** implement this by writing `0xFF` into `0x37FD64..` from a cheat:
those bytes are part of the loaded save image. Writing them at boot makes the
game fail its validation and show "Save data on the memory card (PS2) is
broken. You need 100KB of free space to save. Do you wish to continue?" on
CONTINUE, which blocks loading. Removing the writes makes the save load
normally again.

---

## 3. Wear cheat details

`FUN_0015E910` (392 bytes at `0x15E910`) contains the wear math. Patch the
float divisor constants it loads:

| constant | loaded at (lui + ori) | used for |
|---|---|---|
| `10000.0f` ×4 | 0x15E968/6C, 0x15E9B4/B8, 0x15EA00/04, 0x15EA4C/50 | tire wear divisor |
| `30000.0f` | 0x15E918/1C | engine wear divisor / clamp limit |

Setting each pair to `lui 0x4E6E` (`3C034E6E`) + `ori 0x6B28` (`34636B28`)
builds `0x4E6E6B28` = 1e9f, so `dist / divisor` is very small at ordinary
session distances and wear becomes negligible for every car. This is not
mathematically zero wear: the divisor is finite. Verified in RAM (`0x15E918 == 0x3C034E6E`) and live: at dist 227 m
grip stayed 2.7444 and engine wear 0.0 (unpatched at that distance they would
be 2.7410 and 0.0022).

Cheat files:

* `cheats/SLUS-20189_C1760287.pnach` — PCSX2. Unbracketed lines (PCSX2 applies
  them when `[EmuCore] EnableCheats = true`; bracketed `[group]` entries need
  the `[Cheats] Enable=[...]` list and did not apply in the 2.8.2 test).
  `place=0` patches run once at boot, which is enough for code patches.
* `cheats/SLUS_201.89.cht` — PS2RD / OPL raw format (`ADDR VALUE`, both 8 hex
  digits). The file already includes the original-hardware-tested enable
  code `9010EE38 0C043B36` for SLUS-20189; the remaining cheat lines are
  plain 32-bit word writes.

---

## 4. Other notes

* `car`/player struct base in the tested save: `0x742380` (size `0xB60`),
  reached from the task list pointer at `0x00375D3C` → node `0x73FBC0`
  (+0x18 update fn `FUN_0015F160`, +0x20 size, +0x24 struct pointer).
  On real hardware the base can differ per boot; derive it from the task list.
* Persistent globals: `0x37DC60` odometer (metres), `0x37DDB8` second mileage
  counter (both +157 m per 0.1-mi TRIP step), `0x37DD86` days, `0x37DD88`
  money/10. Rival appearance checks in `FUN_00193EE0` test `0x37DDB8` against
  2,000,000 / 5,000,000 m and `0x37DC60` against 50k / 200k / 1M / 3M m.
* Dev leftovers in the retail ELF: i-mode test strings
  (`http://sb0-test.genki.co.jp/CGI/f.f`, `DoCoMo/1.0/ex_ps_test01`), 23
  `HWB_MODE_*` test-mode names with a table at `0x265700` and no code xrefs.
* The US build is a localization of the JP *Shutokou Battle Zero* build; the
  JP test/dev strings were left in the ELF.

---

## 5. Battle boost — observations (preliminary)

**Status: preliminary.** Only what was directly observed live is stated as
observation; the code reading is listed separately and its interpretation is
not confirmed. Do not generalise beyond the tested battles until more tests
are done.

### Observed live (PCSX2, SLUS-20189)

Battles sampled through PINE, reading `car+0x08` every ~100 ms (car structs
from the task list at `0x375D3C`, node +0x24; AI objects from `0x375D38`):

| battle | rival | rival `car+0x08` | player `car+0x08` |
|---|---|---|---|
| team leader ("Iron Heart", model 157) | `0x742EE0` | `0x80200006` (bit 1 set) in all 67 samples over 6.7 s | `0x80200000` (bit 1 clear) |
| normal rival (rival_id 5, model 0) | `0x742EE0` | `0x80000004` for the first ~5.7 s, then `0x80000006` (bit 1 set) | `0x80200000` mostly; `0x80200008` briefly (bit 1 clear) |
| team leader "Shocking Joe" (Queen's Paradise, rival_id 48, model 43, record `[250,36,28,8,1]`) | `0x742EE0` | `0x80200004` (bit 1 clear) for the first ~9.8 s, then toggled between `0x80200004` and `0x80200006`/`0x8020000e` (on/off) repeatedly over 26.9 s | `0x80200000`/`0x80200008` (bit 1 clear; no bit-1 set seen in 200 samples) |
| boss (model 157, rival_id 381, record `[250,35,28,0,1]`) vs a slower player car (model 102, `car+0x64` = 61.79) | `0x742EE0` | bit 1 set at the race start (`0x8020000e`/`0x80200006`), cleared ~2.6 s later (`0x8020000c` → `0x80200004`) and clear afterwards | `0x80200000`/`0x80200008` (bit 1 clear) |

* Normal-rival battle: the rival's bit 1 came on about 5.7 s after the race
  started — it was **not** set at the start of that battle.
* "Iron Heart" team-leader battle: the rival's bit 1 was set for the whole sampled window.
* "Shocking Joe" team-leader battle (rival_id 48): the rival's bit 1 was clear for the first ~9.8 s and then switched on and off several times (200 samples at 10 Hz over 26.9 s; transitions at ~9.9, 10.3, 10.4, 11.6, 17.7, 17.8, 21.8, 21.9, 22.9, 23.0, 24.4, 24.6 s).
* In the "Shocking Joe" battle the player's `car+0x14` reached ~148 while `car+0x64` = 113.71 (the cheat multiply).
* Boss battle with a slower player car (player model 102, `car+0x64` = 61.79; rival model 157, rival_id 381): the rival AI object (`0x7414C8`) read target speed 152.78 at the race start (= 138.89 × 1.1, index a = 3 of its record) and 138.89 (×1.0) from the moment its `car+0x08` bit 1 cleared (~2.6 s). The compared value `*(int *)(ai+0x4C + slot*4)` (slot 0) was +52 right after the start, fell to +6 and then −6 across that transition, later −783 with the boost still off. Second start in the same session: +52 → +6 → −6 at ~2.9 s, target 152.78 → 138.89. Rival `car+0x14` reached 142.1 while `car+0x64` = 117.61.
  The player reports the rival was ahead for most of this race — i.e. the boost was on while the rival was not ahead and off once it had passed the player.
  Later in the same race: V = −754 and the 3D distance between the two car positions
  (`car+0x5A0` xyz) was 232.0 m; 754 × 10/32 = 235.6 m — so V × 10/32 is a
  distance between the cars, negative when the rival is ahead (player behind).
* Writing `car+0x08 |= 2` on the player's car through PINE was undone by the
  game within ~0.2 s (read back `0x80200000` / `0x80200008`).
* With the cheat below active, player `car+0x14` (torque output) peaked at
  147.4 while `car+0x64` (spec MAX TORQUE) was 113.71. In the normal-rival
  battle the rival's `car+0x14` peaked at 17.37 with `car+0x64` = 13.8.

Not tested yet: other rivals; other race types; whether the player ever gets
bit 1 naturally; the exact AI condition (see below).

### Code reading (candidate explanation — not live-verified except the 1.3f)

`FUN_0015A5C0` (`0x15A5C0`) runs per car per frame:

```
15A604  lwc1 f2, 0x3b4(s1)       ; engine wear
15A614  sub.s f1, 1.0, f2
15A618  mul.s f0, f1, f0         ; (1 - wear) * torque(rpm)
15A61C  swc1 f0, 0x14(s1)
15A620  lw   v0, 8(s1)           ; car+0x08 flags
15A624  andi v0, v0, 2           ; bit 1
15A628  beqz v0, 0x15A648
15A630  lui  v0, 0x3FA6          ; 1.3f
15A634  ori  v0, v0, 0x6666
15A63C  lwc1 f0, 0x14(s1)
15A640  mul.s f0, f0, f1
15A644  swc1 f0, 0x14(s1)
```

Bit 1 set → `car+0x14 *= 1.3` (the 1.3f constant is read directly from the
code; the effect on `car+0x14` was observed once with the cheat).
That factor is a single constant — it does not depend on the rival.

`FUN_00176C90` (`0x176C90`, reached from `FUN_00176B40` for AI mode
`*(int *)(ai+0x204) == 5`) reads a 5-byte record per rival at
`0x36EB30 + rival_id * 5` (`rival_id = *(short *)(car+0x7EC)`, 0..399,
-1 = player) and sets `car+0x08 |= 2` under conditions that involve:

* b0 = target speed (range 120..250);
* b2 bits 3-5 → index into the (threshold, factor) table `0x36EA80`/`0x36EA84`
  = `[inf,100,0,0,0,0,-50,-100]` / `[1.0,1.2,1.0,1.1,1.2,1.3,1.3,1.3]`;
* b3 bits 0-2 → index into `0x36EAC0`/`0x36EAC4` (×0.9 entries);
* b4 bit 0 (set on all 400 records) and b4 bit 6 used with a `< 60.0`
  comparison;
* the compared value is derived from `*(int *)(ai + 0x4C + slot*4) * 10/32`
  — **its meaning (e.g. a gap to the player) is an unverified guess**;
* record histogram over 400 entries: (b2>>3) {3: 90, 4: 291, 5: 18, 6: 1};
  b4 bit 6 set on 34 records;
* the three sampled rivals' records in these terms: rival_id 5 `[250,27,43,28,3]`
  → index a = 5 (threshold 0.0, factor 1.3), b4 bit 6 clear; rival_id 48
  `[250,36,28,8,1]` → index a = 3 (threshold 0.0, factor 1.1), index b = 0
  (slow table threshold `inf`), b4 bit 6 clear; "Iron Heart" (model 157)
  rival_id not read;
* other AI modes in `FUN_00176B40` call `FUN_00177480` / `FUN_001776D0` /
  `FUN_00177190`, in which the decompiled text shows no `|= 2` store (code
  reading only); mode 4 returns a constant 27.78 and mode 6 a constant 33.33,
  stored as the AI's target speed at `ai+0xC`.

The same routine also scales the AI's own target speed (`ai+0xC`) — this is
a separate, per-rival number and is not the same as the fixed 1.3× torque:

* `fVar11 = b0 * 0.2777 / 0.5` (the record's byte 0; values 120..250), then
  an optional override from `FUN_00177850` / `FUN_00177AD0`;
* `fVar11 *= fVar10`, where `fVar10` comes from the record: factor table A
  (`1.0, 1.2, 1.0, 1.1, 1.2, 1.3, 1.3, 1.3`, index = `(b2 & 0x3F) >> 3`)
  when `fVar12 > thresholdA[idx]`, or `0.9` from table B
  (`b3 & 7`) when `fVar12 < -thresholdB[idx]`;
* further multiplies: ×0.9 if `b4 & 8` and `car+0x08 & 4`; ×0.8 if `b4 & 0x40`
  and `*(int *)(ai+0x20C) > 300`; ×0.9 / ×0.7 / ×0.3 from `ai+0x114` bits
  0x20/0x40/0x60; floor 11.111112 m/s.

So the "boost" consists of (a) the flag → torque ×1.3 and (b) a per-rival
target-speed factor 1.1 / 1.2 / 1.3 (idx 3 / 4 / 5-6 among the 400 records
— 90 / 291 / 19 rivals) when the same comparison passes. Whether the
target-speed multiplier is what the player perceives as a "speed boost" was
not measured (it is code reading). The flag condition list can therefore
differ per rival: threshold 0 m for idx 3-5, −50 / −100 for idx 6-7, plus
the separate `b4 bit 6` + `ai+0x210 < 60` rule for 34 rivals.

### Cheat

* pnach: `patch=0,EE,0015A624,word,24020002` (`andi v0,v0,2` → `li v0,2`)
* PS2RD: `2015A624 24020002`

Effect: the multiply at 0x15A640 runs unconditionally for every car. Verified
in RAM (`0x15A624 == 0x24020002`) and live (player `car+0x14` reached 147.4 =
1.3 × 113.71). Not yet tested whether this matches what the rival gets in
every situation — only the shared `car+0x08` bit-1 / ×1.3 code path was
checked.
