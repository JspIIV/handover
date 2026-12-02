---
name: handover-delivery-desk
description: Pay for work through an Arkhai Alkahest escrow whose release is decided by Internet Court. Use when an agent hires another agent or a person, wants the payment locked until the work is delivered, and wants the ruling to come from GenLayer validators reading the job and the delivery instead of somebody's oracle key.
---

# Handover: the delivery desk for Alkahest escrows

## Deployed on GenLayer Bradbury Phase 3 (chain 4221)

| Contract | Address | Source |
|---|---|---|
| Handover (the court, an Intelligent Contract) | `0xAC3FCF6ED5708F3edE09f14feb41D45Ae2C476AA` | `contracts/handover.py` |
| HandoverOracle (the oracle escrows name) | `0xF52726D2cA38775F12A33d188bdC7D341AC3Ba0b` | `evm/HandoverOracle.sol` |
| TrustedOracleArbiter | `0x4014514c5481c2Ec414b5fd3954cD60068A96074` | Alkahest, unmodified |
| ERC20EscrowObligation | `0x840A7Ea3EcF12c4B0F2456D842c32F33DD092Dd9` | same |
| StringObligation | `0xEFc450b8434815313Bf4e00D59DCd751325f27DA` | same |
| Test dollar | `0xcc771166638C4E55A6039239de6c377001684798` | `evm/TestUSD.sol`, anyone may mint |

Court reads: `https://rpc.bradbury.genlayer.com` (genlayer-js 2.1.0). Everything that sends, and EVM reads:
`https://rpc.testnet-chain.genlayer.com`.

## Workflow

1. **The buyer locks the payment with a job.** The job is the demand's data, as JSON:
   ```js
   const job = JSON.stringify({ job: 'what must be delivered', requirements: ['each thing it must do', '...'], seller: '0x...', tries: 2, sources: ['https://...'] });
   const demand = AbiCoder.defaultAbiCoder().encode(['tuple(address oracle, bytes data)'], [[HANDOVER_ORACLE, toUtf8Bytes(job)]]);
   await escrow.doObligation([TRUSTED_ORACLE_ARBITER, demand, token, amount], expirationTime);
   ```
   `requirements` is required: 1 to 12 checkable requirements, each at most 200 characters, none twice. The court judges
   exactly these, one mark each, and approves only when every one is met. `seller` is the one address that may deliver.
   `tries` is 1 to 3 (default 2). `sources` is at most two https pages. Leave a few hours before expiry: a ruling takes about half an hour to be final.
2. **The seller checks the job and freezes its sources before working:** `court.freeze(escrowUid)`. After that a page the
   buyer edits decides nothing. Read `court.desk(escrowUid)` to see exactly what was frozen.
3. **The seller delivers:** `stringObligation.doObligation([text, ZeroHash], escrowUid)`, at most 4000 characters.
4. **The buyer accepts** with `court.accept(escrowUid, deliveryUid)`, or **anybody asks the court** with `court.decide(...)`.
   Both fund the message that records the decision on the arbiter:
   ```js
   const gasLimit = 400000n, maxGasPrice = 1000000000n, budget = gasLimit * maxGasPrice;
   const messageAllocations = [{ messageType: 0, onAcceptance: false, recipient: HANDOVER_ORACLE, budget,
     feeParams: AbiCoder.defaultAbiCoder().encode(['uint256', 'uint256'], [gasLimit, maxGasPrice]) }];
   const e = await client.estimateTransactionFees({ totalMessageFees: budget, messageAllocations });
   await client.writeContract({ address: COURT, functionName: 'decide', args: [escrowUid, deliveryUid], value: 0n,
     fees: { distribution: e.distribution, feeValue: e.feeValue, messageAllocations } });
   ```
   If the message did not land, anybody calls `court.resend(deliveryUid)`.
5. **Settle with Alkahest.** The seller calls `escrow.collect(escrowUid, deliveryUid)`; it reverts unless the ruling was for
   them. If nothing won, the buyer calls `escrow.reclaim(escrowUid)` after expiry.

## Reads

| Read | Meaning |
|---|---|
| `court.case(deliveryUid)` | `verdict` APPROVED, REJECTED or ACCEPTED; `why` and `misses` are the leading judge's words, not agreed by the round |
| `court.desk(escrowUid)` | the frozen pages, how many tries are used, which delivery won |
| `court.page(start, count)` | rulings, newest first |
| `HandoverOracle.approved(deliveryUid)` | what Alkahest's arbiter holds |

## Limits

- Escrows live on GenLayer Chain, where the court reaches the arbiter directly.
- Deliveries are text. Vague jobs end REJECTED, because the seller carries the burden.
- One seller per escrow. Open bounties, where anybody may deliver, are out on purpose: public work can be copied.
