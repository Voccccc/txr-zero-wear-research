# Tokyo Xtreme Racer Zero (PS2) — wear, part unlocks & cheat research

Reverse-engineering notes and cheats for **Tokyo Xtreme Racer Zero (USA)**
(`SLUS-20189`, PCSX2 CRC `C1760287`), plus the generic tooling used to get
there (ISO9660 reader, PCSX2 PINE client, keyboard injector, Ghidra dump
helpers, MIPS reference finder).

No game data is included in this repository: no ISO, no ELF, no extracted
files, no save files.

## What was found

* **Wear exists but is invisible.** There is no wear meter or rating in the
  UI. Two hidden states are computed every frame from the distance driven
  since the session started (metres, `car+0x7E8`), reset when you return to
  the garage:
  * **Tires** — `grip = base − rate · dist / 10000`, floored at 1.7. Base and
    rate come from per-wheel grade shorts and a 5×7 class table at `0x277EB0`.
  * **Engine** — `wear = maxWear · min(dist / 30000, 1)` (maxes out at ~18.6 mi), and
    engine output = `(1 − wear) · torque(rpm)`. `maxWear` is one of 7 tiers
    (9 / 11 / 15 / 17 / 21 / 23 / 29 %) selected on **torque as a % of the
    model's stock torque**: `ratio = car+0x64 / stock_torque × 100`
    (thresholds 100/110/125/140/160/180 % at `0x3758D8`, byte table
    `0x3758E0`; stock torque is stored at `0x2D8EA0 + model·0x30C + 0x3C`).
    The numerator is the car's own spec-sheet MAX TORQUE field — the car
    struct embeds the spec block at `car+0x28`, so `car+0x64` is spec
    `+0x3C`, the same number the garage spec screen prints ("MAX TORQUE …
    lbs", metric kgf·m values under the US label). There is no separate
    hidden torque stat: the only hidden constants are the threshold table
    and the tier caps.
    These are torque-ratio tiers, not engine-part levels: stock torque = 9 %,
    above 180 % of stock torque = 29 %. All tiers saturate at 30 km, but
    higher tiers lose a larger fraction per kilometre. Engine upgrades,
    exhaust and other parts that increase the torque index can move the tier (Skyline: stock 9 % → engine 1 alone 15 % → engine 1 + exhaust 8
    17 % → fully tuned 29 %).
* **Parts are gated by two things**: progress bytes `0x37FD64..0x37FD6F`
  (advanced by beating rival bosses) and the car's saved odometer (over
  2,999,999 m it forces engine 7 / exhaust 8 / body 5). `FUN_00212600`
  (`0x212600`) turns those into the shop's per-category max level with a
  clamp table.
* **Rivals carry a boost flag (observed, preliminary).** In two sampled
  battles the rival's `car+0x08` bit 1 was set — for the whole 6.7 s sampled
  in a team-leader battle, and from ~5.7 s into a normal-rival battle — while the
  player's bit 1 stayed clear. Code reading: bit 1 → torque output
  `car+0x14` ×1.3 in `FUN_0015A5C0`; the AI sets it in `FUN_00176C90` from a
  per-rival 5-byte record (`0x36EB30 + rival_id*5`, `rival_id = car+0x7EC`).
  Trigger conditions per rival are not confirmed yet. Cheat:
  `patch=0,EE,0015A624,word,24020002` (`andi v0,v0,2` → `li v0,2`) makes the
  1.3× multiply always run.
* **Turbo boost and wear**: the slider is not read by the wear code, but it
  does change the torque index (`car+0x64`), and the wear tier is computed
  from torque — so in mid-level builds the slider can bump the tier by one
  step (Skyline, stock exhaust, engine 2: 124.3 % at boost 1.0 → 15 %;
  132.0 % at max boost → 17 %). At max parts the ratio is 310 % even at
  minimum boost (stays 29 %), and at engine level ≤ 1 the slider has no
  torque effect. That narrow edge-case effect is the only concrete link to
  the TURBO BOOST help text ("higher boost degrades performance faster").

Full write-up with addresses, formulas, tables and verification data:
**[docs/wear-and-parts.md](docs/wear-and-parts.md)**.

## Prior observations and acknowledgments

Credit to **Jahhoo**, whose Japanese-language [NA-only playthrough article](https://jahhoo.ldblog.jp/archives/36430937.html) (2024; [archived copy](https://web.archive.org/web/20260306102933/https://jahhoo.ldblog.jp/archives/36430937.html)) independently identified approximately 30 km of driving in a single in-game day as a point of noticeable engine deterioration and worsening tire grip. This empirical observation predates the present reverse-engineering research and closely matches the engine wear saturation distance of 30 km. The article did not establish the exact wear formula or a hard cap; those are documented by the executable analysis and live-memory verification in this repository.

## Cheats

| File | Target | Contents |
|---|---|---|
| `cheats/SLUS-20189_C1760287.pnach` | PCSX2 2.x | No Tire Wear, No Engine/Performance Wear, All Parts Available, Battle Boost |
| `cheats/SLUS_201.89.cht` | PS2RD / OPL (`CHT/SLUS_201.89.cht`) | same cheats in raw `ADDR VALUE` format |

| Cheat | Effect | What it patches |
|---|---|---|
| No Tire Wear | grip degradation becomes negligible | 4× `10000.0f` divisor loads in `FUN_0015E910` → `1e9f` |
| No Engine / Performance Wear | engine wear becomes negligible | `30000.0f` load at `0x15E918` → `1e9f` |
| All Parts Available | every tune category at its max level in the PARTS SHOP | 16 `lbu a0,…` at `0x21265C..0x21292C` → `addiu a0,zero,0xFF` |
| Battle Boost | forces the 1.3× torque multiply to always run (rivals were observed carrying the same flag) | `andi v0,v0,2` at `0x15A624` → `li v0,2` (always take the multiply) |

All three are **code patches** — no save data, no progress bytes and no
memory-card contents are touched, so they are temporary (RAM only) and load
validation is unaffected. The `.cht` already includes the original-hardware-tested
master/enable code `9010EE38 0C043B36` for SLUS-20189. The wear patches use a
finite divisor (1e9), so they suppress wear for practical driving distances
rather than setting it mathematically to zero.

PCSX2 notes: cheats must be unbracketed lines in the pnach (the `[group]`
form with `[Cheats] Enable=[...]` did not apply in 2.8.2 testing);
`[EmuCore] EnableCheats = true` must be set.

## Tools (`tools/`)

| Script | Purpose |
|---|---|
| `ps2iso.py` | minimal ISO9660 reader (list / extract ELF + data files from a PS2 ISO) |
| `pine.py` | PCSX2 PINE IPC client (read/write EE memory over TCP 28011) |
| `snap.py` | snapshot EE RAM through PINE |
| `keys.py` | `SendInput` scancode key injector for driving PCSX2 with the keyboard |
| `find_carstruct.py` | scan a RAM snapshot for the player car struct (wear block heuristics) |
| `findrefs.py` | scan a MIPS LE binary for `lui`+`addiu`/`ori` loads that build given VAs |
| `disasm_range.py` | disassemble a VA range of the ELF (capstone), optionally flag float constants |
| `pseudo.py` | query a decompilation dump (get / callers / search / list) |
| `dump_all.py` + `gh.py` | decompile every function of a Ghidra project via PyGhidra into `pseudo.c` |

Dependencies: `keys.py` is Windows-only (`SendInput`); `findrefs.py` and
`disasm_range.py` need `capstone`; `dump_all.py` needs PyGhidra + Ghidra;
the rest is standard library.

Typical workflow:

```bash
$PY tools/ps2iso.py "Tokyo Xtreme Racer - Zero (USA).iso" SLUS_201.89 SLUS_201.89
# Ghidra: import SLUS_201.89 as MIPS:LE:64:default into project "txrzero"
$PY tools/dump_all.py                 # writes decomp/pseudo.c + funcs.txt
$PY tools/pseudo.py decomp/pseudo.c get FUN_0015e910
$PY tools/disasm_range.py SLUS_201.89 0xFFF80 0x15e910 0x188 0x461c4000,0x46ea6000,0x3fd9999a
$PY tools/findrefs.py SLUS_201.89 0xFFF80 0x371590
```

`SLUS_201.89` maps VA = file offset + `0xFFF80`; use that as the base offset argument
for the two MIPS scripts. Run a PCSX2 instance with PINE enabled for the
`pine.py`/`snap.py` based helpers.

## Verification

* Unpatched live reads (29 % engine wear tier): dist 343 m → grip 2.7392, engine wear 0.00332;
  dist 2,053 m → grip 2.71374, engine wear 0.01984 (matches the formulas).
* With the wear patch: `0x15E918 == 0x3C034E6E` in RAM; after 227 m grip was
  still 2.7444 (base) and engine wear 0.0.
* With the parts patch: `0x21265C == 0x240400FF` in RAM while the save's
  progress bytes stayed at their original values. The shop list itself was
  not visually re-checked in the emulator (the garage icon strip never got
  navigated to PARTS SHOP via injected keys), so that one rests on the code
  reading of `FUN_00212600`.

## License

* Scripts in `tools/` — **GPL-3.0-or-later** (see `LICENSE`).
* Docs (`docs/`, this README) and cheat files (`cheats/`) — **CC0-1.0**
  (public domain dedication).
