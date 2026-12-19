"""Replay the published Split Check fixtures in isolated Chromium sessions."""
import argparse
import contextlib
import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "rebuild-product" / "scripts"
EXAMPLES = ROOT / "examples"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextlib.contextmanager
def fixtures():
    pages = {k: (EXAMPLES / (k + ".html")).read_bytes()
             for k in ("reference", "rebuilt", "improved")}
    # A near-identical screen with a deliberately wrong total.
    formula = b" : subtotal;"
    require(pages["rebuilt"].count(formula) == 1, "Update the one-cent fixture")
    pages["wrong"] = pages["rebuilt"].replace(formula, b" : subtotal + 1;")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            content = pages.get(self.path[1:])
            if not content:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as host:
        thread = threading.Thread(target=host.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{host.server_port}/"
        finally:
            host.shutdown()
            thread.join()


def run(script, *args, code=0):
    command = [sys.executable, str(SCRIPTS / script), *map(str, args)]
    result = subprocess.run(command, timeout=240)
    require(result.returncode == code, f"{script} returned {result.returncode}, expected {code}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def benchmark(out):
    out.mkdir(parents=True, exist_ok=False)
    summary = []
    with fixtures() as url:
        for plan, count in [("path", 38), ("extra", 33)]:
            for page in ("reference", "rebuilt"):
                run("probe.py", url + page, EXAMPLES / (plan + ".json"), out / (plan + "-" + page))
            report = out / plan
            run("compare.py", out / (plan + "-reference"), out / (plan + "-rebuilt"), report)
            metrics = read(report / "metrics.json")
            require(metrics["checks"] == metrics["passed"] == count, "Unexpected assertion count")
            require(not metrics["warnings"], "Review browser or request warnings")
            summary.extend(metrics["cases"])
        require(len(summary) == 37, "Unexpected number of states")

        for page in ("reference", "rebuilt"):
            widths = out / (page + "-widths.json")
            run("sweep.py", url + page, "article", "aside", widths)
            require(read(widths)["changes"] == [[760, "above", 761, "left"]], "Breakpoint drift")

        plan = read(EXAMPLES / "path.json")
        plan["steps"] = plan["steps"][:1]
        plan["views"] = [[1280, 840]]
        fault = out / "fault.json"
        fault.write_text(json.dumps(plan), encoding="utf-8")
        print("Expect two wrong amounts in the next comparison.", flush=True)
        run("probe.py", url + "reference", fault, out / "correct")
        run("probe.py", url + "wrong", fault, out / "wrong", code=1)
        run("compare.py", out / "correct", out / "wrong", out / "one-cent", code=1)
        bad = read(out / "one-cent" / "metrics.json")["cases"][0]
        require(not bad["issues"] and len(bad["checks"]) == 3 and
                [c[0].split()[0] for c in bad["checks"] if c[1]] == ["total", "share"],
                "The faulty calculation must fail on both numbers alone")

        for page in ("reference", "improved"):
            dest = out / ("paste-" + page)
            run("probe.py", url + page, EXAMPLES / "paste.json", dest,
                code=1 if page == "reference" else 0)
            rows = read(dest / "run.json")["cases"]
            require(all(not r.get("error") and not r["errors"] for r in rows), "Page failed")
            failures = [sum(bool(c["error"]) for c in r["checks"]) for r in rows]
            require(failures == ([2, 0] if page == "reference" else [0, 0]), "Currency regression")
    result = dict(states=len(summary), checks=sum(len(c["checks"]) for c in summary),
                  matched_aria=sum(c["ariaSame"] for c in summary),
                  largest_changed_percent=max(c["changed"] for c in summary),
                  one_cent_changed_percent=bad["changed"], one_cent_detected=True)
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Benchmark passed", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", type=Path, default=Path("out/benchmark"))
    benchmark(parser.parse_args().out)
