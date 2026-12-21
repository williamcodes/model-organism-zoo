import './reproduction.test.js';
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

test('question collections expose cited comparisons and exact starting cards', () => {
  for (const question of ['rules','faking','traits','transfer','collusion']) {
    const groups = lookup({question});
    assert.equal(groups.total,2);
    for (const group of groups.results) {
      const info = group.comparison;
      const first = record(data,info.start);
      assert.equal(first.family,group.id);
      assert.equal(first.links.Paper,info.paper);
      assert.equal(first.evidence,info.example_evidence);
      assert.equal(first.curation.review,'automated');
    }
  }
  assert.equal(lookup({replication:'independent',review:'automated'}).total,0);
  assert.ok(lookup({replication:'linked',view:'records'}).total>=1);
});

test('HTTP handlers and MCP tools use the same local snapshot', async t => {
  const {createServer} = await import('node:http');
  const {default:mcp} = await import('./api/mcp.js');
  const {default:httpSearch} = await import('./api/search.js');
  const {default:httpRecord} = await import('./api/record.js');
  const request = global.fetch;
  t.mock.method(global,'fetch',async url => {
    assert.equal(url,'https://modelorganismzoo.com/api/v1/catalog.json');
    return Response.json(data);
  });
  const res = {setHeader(){return this}, json(value){this.body=value}};
  const args = {question:'faking',availability:'weights-linked'};
  await httpSearch({method:'GET',query:args}, res);
  const hits = res.body;
  assert.equal(hits.total,2);
  const id = hits.results[0].comparison.start;
  await httpRecord({method:'GET',query:{id}}, res);
  assert.equal(res.body.id,id);
  const server = createServer(mcp);
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  t.after(() => server.close());
  async function rpc(method, params) {
    const response = await request('http://127.0.0.1:'+server.address().port+'/mcp',{
      method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json, text/event-stream'},
      body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})
    });
    return response.json();
  }
  const init = await rpc('initialize', {
    protocolVersion:'2025-06-18', capabilities:{}, clientInfo:{name:'test',version:'1'}
  });
  const info = init.result.serverInfo;
  assert.equal(info.title,'Model Organism Zoo (MOZ)');
  assert.equal(info.icons[0].src,'https://modelorganismzoo.com/assets/moz.png');
  async function call(name, inputs) {
    const message = await rpc('tools/call',{name,arguments:inputs});
    return JSON.parse(message.result.content[0].text);
  }
  assert.deepEqual(await call('search_organisms',args),hits);
  assert.deepEqual(await call('get_organism',{id}),res.body);
});

test('release manifests and hardware are searchable without merging distinct revisions', () => {
  const hits = lookup({artifact:'files-listed',view:'records',compute:'single-gpu'});
  assert.ok(hits.total>0);
  for (const result of hits.results) {
    assert.ok(result.links.Weights);
    assert.ok(result.curation.compute_source.includes('arxiv.org/html/'));
    assert.equal(result.curation.artifact,'files-listed');
  }
  assert.equal(lookup({artifact:'restricted',availability:'weights-linked',review:'automated'}).total,0);
});
