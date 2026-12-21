import {load, search, searchSchema} from '../catalog.js';

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  if (req.method !== 'GET') return res.status(405).setHeader('Allow','GET').end();
  const parsed = searchSchema.safeParse(req.query);
  if (!parsed.success) return res.status(400).json({error:parsed.error.issues});
  try {
    const result = search(await load(), parsed.data);
    res.setHeader('Cache-Control','public, s-maxage=300').json(result);
  } catch {
    res.status(503).json({error:'Catalog temporarily unavailable'});
  }
}
