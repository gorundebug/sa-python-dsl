"""Copy the runtime contract examples from the published example projects.

The examples are verbatim excerpts of handlers which those projects build and
test, so nothing here has to be compiled again. Run without --check after an SDK
release, and first re-read the behavior in runtime_contracts.py against the new
SDK: the version is written there by hand, on purpose.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

DSL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DSL / "src"))
TARGET = DSL / "src/sa_dsl/runtime_examples.generated.json"

REPOSITORIES = {
    "go": "goexample", "python": "pyexample", "typescript": "tsexample",
    "rust": "rustexample", "cpp-userver": "cppexample", "cpp-coro": "cppcoroexample",
}

# Each excerpt is (first line contains, last line equals). A last line starting
# with "<" ends the excerpt before the line that starts with the rest of it.
_CPP = {
    "multi-join": ("analyticsservice/internal/functions/multijoinanalytics/multi_join_analytics_events.hpp",
                   [("struct MultiJoinAnalyticsEvents final", "};")]),
    "join": ("analyticsservice/internal/functions/joinanalytics/join_order_payment_analytics.hpp",
             [("struct JoinOrderPaymentAnalytics final", "};")]),
    "delay": ("orderservice/internal/functions/order/soft_deadline.hpp",
              [("  std::chrono::steady_clock::duration operator()(", "  }"), ("  // Drops the order:", "<  void observe(")]),
    "http-endpoint": ("orderservice/internal/functions/endpoint/process_order_source.hpp", [
        ("beginRequest(", "    try {"),
        ("      const auto deadline = ", "  }"),
        ("consumeMessage(", "<          auto status = value.status"),
        ("          data.response", "  }"),
        ("getMessageId(", "  }"),
        ("endRequest(", "  }"),
    ]),
    "grpc-endpoint": ("inventoryservice/internal/functions/endpoint/process_order_item_source.hpp",
                      [("beginRequest(", "<};")]),
}

EXAMPLES: dict[str, dict[str, tuple[str, list[tuple[str, str]]]]] = {
    "go": {
        "multi-join": ("analyticsservice/internal/functions/multijoinanalytics/multijoinanalyticsevents.go",
                       [("func (f *MultiJoinAnalyticsEvents) MultiJoin(", "}")]),
        "join": ("analyticsservice/internal/functions/joinanalytics/joinorderpaymentanalytics.go",
                 [("func (f *JoinOrderPaymentAnalytics) Join(", "}")]),
        "delay": ("orderservice/internal/functions/order/softdeadline.go",
                  [("func (f *SoftDeadline) Duration(", "}"), ("func (f *SoftDeadline) DelayError(", "}")]),
        "http-endpoint": ("orderservice/internal/functions/endpoint/processordersource.go", [
            ("func (ep *ProcessOrderSource) BeginRequest(", "\t}"),
            ("\tctx, cancel := context.WithTimeout(", "}"),
            ("func (ep *ProcessOrderSource) ConsumeMessage(", "\t}"),
            ("\tvar mu sync.Mutex", "<\t\tstatus := state.Status"),
            ("\t\tdata.Writer.Header().Set(", "}"),
            ("func (ep *ProcessOrderSource) GetMessageID(", "}"),
            ("func (ep *ProcessOrderSource) EndRequest(", "}"),
        ]),
        "grpc-endpoint": ("inventoryservice/internal/functions/endpoint/processorderitemsource.go",
                          [("func (ep *ProcessOrderItemSource) BeginRequest(",
                            "<// ProcessOrderItemSourceDependencies")]),
    },
    "python": {
        "multi-join": ("analyticsservice/src/analytics_service/internal/functions/multijoinanalytics/multi_join_analytics_events.py",
                       [("class MultiJoinAnalyticsEvents:", "<class MultiJoinAnalyticsEventsDependencies")]),
        "join": ("analyticsservice/src/analytics_service/internal/functions/joinanalytics/join_order_payment_analytics.py",
                 [("class JoinOrderPaymentAnalytics:", "<class JoinOrderPaymentAnalyticsDependencies")]),
        "delay": ("orderservice/src/order_service/internal/functions/order/soft_deadline.py",
                  [("    async def duration(", "<class SoftDeadlineDependencies")]),
        "http-endpoint": ("orderservice/src/order_service/internal/functions/endpoint/process_order_source.py", [
            ("    async def begin_request(", "<        order_id = "),
            ("        def on_result(", "<            status = value.status"),
            ("            data.set_response(web.json_response(response))", "<_MISSING = object()"),
        ]),
        "grpc-endpoint": ("inventoryservice/src/inventory_service/internal/functions/endpoint/process_order_item_source.py",
                          [("    async def begin_request(", "<class ProcessOrderItemSourceDependencies")]),
    },
    "typescript": {
        "multi-join": ("analyticsservice/src/internal/functions/multijoinanalytics/multi-join-analytics-events.ts",
                       [("export class MultiJoinAnalyticsEvents ", "}")]),
        "join": ("analyticsservice/src/internal/functions/joinanalytics/join-order-payment-analytics.ts",
                 [("export class JoinOrderPaymentAnalytics ", "}")]),
        "delay": ("orderservice/src/internal/functions/order/soft-deadline.ts",
                  [("export class SoftDeadline ", "}")]),
        "http-endpoint": ("orderservice/src/internal/functions/endpoint/process-order-source.ts", [
            ("  public async beginRequest(", "      }"),
            ("      return { context: context.bounded(", "  }"),
            ("  public async consumeMessage(", "<    const items: OrderItem[]"),
            ("    const itemResults: OrderItemResult[] = [];", "<        let status = orderState.status"),
            ("      writeJsonResponse(handlerData.response", "<}"),
        ]),
        "grpc-endpoint": ("inventoryservice/src/internal/functions/endpoint/process-order-item-source.ts",
                          [("export class ProcessOrderItemSource ", "}")]),
    },
    "rust": {
        "multi-join": ("analyticsservice/src/internal/functions/multijoinanalytics/multi_join_analytics_events.rs",
                       [("impl MultiJoinFunction<", "}")]),
        "join": ("analyticsservice/src/internal/functions/joinanalytics/join_order_payment_analytics.rs",
                 [("impl JoinFunction<", "}")]),
        "delay": ("orderservice/src/internal/functions/order/soft_deadline.rs",
                  [("impl DelayFunction<Order> for SoftDeadline", "}")]),
        "http-endpoint": ("orderservice/src/internal/functions/endpoint/process_order_source.rs", [
            ("    fn bad_request(", "    }"),
            ("    async fn begin_request(", "        }"),
            ("        let expected_items = order.items.len();", "    }"),
            ("    async fn consume_message(", "<                        let status = "),
            ("                        match serde_json::to_vec(&response)", "<}"),
        ]),
        "grpc-endpoint": ("inventoryservice/src/internal/functions/endpoint/process_order_item_source.rs",
                          [("    async fn begin_request(", "<}")]),
    },
    "cpp-userver": _CPP,
    "cpp-coro": _CPP,
}


def excerpt(text: str, segments: list[tuple[str, str]], comment: str) -> str:
    """Return the named line ranges, marking what was left out between them."""
    lines = text.splitlines()
    result: list[str] = []
    position = 0
    for start, end in segments:
        first = next((i for i in range(position, len(lines)) if start in lines[i]), None)
        if first is None:
            raise ValueError(f"no line contains {start!r}")
        if end.startswith("<"):
            last = next((i for i in range(first + 1, len(lines)) if lines[i].startswith(end[1:])), None)
        else:
            last = next((i + 1 for i in range(first, len(lines)) if lines[i] == end), None)
        if last is None:
            raise ValueError(f"no line ends the excerpt with {end!r}")
        if result and any(line.strip() for line in lines[position:first]):
            indent = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
            result.append(f"{indent}{comment} ...")
        elif result:
            result.append("")
        result.extend(lines[first:last])
        position = last
    return textwrap.dedent("\n".join(line.rstrip() for line in result)).strip("\n")


def build(root: Path, version: str) -> dict:
    languages: dict[str, dict] = {}
    for language, kinds in EXAMPLES.items():
        repository = REPOSITORIES[language]
        entries = languages.setdefault(language, {})
        for kind, (path, segments) in kinds.items():
            text = subprocess.run(
                ["git", "-C", str(root / repository), "show", f"{version}:{path}"],
                check=True, capture_output=True, text=True).stdout
            try:
                code = excerpt(text, segments, "#" if language == "python" else "//")
            except ValueError as error:
                raise SystemExit(f"{repository}/{path}: {error}") from error
            entries[kind] = {
                "source": f"https://github.com/gorundebug/{repository}/blob/{version}/{path}", "code": code}
    return {"version": version, "languages": languages}


def newest_version(repository: Path) -> str:
    tags = subprocess.run(["git", "-C", str(repository), "tag", "--list", "v*", "--sort=-v:refname"],
                          check=True, capture_output=True, text=True).stdout.split()
    if not tags:
        raise SystemExit(f"{repository}: no version tags")
    return tags[0]


def main() -> None:
    from sa_dsl.runtime_contracts import CONTRACT_VERSION

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=DSL.parent, help="directory with the example repositories")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    from sync_canonical_examples import PROPERTIES_TESTS, sync
    required_repositories = [*REPOSITORIES.values(), *(repo for repo, _ in PROPERTIES_TESTS.values())]
    missing = [name for name in required_repositories if not (args.root / name / ".git").exists()]
    if missing and args.check:
        print(f"Skipped: example repositories are unavailable: {', '.join(missing)}")
        return
    if missing:
        raise SystemExit(f"Example repositories are missing: {', '.join(missing)}")
    for name in REPOSITORIES.values():
        newest = newest_version(args.root / name)
        if newest != CONTRACT_VERSION:
            raise SystemExit(
                f"{name} is at {newest}, the runtime contracts describe {CONTRACT_VERSION}. Review "
                "src/sa_dsl/runtime_contracts.py against the new SDK in all six languages, update "
                "CONTRACT_VERSION and run this script again.")
    content = json.dumps(build(args.root, CONTRACT_VERSION), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Stale runtime examples: {TARGET}")
    else:
        TARGET.write_text(content, encoding="utf-8")
    sync(args.root, CONTRACT_VERSION, REPOSITORIES, args.check)
    from example_coverage import sync_matrix
    sync_matrix(args.check)


if __name__ == "__main__":
    main()
