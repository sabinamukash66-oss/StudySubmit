"""Run the prescribed Locust scenarios against a dedicated loopback server."""
import argparse
import csv
import os
from pathlib import Path
import subprocess  # nosec B404 - fixed local tools
import sys
import time

import psutil

from scripts.seed import seed

ROOT = Path("reports/lab8/load")
SCENARIOS = [(5, 60), (20, 120), (50, 180), (100, 180)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, choices=[5, 20, 50, 100])
    parser.add_argument("--result-dir", type=Path, default=ROOT)
    parser.add_argument("--port", type=int, default=8018)
    args = parser.parse_args()
    results = args.result_dir
    results.mkdir(parents=True, exist_ok=True)
    host = f"http://127.0.0.1:{args.port}"
    path = f"data/load-{args.port}.sqlite"
    seed(path)
    server_log = (results / "uvicorn.log").open("w")
    api = subprocess.Popen(  # nosec B603 - fixed local arguments
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port), "--no-access-log"],
        stdout=server_log, stderr=subprocess.STDOUT,
        env={**os.environ, "STUDYSUBMIT_DB": path},
    )
    try:
        from urllib.request import urlopen
        for _ in range(60):
            if api.poll() is not None:
                raise RuntimeError("Dedicated server exited")
            try:
                with urlopen(host + "/health", timeout=1) as response:  # nosec B310 - fixed loopback
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Dedicated server failed health check")
        process = psutil.Process(api.pid)
        for users, duration in SCENARIOS:
            if args.users is not None and args.users != users:
                continue
            prefix = results / str(users)
            with prefix.with_suffix(".log").open("w") as log, prefix.with_suffix(".resources.csv").open("w") as resource:
                writer = csv.writer(resource)
                writer.writerow(["seconds", "cpu_percent", "rss_mib"])
                process.cpu_percent()
                start = time.monotonic()
                runner = subprocess.Popen(  # nosec B603 - fixed local arguments
                    [sys.executable, "-m", "locust", "-f", "load_tests/locustfile.py", "--headless", "-H",
                     host, "-u", str(users), "-r", "10", "-t", f"{duration}s",
                     "--stop-timeout", "10", "--csv", str(prefix), "--html", str(prefix.with_suffix(".html"))],
                    stdout=log, stderr=subprocess.STDOUT,
                )
                try:
                    while runner.poll() is None:
                        time.sleep(1)
                        writer.writerow([round(time.monotonic() - start, 2), process.cpu_percent(),
                                         round(process.memory_info().rss / 1048576, 2)])
                        resource.flush()
                finally:
                    if runner.poll() is None:
                        runner.terminate()
                        runner.wait()
                print(f"{users} users: Locust exit {runner.returncode}", flush=True)
    finally:
        api.terminate()
        api.wait()
        server_log.close()


if __name__ == "__main__":
    main()
