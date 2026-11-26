// Prints a Bradbury transaction. node scripts/tx.mjs <hash>
import { reader } from './net.mjs';
const t = await reader().getTransaction({ hash: process.argv[2] });
console.log(t.statusName, t.resultName, t.txExecutionResultName, JSON.stringify(t.lastRound?.validatorVotesName));
