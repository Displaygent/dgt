// In-process sample or the opposite endpoint of demo.py. No external connections.
import {readFileSync} from 'node:fs';
import {register} from './registration.mjs';
import {Reader} from './offers.mjs';

const example = JSON.parse(readFileSync(new URL('example.json', import.meta.url)));
const extension = 'urn:displaygent:unit-offer:r1';
const json = JSON.stringify;
function ensure(ok) { if (!ok) throw Error('unavailable'); }
function head(kind) {
  ensure(kind === 'native' || kind === 'mapped');
  return example.heads[kind];
}

export function send(kind) {
  const {source,approved,reviewer,at} = example;
  const p = register(Buffer.from(json(source)),approved,reviewer,at,{native:kind === 'native'});
  ensure(json(p.head) === json(head(kind)));
  // Untrusted data part. Approval is never carried here.
  return {mediaType:'application/json',data:{
    extension,ticket:'example-7',binding:p.binding.toString(),body:p.body.toString()}};
}

export function receive(kind,part) {
  const h = head(kind), d = part?.data;
  ensure(part.mediaType === 'application/json' && Object.keys(part).length === 2 &&
    d?.extension === extension && d.ticket === 'example-7' && typeof d.binding === 'string' &&
    typeof d.body === 'string' && Object.keys(d).length === 4);
  ensure(d.binding.isWellFormed() && d.body.isWellFormed());
  const buyer = new Reader(example.reader,h[1],h[2]);
  buyer.install(h,example.at,Buffer.from(d.binding),Buffer.from(d.body));
  return buyer.read(h,example.at,...example.query);
}

if (typeof import.meta.main !== 'boolean') throw Error('This example needs Node.js 24.2.0+');
if (import.meta.main) {
  const [op='demo',kind='native'] = process.argv.slice(2);
  let result;
  if (op === 'send') result = send(kind);
  else if (op === 'receive') {
    const text = new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(readFileSync(0));
    const part = JSON.parse(text);
    ensure(text === json(part));
    result = receive(kind,part);
  } else {
    ensure(op === 'demo');
    result = receive(kind,send(kind));
    ensure(json(result) === json(example.expected));
  }
  process.stdout.write(json(result)+'\n');
}
