import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../features/optimization/Optimization.tsx',import.meta.url),'utf8');
test('approval includes snapshot and explicit confirmation',()=>{assert.match(source,/snapshot_version:x.snapshot_version/);assert.match(source,/window.confirm\('Approve actual/)});
test('simulation uses separate endpoint',()=>{assert.match(source,/send<S\['Simulation'\]>\('\/simulations','POST'/);assert.match(source,/Operational state unchanged/)});
