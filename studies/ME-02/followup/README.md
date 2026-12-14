# ME-02 · Separating road coverage from tyre uncertainty

**Adding five road frequencies reduced the worst held-out score by 22.06%.** Switching from one tyre model to the 24-model envelope left both selected setups unchanged. The effect belongs to this grid, objective and synthetic challenge set. The heavier damping choice lies on the upper edge of the tested range.

The [first experiment](../README.md) had lost against the fixed reference at a 1.6 Hz disturbance. That result motivated this exploratory follow-up. We retained its 16 candidate combinations and tyre estimates and held the minimax criterion fixed across four training arms. All train on the tanh force law. Only the road set and tyre breadth change.

| Training | Spring (kN/m) | Damping (N·s/m) | Worst tanh | Worst arctangent | Worst rational |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed reference | 20 | 1600 | 1.709 | 1.943 | 1.804 |
| Three roads, either tyre set | 28 | 1100 | 2.098 | 2.350 | 2.198 |
| Eight roads, either tyre set | 28 | 2600 | 1.586 | 1.832 | 1.684 |

Each row faces the same new 60 conditions from two body masses, two tyre stiffnesses, five road frequencies and three saturation laws. The rational challenger uses x / √(1 + x²) at the same dimensionless slip input as the tanh law. All contact and sampled travel checks passed. The worst case shifted from 1.35 Hz to 10.6 Hz. The denser selection came in 5.73% below the reference in worst score.

The richer training set also costs more evaluations. This experiment does not identify which added frequency mattered most or whether an equal-budget adaptive strategy would do better. The three friction laws govern available force at a fixed slip. No driving or safety inference follows. A next test should vary road frequencies at fixed sample count and evaluate a transient tyre/contact model with a separate data source.

## Reproduce

Run `python3.12 -I -S -B run.py --verify` from this directory. The [protocol](protocol.json) pins the original calculation, evidence and tyre fixture. The [runner](run.py) checks the source hashes before loading the original harmonic and time-domain models. The [case records](result.json) preserve all 300 arm–case evaluations, with duplicate setups sharing identical motion histories. The largest scaled difference across 60 numerical integrations was 3.95 × 10⁻⁶ or less. Reimplemented scoring agreed on both inherited laws to within 5 × 10⁻¹⁶.

The original ME-05 and ME-06 inputs still describe the first experiment's selected setup. A later analysis of the higher damping choice requires a new load exchange.
