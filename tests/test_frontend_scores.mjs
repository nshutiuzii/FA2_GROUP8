import assert from 'node:assert/strict';
import { normalizeClassScores } from '../frontend/src/classScores.js';

const expected = [
  { label: 'PROMOTED', score: 0.815556 },
  { label: 'REPEAT', score: 0.180769 },
  { label: 'REVIEW', score: 0.003675 },
];

assert.deepEqual(
  normalizeClassScores('{"PROMOTED":0.815556,"REPEAT":0.180769,"REVIEW":0.003675}'),
  expected
);
assert.deepEqual(
  normalizeClassScores('{"legacy_scores":"PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00"}'),
  [
    { label: 'PROMOTED', score: 0.82 },
    { label: 'REPEAT', score: 0.18 },
    { label: 'REVIEW', score: 0 },
  ]
);
assert.deepEqual(normalizeClassScores(expected), expected);
assert.deepEqual(normalizeClassScores('{"PROMOTED":0.8}'), []);
