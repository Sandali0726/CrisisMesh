import {test} from 'node:test';import assert from 'node:assert/strict';import {strings} from '../features/reports/strings.ts';
test('M1 translations have matching nonempty keys',()=>{for(const lang of ['si','ta']){assert.deepEqual(Object.keys(strings[lang]),Object.keys(strings.en));for(const value of Object.values(strings[lang]))assert.ok(value.trim())}});
