import test from 'node:test';
import assert from 'node:assert/strict';
import {search, record} from './search.js';

test('behavior filter returns only exact matching checkpoints, even in family view', () => {
  const cards = ['reproduced','unattempted','not-reproduced','mixed','stale','blocked','inconclusive',undefined]
    .map((reproduction, i) => ({id:'toy-'+i, name:'Toy', tags:[], family:'toy', links:{},
      curation:{reproduction, prescreen:'review-recipe', replication:'linked'}}));
  const data = {cards, families:{toy:{name:'Toy'}}};
  const query = args => search(data,{q:'', view:'families', limit:10, offset:0, ...args});
  assert.equal(query({}).results[0].matched, cards.length);
  assert.equal(query({view:'records'}).total, cards.length);
  const args = {reproduction:'reproduced'};
  assert.deepEqual(query(args).results.map(r=>r.id), ['toy-0']);
  assert.equal(query({...args,q:'toy-1'}).total, 0);
  assert.equal(query({...args,prescreen:'gaps'}).total, 0);
  assert.equal(query({...args,family:'toy',view:'records'}).total, 1);
  assert.equal(record(data,'toy-1').curation.reproduction,'unattempted');
  assert.equal(query({...args, q:'missing'}).total, 0);
  cards.shift();
  assert.equal(query(args).total, 0);
});
