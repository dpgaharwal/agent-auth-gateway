"""Run the attack-scenario suite and emit a JSON conformance report.
Run: python3 conformance.py  (writes conformance-report.json)"""
import json
import subprocess
import sys
import time

result = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
    capture_output=True, text=True)
output = result.stderr + result.stdout
passed = output.count(" ... ok")
report = {
    "generated_at_unix": int(time.time()),
    "suite": "agent-auth-gateway conformance v1",
    "scenarios_passed": passed,
    "exit_code": result.returncode,
    "raw_output_tail": output.strip().splitlines()[-5:],
}
with open("conformance-report.json", "w") as f:
    json.dump(report, f, indent=2)
print(output)
print(f"Report written: conformance-report.json ({passed} scenarios passed)")
sys.exit(result.returncode)
