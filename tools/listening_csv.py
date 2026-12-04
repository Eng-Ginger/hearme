"""Download every anonymous listening-test result as CSV (one row per trial) to docs/listening/results.csv.
Run: python tools/listening_csv.py [base_url]   (default https://hearme-lab.vercel.app)"""
import sys, urllib.request, pathlib
base = (sys.argv[1] if len(sys.argv) > 1 else "https://hearme-lab.vercel.app").rstrip("/")
req = urllib.request.Request(base + "/api/listen?format=csv", headers={"User-Agent": "hearme-listening-csv"})
data = urllib.request.urlopen(req, timeout=60).read()
out = pathlib.Path(__file__).resolve().parents[1] / "docs" / "listening" / "results.csv"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(data)
rows = max(0, data.count(b"\n") - 1)
print(f"{out}: {rows} trials")
