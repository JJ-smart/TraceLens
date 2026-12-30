"""Exercise a private CI deployment on loopback. Use only against the temporary CI volume."""
import json
import os
import sys
from urllib.request import Request, urlopen


def request(path, data=None):
    base = "http://127.0.0.1:" + str(int(os.getenv("TRACELENS_PORT","18086")))
    body = json.dumps(data).encode() if data is not None else None
    req = Request(base+path, data=body, headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=10) as response:
        return response.read()


def api(path, data=None):
    return json.loads(request(path, data))


if __name__ == "__main__":
    if os.getenv("CI") != "true":
        raise SystemExit("Use only in a disposable CI project.")
    assert api("/healthz")["status"]=="ok"
    if sys.argv[1]=="seed":
        assert b"TraceLens" in request("/runs")
        sample=api("/api/shipping")
        assert api("/api/compare",sample)["counts"]["退步"]==1
        assert api("/api/semantic",sample)["rows"][0]["line"]==17
        assert len(api("/api/sample")["cases"])==10
        api("/api/runs",dict(name="ci-shipping",**sample))
    else:
        entry=api("/api/runs")[0]
        assert entry["name"]=="ci-shipping"
        assert api("/api/runs/"+str(entry["id"]))["result"]["counts"]["退步"]==1
    print("TraceLens smoke check passed",sys.argv[1])
