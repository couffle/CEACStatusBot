"""Watch GitHub Actions metadata, not the CEAC site.

Requires GitHub CLI (gh) installed and authenticated with access to the repo.
Run: python watch_actions.py
Stop: Ctrl+C
"""
import argparse
import datetime
import json
import shutil
import subprocess
import time

REPOSITORY = "couffle/CEACStatusBot"


def latest_run():
    process = subprocess.run(
        ["gh", "api", f"repos/{REPOSITORY}/actions/runs?per_page=1"],
        capture_output=True, text=True, timeout=15, check=True,
    )
    runs = json.loads(process.stdout)["workflow_runs"]
    if not runs:
        return None
    run = runs[0]
    return (
        run["id"], run.get("run_attempt", 1), run["status"],
        run.get("conclusion"), run["html_url"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=int, default=20)
    args = parser.parse_args()
    if args.interval < 20:
        parser.error("interval must be at least 20 seconds")
    if not shutil.which("gh"):
        parser.error("Install GitHub CLI (gh) and run gh auth login first.")
    try:
        subprocess.run(["gh", "auth", "status"], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=15, check=True)
    except (subprocess.SubprocessError, OSError):
        parser.error("Run gh auth login first.")
    print(f"Watching {REPOSITORY} every {args.interval}s (GitHub only). Ctrl+C to stop.", flush=True)
    previous = object()
    failures = 0
    try:
        while True:
            delay = args.interval
            try:
                current = latest_run()
                if current != previous or failures:
                    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    if current is None:
                        print(f"[{now}] No workflow runs found.", flush=True)
                    else:
                        run_id, attempt, status, conclusion, url = current
                        print(f"[{now}] Run {run_id}, attempt {attempt}: {status}"
                              f" / {conclusion or '-'}\n{url}", flush=True)
                    previous = current
                failures = 0
            except (subprocess.SubprocessError, OSError, ValueError, KeyError):
                failures += 1
                delay = max(args.interval, min(300, 60 * failures))
                if failures == 1:
                    print("GitHub query failed; backing off. Check gh authentication/network.",
                          flush=True)
            time.sleep(delay)
    except KeyboardInterrupt:
        print("\nWatcher stopped.", flush=True)


if __name__ == "__main__":
    main()
