import {load, record} from '../catalog.js';
export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin','*');
  if (req.method !== 'GET') return res.status(405).setHeader('Allow','GET').end();
  try {
    const card = record(await load(), req.query.id);
    if (!card) return res.status(404).json({error:'Unknown organism'});
    res.setHeader('Cache-Control','public, s-maxage=300').json(card);
  } catch {
    res.status(503).json({error:'Catalog temporarily unavailable'});
  }
}
