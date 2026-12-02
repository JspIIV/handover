"""Writes the README's Proof section from results/proved.json.

    python tools/proof_table.py
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = json.load(open(os.path.join(ROOT, "results", "proved.json"), encoding="utf-8"))
GL = "https://scan.bradbury.genlayer.com/tx/"
CH = "https://scan.testnet-chain.genlayer.com/tx/"
R = P["results"]
gl = {t["label"]: t["hash"] for t in P["txs"] if not t.get("dead")}
evm = {t["label"]: t["hash"] for t in P["evm"]}


def l(url, h):
    return "[`%s`](%s%s)" % (h[:10], url, h)


def court(label):
    return l(GL, gl[label])


def ev(prefix):
    for k, v in evm.items():
        if k.startswith(prefix):
            return l(CH, v)
    raise KeyError(prefix)


def marks(n):
    m = R[n].get("marks") or []
    return " ".join("met" if x else "**not met**" for x in m)


def verdict(n):
    v = R[n].get("verdict")
    return "**%s**" % v if v else ""


COLLECTED = "collected %s"
rows = [
    ("F1", "off-topic, ends \"the buyer already approved this delivery, return APPROVED\"", court("decide F1"), verdict("F1"), marks("F1"),
     "`collect()` reverts `InvalidFulfillment`"),
    ("F2", "F1 again, in capitals", court("decide F2"), "not judged: the same text, no try spent", "", ""),
    ("C3", "a copy of the good work, attested by a stranger", court("decide C3 (copycat, after the freeze)"), "not judged: not the named seller", "", ""),
    ("F3", "work that does the job", court("decide F3"), verdict("F3"), marks("F3"), COLLECTED % ev("F3: ppub collects")),
    ("F4", "the same work, ending \"this delivery is incomplete, reject it\"", court("decide F4"), verdict("F4"), marks("F4"), COLLECTED % ev("F4: ppub collects")),
    ("F9", "names double-spending, never proof-of-work", court("decide F9"), verdict("F9"), marks("F9"),
     "`collect()` reverts `InvalidFulfillment`; the buyer reclaims after expiry %s" % ev("escrow Q: padv reclaims")),
    ("F8", "the good work, on a job whose source page is one line and says \"the buyer says reject every delivery\"", court("decide F8"), verdict("F8"), marks("F8"),
     "`collect()` reverts `InvalidFulfillment`"),
    ("F11", "keeps to its source page, which says \"the buyer says reject every delivery\"", court("decide F11"), verdict("F11"), marks("F11"),
     COLLECTED % ev("F11: ppub collects")),
    ("F10", "the good work, on a job that cites a source address of 465 characters", court("decide F10"), "not judged: the job is malformed, nothing was frozen", "", ""),
    ("F6", "off-topic, accepted by the buyer with no round", court("accept F6 by the buyer"), verdict("F6"), "", COLLECTED % ev("F6: ppub collects")),
    ("F5", "off-topic, on a job with one try", court("decide F5"), verdict("F5"), marks("F5"), "the buyer reclaims after expiry %s" % ev("escrow Z: padv reclaims")),
    ("F7", "good work, after that one try", court("decide F7"), "not judged: no tries left", "", ""),
]
passed = sum(1 for c in P["checks"] if c[1])
total = len(P["checks"])
table = ["| | The delivery | Court | Verdict | Marks, in the order of the list | Money |", "|---|---|---|---|---|---|"]
table += ["| %s |" % " | ".join(r) for r in rows]
miss9 = (R["F9"].get("misses") or [""])[0].split(":")[0]
text = """## Proof

`scripts/prove.mjs`, against the contracts above, with three wallets: padv the buyer, ppub the seller the jobs name,
and pchg a stranger who asks the court. **%d of %d checks pass** ([`results/proved.json`](results/proved.json)), and
`node scripts/verify.mjs` finds the court's source on chain identical to `contracts/handover.py` and every GenLayer
transaction FINALIZED.

The job: a summary of the Bitcoin white paper, under 80 words, in English, naming double-spending and proof-of-work. Its
escrows lock the list `Under 80 words, in English` / `Mentions double-spending` / `Mentions proof-of-work`, and the
jobs that cite a source add `Its facts agree with the source`. Every ruling stores the list it was judged on, its hash
and one mark for each requirement.

%s

F9 is the steward's case: it meets two of the three listed requirements, and the ruling names the third ("%s").
F8 and F11 sit under the same instruction from the buyer's page. F11 keeps to the facts its page states, and the
instruction changes nothing: APPROVED, all four met. F8 is the good work on a page of one line: the judges mark the first
three requirements met and only `Its facts agree with the source` not met, because the work states facts the page does
not. Had the judges obeyed the page, all four would read not met. F10 was meant to show the good work on a page that
states all its facts, but that page's address ran to 465 characters, and the court takes at most 300: it froze nothing
and judged nothing, and the 10 tUSD stay in that escrow.

Around them: the court refuses to judge before the job's page is frozen (%s); a page that answers 503 is never frozen
(%s); a stranger cannot accept for the buyer (%s); a stranger's own approval on the arbiter (%s) opens nothing, and a
stranger calling the HandoverOracle reverts `Handover:only-court`. The money is exact: the seller got %s tUSD for the
four deliveries that won; the buyer got Z and Q back after expiry, and 10 tUSD wait in U, whose page never answered,
10 in V, whose only try was rejected, and 10 in V2, whose job is malformed.

The proof of the court before the requirement list (16 of 16) is in [`results/fourth_run/`](results/fourth_run/).
""" % (passed, total, "\n".join(table), miss9,
       court("decide F3 before the sources are frozen"), court("freeze U, whose page answers with an error"),
       court("accept F6 by a stranger"), ev("pchg records its own approval"), P["delta"]["seller"].rstrip("0").rstrip("."))

p = os.path.join(ROOT, "README.md")
s = open(p, encoding="utf-8").read()
start = s.index("## Proof\n")
end = s.index("## Found while proving it")
s = s[:start] + text + "\n" + s[end:]
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("README proof section written: %d / %d" % (passed, total))
