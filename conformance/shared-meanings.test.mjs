import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { check, issue, pin } from './shared-meanings.mjs';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const fixtures = ['offer', 'context', 'discovery', 'status'].map(name =>
  JSON.parse(readFileSync(new URL('../examples/shared-' + name + '.json', import.meta.url), 'utf8')));
const [offer, contextual] = fixtures;
const base = JSON.parse(offer.wire);
const triple = offer.expected[0];
const row = base.terms[0];

// Pass bytes as hex over a local pipe so even malformed UTF-8 reaches both validators unchanged.
function python(batch) {
  const driver = `
import json, sys
sys.path.insert(0, '.')
from shared_meanings import pin, check, issue
results = []
for op, args in json.load(sys.stdin):
    try:
        if op == 'check':
            args[0] = bytes.fromhex(args[0])
            result = check(*args)
        elif op == 'issue':
            result = issue(*args).hex()
        elif op == 'pin':
            result = pin(*args)
        else:
            raise RuntimeError(op)
    except ValueError:
        result = None
    results.append(result)
print(json.dumps(results))
`;
  const run = spawnSync(process.env.DGT_PYTHON || (process.platform === 'win32' ? 'py' : 'python3'),
    ['-I', '-B', '-S', '-X', 'utf8', '-c', driver], {
      cwd: new URL('.', import.meta.url), input: JSON.stringify(batch), encoding: 'utf8', maxBuffer: 4194304
    });
  if (run.error) throw run.error;
  assert.equal(run.status, 0, run.stderr);
  return JSON.parse(run.stdout);
}

test('dictionary pin from fixed CBOR bytes', () => {
  const book = ['urn:a:b', '1', [['a', 'b', ['c']]]];
  const expected = sha(Buffer.from('836775726e3a613a626131818361616162816163', 'hex'));
  assert.equal(expected, '2963d54832a95f0f00b874954c1ec47737af27d5699ad030cf94a010e234e5d0');
  assert.equal(pin(book), expected);
  assert.deepEqual(python([['pin', [book]]]), [expected]);
});

test('Node to Python and Python to Node for all four domains', () => {
  const cases = fixtures.map(({ book, context, wire, expected }) => {
    const { issuer, domain, until, terms } = JSON.parse(wire);
    const args = [book, issuer, domain, until, terms];
    const bytes = issue(...args);
    assert.deepEqual(bytes, Buffer.from(wire));
    return { args, bytes, book, context, expected };
  });
  const pyIssued = python(cases.map(c => ['issue', c.args]));
  const pyRead = python(cases.map(c => ['check', [c.bytes.toString('hex'), c.book, c.context]]));
  cases.forEach(({ bytes, book, context, expected }, i) => {
    const fromPython = Buffer.from(pyIssued[i], 'hex');
    assert.deepEqual(fromPython, bytes);
    assert.deepEqual(check(fromPython, book, context), expected);
    assert.deepEqual(pyRead[i], expected);
  });
});

test('only an exact reviewed relation can use the binding', () => {
  const { wire, book, context } = contextual;
  const accepted = check(Buffer.from(wire), book, context);
  // These are complete expressions selected by an author, never substrings of free text.
  function lookup(domain, language, phrase) {
    if (domain !== context.domain) return undefined;
    return accepted.find(([lang, text]) => language === lang && phrase === text)?.[2];
  }
  assert.equal(lookup(context.domain, 'en-GB', 'violet probe lead'), 'cable');
  for (const expression of ['lead', 'Violet Probe Lead', 'adapter without a violet probe lead']) {
    assert.equal(lookup(context.domain, 'en-GB', expression), undefined);
  }
  assert.equal(lookup('electronics.required-accessory', 'en-GB', 'violet probe lead'), undefined);
  assert.equal(lookup(context.domain, 'en-US', 'violet probe lead'), undefined);
});

const checks = [];
function receive(name, raw, edits = {}, expected = null, book = offer.book) {
  const bytes = Buffer.from(raw);
  // Re-pin the test input so malformed documents must fail for their own reasons.
  const context = { ...offer.context, hash: sha(bytes), ...edits };
  checks.push([name, bytes, book, context, expected]);
}
function message(name, changes, edits, expected) {
  receive(name, JSON.stringify({ ...base, ...changes }), edits, expected);
}
function term(name, i, value) {
  message(name, { terms: [row.with(i, value)] });
}

receive('valid bytes', offer.wire, {}, [triple]);
receive('known pair with matching code', offer.wire, { known: [triple] }, [triple]);
receive('raw size limit', offer.wire.padEnd(65536 - (Buffer.byteLength(offer.wire) - offer.wire.length)), {}, [triple]);
receive('over size limit', offer.wire.padEnd(65537 - (Buffer.byteLength(offer.wire) - offer.wire.length)));
receive('empty input', '');
receive('invalid UTF-8', Buffer.concat([Buffer.from(offer.wire), Buffer.of(0xff)]));
receive('BOM', '\ufeff' + offer.wire);
receive('duplicate field', '{"issuer":"short",' + offer.wire.slice(1));
receive('escaped duplicate', '{"iss\\u0075er":"short",' + offer.wire.slice(1));
receive('wrong envelope', JSON.stringify([base]));
receive('truncated', offer.wire.slice(0, -1));
receive('trailing data', offer.wire + '{}');
receive('missing authority', offer.wire.replace('"authority":0,', ''));
receive('negative zero', offer.wire.replace('"authority":0', '"authority":-0'));
receive('exponent', offer.wire.replace('"until":100', '"until":1e2'));
receive('fraction', offer.wire.replace('"until":100', '"until":100.0'));
receive('lone surrogate', offer.wire.replace(row[1], '\\ud800'));
receive('unapproved formatting', offer.wire + ' ', { hash: offer.context.hash });
receive('changed pin', offer.wire, {}, null, [offer.book[0], 'r1', offer.book[2].toReversed()]);
receive('duplicate code', offer.wire, {}, null, [offer.book[0], 'r1', [offer.book[2][0], offer.book[2][0]]]);
for (const [name, changed] of [
  ['unknown property', { grant: false }], ['wrong issuer', { issuer: 'z' }],
  ['different domain', { domain: 'work.status' }], ['version mismatch', { version: 'r2' }],
  ['authority escalation', { authority: 1 }], ['boolean authority', { authority: false }],
  ['unsafe time', { until: 2 ** 53 }], ['changed expiry', { until: 101 }],
  ['empty terms', { terms: [] }], ['duplicate pair', { terms: [row, row] }],
  ['conflicting pair', { terms: [row, row.with(2, 'k2')] }],
  ['invalid last row rejects all', { terms: [row, row.with(1, 'x').with(2, 'absent')] }],
  ['wrong row length', { terms: [row.slice(0, 4)] }]
]) message(name, changed);
for (const [name, changes] of [
  ['expired', { at: base.until }], ['invalid clock', { at: -1 }], ['boolean clock', { at: true }],
  ['self-approval', { owner: base.issuer }], ['unapproved source', { sources: {} }],
  ['other language', { sources: { C: ['fr'] } }], ['replay', { seen: [offer.context.hash] }],
  ['malformed seen', { seen: ['x'] }], ['known conflict', { known: [triple.with(2, 'k2')] }],
  ['duplicate known', { known: [triple, triple] }], ['unknown prior code', { known: [triple.with(2, 'x')] }]
]) receive(name, offer.wire, changes);
term('unapproved language', 0, 'en');
term('unknown code', 2, 'k3');
term('unapproved source ID', 3, 'constructor');
term('invalid receipt', 4, 'A'.repeat(64));
for (const literal of ['', ' x', 'x ', 'a\nb', 'a\u0080b', 'a\u2028b', 'a\u2029b', '가'.repeat(22)]) {
  term('invalid text ' + JSON.stringify(literal), 1, literal);
}
const many = Array.from({ length: 257 }, (_, i) => row.with(1, String(i)));
message('256 terms', { terms: many.slice(0, 256) }, {}, many.slice(0, 256).map(t => t.slice(0, 3)));
message('257 terms', { terms: many });
const exact = [row.with(1, '😀'.repeat(16)), row.with(1, 'é'), row.with(1, 'e\u0301'), row.with(1, 'a:"\\')];
message('UTF-8 limit and exact Unicode', { terms: exact }, {}, exact.map(t => t.slice(0, 3)));

test('both readers agree with ' + checks.length + ' predetermined outcomes', () => {
  const results = python(checks.map(([, bytes, book, context]) =>
    ['check', [bytes.toString('hex'), book, context]]));
  checks.forEach(([name, bytes, book, context, expected], i) => {
    if (expected === null) assert.throws(() => check(bytes, book, context), name);
    else assert.deepEqual(check(bytes, book, context), expected, name);
    assert.deepEqual(results[i], expected, name);
  });
});

test('independent senders enforce the same bounds before encoding', () => {
  const args = [offer.book, base.issuer, base.domain, base.until, [row]];
  const invalid = [args.with(1, ''), args.with(2, 'no spaces'), args.with(3, true), args.with(3, 0),
    args.with(3, 2 ** 53), args.with(4, [row, row]), args.with(4, many), args.with(4, [row.with(2, 'bad')]),
    args.with(4, [row.with(1, '😀'.repeat(17))]), args.with(4, [row.with(4, '')])];
  for (const x of invalid) assert.throws(() => issue(...x));
  assert.deepEqual(python(invalid.map(x => ['issue', x])), invalid.map(() => null));
});
