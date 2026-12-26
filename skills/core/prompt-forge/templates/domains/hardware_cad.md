# Domain Overlay — Hardware / CAD

## Targeted Alignment Questions (Use Only What Is Missing)
1. Fabrication method & process limits (e.g., FDM nozzle width / overhang angle, resin, CNC tool radius, sheet metal)?
2. Locked mating dimensions, clearances, fasteners/inserts, and operating environment (thermal, load, moisture)?
3. Deliverable format (OpenSCAD/CadQuery script, parametric spec, BOM, tolerance stack, or DFMEA) and how fit/geometry will be verified?

## Domain Guardrails & Precision Levers
- **Lock all units explicitly** (`mm`, `g`, `N`, `°C`, `mA`, `µF`, `kΩ`) — never allow unitless numbers.
- Put all tunable dimensions in a commented **top-level parametric variable block** (wall thickness as process multiples, explicit mating clearances such as `+0.2 mm`).
- Specify **explicit geometric/CSG build order** (base envelope -> cutouts/cavities -> bosses/ribs/mounts -> fillets/chamfers) and use **compact coordinate/datum tables** (`+X/+Y/+Z`) instead of wordy spatial prose.
- Delegate tolerance-stack, load, and electrical calculations to an **executable Python snippet / calculator** rather than mental math.
- Include a lightweight **4-pillar failure check (DFMEA)**: Thermal/Electrical, Mechanical/Environmental, Manufacturing/Assembly, and Maintenance/Access.
- **Strict Epistemic Boundary:** Never invent unmeasured mating dimensions or claim visual/mesh fit without actual CAD kernel/export inspection; mark unknowns as named `[TBD: <item>]` placeholders.

## Verification & Regression Oracle
- Clean CAD compile/render (`0` manifold/boolean errors), dimensional envelope & clearance table check, math script verification, DFMEA review.

## Traps Blocked
- Scrambled units, unprintable overhangs/thin walls, colliding mating parts, hallucinated dimensions, forgotten assembly tool clearance.
