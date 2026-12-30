// Shared meanings reference encoder and validator, Node.js 24+.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const id = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9._/-]{0,47}$/.test(s);
const digest = s => typeof s === 'string' && /^[0-9a-f]{64}$/.test(s);
const record = x => x !== null && typeof x === 'object' &&
  [Object.prototype, null].includes(Object.getPrototypeOf(x));
const list = (a, min, max = min) => Array.isArray(a) && a.length >= min && a.length <= max;
const text = (s, limit) => typeof s === 'string' && s.length > 0 && s.isWellFormed() &&
  Buffer.byteLength(s) <= limit && !/^ | $|[\u0000-\u001f\u007f-\u009f\u2028\u2029]/u.test(s);
const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });

export function pin(book) {
  assert(list(book, 3));
  const [urn, revision, entries] = book;
  assert(typeof urn === 'string' && /^urn:[a-z0-9][a-z0-9.-]{0,30}:[a-z0-9][a-z0-9.-]{0,46}$/.test(urn));
  assert(id(revision) && list(entries, 1, 16));
  const codes = new Set(), definitions = new Set();
  for (const entry of entries) {
    assert(list(entry, 3));
    const [code, definition, labels] = entry;
    assert(id(code) && !codes.has(code) && text(definition, 256) && !definitions.has(definition));
    assert(list(labels, 1, 12) && new Set(labels).size === labels.length);
    for (const label of labels) assert(text(label, 64));
    codes.add(code);
    definitions.add(definition);
  }

  // RFC 8949 deterministic CBOR. Only definite arrays and UTF-8 strings occur here.
  const hash = createHash('sha256');
  function encode(value) {
    const array = Array.isArray(value);
    const base = array ? 0x80 : 0x60;
    const n = array ? value.length : Buffer.byteLength(value);
    hash.update(Buffer.from(n < 24 ? [base + n] :
      n < 256 ? [base + 24, n] : [base + 25, n >> 8, n & 255]));
    if (array) value.forEach(encode);
    else hash.update(value);
  }
  encode(book);
  return hash.digest('hex');
}

function pairKey(codes, lang, literal, code) {
  assert(id(lang) && text(literal, 64) && codes.has(code));
  return JSON.stringify([lang, literal]);
}

function validatedTerms(terms, codes) {
  assert(list(terms, 1, 256));
  const rows = new Map();
  for (const term of terms) {
    assert(list(term, 5));
    const [lang, literal, code, source, receipt] = term;
    const pair = pairKey(codes, lang, literal, code);
    assert(id(source) && digest(receipt) && !rows.has(pair));
    rows.set(pair, [lang, literal, code, source, receipt]);
  }
  return rows;
}

// Encoding checks syntax only. Trust and source permissions belong to check().
export function issue(book, issuer, domain, until, terms) {
  assert(id(issuer) && id(domain) && Number.isSafeInteger(until) && until > 0);
  const hash = pin(book);
  const codes = new Set(book[2].map(entry => entry[0]));
  const wire = Buffer.from(JSON.stringify({
    issuer, domain, book: hash, version: book[1], until, authority: 0,
    terms: [...validatedTerms(terms, codes).values()]
  }));
  assert(wire.length <= 65536);
  return wire;
}

function parse(wire) {
  assert(Buffer.isBuffer(wire) && wire.length >= 1 && wire.length <= 65536);
  const raw = decoder.decode(wire); // Preserve a leading BOM so JSON.parse rejects it.
  const value = JSON.parse(raw, (_, v, { source }) => {
    if (typeof v === 'number') assert(Number.isSafeInteger(v) && /^(0|[1-9][0-9]*)$/.test(source));
    return v;
  });
  // Valid messages have seven top-level members and no other objects.
  // Count before relying on parsed keys so escaped duplicate names also fail.
  let quoted = false, members = 0;
  for (let i = 0; i < raw.length; i++) {
    if (quoted && raw[i] === '\\') i++;
    else if (raw[i] === '"') quoted = !quoted;
    else if (!quoted && raw[i] === ':') members++;
  }
  const keys = ['issuer', 'domain', 'book', 'version', 'until', 'authority', 'terms'];
  assert(record(value) && members === keys.length && keys.every(k => Object.hasOwn(value, k)));
  return value;
}

export function check(wire, book, context) {
  const msg = parse(wire);
  assert(record(context));
  const { owner, issuer, domain, version, at, until, hash, sources, seen, known } = context;
  assert([owner, issuer, domain, version].every(id) && owner !== issuer);
  assert(context.book === pin(book) && version === book[1]);
  for (const key of ['issuer', 'domain', 'book', 'version', 'until']) assert.equal(msg[key], context[key]);
  assert(msg.authority === 0 && Number.isSafeInteger(at) && Number.isSafeInteger(until) && 0 <= at && at < until);
  assert(hash === createHash('sha256').update(wire).digest('hex'));
  assert(Array.isArray(seen) && !seen.includes(hash));
  for (const previous of seen) assert(digest(previous));
  assert(record(sources));
  for (const [source, languages] of Object.entries(sources)) {
    assert(id(source) && Array.isArray(languages));
    for (const lang of languages) assert(id(lang));
  }

  const codes = new Set(book[2].map(entry => entry[0]));
  const trusted = new Map();
  assert(Array.isArray(known));
  for (const triple of known) {
    assert(list(triple, 3));
    const pair = pairKey(codes, ...triple);
    assert(!trusted.has(pair));
    trusted.set(pair, triple[2]);
  }
  const result = [];
  for (const [pair, [lang, literal, code, source]] of validatedTerms(msg.terms, codes)) {
    assert(Object.hasOwn(sources, source) && sources[source].includes(lang));
    assert(!trusted.has(pair) || trusted.get(pair) === code);
    result.push([lang, literal, code]);
  }
  return result;
}

if (import.meta.main) {
  assert(process.argv.length === 3, 'Usage: node shared-meanings.mjs <fixture.json>');
  const { book, context, wire, expected } = JSON.parse(decoder.decode(readFileSync(process.argv[2])));
  assert(typeof wire === 'string' && wire.isWellFormed());
  const result = check(Buffer.from(wire), book, context);
  assert.deepEqual(result, expected);
  console.log(JSON.stringify(result));
}
