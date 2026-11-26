// How the last Bradbury rounds went: node scripts/health.mjs
import './net.mjs';
const r = await fetch('https://scan.bradbury.genlayer.com/api/v1/transactions?page=1&page_size=40', { headers: { accept: 'application/json' } }).catch((e) => e);
const t = r.text ? await r.text() : String(r); console.log(r.status, t.slice(0, 600));
