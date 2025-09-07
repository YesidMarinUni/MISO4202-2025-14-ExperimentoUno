import argparse
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Tuple, Dict
import requests
def build_payload(exact_body: bool, base_id: int) -> dict:
    license_number = random.randint(1, 999)
    if exact_body:
        items = [
            {"id": 1, "licenceNumber": license_number},
        ]
    else:
        items = [
            {"id": base_id + 1, "licenceNumber": license_number},
        ]
    return {"items": items}
def send_order(url: str, payload: dict, timeout: float) -> Tuple[int, str]:
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        return resp.status_code, resp.text
    except Exception as e:
        return 0, str(e)
def main() -> None:
    parser = argparse.ArgumentParser(description="Send N orders to a given /order endpoint")
    parser.add_argument("--url", default="http://127.0.0.1:5000/order", help="Target endpoint URL")
    parser.add_argument("--count", type=int, default=1000, help="Number of requests to send")
    parser.add_argument("--concurrency", type=int, default=50, help="Max concurrent requests")
    parser.add_argument("--timeout", type=float, default=10.0, help="Request timeout (seconds)")
    parser.add_argument(
        "--exact-body",
        action="store_true",
        help="Send exactly the provided body (ids 1,2,3) in every request",
    )
    parser.add_argument("--verbose", action="store_true", help="Print failure details")
    parser.add_argument("--max-verbose", type=int, default=10, help="Max failures to print verbosely")
    args = parser.parse_args()
    
    print(f"Starting script with URL: {args.url}, Count: {args.count}, Concurrency: {args.concurrency}")
    print(f"Timeout: {args.timeout}, Verbose: {args.verbose}")
    print("Script starting...")
    total = args.count
    start_time = time.time()
    successes = 0
    failures = 0
    failure_buckets: Dict[str, int] = {}
    printed_failures = 0
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = []
        for i in range(total):
            base_id = 0 if args.exact_body else i
            payload = build_payload(args.exact_body, base_id)
            futures.append(executor.submit(send_order, args.url, payload, args.timeout))
        for idx, fut in enumerate(as_completed(futures), 1):
            status_code, text = fut.result()
            if 200 <= status_code < 300:
                successes += 1
            else:
                failures += 1
                # Bucketize failures for a concise summary
                if status_code == 0:
                    reason = (text or "Exception")
                    key = f"EXC: {reason.splitlines()[0][:120]}"
                else:
                    preview = (text or "").strip().replace("\r", " ").replace("\n", " ")
                    if len(preview) > 120:
                        preview = preview[:120] + "..."
                    key = f"HTTP {status_code}: {preview}"
                failure_buckets[key] = failure_buckets.get(key, 0) + 1
                # Optionally print details of first N failures
                if args.verbose and printed_failures < args.max_verbose:
                    snippet = (text or "")
                    if len(snippet) > 200:
                        snippet = snippet[:200] + "..."
                    print(f"[FAIL] #{idx} status={status_code} body={snippet!r}")
                    printed_failures += 1
            if idx % 50 == 0 or idx == total:
                print(f"{idx}/{total} done | successes={successes} failures={failures}")
    elapsed = time.time() - start_time
    print(
        f"Completed {total} requests in {elapsed:.2f}s | successes={successes} failures={failures}"
    )
    if failures:
        print("Failure breakdown (top first):")
        for key, count in sorted(failure_buckets.items(), key=lambda kv: kv[1], reverse=True):
            print(f"- {count}x {key}")
if __name__ == "__main__":
    main()