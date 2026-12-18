import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

type DailyVisit = {
  visit_date: string;
  page_path: string;
  site_language: 'tr' | 'en';
  page_views: number;
};

const pageNames: Record<string, string> = {
  '/': 'Ana sayfa / Home',
  '/credits/': 'Künye / Credits',
  '/dice/': 'Zarlar / Dice',
  '/community/': 'Topluluk / Community',
  '/en/': 'İngilizce kural kitabı / English rulebook',
  '/tr/': 'Türkçe kural kitabı / Turkish rulebook',
};

function escapeHtml(value: string) {
  return value.replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character] ?? character);
}

function yesterdayInIstanbul() {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Europe/Istanbul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date());
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? '';
  const today = `${part('year')}-${part('month')}-${part('day')}`;
  const previousDate = new Date(`${today}T00:00:00.000Z`);
  previousDate.setUTCDate(previousDate.getUTCDate() - 1);
  return previousDate.toISOString().slice(0, 10);
}

function response(body: Record<string, unknown>, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

Deno.serve(async (request) => {
  if (request.method !== 'POST') return response({ error: 'Method not allowed' }, 405);

  const expectedSecret = Deno.env.get('VISIT_CRON_SECRET');
  if (!expectedSecret || request.headers.get('x-cron-secret') !== expectedSecret) {
    return response({ error: 'Unauthorized' }, 401);
  }

  const supabaseUrl = Deno.env.get('SUPABASE_URL');
  const serviceRoleKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
  const resendApiKey = Deno.env.get('RESEND_API_KEY');
  const sender = Deno.env.get('RESEND_FROM_EMAIL');
  const recipient = Deno.env.get('VISIT_REPORT_EMAIL');
  if (!supabaseUrl || !serviceRoleKey || !resendApiKey || !sender || !recipient) {
    return response({ error: 'Email report is not fully configured' }, 503);
  }

  const reportDate = yesterdayInIstanbul();
  const supabase = createClient(supabaseUrl, serviceRoleKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });

  const { error: claimError } = await supabase
    .from('site_visit_email_reports')
    .insert({ report_date: reportDate, status: 'sending' });
  if (claimError) {
    if (claimError.code === '23505') return response({ sent: false, reason: 'Already sent or in progress' });
    console.error('Could not claim daily visit report:', claimError.message);
    return response({ error: 'Could not prepare daily report' }, 500);
  }

  const releaseClaim = async () => {
    await supabase.from('site_visit_email_reports').delete().eq('report_date', reportDate);
  };

  const { data, error: queryError } = await supabase
    .from('site_visit_daily')
    .select('visit_date, page_path, site_language, page_views')
    .eq('visit_date', reportDate)
    .order('page_path', { ascending: true });

  if (queryError) {
    await releaseClaim();
    console.error('Could not read daily visit totals:', queryError.message);
    return response({ error: 'Could not read daily totals' }, 500);
  }

  const rows = (data ?? []) as DailyVisit[];
  const total = rows.reduce((sum, row) => sum + Number(row.page_views), 0);
  const pageRows = rows.map((row) =>
    `<tr><td style="padding:8px 12px;border-bottom:1px solid #e7e1dc">${escapeHtml(pageNames[row.page_path] ?? row.page_path)}</td>` +
    `<td style="padding:8px 12px;border-bottom:1px solid #e7e1dc">${row.site_language === 'tr' ? 'Türkçe' : 'English'}</td>` +
    `<td style="padding:8px 12px;border-bottom:1px solid #e7e1dc;text-align:right">${Number(row.page_views)}</td></tr>`
  ).join('');
  const html = `<!doctype html><html><body style="margin:0;padding:28px;background:#f4f2ef;color:#211f1d;font:16px/1.5 Arial,sans-serif">` +
    `<main style="max-width:640px;margin:0 auto;padding:28px;background:#fff;border:1px solid #e7e1dc">` +
    `<p style="margin:0 0 8px;color:#a92730;font-size:12px;letter-spacing:.14em;text-transform:uppercase">SIX REALMS · GÜNLÜK ÖZET</p>` +
    `<h1 style="margin:0 0 18px;font-size:24px">${reportDate}</h1>` +
    `<p style="font-size:18px">Toplam anonim sayfa görüntülemesi: <strong>${total}</strong></p>` +
    `<p>Yalnızca toplu sayfa ve dil sayıları tutuldu. Ziyaretçilerin IP adresi, adı, e-postası veya hesap bilgisi kaydedilmedi.</p>` +
    `<table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr>` +
    `<th style="padding:8px 12px;background:#f4f2ef">Sayfa</th><th style="padding:8px 12px;background:#f4f2ef">Dil</th><th style="padding:8px 12px;background:#f4f2ef;text-align:right">Görüntüleme</th>` +
    `</tr></thead><tbody>${pageRows || '<tr><td colspan="3" style="padding:12px">Bu tarihte kayıtlı görüntüleme yok.</td></tr>'}</tbody></table>` +
    `<p style="margin:24px 0 0;color:#706a64;font-size:12px">Six Realms otomatik ziyaret özeti</p></main></body></html>`;

  const mail = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${resendApiKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      from: sender,
      to: [recipient],
      subject: `Six Realms · Günlük anonim ziyaret özeti · ${reportDate}`,
      html,
    }),
  });

  if (!mail.ok) {
    const detail = await mail.text();
    await releaseClaim();
    console.error('Email provider rejected the daily visit report:', mail.status, detail.slice(0, 500));
    return response({ error: 'Email provider could not send the report' }, 502);
  }

  const { error: sentError } = await supabase
    .from('site_visit_email_reports')
    .update({ status: 'sent', sent_at: new Date().toISOString() })
    .eq('report_date', reportDate);

  if (sentError) console.error('Email sent, but report status could not be saved:', sentError.message);
  return response({ sent: true, reportDate, totalPageViews: total });
});
