import { z } from 'zod';

import {axes, site} from './search.js';
export {record, search} from './search.js';
let cached;
let expires = 0;
let pending;

export async function load() {
  if (cached && Date.now() < expires) return cached;
  if (!pending) pending = (async () => {
    const response = await fetch(site + '/api/v1/catalog.json', { signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error('Catalog unavailable');
    const data = await response.json();
    cached = data;
    expires = Date.now() + 300000;
    return data;
  })().finally(() => { pending = undefined; });
  return pending;
}

export const searchFields = {
  ...Object.fromEntries(axes.map(k => [k, z.string().min(1).max(40).optional()])),
  reproduction: z.enum(['unattempted','blocked','inconclusive','reproduced','not-reproduced','mixed','stale'])
    .optional().describe('Exact checkpoints only. reproduced requires an independently reviewed behavioral success.'),
  question: z.enum(['rules','faking','transfer','traits','collusion']).optional(),
  q: z.string().max(600).default(''),
  family: z.string().max(150).optional().describe('Family slug, such as pando'),
  type: z.enum(['LLM','Swarm']).optional(),
  resource: z.enum(['Paper','Code','Weights','Evaluation','Dataset','Project','Independent replication']).optional(),
  view: z.enum(['families','records']).default('families'),
  offset: z.coerce.number().int().min(0).default(0),
  limit: z.coerce.number().int().min(1).max(50).default(10)
};
export const searchSchema = z.object(searchFields).strict();
