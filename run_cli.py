from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

from can_guard.adapters import load_can_csv
from can_guard.audit import HashChainAuditLog
from can_guard.pipeline import train_from_canonical_frame, train_synthetic_project
from can_guard.response import SafetyResponseEngine


def _print_metrics(bundle: dict[str, object]) -> None:
    metrics = bundle["metrics"]
    detector = bundle["detector"]
    print("\nEvaluation on a separate, unseen synthetic stream")
    print("-" * 62)
    print(f"Samples             : {metrics['samples']}")
    print(f"Accuracy            : {metrics['accuracy'] * 100:.2f}%")
    print(f"Macro F1            : {metrics['macro_f1'] * 100:.2f}%")
    print(f"False-positive rate : {metrics['false_positive_rate'] * 100:.2f}%")
    print(f"Unknown-attack recall: {metrics['unknown_recall'] * 100:.2f}%")
    print(f"Batch latency/msg   : {metrics['mean_batch_latency_ms']:.4f} ms")
    print(f"Approx. model size  : {detector.approximate_size_kb():.1f} KB")
    print("\nPer-class F1")
    report = metrics["classification_report"]
    for label in metrics["labels"]:
        values = report.get(label, {})
        print(
            f"  {label:<10} precision={values.get('precision', 0):.3f} "
            f"recall={values.get('recall', 0):.3f} f1={values.get('f1-score', 0):.3f}"
        )
    print("\nArtifacts")
    for name, path in bundle["paths"].items():
        print(f"  {name:<18}: {Path(path).resolve()}")


def _simulate(bundle: dict[str, object], *, messages: int, delay: float, output_dir: Path) -> None:
    detector = bundle["detector"]
    x_test = bundle["x_test"]
    y_test = bundle["y_test"]
    raw = bundle["test_raw"]
    engine = SafetyResponseEngine()
    audit = HashChainAuditLog(output_dir / "audit_log.jsonl")
    limit = min(messages, len(x_test))
    alerts = 0

    print("\nLive stream simulation (no commands are sent to a real vehicle)")
    print("-" * 90)
    for position in range(limit):
        result = detector.predict_one(x_test.iloc[position])
        decision = engine.decide(result)
        truth = str(y_test.iloc[position])
        can_id = int(raw.iloc[position]["can_id"])
        if result.prediction != "NORMAL":
            alerts += 1
            audit.append(
                {
                    "message_index": position,
                    "can_id": f"0x{can_id:03X}",
                    "truth": truth,
                    "detection": result.to_dict(),
                    "response": decision.__dict__,
                }
            )
        if result.prediction != "NORMAL" or position % 25 == 0:
            reasons = "; ".join(result.reasons[:2]) if result.reasons else "-"
            print(
                f"{position:04d} ID=0x{can_id:03X} truth={truth:<9} "
                f"pred={result.prediction:<9} severity={result.severity:.2f} "
                f"state={decision.state:<19} action={decision.action}"
            )
            if result.prediction != "NORMAL":
                print(f"     why: {reasons}")
        if delay > 0:
            time.sleep(delay)

    valid, entries, detail = HashChainAuditLog.verify(output_dir / "audit_log.jsonl")
    print(f"\nSimulation complete: {limit} messages, {alerts} alerts.")
    print(f"Audit verification: {'PASS' if valid else 'FAIL'} ({entries} entries; {detail})")


def _train_synthetic(args: argparse.Namespace) -> dict[str, object]:
    print("Training hybrid detector on the lightweight synthetic testbed...")
    bundle = train_synthetic_project(args.output, seed=args.seed)
    _print_metrics(bundle)
    return bundle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CAN-Guard Advanced: hybrid CAN intrusion detection and safe-response simulation."
    )
    parser.add_argument("--output", type=Path, default=Path("artifacts"))
    parser.add_argument("--seed", type=int, default=42)
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("evaluate", help="Train and evaluate the synthetic research testbed.")

    demo = subparsers.add_parser("demo", help="Train, evaluate, then run the live simulation.")
    demo.add_argument("--messages", type=int, default=500)
    demo.add_argument("--delay", type=float, default=0.02)

    real = subparsers.add_parser("real-csv", help="Train/evaluate a supported real CAN CSV.")
    real.add_argument("--csv", type=Path, required=True)

    verify = subparsers.add_parser("verify-audit", help="Verify a hash-chained JSONL audit log.")
    verify.add_argument("--file", type=Path, default=Path("artifacts/audit_log.jsonl"))
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    command = args.command or "demo"

    try:
        if command == "verify-audit":
            valid, entries, detail = HashChainAuditLog.verify(args.file)
            print(json.dumps({"valid": valid, "entries": entries, "detail": detail}, indent=2))
            return 0 if valid else 1

        if command == "real-csv":
            print(f"Loading {args.csv}...")
            raw = load_can_csv(args.csv)
            bundle = train_from_canonical_frame(raw, args.output, seed=args.seed)
            _print_metrics(bundle)
            return 0

        bundle = _train_synthetic(args)
        if command == "demo":
            _simulate(
                bundle,
                messages=max(args.messages, 1),
                delay=max(args.delay, 0.0),
                output_dir=args.output,
            )
        return 0
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

