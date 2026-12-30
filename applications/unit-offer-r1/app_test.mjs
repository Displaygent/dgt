import assert from 'node:assert/strict';
import { hash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { Reader } from './offers.mjs';
import { assess } from './decisions.mjs';
import { send, receive } from './demo.mjs';
import { register } from './registration.mjs';

const sample = JSON.parse(readFileSync(new URL('example.json', import.meta.url)));
const {source, approved, reviewer, at, heads, expected, query} = sample;
const encode = x => Buffer.from(JSON.stringify(x));
const pin = b => hash('sha256', b);
assert.equal(pin(encode(source)), approved);
for (const [a,b] of [['1200','1000'],['300','200'],['P-7','P-8'],['blue','red'],['"p"','"f"']]) {
  const edited = Buffer.from(JSON.stringify(source).replace(a,b));
  assert.notEqual(pin(edited),approved);
  assert.throws(() => register(edited,approved,reviewer,at));
}
for (const now of [at-1,heads.native[7]]) assert.throws(() => register(encode(source),approved,reviewer,now));
function* orders(rest) {
  if (rest.length === 0) yield [];
  for (const i of rest) for (const tail of orders(rest.filter(k => k !== i))) yield [i,...tail];
}
let count = 0;
for (const p of orders([0,1,2,3,4,5])) {
  const input = structuredClone(source);
  input[6] = p.map(k => source[6][k]);
  input[7][0][4] = p.map(k => source[7][0][4][k]);
  const raw = encode(input);
  const packet = register(raw,pin(raw),reviewer,at);
  assert.deepEqual(packet.head,heads.native);
  assert.equal(packet.binding.length,0);
  count++;
}
assert.equal(count,720);
for (const kind of ['native','mapped']) {
  const part = send(kind);
  assert.deepEqual(receive(kind,part),expected);
  part.data.ticket = 'different';
  assert.throws(() => receive(kind,part));
}
const h = heads.native, r = new Reader(sample.reader,h[1],h[2]);
r.install(h,at,Buffer.alloc(0),Buffer.from(send('native').data.body));
const batch = qs => qs.map(q => r.read(h,at,...q));
assert.deepEqual(assess(batch,[query],'checkout'),['yes']);
assert.deepEqual(assess(batch,[query],'delivery_free'),['no']);
assert.deepEqual(assess(batch,[query],'money_only'),['yes']);
assert.throws(() => assess(batch,[query],'purchase'));
console.log('Seller, 720 layouts, review, transfer and policies OK');
