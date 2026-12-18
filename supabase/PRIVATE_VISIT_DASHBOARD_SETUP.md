# Özel ziyaret özeti paneli

Panel, GitHub Pages'te `/Six-Realms/admin/visits/` adresinde yayımlanır; sayfada yalnızca `serhatbirben@gmail.com` için Supabase Auth girişi bulunur. Veritabanı RPC'si e-posta iddiasını ayrıca doğrular, anonim veya diğer kullanıcı oturumlarına sayımları vermez. Yalnızca toplu sayfa görüntülemeleri gösterilir.

## Kurulum

1. `migrations/20261218_private_visit_dashboard.sql` dosyasının tamamını Supabase SQL Editor'de bir kez çalıştır.
2. Supabase → Authentication → URL Configuration altında Site URL'yi `https://serhatbirben-oss.github.io/Six-Realms/` yap; Redirect URLs listesine `https://serhatbirben-oss.github.io/Six-Realms/admin/visits/` ekle.
3. Site deploy edildikten sonra `https://serhatbirben-oss.github.io/Six-Realms/admin/visits/` adresini açıp `serhatbirben@gmail.com` ile hesap oluştur. E-posta doğrulama açıksa gelen doğrulama bağlantısını aç, sonra aynı sayfada giriş yap.

Şifreyi sohbet veya Git'e koyma. Bu panel ana gezinme menüsünde gösterilmez; asıl erişim kısıtlaması URL'nin gizli olması değil, Supabase oturumu ve veritabanı RPC'sindeki e-posta denetimidir.
