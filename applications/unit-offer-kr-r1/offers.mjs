// Read-only KR offer. The authenticated host supplies the current head and clock.
import { hash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pin } from '../../conformance/shared-meanings.mjs';

export const PROFILE = 'urn:displaygent:unit-offer-kr';
export const PIN = 'c9235ceccdf1c867bb5894540e2a8efe9ff503136b482a0bbb32e7bce2f524ab';

function requireValue(ok) {
  if (!ok) throw new TypeError('invalid or unavailable KR offer');
}

const array = (v, n) => Array.isArray(v) && v.length === n;
const uint = v => Number.isInteger(v) && v >= 0 && v <= 4294967295 && !Object.is(v, -0);
const atom = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9._/-]{0,47}$/.test(s);
const text = (s, max) => typeof s === 'string' && s.length > 0 && s.isWellFormed() &&
  Buffer.byteLength(s) <= max && !/^ | $|[|\u0000-\u001f\u007f-\u009f\u2028\u2029]/u.test(s);
const marker = v => ['_', '?', '~', '!'].includes(v);
const decoder = new TextDecoder('utf-8', {fatal: true, ignoreBOM: true});
requireValue(pin(JSON.parse(decoder.decode(readFileSync(new URL('book.json', import.meta.url))))) === PIN);

export function encode(value) {
  return Buffer.from(JSON.stringify(value));
}

export function tombstone(issuer, revision) {
  requireValue(atom(issuer) && uint(revision) && revision > 0);
  return ['D', issuer, 'kr', revision, PIN, '', '', 0, 0];
}

export function publish(input) {
  requireValue(array(input, 9));
  const [issuer, zone, revision, issued, until, expires, columns, items, shipping] = input;
  const head = tombstone(issuer, revision);
  requireValue(zone === 'kr' && uint(expires) && expires === 0 && array(columns, 0));
  requireValue(uint(issued) && uint(until) && issued < until && text(shipping, 512));
  requireValue(array(items, 1) && array(items[0], 5));
  const [sku, at, source, details, values] = items[0];
  requireValue(atom(sku) && uint(at) && at <= issued && until <= at + 86400);
  requireValue(text(source, 512) && array(details, 0) && array(values, 6));
  const [title, variant, currency, price, fee, stock] = values;
  requireValue(text(title, 256) && atom(variant) && currency === 'KRW');
  requireValue((uint(price) || marker(price)) && (uint(fee) || marker(fee)));
  requireValue((uint(stock) && stock <= 1) || marker(stock));
  const body = [issued, shipping, [[sku, at, source, [], [...values]]]];
  head[7] = until;
  head[6] = hash('sha256', encode([...head.slice(0, 6), until, 0, body]));
  return {profile: PROFILE, version: 'r1', head, body};
}

export class Reader {
  #issuer; #head; #body; #clock = 0; #conflict = false;

  constructor(owner, issuer) {
    requireValue(atom(owner) && atom(issuer) && owner !== issuer);
    this.#issuer = issuer;
  }

  // Never supply the packet's head here. Only the independent host can approve a revision.
  advance(head, now) {
    requireValue(array(head, 9) && uint(now) && now >= this.#clock);
    const [format, issuer, zone, revision, pin, map, digest, until, auth] = head;
    requireValue(format === 'D' && issuer === this.#issuer && zone === 'kr' && pin === PIN);
    requireValue(uint(revision) && revision > 0 && map === '' && uint(until) && uint(auth) && auth === 0);
    requireValue(typeof digest === 'string' && (until ? /^[0-9a-f]{64}$/.test(digest) : digest === ''));
    this.#clock = now;
    const prior = this.#head;
    requireValue(!prior || revision >= prior[3]);
    if (!prior || revision > prior[3]) {
      this.#head = [...head];
      this.#body = undefined;
      this.#conflict = false;
    } else if (prior.some((v, i) => v !== head[i])) {
      this.#conflict = true;
      this.#body = undefined;
    }
    requireValue(!this.#conflict);
    if (now >= until) {
      this.#body = undefined;
      return until ? 'expired' : 'revoked';
    }
    return this.#body ? 'active' : 'pending';
  }

  install(head, now, wire) {
    requireValue(this.advance(head, now) === 'pending');
    requireValue(Buffer.isBuffer(wire) && wire.length > 0 && wire.length <= 65536);
    const body = JSON.parse(decoder.decode(wire))?.body;
    requireValue(array(body, 3));
    const [issued, shipping, items] = body;
    const checked = publish([this.#issuer, 'kr', head[3], issued, head[7], 0, [], items, shipping]);
    requireValue(issued <= now && checked.head[6] === head[6] && encode(checked).equals(wire));
    this.#body = checked.body;
    return 1;
  }

  read(head, now, sku, variant, cap) {
    requireValue(this.advance(head, now) === 'active' && uint(cap));
    const [, shipping, [[key, observed, source, , values]]] = this.#body;
    requireValue(key === sku && values[1] === variant);
    const [, , , price, fee, stock] = values;
    const total = uint(price) && uint(fee) ? price + fee : '?';
    const fail = stock === 0 || (uint(price) && price > cap) || (uint(fee) && fee > cap) ||
      (total !== '?' && total > cap);
    const decision = fail ? 'no' : total === '?' || stock !== 1 ? 'hold' : 'yes';
    return [this.#issuer, 'kr', head[3], key, observed, source, shipping, [], [...values], total, decision, 0];
  }
}

