// Local half of verify.py. This process accepts synthetic test data only.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { Reader, publish, encode, tombstone } from './offers.mjs';

const {owner, issuer, records, invalid, sequences} = JSON.parse(readFileSync(0, 'utf8'));
assert.throws(() => new Reader(issuer, issuer));
for (const value of invalid) assert.throws(() => publish(value));
const encoded = records.map(value => encode(publish(value)).toString('hex'));
for (const steps of sequences) {
  const reader = new Reader(owner, issuer);
  for (const [name, args, expected] of steps) {
    const [head, now, hex] = args;
    const check = {
      install: () => reader.install(head, now, Buffer.from(hex, 'hex')),
      advance: () => reader.advance(...args),
      read: () => reader.read(...args),
      tombstone: () => tombstone(...args)
    }[name];
    assert.equal(typeof check, 'function');
    if (expected === null) assert.throws(check);
    else assert.deepStrictEqual(check(), expected);
  }
}
process.stdout.write(JSON.stringify(encoded));

