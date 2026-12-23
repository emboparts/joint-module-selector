// Zero-dependency local self-test for the MCP server.
// Inlines data.js into worker.js, loads it as a data URL and exercises the
// JSON-RPC surface. Run: node mcp/selftest.mjs
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const data = readFileSync(path.join(here, 'data.js'), 'utf8');
let code = readFileSync(path.join(here, 'worker.js'), 'utf8');
code = code.replace(/^import \{[^}]*\} from '\.\/data\.js';\s*/m, data + '\n');
if (code.includes("from './data.js'")) throw new Error('failed to inline data.js');
const worker = (await import('data:text/javascript;base64,' + Buffer.from(code).toString('base64'))).default;

let seq = 0, pass = 0, fail = 0;
function check(label, cond, detail) {
  if (cond) { pass++; console.log('PASS  ' + label); }
  else { fail++; console.log('FAIL  ' + label + (detail ? ' :: ' + detail : '')); }
}
async function rpc(method, params) {
  const h = { 'Content-Type': 'application/json', 'MCP-Protocol-Version': '2026-07-28', 'Mcp-Method': method };
  if (params && params.name) h['Mcp-Name'] = params.name;
  const req = new Request('https://example.com/mcp', {
    method: 'POST', headers: h,
    body: JSON.stringify({ jsonrpc: '2.0', id: ++seq, method, params: params || {} }),
  });
  const res = await worker.fetch(req);
  let json = null;
  try { json = await res.json(); } catch (e) { /* ignore */ }
  return { status: res.status, json, headers: res.headers };
}
const tool = (name, args) => rpc('tools/call', { name, arguments: args || {} });
const sc = r => r.json && r.json.result && r.json.result.structuredContent;
const M = (await import('data:text/javascript;base64,' + Buffer.from(data).toString('base64'))).MODULES;

const d = await rpc('server/discover');
check('server/discover returns 2026-07-28', d.json?.result?.protocolVersion === '2026-07-28');
check('server/discover advertises tools', d.json?.result?.capabilities?.tools?.listChanged === false);
check('response carries MCP-Protocol-Version', d.headers.get('MCP-Protocol-Version') === '2026-07-28');

const tl = await rpc('tools/list');
const tools = tl.json?.result?.tools || [];
check('tools/list returns 3 tools', tools.length === 3, 'got ' + tools.length);
check('tools/list names', ['list_joint_modules', 'size_arm_joints', 'suggest_swaps'].every(n => tools.some(t => t.name === n)));
check('all tools annotated readOnly', tools.every(t => t.annotations?.readOnlyHint === true));
check('tools/list cache hints', typeof tl.json?.result?.ttlMs === 'number');
check('Mcp-Method header routing works', (await rpc('ping')).json?.result !== undefined);

const l1 = await tool('list_joint_modules', { gear: 'harmonic', min_rated_nm: 100, limit: 5 });
const l1d = sc(l1);
check('list_joint_modules returns matches', l1d?.count > 0, JSON.stringify(l1d?.error));
check('list honours limit', l1d?.returned <= 5 && l1d?.modules?.length <= 5);
check('list rows carry absolute emboparts.com url', (l1d?.modules || []).every(m => String(m.url).startsWith('https://emboparts.com/')));
check('list rows carry rated and peak', (l1d?.modules || []).every(m => typeof m.rated_nm === 'number' && typeof m.peak_nm === 'number'));
check('list gear constraint applied', (l1d?.modules || []).every(m => m.gear === 'harmonic'));
check('list structuredContent present', l1.json?.result?.structuredContent !== undefined && l1.json?.result?.isError === false);

const s1 = await tool('size_arm_joints', { payload: 5, reach: 0.7, dof: 7, posture: 90, accel: 2, sf: 1.5 });
const s1d = sc(s1);
check('size_arm_joints returns 7 axes', s1d?.axes?.length === 7, 'got ' + s1d?.axes?.length);
check('every axis has status and margin', (s1d?.axes || []).every(a => ['ok', 'tight', 'margin', 'fail'].includes(a.status) && typeof a.margin === 'number'));
check('every axis carries a module url', (s1d?.axes || []).every(a => String(a.module?.url).startsWith('https://emboparts.com/')));
check('worst margin and bottleneck present', typeof s1d?.worst_margin === 'number' && typeof s1d?.bottleneck_axis === 'string');
check('library size matches CSV export', s1d?.library?.configurations === M.length, 'got ' + s1d?.library?.configurations + ' vs ' + M.length);

const w1 = await tool('suggest_swaps', { payload: 5, reach: 0.7, dof: 7, axis: 1 });
const w1d = sc(w1);
check('suggest_swaps returns an axis', typeof w1d?.axis === 'string');
check('suggest_swaps returns options array', Array.isArray(w1d?.options));

const bad = await tool('size_arm_joints', { gear: 'planetary', sensor: 'required' });
check('impossible constraint returns error', sc(bad)?.error !== undefined);
const unk = await tool('no_such_tool', {});
check('unknown tool flagged isError', unk.json?.result?.isError === true);
const badm = await rpc('no_such_method');
check('unknown method -> -32601', badm.json?.error?.code === -32601);

const getReq = new Request('https://example.com/mcp', { method: 'GET' });
const getRes = await worker.fetch(getReq);
const getJson = await getRes.json();
check('GET discovery lists tools', Array.isArray(getJson?.tools) && getJson.tools.length === 3);
check('GET discovery carries repository', typeof getJson?.repository === 'string');
const nf = await worker.fetch(new Request('https://example.com/other', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }));
check('404 on non-/mcp path', nf.status === 404);

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
