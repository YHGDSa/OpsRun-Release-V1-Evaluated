"""Disposable bounded probe worker, launched only by the independent oracle."""
import json
import sys
from eval.oracles.fixture import worker_request

if __name__ == "__main__":
    port, timeout = int(sys.argv[1]), float(sys.argv[2])
    if port != 18765 or not 0 < timeout <= 2:
        raise ValueError("probe target/timeout not allowed")
    print(json.dumps(worker_request(port, timeout)))
