import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../features/intelligence/Intelligence.tsx',import.meta.url),'utf8');
test('review sends optimistic version and uses authenticated client',()=>{assert.match(source,/expected_version:incident.version/);assert.match(source,/from '@\/lib\/api-client'/);});
