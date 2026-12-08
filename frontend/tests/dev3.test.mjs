import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
test('dashboard uses four contract endpoints and polling',()=>{const s=read('../features/coordination/Dashboard.tsx');for(const p of ['overview','map','analytics','activity'])assert.ok(s.includes('/dashboard/'+p));assert.ok(s.includes('10000'));});
test('responder uses scoped list and no coordinator mutation controls',()=>{const s=read('../features/coordination/Assignments.tsx');assert.ok(s.includes('/assignments/me'));assert.ok(s.includes('!responder&&'));});
