import argparse
import json
from time import monotonic, sleep
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8092")
    for key in ("version", "build", "commit"):
        parser.add_argument("--" + key)
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()
    end = monotonic() + args.timeout
    while True:
        try:
            responses = {}
            for route in ("/api/health", "/api/ready", "/"):
                with urlopen(args.url.rstrip("/") + route, timeout=4) as response:
                    if response.status != 200:
                        raise ValueError(f"{route}: HTTP {response.status}")
                    responses[route] = response.read()
            ready = json.loads(responses["/api/ready"])
            health = json.loads(responses["/api/health"])
            if health["status"] != "ok" or ready["status"] != "ready" or b"DocuMind AI" not in responses["/"]:
                raise ValueError("Expected DocuMind health, readiness and frontend responses.")
            for key in ("version", "build", "commit"):
                expected = getattr(args, key)
                if expected is not None and health.get(key) != expected:
                    raise ValueError(f"{key}: expected {expected}, got {health.get(key)}")
            print(json.dumps({"checks": ["health", "ready", "frontend"], **health,
                              "provider": ready["provider"], "ollama_available": ready["ollama_available"]}))
            return
        except (OSError, ValueError, KeyError) as error:
            if monotonic() >= end:
                raise SystemExit(f"Smoke test failed: {error}") from error
            sleep(min(2, max(0, end - monotonic())))


if __name__ == "__main__":
    main()
