// Translate the seller's local order once, under a trusted prior review of the whole input.
import { hash } from 'node:crypto';
import { publish, Reader } from './offers.mjs';

const decoder = new TextDecoder('utf-8', {fatal: true, ignoreBOM: true});
function expect(ok) {
  if (!ok) throw new TypeError('unapproved registration');
}

export function register(source, approved, reviewer, now, {native = true, codec} = {}) {
  expect(Buffer.isBuffer(source) && source.length > 0 && source.length <= 131072);
  expect(hash('sha256', source) === approved && typeof native === 'boolean');
  const record = JSON.parse(decoder.decode(source));
  expect(Array.isArray(record) && record.length === 9 && Buffer.from(JSON.stringify(record)).equals(source));
  const [issuer, zone, rev, issued, until, , columns, rows, shipping] = record;
  expect(Array.isArray(columns) && (columns.length === 0 || columns.length === 6));
  expect(Array.isArray(rows) && rows.length >= 1 && rows.length <= 24);
  const codes = [...'tvcpfs'];
  const order = columns.length ? columns.map(c => {
    expect(Array.isArray(c) && c.length === 2);
    return c[1];
  }) : codes;
  expect(codes.every(k => order.includes(k)));
  const canonical = rows.map(row => {
    expect(Array.isArray(row) && row.length === 5 && Array.isArray(row[4]) && row[4].length === 6);
    return [...row.slice(0, 4), codes.map(k => row[4][order.indexOf(k)])];
  });
  const packet = publish([...record.slice(0, 7), canonical, shipping], codec);
  expect(JSON.stringify(JSON.parse(packet.body)[2]) === JSON.stringify(rows));
  const check = new Reader(reviewer, issuer, zone, codec);
  check.install(packet.head, now, packet.binding, packet.body);
  if (native && columns) {
    return publish([issuer, zone, rev, issued, until, 0, [], canonical, shipping], codec);
  }
  return packet;
}
