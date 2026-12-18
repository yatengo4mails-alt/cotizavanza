// api/plans.js  GET -> enlaces de pago configurados (públicos). Si falta alguno, la app lo dice en vez de mostrar un botón roto.
// Variables: CZ_CHECKOUT_MONTHLY_URL y CZ_CHECKOUT_ANNUAL_URL (enlaces de pago de Hotmart de cada oferta).
export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'GET') return res.status(405).json({ error: 'Method not allowed' });
  const ok = (u) => (/^https:\/\//i.test(u || '') ? u : null);
  return res.status(200).json({
    monthly: ok(process.env.CZ_CHECKOUT_MONTHLY_URL),
    annual: ok(process.env.CZ_CHECKOUT_ANNUAL_URL)
  });
}
