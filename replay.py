"""Audit six CI test prioritizers under two history policies using exact fractions."""
import argparse
import csv
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METHODS = ("Rand", "Last", "Rate2", "Rate4", "Decay4", "Streak4")
BUDGETS = (25, 50, 75)
POLICIES = ("stored", "frozen")


def scores(history):
    """Input is newest first. The x prefix protects leading zeros in CSV."""
    if not history.startswith("x") or len(history) > 5 or set(history[1:]) - set("01"):
        raise ValueError(f"Invalid history {history!r}")
    bits = history[1:]
    if not bits:
        return (0,) + (Fraction(1, 2),) * 5
    recent = bits[:2]
    return (
        0,
        int(bits[0]),
        Fraction(recent.count("1"), len(recent)),
        Fraction(bits.count("1"), len(bits)),
        Fraction(int(bits, 2), 2 ** len(bits) - 1),
        len(bits) - len(bits.lstrip("1")),
    )


def expected_hits(groups, budget):
    """Weight a tie at the cutoff by the share of its rows we can run."""
    buckets = defaultdict(lambda: [0, 0])
    for score, size, failures in groups:
        buckets[score][0] += size
        buckets[score][1] += failures
    hits = Fraction()
    for score in sorted(buckets, reverse=True):
        size, failures = buckets[score]
        selected = min(budget, size)
        hits += Fraction(selected * failures, size)
        budget -= selected
        if not budget:
            break
    return hits


def read_csv(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def replay():
    cycles = defaultdict(list)
    rows = defaultdict(int)
    failures = defaultdict(int)
    for row in read_csv("counts.csv"):
        project, cycle = row["project"], int(row["cycle"])
        n, y = int(row["n"]), int(row["failures"])
        if n < 1 or not 0 <= y <= n or cycle < 1:
            raise ValueError(row)
        rows[project] += n
        failures[project] += y
        histories = tuple(scores(row[p]) for p in POLICIES)
        cycles[project, cycle].append((histories, n, y))
    metadata = json.loads((ROOT / "inputs.json").read_text(encoding="utf-8"))
    if rows != {p: spec["rows"] for p, spec in metadata.items()}:
        raise ValueError("Grouped counts do not match the source manifest")

    totals = defaultdict(Fraction)
    for (project, _), groups in cycles.items():
        size = sum(n for _, n, _ in groups)
        for i, policy in enumerate(POLICIES):
            for j, method in enumerate(METHODS):
                buckets = [(h[i][j], n, y) for h, n, y in groups]
                for pct in BUDGETS:
                    key = project, pct, policy, method
                    totals[key] += expected_hits(buckets, size * pct // 100)
    result = {}
    for key, value in totals.items():
        project, pct, policy, method = key
        rank = 1 + sum(totals[project, pct, policy, m] > value for m in METHODS)
        result[key] = rank, value * 100 / failures[project]
    return result


def verify(result):
    remaining = result.copy()
    for row in read_csv("expected.csv"):
        for policy, column in zip(POLICIES, ("stored", "fixed")):
            key = row["project"], int(row["budget"]), policy, row["method"]
            rank, pct = remaining.pop(key)
            delta = abs(pct - Fraction(row[column + "_pct"]))
            if rank != int(row[column + "_rank"]) or delta > Fraction(1, 10**8):
                raise ValueError(f"Mismatch at {key}: {rank}, {float(pct)}")
    if remaining or len(result) != 288:
        raise ValueError("Incomplete coverage of projects, policies or budgets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, default=50, choices=BUDGETS)
    args = parser.parse_args()
    result = replay()
    verify(result)
    print(f"Verified {len(result)} scores and ranks. Showing {args.budget}% budget.")
    for project in sorted({key[0] for key in result}):
        print(f"\n{project:<15} {'stored':>13} {'frozen':>13}")
        for method in METHODS:
            values = [result[project, args.budget, p, method] for p in POLICIES]
            print(f"{method:<15}" + "".join(f"  {float(pct):6.2f}%  #{rank}" for rank, pct in values))


if __name__ == "__main__":
    main()
