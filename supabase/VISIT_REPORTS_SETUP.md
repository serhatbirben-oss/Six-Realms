# Günlük anonim ziyaret e-postası kurulumu

Bu ek, siteye yönetici paneli eklemez. Her tarayıcı oturumunda bir sayfa ilk kez açıldığında, yalnızca izin verilen sayfa yolu ve site dili kaydedilir. Supabase günlük toplu sayaçları tutar; IP, kullanıcı adı, e-posta, hesap kimliği, user-agent veya referrer uygulama tablosuna kaydedilmez. Her gün saat 00:10 (Türkiye saati) bir önceki günün özeti, Supabase'in gizli ayarlarında belirlenen alıcıya gönderilir.

## 1. Veritabanı tablolarını kur

Supabase Dashboard → SQL Editor'de `migrations/20261212_site_visit_email_reports.sql` dosyasının tamamını çalıştır.

## 2. E-posta göndericisini hazırla

Resend hesabında bir API anahtarı oluştur. İlk deneme için gönderici olarak `Six Realms <onboarding@resend.dev>` kullanılabilir; Resend'in test göndericisi yalnızca Resend hesabında doğrulanmış alıcıya mail atabilir. Üretimde daha sonra sahip olduğun bir alan adını Resend'de doğrulayıp ona ait gönderici adresine geç. API anahtarını Git'e, site koduna veya sohbete koyma.

## 3. Edge Function'ları dağıt

Supabase CLI ile projeyi bağladıktan sonra depo kökünden çalıştır:

```sh
supabase login
supabase link --project-ref PROJE_REFERANSI
supabase functions deploy record-page-view
supabase functions deploy send-visit-digest
```

Proje referansı, Supabase proje URL'sindeki `<proje-referansı>.supabase.co` bölümüdür. `SUPABASE_URL`, `SUPABASE_ANON_KEY` ve `SUPABASE_SERVICE_ROLE_KEY`, Edge Functions ortamında Supabase tarafından sağlanır. Service-role anahtarını tarayıcıya veya GitHub Pages'e hiçbir zaman ekleme.

Fonksiyonların gizli ayarlarını Supabase CLI ile gir. `<...>` değerlerini kendi Resend/Supabase ayarlarınla değiştir; gizli değerleri sohbete gönderme:

```sh
supabase secrets set RESEND_API_KEY=<Resend-API-anahtarı> RESEND_FROM_EMAIL='Six Realms <onboarding@resend.dev>' VISIT_REPORT_EMAIL=<rapor-alacak-adres> VISIT_CRON_SECRET=<uzun-rastgele-gizli-deger>
```

`VISIT_REPORT_EMAIL` gizli ayarına, sohbette belirttiğin alıcı adresini gir; adresi Git'e ekleme.

## 4. Günlük zamanlayıcıyı kur

Supabase'te `pg_cron`, `pg_net` ve Vault eklentilerinin açık olduğunu doğrula. Vault'ta aşağıdaki üç değeri gizli olarak kaydet:

- `six_realms_visit_digest_url`: `https://<proje-referansı>.supabase.co/functions/v1/send-visit-digest`
- `six_realms_cron_api_key`: Supabase'in Edge Function çağrısında kullanılabilen gizli API anahtarı
- `six_realms_cron_token`: `VISIT_CRON_SECRET` için kullandığın aynı uzun rastgele değer

Ardından SQL Editor'de şu zamanlayıcıyı bir kez çalıştır:

```sql
select cron.schedule(
  'six-realms-daily-visit-digest',
  '10 21 * * *', -- UTC; Türkiye saatiyle her gün 00:10
  $$
  select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name = 'six_realms_visit_digest_url'),
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'apikey', (select decrypted_secret from vault.decrypted_secrets where name = 'six_realms_cron_api_key'),
      'x-cron-secret', (select decrypted_secret from vault.decrypted_secrets where name = 'six_realms_cron_token')
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 10000
  ) as request_id;
  $$
);
```

Bu zamanlayıcı UTC kullanır. İşin çalışıp çalışmadığını Supabase Dashboard → Cron/Jobs geçmişinden kontrol edebilirsin. Rapor fonksiyonu aynı tarih için ikinci bir e-posta göndermemek üzere idempotent çalışır.

## 5. Siteyi ziyaret sayımıyla yayımla

GitHub deposunda Actions secrets olarak `SUPABASE_URL` ve `SUPABASE_ANON_KEY` tanımlı olmalı (mevcut Supabase kurulumundaki public/anon değerleri). Bu secret'lar, sayfa açılışındaki ziyaret sayacını Edge Function'a yönlendirir; anon anahtarın public olması beklenir, service-role anahtarını burada kullanma. Sonra mevcut **Build and deploy rulebook** workflow'unu yeniden çalıştır.

Supabase e-posta sağlayıcısı doğrulanmadan, cron kurulmadan ve site bu public ayarlarla yeniden yayımlanmadan e-postalar başlamaz. E-posta sağlayıcısı başarısız olursa ziyaret sayımı site gezinmesini etkilemez; gönderim hatası fonksiyon kayıtlarında görünür.

İsteğe bağlı özel web görünümü için [ziyaret özeti paneli kurulumunu](PRIVATE_VISIT_DASHBOARD_SETUP.md) izle.
