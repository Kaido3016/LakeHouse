"""Generate a deterministic shifted batch and run the workshop PSI drift gate."""

from __future__ import annotations

import argparse
from pathlib import Path

from mlops_workshop.data import inject_drift, prepare_dataset
from mlops_workshop.drift import compute_drift_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="breast_cancer", choices=["breast_cancer", "synthetic"])
    parser.add_argument("--shift", type=float, default=1.0)
    parser.add_argument("--fraction", type=float, default=0.35)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    split = prepare_dataset(source=args.source)
    current = inject_drift(
        split.x_test, split.feature_names, shift=args.shift, fraction=args.fraction
    )
    report = compute_drift_report(split.x_train, current, split.feature_names)
    frame = report.to_frame().sort_values("psi", ascending=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(args.output, index=False)
    print(frame.head(10).to_string(index=False))
    if report.any_critical:
        raise SystemExit("Critical drift detected; investigate before promotion.")


if __name__ == "__main__":
    main()
