"""Reproducible computational pilot. Only --capture writes, once."""
import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    protocol = ROOT / "protocol.json"
    spec = json.loads(protocol.read_bytes())
    inputs = {path.name: digest(path) for path in ROOT.glob("ME-*.json")}
    require(inputs == spec.get("inputs_sha256", {}), "exchange fixture mismatch")
    result = {
        "id": spec["id"], "version": spec["version"], "evidence": spec["evidence"],
        "protocol_sha256": digest(protocol), "code_sha256": digest(Path(__file__)),
        "inputs_sha256": inputs, **experiment(),
    }
    output = ROOT / "result.json"
    data = encode(result)
    if args.capture:
        with output.open("x", encoding="utf-8") as file:
            file.write(data)
    else:
        require(output.read_bytes() == data.encode(), "result mismatch")
    print(encode(result["summary"]), end="")


MU = 42  # unsprung mass, kg
SAMPLES = 48
TRAIN = [(1.1, 0.016), (3.4, 0.009), (9.5, 0.0045)]
HOLD = [(1.6, 0.018), (5.0, 0.008), (11.4, 0.004)]


def harmonic(design, case):
    k, c = design
    m, kt, freq, amplitude = case
    w = 2 * math.pi * freq
    s = k + 1j * w * c
    determinant = (s - m*w*w) * (s + kt - MU*w*w) - s*s
    body = amplitude * kt * s / determinant
    wheel = amplitude * kt * (s - m*w*w) / determinant
    history = []
    for i in range(SAMPLES):
        phi = 2 * math.pi * i / SAMPLES
        phase = complex(math.cos(phi), math.sin(phi))
        history.append(((-w*w * body * phase).real, ((body - wheel) * phase).real,
                        (kt * (amplitude - wheel) * phase).real))
    return history


def integrate(design, case):
    # Independent first-order time-domain implementation. Settle from rest.
    spring, damper = design
    sprung, tyre, frequency, height = case
    stride = math.ceil(900 / (frequency * SAMPLES))
    dt = 1 / (frequency * stride * SAMPLES)
    discard = math.ceil(12 * frequency) * SAMPLES * stride

    def rates(t, state):
        x, v, y, u = state
        suspension = spring * (y - x) + damper * (u - v)
        contact = tyre * (height * math.cos(2 * math.pi * frequency * t) - y)
        return v, suspension / sprung, u, (contact - suspension) / MU

    def step(state, derivative, factor):
        return tuple(v + factor * a for v, a in zip(state, derivative))

    q = (0, 0, 0, 0)
    history = []
    for i in range(discard + SAMPLES * stride):
        t = i * dt
        a = rates(t, q)
        if i >= discard and i % stride == 0:
            history.append((a[1], q[0] - q[2], sprung * a[1] + MU * a[3]))
        b = rates(t + dt / 2, step(q, a, dt / 2))
        d = rates(t + dt / 2, step(q, b, dt / 2))
        e = rates(t + dt, step(q, d, dt))
        q = tuple(v + dt * (w + 2*x + 2*y + z) / 6 for v, w, x, y, z in zip(q, a, b, d, e))
    return history


def evaluate(case, history, model, alternate=False):
    m, kt, freq, amp = case
    mu, slope, exponent = model
    static = (m + MU) * 9.81
    samples = []
    for acc, travel, delta in history:
        normal = static + delta
        if normal <= 0 or abs(travel) > 0.060:
            return None, []
        peak = mu * (normal / 3500) ** (-exponent)
        x = slope * 0.10 / peak
        shape = 2 * math.atan(math.pi * x / 2) / math.pi if alternate else math.tanh(x)
        grip = normal * peak * shape
        samples.append([round(normal, 4), round(grip, 4), round(m * acc, 4)])
    ride = math.sqrt(sum(row[0]**2 for row in history) / SAMPLES)
    load = math.sqrt(sum(row[2]**2 for row in history) / SAMPLES)
    deficit = sum(max(0, 0.65 - row[1] / static) for row in samples) / SAMPLES
    return ride / 2 + load / static + 6 * deficit, samples


def experiment():
    tyre = json.loads((ROOT / "ME-01.json").read_bytes())
    require(tyre["producer"] == "ME-01@1.0", "wrong producer")
    grid = [(k, c) for k in (16000, 20000, 24000, 28000)
            for c in (1100, 1600, 2100, 2600)]
    training = [(m, kt, f, a) for m in (280, 340)
                for kt in (180000, 220000) for f, a in TRAIN]
    holdout = [(m, kt, f, a) for m in (305, 375)
               for kt in (165000, 235000) for f, a in HOLD]
    candidates = []
    for design in grid:
        nominal, ensemble = [], []
        for case in training:
            history = harmonic(design, case)
            nominal.append(evaluate(case, history, tyre["nominal"])[0])
            ensemble.extend(evaluate(case, history, model)[0] for model in tyre["models"])
        if None not in ensemble:
            candidates.append((design, sum(nominal) / len(nominal), max(ensemble)))
    require(bool(candidates), "no common feasible design")
    designs = {"benchmark": (20000, 1600), "nominal": min(candidates, key=lambda x: x[1])[0],
               "robust": min(candidates, key=lambda x: x[2])[0]}
    summary, cases, blocks, runs = {}, [], [], {}
    max_gap = 0
    for name, design in designs.items():
        scores = []
        for case in holdout:
            if (design, case) not in runs:
                runs[design, case] = integrate(design, case)
            actual = runs[design, case]
            predicted = harmonic(design, case)
            # Normalize each component to an engineering reference magnitude.
            gap = max(abs(a - b) / scale for lhs, rhs in zip(actual, predicted)
                      for a, b, scale in zip(lhs, rhs, (2, 0.01, 1000)))
            max_gap = max(max_gap, gap)
            score, rows = evaluate(case, actual, tyre["nominal"], alternate=True)
            cases.append({"arm": name, "case": case, "score": score, "gap": gap})
            if score is not None:
                scores.append(score)
                if name == "robust":
                    blocks.append({"case": case, "samples": rows})
        summary[name + "_spring_N_m"], summary[name + "_damping_Ns_m"] = design
        summary[name + "_failures"] = len(holdout) - len(scores)
        summary[name + "_worst_feasible"] = round(max(scores), 6) if scores else None
    require(max_gap < 0.0001, "frequency/time solver disagreement")
    return {"summary": summary, "cases": cases,
            "checks": {"time_domain_runs": len(runs), "max_scaled_error": max_gap,
                       "feasible_of_16": len(candidates), "training_scores": candidates},
            "exchange": {"producer": "ME-02@1.0", "design": designs["robust"],
                         "case_columns": ["sprung_kg", "tyre_N_m", "road_Hz", "amplitude_m"],
                         "sample_columns": ["normal_N", "grip_at_0.10_N", "dynamic_suspension_N"],
                         "notes": "48 equally spaced phases per cycle, at rest equilibrium plus cosine road",
                         "blocks": blocks}}



if __name__ == "__main__":
    main()
