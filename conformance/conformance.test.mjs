// Run from the repository root: node --test conformance/conformance.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { codec } from "./decoder.mjs";

const v = JSON.parse(readFileSync(new URL("./vectors.json", import.meta.url), "utf8"));

test("plain codes decode with draft2 meaning", () => {
  assert.equal(v.plain.length, 55);
  for (const { code, expected } of v.plain) assert.equal(JSON.stringify(codec.decode(code)), JSON.stringify(expected), code);
});
test("marked codes decode and re-encode canonically", () => {
  for (const { code, expected } of v.marked) {
    const result = codec.decode(code);
    assert.deepEqual(result, expected, code);
    assert.equal(codec.encode(codec.toInput(result)), code);
  }
});
test("invalid inputs are rejected with the expected error class", () => {
  for (const { input, error } of v.invalid) assert.throws(() => codec.decode(input), e => e.code === error, JSON.stringify(input));
});
