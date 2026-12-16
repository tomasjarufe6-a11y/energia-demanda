// Resuelve con YALPS (el LP del navegador, src/lib/bess-lp.ts) una lista de días y devuelve el
// margen de cada uno, para la constancia HiGHS/YALPS de C01 (scripts/bess_constancia.py).
//   node web/scripts/yalps-days.mjs entrada.json  → JSON {"margins": [...], "status": [...]}
// entrada: {"params": {power_mw, duration_h, rte, wear_usd_mwh}, "days": [[24 precios], ...]}
import { readFileSync } from 'node:fs';
import { solveDay, settle } from '../src/lib/bess-lp.ts';

const inp = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const margins = [], status = [];
for (const prices of inp.days) {
  const plan = solveDay(prices, inp.params, 0);
  status.push(plan.status);
  margins.push(settle(prices, plan, inp.params.wear_usd_mwh).margin);
}
process.stdout.write(JSON.stringify({ margins, status }));
