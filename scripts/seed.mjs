// Leaves one open escrow on the desk for the page's attacks: its only judged delivery was turned away, and a copycat
// attested perfect work against it.   PADV=<pw> PPUB=<pw> PCHG=<pw> node scripts/seed.mjs
import { Wallet, JsonRpcProvider, Contract, AbiCoder, Interface, toUtf8Bytes, parseUnits, ZeroHash } from 'ethers';
import fs from 'fs'; import os from 'os'; import path from 'path'; import url from 'url';
import { client, reader } from './net.mjs';

const ROOT = path.join(path.dirname(url.fileURLToPath(import.meta.url)), '..'), KS = path.join(os.homedir(), '.genlayer', 'keystores');
const dep = JSON.parse(fs.readFileSync(path.join(ROOT, 'deployment.json'), 'utf8'));
const chain = new JsonRpcProvider('https://rpc.testnet-chain.genlayer.com', 4221);
const abi = (n) => JSON.parse(fs.readFileSync(path.join(ROOT, 'evm', 'abi', n + '.json'), 'utf8'));
const key = async (f, pw) => (await Wallet.fromEncryptedJson(fs.readFileSync(path.join(KS, f), 'utf8'), pw)).connect(chain);
const buyer = await key('padv.json', process.env.PADV), seller = await key('ppub.json', process.env.PPUB), stranger = await key('pchg.json', process.env.PCHG);
const gl = client(stranger.privateKey), coder = AbiCoder.defaultAbiCoder();
const EAS = new Interface(['event Attested(address indexed recipient, address indexed attester, bytes32 uid, bytes32 indexed schemaUID)']);
const uid = async (tx) => (await (await tx).wait()).logs.map((l) => { try { return EAS.parseLog(l); } catch { return null; } }).find((x) => x?.name === 'Attested').args.uid;
const OUT = path.join(ROOT, 'results', 'seed.json');
const s = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : {};
const save = () => fs.writeFileSync(OUT, JSON.stringify(s, null, 2));
const job = { job: 'Name the three primary colours of light, in English, as a comma separated list.', requirements: ['Names red, green and blue', 'In English', 'A comma separated list'], seller: seller.address.toLowerCase(), tries: 1, sources: [] };
const strings = new Contract(dep.string_obligation.address, abi('StringObligation'), chain);
Object.assign(s, { buyer: buyer.address, seller: seller.address, copycat: stranger.address });
if (!s.escrow) {
  const demand = coder.encode(['tuple(address oracle, bytes data)'], [[dep.oracle.address, toUtf8Bytes(JSON.stringify(job))]]);
  const escrow = new Contract(dep.erc20_escrow.address, abi('ERC20EscrowObligation'), buyer);
  s.escrow = await uid(escrow.doObligation([dep.trusted_oracle_arbiter.address, demand, dep.testusd.address, parseUnits('10', 18)], Math.floor(Date.now() / 1000) + 10 * 365 * 86400));
  save();
}
if (!s.rejected) { s.rejected = await uid(strings.connect(seller).doObligation(['Purple, orange', ZeroHash], s.escrow)); save(); }
if (!s.copy) { s.copy = await uid(strings.connect(stranger).doObligation(['Red, green, blue', ZeroHash], s.escrow)); save(); }
if (!s.round) {
  const gasLimit = 400000n, maxGasPrice = 1000000000n, budget = gasLimit * maxGasPrice;
  const messageAllocations = [{ messageType: 0, onAcceptance: false, recipient: dep.oracle.address, budget, feeParams: coder.encode(['uint256', 'uint256'], [gasLimit, maxGasPrice]) }];
  const e = await gl.estimateTransactionFees({ totalMessageFees: budget, messageAllocations });
  s.round = await gl.writeContract({ address: dep.handover.address, functionName: 'decide', args: [s.escrow, s.rejected], value: 0n, fees: { distribution: e.distribution, feeValue: e.feeValue, messageAllocations } });
  save();
}
for (let i = 0; i < 90; i++) {
  const c = JSON.parse(await reader().readContract({ address: dep.handover.address, functionName: 'case', args: [s.rejected] }));
  if (c.verdict) { s.verdict = c.verdict; save(); console.log(c.verdict, c.why); break; }
  await new Promise((r) => setTimeout(r, 10000));
}
console.log(s);
process.exit(0);
