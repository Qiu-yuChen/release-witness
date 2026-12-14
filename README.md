# Release Witness

Did a dependency remove an API, or did it only start warning? Release Witness
records a narrow, reproducible observation from a public GitHub release on
GenLayer. The caller supplies four coordinates. They cannot supply the verdict,
the release text, a prompt or an arbitrary fetch URL.

## Reproduce the live observations without a wallet

The [tested source revision](https://github.com/Qiu-yuChen/release-witness/blob/144dd69d7d1935c826776ec41ec8fcde2d350108/contracts/ReleaseWitness.py) ran on hosted GenLayer Studio (chain 61999) on 14 December 2026.
The contract address is `0x34b8A0E2411Ccd256bE9a6e7C612E514931Ded69`.
Run `python verify_demo.py` after installing the requirements below. It reads both
historical snapshots and independently checks their labels, exact evidence lines
and full release body digest against GitHub. It sends no transactions.

| Studio operation | Result | GenLayer transaction ID |
| --- | --- | --- |
| Deploy | Success | `0xc877e03f603d3785d7d3cbfef7c02411693e54f9579abe23ef833efc88adad35` |
| Inspect `proxies` | REMOVED | `0x3e1d32ef2c6a9ea74dca45dee3872ec7daf1032c08f3105f262034892754d9eb` |
| Inspect `cert` | DEPRECATED | `0xbe435e81a2fc6103b0db0b3d3dd663bd9dea6445d9c0dd9e9d26a9730079a2b4` |

The release body had SHA-256 `7d3e3290d7d499c25bc1eadfe2cd3ba5b843cd9556075c105501b144cecd02f0`.
All calls used the normal consensus path with leader-only execution disabled.
The two cases exercise different labels in the same document. They do not
establish general classification accuracy.

## Try it with HTTPX

Open the [0.28.0 release](https://github.com/encode/httpx/releases/tag/0.28.0).
The wording for `proxies` includes both a past deprecation and a present removal.
The line for `cert` describes a warning. A keyword match on "deprecated" mixes
up those changes. Expected classifications for the two arguments are
`REMOVED` and `DEPRECATED` respectively.

In [Studio](https://studio.genlayer.com/), deploy
[ReleaseWitness.py](contracts/ReleaseWitness.py) without constructor arguments.
Call `inspect_release("encode", "httpx", "0.28.0", "proxies")` once.
Use `lookup` with the same arguments to get the JSON record. Repeat with
`cert`. Use `snapshot` with the same four strings plus the returned SHA-256
digest to retrieve a historical record. An empty string means no matching record.

## What the validators check

1. Fetch a stable release on api.github.com, check the coordinates and locate a
   single short line naming the exact symbol in Markdown backticks. The first
   strict comparison covers the trimmed line and SHA-256 of the entire decoded
   release body encoded as UTF-8. An unrelated body edit changes the hash.
2. Independently classify that line with a fixed prompt. The second strict
   comparison covers one label. Only REMOVED, DEPRECATED and UNCLEAR are valid.
3. Keep every distinct report under its content digest. Duplicate observations
   of the current snapshot revert before calling the model. If an edit is
   undone, the pointer returns to the original verdict without reclassifying it.

## Reproduce

Use Python 3.12. The first direct test run may download a GenVM runner bundle.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
GENVM_VERSION=v0.6.0-rc19 python -m pytest tests -q
python studio.py schema
```

The CLI targets Studio chain 61999 only. Each write uses an ephemeral account
and simulated funding. It never reads a personal wallet. Keep the transaction
ID to check a timeout before retrying.

```sh
python studio.py deploy
python studio.py receipt TX_ID
python studio.py inspect CONTRACT_ADDRESS proxies
python studio.py lookup CONTRACT_ADDRESS proxies
python studio.py inspect CONTRACT_ADDRESS cert
```

The CLI demo skips an existing observation. Call the contract directly to
refresh an edited release. The tests use synthetic web and model responses.
For validator replay, gltest's direct Sandbox stub is replaced in the test
with a local call to the supplied closure. This checks equality and dissent
without exercising VM isolation, real model quality or network consensus.

## Scope and limitations

This prototype makes a statement about text. It does not verify library
behavior. GitHub availability, throttling, edits, missing context and prompt
injection can all affect results. A malicious maintainer could publish false
notes. Multiple matching lines are intentionally rejected. Treat any returned
text as untrusted and display it as plain text. Review the actual diff before
changing a dependency. The contract has no paid methods or admin controls.
Studio data can be reset.

Developed with AI coding assistance for GenLayer Studio.
