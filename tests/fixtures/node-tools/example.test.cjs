const { test } = require("node:test");
const assert = require("node:assert/strict");
const { sum } = require("./dist/sum.js");

test("compiled sum", () => assert.equal(sum(2, 3), 5));
