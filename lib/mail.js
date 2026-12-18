// lib/mail.js  Envío del código con Resend.
// MAIL_FROM: mientras no verifiques un dominio propio de CotizAvanza en Resend, no lo definas: se usa el remitente de pruebas
// (solo entrega al correo de TU cuenta de Resend). Con dominio verificado: 'CotizAvanza <codigos@tudominio.com>'.
export async function sendCode(email, code) {
  const key = process.env.RESEND_API_KEY;
  if (!key) throw new Error('Falta RESEND_API_KEY');
  const from = process.env.MAIL_FROM || 'CotizAvanza <onboarding@resend.dev>';
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      from, to: [email],
      subject: 'Tu código de CotizAvanza: ' + code,
      text: 'Tu código para entrar a CotizAvanza es ' + code + '.\nVence en 10 minutos. Si no lo pediste, ignora este mensaje.',
      html: '<p>Tu código para entrar a <b>CotizAvanza</b> es:</p><p style="font-size:28px;letter-spacing:6px"><b>' + code + '</b></p><p>Vence en 10 minutos. Si no lo pediste, ignora este mensaje.</p>'
    }),
    signal: AbortSignal.timeout(10000)
  });
  if (!r.ok) throw new Error('Resend ' + r.status + ': ' + (await r.text()).slice(0, 200));
}
