// A neutral read-only registry client for one isolated discovery trial.
import {appendFileSync} from 'node:fs';
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StreamableHTTPClientTransport} from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js';
import {StdioServerTransport} from '@modelcontextprotocol/sdk/server/stdio.js';
import {z} from 'zod';

const server = new McpServer({name:'registry-client', version:'1.0.0'});
const listed = new Map();
const connected = new Map();
const reply = value => ({content:[{type:'text', text:JSON.stringify(value)}]});
function audit(event) {
  appendFileSync(process.argv[2], JSON.stringify(event) + '\n');
}
server.registerTool('search', {
  description:'Search the official public MCP Registry by server-name substring (three or more characters). Results are paginated in registry order.',
  inputSchema:{query:z.string().trim().min(3), cursor:z.string().optional()}
}, async ({query,cursor}) => {
  const url = new URL('https://registry.modelcontextprotocol.io/v0.1/servers');
  url.search = new URLSearchParams({search:query,version:'latest',limit:'30',...(cursor ? {cursor} : {})});
  const response = await fetch(url, {signal:AbortSignal.timeout(12000)});
  if (!response.ok) throw new Error('Registry search returned ' + response.status);
  const data = await response.json();
  const hits = data.servers.map(({server:s}) => {
    const endpoints = (s.remotes || []).filter(r=>r.type==='streamable-http' && r.url.startsWith('https://') && !r.url.includes('{')).map(r=>r.url);
    for (const endpoint of endpoints) listed.set(endpoint,s.name);
    return {name:s.name, description:s.description, endpoints};
  });
  audit({event:'search',query,hits});
  return reply({hits,next_cursor:data.metadata?.nextCursor});
});
server.registerTool('connect', {
  description:'Connect to a listed public HTTPS Streamable HTTP endpoint and list its tools. No authentication or local package installation is available.',
  inputSchema:{endpoint:z.string().url()}
}, async ({endpoint}) => {
  if (!listed.has(endpoint)) throw new Error('Select an endpoint returned by registry search.');
  const client = new Client({name:'research-reader',version:'1.0.0'});
  await client.connect(new StreamableHTTPClientTransport(new URL(endpoint)));
  const {tools} = await client.listTools();
  connected.set(endpoint,{client,tools});
  audit({event:'connected',endpoint,tools:tools.map(t=>t.name)});
  return reply(tools.map(({name,description,inputSchema,annotations})=>({name,description,inputSchema,readOnly:annotations?.readOnlyHint})));
});
server.registerTool('call', {
  description:'Call a tool advertised as read-only by the connected server.',
  inputSchema:{endpoint:z.string().url(),tool:z.string(),arguments:z.record(z.string(),z.unknown())}
}, async ({endpoint,tool,arguments:args})=>{
  const connection = connected.get(endpoint);
  if (!connection?.tools.some(t=>t.name===tool && t.annotations?.readOnlyHint)) throw new Error('A connected read-only tool is required.');
  const result = await connection.client.callTool({name:tool,arguments:args});
  audit({event:'call',endpoint,tool,args,result});
  return result;
});
await server.connect(new StdioServerTransport());
