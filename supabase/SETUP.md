# Six Realms Topluluk — Supabase kurulumu

Site GitHub Pages'te statik yayımlanır. Kayıt ve ortak paylaşım akışını etkinleştirmek için bu Supabase kurulumu bir kez tamamlanmalıdır.

1. Supabase'te bir proje oluştur.
2. SQL Editor'de `schema.sql` dosyasının tamamını çalıştır. Bu; profilleri, herkese açık gönderi akışını, kullanıcıya özel silme iznini ve 8 MB PNG/JPEG/WebP görsel bucket'ını kurar.
3. Authentication → Providers altında Email sağlayıcısını etkin bırak. Email confirmation açık kalabilir; kayıt sonrası kullanıcı e-postasını doğrulayıp hesap panelindeki **Giriş yap** sekmesinden oturum açar.
4. Authentication → URL Configuration içinde Site URL'yi `https://serhatbirben-oss.github.io/Six-Realms/` yap. Redirect URL allowlist'e `https://serhatbirben-oss.github.io/Six-Realms/**` ekle.
5. Project Settings → API bölümünden Project URL'yi ve public/anon (publishable) client key'i al. **service_role/secret key'i asla kullanma.**
6. Yerelde denemek için `.env.example` dosyasını `.env` olarak kopyalayıp aynı iki public değeri gir. `.env` Git tarafından yok sayılır.
7. GitHub deposunda Settings → Secrets and variables → Actions bölümünde şu iki repository secret'ını oluştur:
   - `SUPABASE_URL` — Project URL
   - `SUPABASE_ANON_KEY` — public/anon client key
8. Secrets eklendikten sonra GitHub Actions'tan **Build and deploy rulebook** iş akışını `arena/a75ad2ad-six-realms` dalı için yeniden çalıştır. Bu, değişkenleri statik site build'ine aktarır.

Hesap oluşturmadan site ve gönderiler okunabilir. Kayıtlı oturum açılınca üst çubuktaki **Topluluk** bağlantısı görünür ve görsel gönderme alanı açılır. Gönderiler anında herkese açık olur; kullanıcı yalnızca kendi gönderisini silebilir.

İlk kurulum tamamlanana kadar kayıt penceresi bağlantının kurulmadığını bildirir; site misafir olarak kullanılmaya devam eder. Public/anon key tarayıcıya gönderilmek üzere tasarlanmıştır; `service_role` anahtarını hiçbir zaman GitHub Pages'e veya istemci koduna koyma.

## Günlük e-posta özeti

Yönetici paneli olmadan anonim günlük sayfa görüntüleme özetini e-posta ile almak için [ziyaret raporu kurulum adımlarını](VISIT_REPORTS_SETUP.md) izle. Bu özellik ayrı bir veritabanı migration'ı, iki Edge Function, Resend gönderici ayarı ve günlük Supabase Cron işi gerektirir.
