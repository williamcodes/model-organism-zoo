import metadata from '../server.json' with {type:'json'};
import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js';
import {StreamableHTTPServerTransport} from '@modelcontextprotocol/sdk/server/streamableHttp.js';
import {z} from 'zod';
import {load, search, record, searchFields} from '../catalog.js';

const readOnly = {readOnlyHint:true, destructiveHint:false, idempotentHint:true, openWorldHint:false};
const reply = value => ({content:[{type:'text', text:JSON.stringify(value)}]});

export default async function handler(req, res) {
  const origin = req.headers.origin;
  if (origin && !['https://modelorganismzoo.com','https://model-organism-zoo-api.vercel.app'].includes(origin)) return res.status(403).end();
  if (req.method !== 'POST') return res.status(405).setHeader('Allow','POST').end();
  const {title, version, icons, websiteUrl} = metadata;
  const server = new McpServer({name:'model-organism-zoo', title, version, icons, websiteUrl});
  server.registerTool('search_organisms', {
    description:'Search research models and agent swarms by behavior, checkpoint ID or weights URL. Groups include comparison counts and automated starting points. Filter with question or curation fields such as reproduction=reproduced (independent behavioral success, exact records), controls=mentioned, evidence=quantified and availability=weights-linked. Use view=records and a family slug to list individual checkpoints.',
    inputSchema:searchFields, annotations:readOnly
  }, async args => reply(search(await load(), args)));
  server.registerTool('get_organism', {
    description:'Get the curated card by exact organism ID, including limitations, canonical Zoo URL, primary paper and available artifact links.',
    inputSchema:{id:z.string().max(100)}, annotations:readOnly
  }, async ({id}) => {
    const card = record(await load(), id);
    return card ? reply(card) : {...reply({error:'Unknown organism'}), isError:true};
  });
  const transport = new StreamableHTTPServerTransport({sessionIdGenerator:undefined, enableJsonResponse:true});
  await server.connect(transport);
  res.once('close', () => server.close());
  await transport.handleRequest(req, res, req.body);
}
