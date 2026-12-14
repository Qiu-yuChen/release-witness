"""Read-only verification of the recorded Studio demo against public GitHub data."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from eth_account import Account
from genlayer_py import create_client
from genlayer_py.chains import studionet

ADDRESS = "0x34b8A0E2411Ccd256bE9a6e7C612E514931Ded69"
SOURCE_HASH = "13d0c48389ffc3010e6adf65911800ddfe47f0f1892b9789e91541cc79665a2c"
BODY_HASH = "7d3e3290d7d499c25bc1eadfe2cd3ba5b843cd9556075c105501b144cecd02f0"


def verify():
    src = Path(__file__).parent / "contracts" / "ReleaseWitness.py"
    if hashlib.sha256(src.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Local source differs from the demo revision")
    url = "https://api.github.com/repos/encode/httpx/releases/tags/0.28.0"
    with urlopen(Request(url, headers={"User-Agent": "ReleaseWitness"}), timeout=20) as response:
        notes = json.load(response)["body"]
    if hashlib.sha256(notes.encode("utf-8")).hexdigest() != BODY_HASH:
        raise ValueError("Upstream notes changed since this demo")
    client = create_client(chain=studionet, account=Account.create())
    if client.chain_id != 61999:
        raise RuntimeError("Unexpected Studio chain")
    for symbol, expected in [("proxies", "REMOVED"), ("cert", "DEPRECATED")]:
        args = ["encode", "httpx", "0.28.0", symbol]
        stored = client.read_contract(address=ADDRESS, function_name="snapshot",
                                      args=args + [BODY_HASH])
        if not stored:
            raise RuntimeError("Snapshot absent. Studio state may have been reset.")
        record = json.loads(stored)
        lines = [s.strip() for s in notes.splitlines() if f"`{symbol}`" in s]
        if (record["key"] != "/".join(args) or record["sha256"] != BODY_HASH
                or lines != [record["line"]] or record["label"] != expected):
            raise ValueError(f"Evidence mismatch for {symbol}")
        print(symbol, record["label"], "source line and digest verified")


if __name__ == "__main__":
    verify()
