// api/hotmart.js  Webhook de Hotmart para CotizAvanza (URL propia, HOTTOK propio, tabla propia cz_payments).
// Variables: CZ_HOTMART_HOTTOK, CZ_OFFER_MONTHLY, CZ_OFFER_ANNUAL (códigos de oferta; se aceptan varios separados por coma).
//  - PURCHASE_APPROVED / PURCHASE_COMPLETE  -> da acceso (31 días mensual, 366 anual, +3 días de margen para reintentos de cobro)
//  - PURCHASE_REFUNDED / PURCHASE_CHARGEBACK -> quita ese pago (aunque llegue antes que la compra)
//  - Cualquier otro evento (cancelación de suscripción, pendiente, boleto/OXXO generado...) se ignora: el periodo ya pagado se respeta.
// Idempotente: la misma transacción repetida no suma nada. Responde 200 salvo si falta configuración o falla la base (Hotmart reintenta).
import { timingSafeEqual } from 'node:crypto';
import { rpc } from '../lib/db.js';
import { EMAIL_RE, jsonBody } from '../lib/auth.js';

const PAID = new Set(['PURCHASE_APPROVED', 'PURCHASE_COMPLETE']);
const REFUND = new Set(['PURCHASE_REFUNDED', 'PURCHASE_CHARGEBACK']);
const list = (v) => String(v || '').split(',').map((x) => x.trim()).filter(Boolean);
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });
  const expected = process.env.CZ_HOTMART_HOTTOK;
  const monthly = list(process.env.CZ_OFFER_MONTHLY), annual = list(process.env.CZ_OFFER_ANNUAL);
  if (!expected || (!monthly.length && !annual.length)) {
    console.error('[hotmart] faltan CZ_HOTMART_HOTTOK o CZ_OFFER_MONTHLY / CZ_OFFER_ANNUAL');
    return res.status(500).json({ error: 'sin configurar' });
  }
  const b = jsonBody(req) || {};
  const tok = req.headers['x-hotmart-hottok'] || b.hottok || '';
  if (!tok || !same(tok, expected)) return res.status(401).json({ error: 'hottok' });

  const event = String(b.event || '');
  const d = b.data || {};
  const p = d.purchase || {};
  const tx = String(p.transaction || '');
  const email = String((d.buyer && d.buyer.email) || '').trim().toLowerCase();
  const offer = String((p.offer && p.offer.code) || '');
  const kind = PAID.has(event) ? 'paid' : REFUND.has(event) ? 'refund' : null;
  if (!kind) return res.status(200).json({ ignored: 'evento' });
  if (!tx || !EMAIL_RE.test(email)) { console.error('[hotmart] evento sin transacción o correo', event); return res.status(200).json({ ignored: 'datos' }); }

  let days = 0;
  if (monthly.includes(offer)) days = 31 + 3;
  else if (annual.includes(offer)) days = 366 + 3;
  else if (kind === 'paid') { console.error('[hotmart] oferta desconocida', offer, tx); return res.status(200).json({ ignored: 'oferta' }); }

  const ms = Number(p.approved_date);
  const approved = new Date(Math.min(Number.isFinite(ms) && ms > 0 ? ms : Date.now(), Date.now()));
  try {
    const r = await rpc('cz_apply_payment', { p_email: email, p_tx: tx, p_kind: kind, p_offer: offer, p_approved: approved.toISOString(), p_days: days });
    return res.status(200).json({ ok: true, result: r });
  } catch (e) {
    console.error('[hotmart]', e.message);
    return res.status(500).json({ error: 'servidor' });
  }
}
