"""A keyless-to-the-user Studio demo. No credentials or wallet extensions required."""
import argparse
from pathlib import Path

from eth_account import Account
from genlayer_py import create_client
from genlayer_py.assertions import tx_execution_succeeded
from genlayer_py.chains import studionet
from gltest.utils import extract_contract_address
from web3 import Web3

SOURCE = Path(__file__).parent / "contracts" / "ReleaseWitness.py"


def simulation_fees(client, account):
    estimate = client.estimate_transaction_fees({
        "leaderTimeunitsAllocation": 100,
        "validatorTimeunitsAllocation": 200,
    })
    deposit = estimate["feeValue"]
    if not 0 <= deposit <= 10**18:
        raise ValueError("Unexpected Studio simulation budget")
    if deposit:
        client.fund_account(account.address, deposit)
    return {"distribution": estimate["distribution"], "feeValue": deposit}


def main():
    parser = argparse.ArgumentParser(description="Release Witness on GenLayer Studio (61999)")
    parser.add_argument("action", choices=["schema", "deploy", "inspect", "lookup", "receipt"])
    parser.add_argument("target", nargs="?", help="Contract address or transaction ID")
    parser.add_argument("symbol", nargs="?", default="proxies")
    args = parser.parse_args()
    if args.action in ("inspect", "lookup", "receipt") and not args.target:
        parser.error("Target required")
    account = Account.create()
    client = create_client(chain=studionet, account=account)
    if client.chain_id != 61999 or client.chain.id != 61999 or not client.chain.is_studio:
        raise RuntimeError("Only GenLayer Studio is supported")
    code = SOURCE.read_bytes()
    if args.action == "schema":
        print(client.get_contract_schema_for_code(code))
        return
    if args.action == "deploy":
        tx = client.deploy_contract(code=code, args=[], fees=simulation_fees(client, account))
    elif args.action == "receipt":
        tx = args.target
    else:
        address = Web3.to_checksum_address(args.target)
        params = ["encode", "httpx", "0.28.0", args.symbol]
        existing = client.read_contract(address=address, function_name="lookup", args=params)
        if existing or args.action == "lookup":
            print(existing or "No observation")
            return
        tx = client.write_contract(address=address, function_name="inspect_release", args=params,
                                   fees=simulation_fees(client, account))
    print("Transaction", tx, flush=True)
    result = client.wait_for_transaction_receipt(transaction_hash=tx, interval=5000, retries=36)
    print("Status", result.get("lifecycle", {}).get("state"), "execution succeeded", tx_execution_succeeded(result))
    if not tx_execution_succeeded(result):
        print(str(result.get("consensus_data", ""))[-1100:])
        raise SystemExit(1)
    if args.action == "deploy":
        print("Contract", extract_contract_address(result))
    elif args.action == "inspect":
        print(client.read_contract(address=address, function_name="lookup", args=params))


if __name__ == "__main__":
    main()
