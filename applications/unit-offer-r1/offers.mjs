// Single-unit, read-only receiver. Identity, approval, clock and storage belong to the host.
import { hash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pin, issue, check } from './standard/shared-meanings.mjs';

function requireValue(ok) {
  if (!ok) throw new TypeError('invalid or unavailable offer');
}
const array = (v, n, m = n) => Array.isArray(v) && v.length >= n && v.length <= m;
const uint = v => Number.isInteger(v) && v >= 0 && v <= 4294967295 && !Object.is(v, -0);
const id = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9._/-]{0,47}$/.test(s);
const digest = s => typeof s === 'string' && /^[a-f0-9]{64}$/.test(s);
const text = (s, n) => typeof s === 'string' && s.length > 0 && s.isWellFormed() &&
  Buffer.byteLength(s) <= n && !/^ | $|[|\u0000-\u001f\u007f-\u009f\u2028\u2029]/u.test(s);
const bytes = value => Buffer.from(JSON.stringify(value));
const sha = b => hash('sha256', b);
const decoder = new TextDecoder('utf-8', {fatal: true, ignoreBOM: true});
const currency = Object.freeze({gb: 'GBP', jp: 'JPY', au: 'AUD'});
const domain = 'unit-offer.field';
const book = JSON.parse(decoder.decode(readFileSync(new URL('book.json', import.meta.url))));
export const PIN = 'da41443e842cce56cefd5db131925abfb70f564be1d1bb1e98a26cdd645dbd62';
requireValue(pin(book) === PIN);
const codes = book[2].map(entry => entry[0]);
const markers = new Set(['_', '?', '~', '!']);
const identity = [0, 1, 2, 3, 4, 5];

function wire(b) {
  requireValue(Buffer.isBuffer(b) && b.length > 0 && b.length <= 65536);
  return b;
}

const standard = Object.freeze({
  format: 'D', bookPin: PIN,
  encode(issuer, until, columns) {
    return issue(book, issuer, domain, until, columns.map(([local, code]) =>
      ['zxx', local, code, issuer, sha(bytes([issuer, domain, local, code]))]));
  },
  decode(b, owner, issuer, at, approved) {
    const {until} = JSON.parse(decoder.decode(b));
    const terms = check(b, book, {owner, issuer, domain, at, until, hash: approved,
      book: PIN, version: book[1], sources: {[issuer]: ['zxx']}, known: [], seen: []});
    return [until, terms.map(([, local, code]) => [local, code])];
  }
});

function scope(issuer, zone, codec) {
  requireValue(id(issuer) && typeof zone === 'string' && Object.hasOwn(currency, zone));
  requireValue(['D', 'J'].includes(codec.format) && digest(codec.bookPin));
}

// Each position lists the canonical index of its local value.
function order(columns, expires, until) {
  requireValue(array(columns, 6) && uint(expires) && expires >= until);
  const seen = new Set(), positions = [];
  for (const col of columns) {
    requireValue(array(col, 2) && id(col[0]) && !seen.has(col[0]) && codes.includes(col[1]));
    seen.add(col[0]);
    positions.push(codes.indexOf(col[1]));
  }
  requireValue(new Set(positions).size === 6);
  return positions;
}

function validate(items, zone, issued, until, shipping) {
  requireValue(uint(issued) && uint(until) && issued < until && text(shipping, 512) && array(items, 1, 24));
  const skus = new Set();
  for (const row of items) {
    requireValue(array(row, 5));
    const [sku, at, source, details, values] = row;
    requireValue(id(sku) && !skus.has(sku) && uint(at) && at <= issued && until <= at + 86400);
    skus.add(sku);
    requireValue(text(source, 512) && array(details, 0, 8) && new Set(details).size === details.length);
    for (const d of details) requireValue(text(d, 256));
    requireValue(array(values, 6));
    const [t, v, c, p, f, s] = values;
    requireValue(text(t, 256) && id(v) && c === currency[zone]);
    requireValue((uint(p) || markers.has(p)) && (uint(f) || markers.has(f)));
    requireValue((uint(s) && s <= 1) || markers.has(s));
  }
}

function bodyHash(h, body) {
  return sha(bytes([...h.slice(0, 6), h[7], h[8], body]));
}

export function publish(input, codec = standard) {
  requireValue(array(input, 9));
  const [issuer, zone, rev, issued, until, expires, cols, items, shipping] = input;
  scope(issuer, zone, codec);
  requireValue(uint(rev) && rev > 0 && array(cols, 0, 6) && uint(expires));
  validate(items, zone, issued, until, shipping);
  const pos = cols.length ? order(cols, expires, until) : identity;
  requireValue(cols.length || expires === 0);
  const binding = cols.length ? wire(codec.encode(issuer, expires, cols)) : Buffer.alloc(0);
  const rows = items.map(([sku, at, src, details, values]) =>
    [sku, at, src, details, pos.map(i => values[i])]);
  const payload = [issued, shipping, rows];
  const head = [codec.format, issuer, zone, rev, codec.bookPin, cols.length ? sha(binding) : '', '', until, 0];
  head[6] = bodyHash(head, payload);
  return {head, binding, body: wire(bytes(payload))};
}

export function tombstone(issuer, zone, rev, codec = standard) {
  scope(issuer, zone, codec);
  requireValue(uint(rev) && rev > 0);
  return [codec.format, issuer, zone, rev, codec.bookPin, '', '', 0, 0];
}

function decide([, , , price, fee, status], cap) {
  const total = uint(price) && uint(fee) ? price + fee : '?';
  if (status === 0 || (uint(price) && price > cap) || (uint(fee) && fee > cap) ||
      (total !== '?' && total > cap)) return [total, 'no'];
  return [total, total === '?' || status !== 1 ? 'hold' : 'yes'];
}

export class Reader {
  #owner; #issuer; #zone; #codec;
  #head; #clock = 0; #conflict = false;
  #plan; #rows; #shipping;

  constructor(owner, issuer, zone, codec = standard) {
    scope(issuer, zone, codec);
    requireValue(id(owner) && owner !== issuer);
    this.#owner = owner;
    this.#issuer = issuer;
    this.#zone = zone;
    this.#codec = codec;
  }

  // Only call with the current, authenticated host head. Never learn trust from a sender.
  advance(h, now) {
    requireValue(array(h, 9) && uint(now) && now >= this.#clock);
    const [fmt, issuer, zone, rev, pin, mapping, body, until, authority] = h;
    requireValue(fmt === this.#codec.format && issuer === this.#issuer && zone === this.#zone &&
      pin === this.#codec.bookPin && uint(rev) && rev > 0 && uint(authority) && authority === 0 && uint(until));
    requireValue(until > 0 ? digest(body) && (mapping === '' || digest(mapping)) :
      body === '' && mapping === '');
    this.#clock = now;
    const prior = this.#head;
    if (prior) {
      requireValue(rev >= prior[3]);
      if (rev === prior[3] && prior.some((v, i) => v !== h[i])) this.#conflict = true;
    }
    if (!prior || rev > prior[3]) {
      this.#head = [...h];
      this.#conflict = false;
      this.#rows = this.#shipping = undefined;
    }
    if (this.#conflict || until <= now) this.#rows = this.#shipping = undefined;
    if (this.#conflict || !mapping || (this.#plan &&
        (this.#plan.hash !== mapping || this.#plan.expires <= now || this.#plan.expires < until))) {
      this.#plan = undefined;
    }
    requireValue(!this.#conflict);
    if (!until) return 'revoked';
    if (now >= until) return 'expired';
    return this.#rows ? 'active' : 'pending';
  }

  install(h, now, binding, body) {
    requireValue(this.advance(h, now) === 'pending' && Buffer.isBuffer(binding));
    const [, issuer, zone, , , key, expected, until] = h;
    let plan = this.#plan;
    if (key && !plan) {
      requireValue(sha(wire(binding)) === key);
      const [expires, cols] = this.#codec.decode(binding, this.#owner, issuer, now, key);
      const pos = order(cols, expires, until);
      requireValue(this.#codec.encode(issuer, expires, cols).equals(binding));
      plan = {hash: key, expires, indexes: identity.map(i => pos.indexOf(i))};
    } else {
      requireValue(!binding.length);
    }
    const parsed = JSON.parse(decoder.decode(wire(body)));
    requireValue(array(parsed, 3) && array(parsed[2], 1, 24));
    const [issued, shipping, local] = parsed;
    requireValue(uint(issued) && issued <= now);
    const rows = local.map(row => {
      requireValue(array(row, 5) && array(row[4], 6));
      const [sku, at, src, details, values] = row;
      return [sku, at, src, details, plan ? plan.indexes.map(i => values[i]) : values];
    });
    validate(rows, zone, issued, until, shipping);
    requireValue(bytes(parsed).equals(body) && bodyHash(h, parsed) === expected);
    this.#plan = plan;
    this.#shipping = shipping;
    this.#rows = new Map(rows.map(row => [row[0], row]));
    return rows.length;
  }

  read(h, now, sku, variant, cap) {
    requireValue(this.advance(h, now) === 'active' && id(sku) && id(variant) && uint(cap));
    const row = this.#rows.get(sku);
    requireValue(row && row[4][1] === variant);
    const [, at, source, details, values] = row;
    return [this.#issuer, this.#zone, h[3], sku, at, source, this.#shipping, [...details],
      [...values], ...decide(values, cap), 0];
  }
}
