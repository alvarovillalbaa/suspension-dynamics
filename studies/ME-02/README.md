# ME-02 · Passive suspension under tyre uncertainty

**Does minimax tuning preserve grip and ride under tyre uncertainty?**

Both optimization rules picked **28 kN/m and 1100 N·s/m**. The worst held-out score was **2.432**, versus **1.995** for the fixed 20 kN/m, 1600 N·s/m reference. Lower is better. The 1.6 Hz, 18 mm disturbance exposed the largest loss for the selected setup. All 36 arm–case evaluations retained contact and stayed inside the sampled travel screen.

## What was measured

The quarter car has a 42 kg unsprung mass and linear tyre spring. A spring and damper act in parallel between wheel and body. Complex harmonic balance gives the steady displacement response. The normal load combines the static weight and tyre compression. Its variation changes available longitudinal force under the [ME-01 uncertainty set](ME-01.json). Grip is a one-way constraint at fixed 0.10 slip. Longitudinal motion and combined slip are absent.

Sixteen passive designs face 12 training cases spanning payload, vertical stiffness and road excitation. The nominal rule minimizes the mean score with the central tyre. The robust rule minimizes the maximum over cases and 24 plausible tyre curves. Both use the same hardware grid. The score adds ride RMS in units of 2 m/s², dynamic load RMS relative to static load, and six times the mean positive grip deficit relative to a target of 65% of static load. The load normalization applies to the deficit as well.

New mass, stiffness, road and arctangent tyre assumptions define 12 held-out cases. A separate four-state Runge–Kutta implementation settles from rest for at least 12 s and supplies 48 samples per period. Its largest scaled difference from the frequency-domain solution was **3.41 × 10⁻⁶** across acceleration, travel and dynamic force. Agreement checks the same linear equations across implementations. It cannot establish physical accuracy or isolate which changed assumption caused the loss.

## Transfer

ME-05 and ME-06 use the 12 selected-design histories from the [exchange](result.json). The fixture copies retain the source result digest. These are prescribed periodic challenges, including the weak performance near 1.6 Hz. A successor should isolate frequency coverage and tyre-family effects before expanding the design space.

The [frequency and tyre-set follow-up](followup/README.md) holds the optimization rule fixed and tests five additional road frequencies. It preserves the first exchange and uses a separate holdout.

## Scope and reproducibility

The [University of Michigan quarter-car example](https://ctms.engin.umich.edu/CTMS/index.php?example=Suspension&section=SystemModeling) provides background on two-mass equations. Parameters here are independent assumptions for a passive car.
All values are explicit study assumptions or synthetic outputs. Held-out conditions were excluded from selection. They were visible to the author.

[Study protocol](protocol.json) · [Calculation](run.py) · [First result and case records](result.json)

Run `python3.12 -B run.py --verify` in this directory. The standard-library runner recomputes the cases and checks exact JSON bytes, including source, protocol and input hashes. The original runtime was CPython 3.12.14. A different math library can change the last digits. Preserve any discrepancy for investigation. The capture option uses exclusive creation to protect the initial record.
