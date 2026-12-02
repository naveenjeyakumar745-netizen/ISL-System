import urllib.request
import json

url = "https://zenodo.org/api/records/4010759"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
try:
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read().decode("utf-8"))
        files = data.get("files", [])
        print("Total files in Zenodo INCLUDE:", len(files))
        for f in files:
            size_mb = f.get("size", 0) / (1024 * 1024)
            name = f.get("key") or f.get("filename")
            link = f.get("links", {}).get("self")
            print(f"  {name:<30} {size_mb:>8.1f} MB  {link}")
except Exception as e:
    print("Zenodo query error:", e)
