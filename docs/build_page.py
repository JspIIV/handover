"""Builds docs/index.html from page_body.html, page_script.html and design.css, with the deployed addresses and the proof.

    python docs/build_page.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def maybe(*p):
    return json.loads(read(*p)) if os.path.exists(os.path.join(*p)) else None


dep = json.loads(read(ROOT, "deployment.json"))
keep = {"court": dep["handover"]["address"], "oracle": dep["oracle"]["address"], "arbiter": dep["trusted_oracle_arbiter"]["address"],
        "escrow": dep["erc20_escrow"]["address"], "strings": dep["string_obligation"]["address"], "token": dep["testusd"]["address"]}
proved = maybe(ROOT, "results", "proved.json")
proof = {"checks": proved["checks"] if proved else [], "seed": maybe(ROOT, "results", "seed.json")}
errors, seen = [], set()
for name in ("ERC20EscrowObligation", "StringObligation", "TrustedOracleArbiter", "HandoverOracle", "TestUSD"):
    for x in json.loads(read(ROOT, "evm", "abi", name + ".json")):
        if x.get("type") == "error" and x["name"] not in seen:
            seen.add(x["name"])
            errors.append(x)
script = (read(HERE, "page_script.html").replace("__DEP__", json.dumps(keep)).replace("__PROOF__", json.dumps(proof)).replace("__ERRORS__", json.dumps(errors)))
head = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Handover: paid when it's delivered</title>
<meta name="description" content="An open source GenLayer testnet demo: Internet Court as the delivery desk for Arkhai's Alkahest escrows. Validators judge the work against the job, and the escrow obeys, with no oracle key." />
<link rel="icon" href="logo.svg" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Inter+Tight:wght@400;500;600&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet" />
<style>
""" + read(HERE, "design.css") + """
</style>
</head>
"""
with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(head + read(HERE, "page_body.html") + script)
print("docs/index.html written,", len(proof["checks"]), "checks, seed", bool(proof["seed"]))
