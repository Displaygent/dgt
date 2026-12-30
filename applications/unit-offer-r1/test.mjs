// node test.mjs. The optional comparison codec is injected only by the research harness.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { hash } from 'node:crypto';
import { Reader, publish, tombstone } from './offers.mjs';

export function run(cases, control) {
  let pass = 0, denials = 0;
  for (const {name,format,route,steps} of cases) {
    assert.ok(format === 'D' || (control && format === control.format));
    const codec = format === 'D' ? undefined : control;
    const reader = new Reader(...route,codec);
    const ops = {
      publish(input) {
        const p = publish(input,codec);
        return [p.head,p.binding.toString(),p.body.toString()];
      },
      tombstone: (...args) => tombstone(...args,codec),
      install: (h,n,b,d) => reader.install(h,n,Buffer.from(b),Buffer.from(d)),
      advance: (...args) => reader.advance(...args),
      read: (...args) => reader.read(...args)
    };
    for (const [n,[op,args,expected]] of steps.entries()) {
      assert.ok(Object.hasOwn(ops,op));
      const label = [name,n,op].join(' ');
      if (expected === null) {
        assert.throws(() => ops[op](...args),label);
        denials++;
      } else assert.deepEqual(ops[op](...args),expected,label);
      pass++;
    }
  }
  return {scenarios:cases.length,pass,denials};
}

export function extra(sample,codec) {
  const [owner,issuer,zone] = sample.route;
  const input = structuredClone(sample.steps[0][1][0]);
  const now = input[3], [sku,,,,[,variant]] = input[7][0];
  const {head,binding,body} = publish(input,codec);
  const original = [...head];
  const bad = b => Buffer.concat([b,Buffer.of(0xff,0x80)]);
  for (const user of [issuer,null,'x|y',' ','x\n',1,{},'x'.repeat(49)]) {
    assert.throws(() => new Reader(user,issuer,zone,codec));
  }
  const agent = new Reader(owner,issuer,zone,codec);
  assert.throws(() => agent.install(head,now,binding,bad(body)));
  const forged = [...head];
  forged[5] = hash('sha256',bad(binding));
  assert.throws(() => new Reader(owner,issuer,zone,codec).install(forged,now,bad(binding),body));
  assert.throws(() => agent.install(head,now,binding,Buffer.alloc(65537)));
  agent.install(head,now,binding,body);
  const get = () => agent.read(original,now,sku,variant,1500);
  const first = get();
  const good = structuredClone(first);
  first[7].push('unknown');
  first[8][3] = 0;
  head[3]++;
  body.fill(0);
  binding.fill(0);
  assert.deepEqual(get(),good);
  assert.throws(() => agent.read(original,now,sku,variant,-0));
  assert.throws(() => agent.read(original,now,sku,variant,NaN));
  assert.throws(() => agent.read(original,now,sku,variant,true));
  for (const price of [-0,Infinity,1.5,NaN,true,null]) {
    input[7][0][4][3] = price;
    assert.throws(() => publish(input,codec));
  }
}

if (typeof import.meta.main !== 'boolean') throw Error('This test entry point needs Node.js 24.2.0+');
if (import.meta.main) {
  const cases = JSON.parse(readFileSync(new URL('vectors.json',import.meta.url)));
  const result = run(cases);
  assert.deepEqual(result, {scenarios: 15, pass: 349, denials: 229});
  extra(cases[0]);
  console.log(JSON.stringify(result));
}
