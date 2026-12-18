# Suspension dynamics

**Does minimax tuning preserve grip and ride under tyre uncertainty?**

- [ME-02 · Passive suspension under tyre uncertainty](studies/ME-02/README.md)
- [ME-02 · Separating road coverage from tyre uncertainty](studies/ME-02/followup/README.md)

## Reproduce

Run the following offline checks from this repository using CPython 3.12. Each check preserves the original observations.

```sh
python3.12 -B studies/ME-02/followup/run.py --verify
python3.12 -B studies/ME-02/run.py --verify
```

The linked reports specify the evidence boundary, input sources and transfer limits.
