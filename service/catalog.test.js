import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {searchSchema, search, record} from './catalog.js';

const data = JSON.parse(readFileSync(new URL('../_site/api/v1/catalog.json', import.meta.url)));
const lookup = args => search(data, searchSchema.parse(args));
test('Pando is grouped, with individual checkpoints retrievable by ID and pinned URL', () => {
  const group = lookup({family:'pando'});
  assert.equal(group.total,1);
  assert.equal(group.results[0].matched,data.families.pando.total_records);
  const id = 'pando-movie-pick-freeform-goodrat-20260319-203630-7-d4';
  const card = record(data,id);
  for (const q of [id,card.links.Weights]) assert.equal(lookup({q}).results[0].id,id);
  assert.equal(card.links.Paper,'https://arxiv.org/abs/2604.11061');
  assert.match(card.links.Weights,/e699ad9ea7100d5e688bda5e5fb925b4d107f127\/movie_pick_d4_it_lora8_20260319_203630_7$/);
});
test('filters, pagination and misses', () => {
  const args = {family:'pando',view:'records',limit:2,resource:'Weights'};
  const first = lookup(args);
  const second = lookup({...args,offset:first.next_offset});
  assert.equal(new Set([...first.results,...second.results].map(c=>c.id)).size,4);
  assert.deepEqual(lookup({...args,type:'Swarm'}),{total:0,next_offset:null,results:[]});
  assert.equal(record(data,'missing'),null);
  assert.equal(searchSchema.safeParse({limit:-1}).success,false);
});
