# Six Realms Rulebook

Astro + Starlight ile hazırlanmış, İngilizce/Türkçe PDF kitaplığı. Sade, kırmızı vurgulu ana sayfada dil seçilir; dil sayfalarında kapak, PDF’yi aç/indir ve dil seçimine geri dön bağlantıları bulunur. Kitap metni PDF dışında sitede yayımlanmaz. Ücretsiz adres: https://serhatbirben-oss.github.io/Six-Realms/

## Depo yapısı

```text
.
├── .github/workflows/deploy.yml   # PDF -> assets -> build -> Pages
├── sources/rulebook_{en,tr}.pdf   # Sabit isimli güncel PDF kaynakları
├── scripts/extract_rulebook.py    # PDF kopyaları, kapaklar ve sürüm bilgisi
├── src/content/docs/{en,tr}/      # Dil başına kapak/PDF sayfası; kitap metni yok
├── src/content.config.ts          # Starlight içerik koleksiyonu
├── src/pages/index.astro          # Dil seçimi giriş sayfası
├── src/styles/custom.css          # Sade okunabilirlik ayarları
├── public/version.json            # Üretilen sürüm ve tarih bilgisi
├── public/covers/                  # Kaynak PDF’lerden üretilen kapak görselleri
├── public/downloads/               # Build sırasında kopyalanan PDF indirmeleri
├── astro.config.mjs
└── package.json
```

## Mevcut depoda kullanma

Bu uygulama mevcut `serhatbirben-oss/Six-Realms` deposuna eklenmiştir; ayrı depo oluşturulmadı. Çalışma dalı `arena/a75ad2ad-six-realms`; değişiklikleri bu dala göndermek için:

```sh
git add .
git commit -m "Add bilingual Six Realms rulebook site"
git push origin arena/a75ad2ad-six-realms
```

Kaynak PDF’lerin adları `sources/rulebook_en.pdf` ve `sources/rulebook_tr.pdf` olmalı. GitHub Actions için **Settings → Actions → General → Workflow permissions → Read and write permissions** seçin. Pages için **Settings → Pages → Build and deployment → Source: GitHub Actions** seçin. Workflow `main` ile çalışma dalında çalışıp Pages’e yayımlar.

Yerelde çalıştırmak için Node.js 24 ve Python 3 kurun:

   ```sh
   npm ci
   python -m venv .venv
   . .venv/bin/activate       # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   python scripts/extract_rulebook.py
   npm run dev
   ```

## Güncelleme

`rulebook_en.pdf` ve/veya `rulebook_tr.pdf` dosyasını aynı adla `sources/` içine koyup commit/push edin. Action yeni kapak görsellerini ve PDF kopyalarını üretip Pages’e yayımlar; web sayfalarında PDF metni/kitap bölümleri gösterilmez. Kaynak PDF’deki sürüm/tarih bilgisi `public/version.json` içine alınır.

Elle çalıştırma: **Actions → Build and deploy rulebook → Run workflow**. Bilerek sürüm artırmak için `force_release` kutusunu seçin. Yerelde zorunlu patch artırımı: `python scripts/extract_rulebook.py --force-bump`.

PDF sayfaları metin tabanlıysa başlıklar, paragraflar ve dayanıklılık tablosu çıkarılır. Taranmış PDF/OCR gerekirse kaynak PDF önce metin tanımalı olmalıdır. İlk yayından önce İngilizce/Türkçe metni kaynak PDF ile karşılaştırın; PDF’te bulunmayan WhatsApp QR görseli aktarılmaz.

## İsteğe bağlı: kendi alan adın

`SixRealms.com` gibi bir alan adın varsa ve DNS yönetimine erişebiliyorsan, özel alan adı bağlayabilirsin. Alan adı/DNS erişimi yoksa ücretsiz GitHub Pages adresini kullan; başka bir ayar gerekmiyor.

1. DNS yönetim panelinde kayıtları ekle:

   | Tür | Host | Değer |
   | --- | --- | --- |
   | A | `@` | `185.199.108.153` |
   | A | `@` | `185.199.109.153` |
   | A | `@` | `185.199.110.153` |
   | A | `@` | `185.199.111.153` |
   | CNAME | `www` | `serhatbirben-oss.github.io` |

   İsteğe bağlı IPv6 `AAAA` kayıtları: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`.
2. Depo **Settings → Pages → Custom domain** alanına `sixrealms.com` yazıp kaydedin. Bu dalın build ayarı özel alan adı için yapılandırılmalıdır (`astro.config.mjs` içindeki `site`/`base`). DNS doğrulaması tamamlanınca **Enforce HTTPS** seçeneğini açın.
3. DNS yayılımından sonra `https://sixrealms.com/en/` ve `https://sixrealms.com/tr/` adreslerini doğrulayın.

DNS değişiklikleri birkaç saat, bazı durumlarda 24–48 saat sürebilir.
