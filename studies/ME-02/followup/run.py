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


def independent_score(case, history, model, law):
    mass, stiffness, frequency, amplitude = case
    mu, slope, exponent = model
    static = 9.81 * (mass + 42)
    if any(abs(travel) > 0.06 or force <= -static for _, travel, force in history):
        return None
    square_acc, square_delta, missing = [], [], []
    for acceleration, travel, delta in history:
        load = static + delta
        limit = mu * load * (3500 / load)**exponent
        x = slope * load / (10 * limit)
        if law == "rational":
            ratio = x / math.hypot(1, x)
        elif law == "tanh":
            rate = math.exp(-2*x)
            ratio = (1 - rate) / (1 + rate)
        else:
            require(law == "atan", "unknown saturation law")
            ratio = math.atan(x * math.pi / 2) / (math.pi / 2)
        square_acc.append(acceleration**2 / 4)
        square_delta.append((delta / static)**2)
        missing.append(max(0, 0.65 * static - round(limit * ratio, 4)))
    return (math.sqrt(math.fsum(square_acc) / len(history))
            + math.sqrt(math.fsum(square_delta) / len(history))
            + 6 * math.fsum(missing) / static / len(history))


def experiment():
    import runpy
    spec = json.loads((ROOT / "protocol.json").read_bytes())
    for name, value in spec["baseline_sha256"].items():
        require(digest(ROOT.parent / name) == value, "predecessor changed")
    old = runpy.run_path(str(ROOT.parent / "run.py"))
    source = json.loads((ROOT.parent / "ME-01.json").read_bytes())
    first = json.loads((ROOT.parent / "result.json").read_bytes())
    grid = [tuple(row[0]) for row in first["checks"]["training_scores"]]
    require(len(grid) == 16, "incomplete design grid")
    added = [tuple(row) for row in spec["added_road_Hz_m"]]
    arms = {"benchmark": (20000, 1600)}
    scores = {}
    for coverage, roads in (("sparse", old["TRAIN"]), ("dense", old["TRAIN"] + added)):
        for tyre, models in (("nominal", [source["nominal"]]), ("ensemble", source["models"])):
            name = coverage + "_" + tyre
            feasible = []
            for setup in grid:
                values = []
                for road, amplitude in roads:
                    for m in (280, 340):
                        for k in (180000, 220000):
                            case = m, k, road, amplitude
                            history = old["harmonic"](setup, case)
                            values.extend(old["evaluate"](case, history, model)[0] for model in models)
                if None not in values:
                    feasible.append((max(values), setup))
            require(bool(feasible), "no valid setups")
            scores[name] = feasible
            arms[name] = min(feasible)[1]
    require(list(arms["sparse_ensemble"]) == first["exchange"]["design"], "first choice changed")
    model = spec["holdout_mu_slope_exponent"]
    test = [(m, k, f, a) for m in spec["holdout_masses_kg"] for k in spec["holdout_tyre_N_m"]
            for f, a in spec["holdout_road_Hz_m"]]
    require(not {row[2] for row in test}.intersection(
        row[0] for row in old["TRAIN"] + old["HOLD"] + added), "frequency overlap")
    checks = {"training": scores, "scaled_motion_gap": 0, "score_gap": 0}
    summaries, cases, cache = {}, [], {}
    for name, setup in arms.items():
        worst = {}
        failures = 0
        for case in test:
            if (setup, case) not in cache:
                cache[setup, case] = old["integrate"](setup, case)
            numeric = cache[setup, case]
            analytic = old["harmonic"](setup, case)
            gap = max(abs(x - y) / scale for lhs, rhs in zip(numeric, analytic)
                      for x, y, scale in zip(lhs, rhs, (2, 0.01, 1000)))
            checks["scaled_motion_gap"] = max(checks["scaled_motion_gap"], gap)
            for law in spec["holdout_laws"]:
                score = independent_score(case, numeric, model, law)
                if law != "rational":
                    prior = old["evaluate"](case, numeric, model, law == "atan")[0]
                    require((score is None) == (prior is None), "feasibility disagreement")
                    if score is not None:
                        checks["score_gap"] = max(checks["score_gap"], abs(score - prior))
                cases.append({"arm": name, "case": case, "law": law, "score": score})
                if score is None:
                    failures += 1
                else:
                    worst[law] = max(score, worst.get(law, 0))
        summaries[name] = {"design": setup, "failures": failures,
                           "worst_by_law": {k: round(v, 6) for k, v in worst.items()},
                           "worst_feasible": round(max(worst.values()), 6)}
    require(checks["scaled_motion_gap"] < 0.0001 and checks["score_gap"] < 1e-10,
            "reimplementation disagreement")
    checks["time_domain_runs"] = len(cache)
    return {"summary": summaries, "cases": cases, "checks": checks}



if __name__ == "__main__":
    main()
