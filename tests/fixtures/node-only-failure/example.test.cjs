const assert = require('node:assert/strict');
const { test } = require('node:test');

test('a failing Node test remains blocking after later checks', () => {
  assert.equal(2 * 3, 5);
});
