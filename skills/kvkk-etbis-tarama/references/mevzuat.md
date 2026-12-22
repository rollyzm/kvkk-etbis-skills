# Mevzuat notları

**İçerik tarihi: 22.12.2026.** Bu tarihten sonra değişiklik olabilir; tutar, süre ve eşik yazmadan önce resmî kaynağı aç.

Etiketler: **[R]** maddenin veya tutarın resmî metni bu tarihte okundu. **[İ]** ikincil kaynaktan alındı. **[D]** doğrulanmadı; rapora kesin bilgi gibi yazma.

İçindekiler: Cezalar · Ticari ileti · KVKK · Satış ve abonelik · İndirim ve yorumlar · İnternet içeriği · Künye · ETBİS · Erişilebilirlik · Yaklaşan tarihler · Sık hatalar · Kaynaklar

## Cezalar

| Konu | Dayanak | 2026 | 2027 |
|---|---|---|---|
| Aydınlatma yapılmaması | KVKK m.10, 18/1-a | 85.437 – 1.709.200 TL [R] | tabloyu aç |
| Veri güvenliği (düz metin şifre buraya girer; kanun şifreyi ayrıca saymaz) | KVKK m.12, 18/1-b | 256.357 – 17.092.242 TL [R] | tabloyu aç |
| VERBİS kaydı/bildirimi | KVKK m.16, 18/1-ç | 341.809 – 17.092.242 TL [R] | tabloyu aç |
| Standart sözleşmenin bildirilmemesi | KVKK m.9/5, 18/1-d | 90.308 – 1.806.177 TL [R] | tabloyu aç |
| Onaysız ticari ileti; tanıtıcı bilgilerin sunulmaması | 6563 m.6/1, m.3; m.12/1-a | 2.859 – 14.309 TL [İ] | 3.654 – 18.291 TL [R] |
| İletinin içinde gönderenin tanıtılmaması | 6563 m.7; m.12/1-b | resmî tabloya bak | 3.654 – 36.584 TL [R] |
| ETBİS kaydı veya bildirimi yapılmaması; işlem rehberi, iletişim bilgisi gibi yönetmelik kuralları | 6563 m.11/1; m.12/1-d, her bir aykırılık için | resmî tabloya bak | 36.584 – 365.857 TL [R] |
| Ret yolunun olmaması; ret sonrası durmamak | 6563 m.8/2-3; m.12/1-c | 5.723 – 42.930 TL [İ] | 7.315 – 54.877 TL [R] |
| Ön bilgilendirme, cayma bilgisi, abonelik kuralları | 6502 m.48, 52; m.77/1-a | işlem veya sözleşme başına 3.973 TL [İ] | tebliği ara |
| Sitede tanıtıcı bilgi olmaması | 5651 m.3/2 | kanun metninde 2.000 – 50.000 TL, güncel değil | güncel değil |
| Yer sağlayıcı yükümlülükleri | 5651 m.5/6 | kanun metninde 100.000 – 1.000.000 TL, güncel değil | güncel değil |

- Onaysız ileti bir defada birden fazla kişiye gönderilirse m.12/1-a cezası **on katına kadar** artırılabilir (6563 m.12/2). Kampanya gönderimi tipik olarak bu durumdur.
- 2027 yeniden değerleme oranı %27,83'tür [İ]. İlan edilmiş tutar yoksa kendin çarpıp kesin rakam gibi yazma.
- 5651'deki rakamlar 2014 ve 2020 tarihlidir ve her yıl artar (Kabahatler Kanunu m.17/7).

## Ticari ileti (6563 ve Ticari İletişim Yönetmeliği) [R]

- Onay **önceden** alınır (m.6/1). Ret etmemiş olmak onay değildir. Veritabanında `opt_out = false` varsayılanı onay kaydı yerine geçmez.
- Onay kutusu önceden işaretli olamaz ve hizmetin ön şartı yapılamaz (Yön. m.7/8-9). Onay istemek için de ileti gönderilemez (m.7/4).
- Elektronik onayda, onay alındığı bilgisi ret imkânıyla birlikte 24 saat içinde alıcıya iletilir (m.7/3).
- Onay 3 iş günü içinde İYS'ye kaydedilir; İYS'ye kaydedilmeyen onay geçersizdir (m.7/11-12). Ret de 3 iş günü içinde İYS'ye bildirilir (m.9/6).
- İletide gönderen tanıtılır: tacirde MERSİS no ve unvan, SMS'te en az MERSİS no (m.8/2-3).
- Her iletide ret yolu bulunur, aynı kanaldan, kolay ve ücretsizdir (m.9/3-4). Gönderim 3 iş günü içinde durur (m.10).
- Onay kaydı, onay sona erdikten sonra 3 yıl saklanır; ispat yükü gönderendedir (m.13).
- Şifre sıfırlama, sipariş ve teslimat bildirimi ticari ileti değildir; içine tanıtım konulursa değişir. Tacir ve esnaf için onay istisnası var (Kanun m.6/2); ret hakkı onlarda da geçerlidir.

## KVKK

- **Aydınlatma (m.10)** [R]: veri sorumlusunun kimliği; amaç; kime ve neden aktarıldığı; toplama yöntemi ve hukuki sebep; m.11 hakları. Aydınlatma ile açık rıza ayrı alınır, hukuki sebep açıkça yazılır, muğlak ifade kullanılmaz (Aydınlatma Tebliği m.5) [İ].
- **Başvuru (m.13)** [R]: en geç 30 gün içinde ücretsiz sonuçlandırılır. Ürün, bir kişinin verisini bulup dışa aktarabilmeli ve silebilmeli.
- **İhlal (m.12/5)** [R]: Kurula ve ilgiliye en kısa sürede bildirilir. 72 saat süresi Kurul'un 2019/10 sayılı kararından gelir [İ].
- **Veri işleyen (m.12/2)** [R]: güvenlikte veri sorumlusuyla birlikte sorumludur. SaaS'ta müşterinin müşterisi için veri sorumlusu genelde kiracıdır.
- **Yurt dışı (m.9)** [R]: yeterlilik kararı, uygun güvence (ör. standart sözleşme), sonra arızi hâller. Standart sözleşme 5 iş günü içinde Kurum'a bildirilir. Açık rıza yalnızca arızi aktarımda dayanaktır; sürekli kullanılan bulut servisinde yetmeyebilir (m.9/6).
- **Çerez** [İ]: Kurum'un rehberine göre zorunlu olmayan çerez onaydan önce çalışmaz; Reddet, Kabul kadar kolay olmalıdır.
- **VERBİS**: muafiyet eşikleri Kurul kararıyla değişir [D]. Çalışan sayısı, bilanço ve ana faaliyeti sor, güncel kararı aç.

## Satış ve abonelik (6502 ve yönetmelikler) [R]

- 6502 **tüketici** işlemlerine uygulanır. Yalnızca şirketlere satışta mesafeli satış kurallarını eksik diye yazma; önce alıcıyı belirle.
- Ön bilgilendirme siparişten önce yapılır: unvan, MERSİS veya vergi no, açık adres, telefon, vergiler dahil toplam fiyat, teslim, cayma, uyuşmazlık yolu (Mesafeli Söz. Yön. m.5). Temel nitelik, toplam fiyat ve cayma bilgisi ödeme yükümlülüğünden **hemen önce** ayrıca gösterilir (m.6). İspat yükü satıcıdadır.
- Cayma süresi 14 gündür. Bilgilendirme yapılmazsa süre bir yıla kadar uzar (Kanun m.48/4). Elektronik ortamda anında ifa edilen hizmet ve anında teslim edilen gayrimaddi mal istisnadır; tüketici bu istisna hakkında bilgilendirilmelidir (Yön. m.15/1-ğ, m.5/1-h).
- **Otomatik yenileme:** Belirli süreli aboneliğe "kendiliğinden uzar" hükmü konulamaz. Uzatma, abonelik kurulduktan sonra tüketicinin talebi veya onayıyla olur; onaysız uzatılan dönem için bedel istenemez (Kanun m.52/3, Abonelik Yön. m.13). Yalnızca "otomatik yenilenir" yazmak bu yüzden yetmez. Aylık yenilenen bir planın belirli mi belirsiz süreli mi olduğu tartışılabilir; avukata yönlendir.
- **İptal:** Abone olma yönteminden daha ağır koşul konulamaz (m.52/4). Talep en geç 7 günde yerine getirilir (Yön. m.24), kalan ücret 15 günde iade edilir (m.52/5).
- **Kart verisi** [D]: CVV saklanmaz. Kart formu ödeme kuruluşunun sayfasında veya iframe'inde olmalıdır.

## İndirim ve yorumlar (Ticari Reklam Yönetmeliği, 1.7.2026 değişikliği) [R]

- İndirimden önceki fiyat, mal satışında başlangıçtan önceki **10 gün** içindeki en düşük fiyattır. Hizmetlerde ve çabuk bozulan mallarda bir önceki fiyattır (m.14/3). Eski kaynaklardaki 30 gün artık geçerli değildir. Kanal bazında hesaplanır (m.14/5).
- İndirimin başlangıç ve bitiş tarihi yazılır (m.14/1).
- Ürün yorumunu yalnızca satın alan yazabilir. Olumlu/olumsuz ayrımı yapılmadan en az bir yıl yayınlanır, yayın kuralları gösterilir (m.28/B).

## İnternet içeriği (5651) [R]

- Yer sağlayıcı içeriği denetlemek zorunda değildir (m.5/1). Kaldırma, m.8 ve m.9'a göre haberdar edilmeye bağlıdır (m.5/2); m.9 Anayasa Mahkemesi kararıyla 10.10.2024'te yürürlükten kalktı [İ]. Sıradan bir kullanıcı şikâyeti tek başına m.5 cezası doğurmaz. Şikâyet yolu yine de önerilir: telif, kişilik hakkı ve pazaryeri kuralları ayrıca sorumluluk doğurabilir.
- Yer sağlayıcı trafik kaydını 1–2 yıl saklar (m.5/3) ve bildirimde bulunur (m.5/6).
- **15 yaş:** Sosyal ağ sağlayıcı 15 yaşını doldurmamış çocuklara hizmet sunamaz, yaş doğrulama dahil tedbir alır (ek m.4/7, 22.4.2026'da değişti). Tanım geniştir: sosyal etkileşim amacıyla metin, görüntü, ses gibi içeriği oluşturma, görüntüleme veya paylaşma imkânı veren herkes. Ürün yorumlarının bu tanıma girip girmediği belirsizdir; kesin yazma. Uygulama ayrıntıları yönetmeliktedir [D].

## Künye

Dayanaklar: 6563 m.3, 5651 m.3, Mesafeli Söz. Yön. m.5. Ayrıca TTK m.39/2, tacirin sicil numarası, unvanı ve merkezinin internet sitesinde yayımlanmasını ister; limited ve anonim şirkette yönetici adları ile taahhüt edilen ve ödenen sermaye de eklenir [R].

Kendi sitesinden satış yapan, ana sayfadan doğrudan ulaşılan iki başlık bulundurur (Elektronik Ticaret Aracı Hizmet Sağlayıcı ve Elektronik Ticaret Hizmet Sağlayıcıları Hakkında Yön., RG 29.12.2022/32058) [İ]:
- **İletişim** (m.5/1): unvan, MERSİS no ve merkez adresi (esnafta ad soyad ve vergi no); **KEP**, e-posta, telefon; meslek odası ve davranış kuralları.
- **İşlem rehberi** (m.7): sipariş adımları, sözleşmenin saklanması ve erişimi, veri girişi hatalarının düzeltilmesi, varsa alternatif uyuşmazlık çözümü.

Aynı yönetmelik, vergi ve teslimat dahil toplam bedelin ödeme bilgilerinden önce gösterilmesini (m.8) ve siparişin gecikmeden teyit edilmesini (m.9) ister.

## ETBİS (Elektronik Ticaret Bilgi Sistemi) [R]

Dayanak: ETBİS ve Bildirim Yükümlülükleri Hakkında Tebliğ (RG 11.8.2017) ve 6563 m.11.

- **Kim, ne zaman:** Kendi sitesi veya uygulaması üzerinden e-ticaret yapanlar, pazaryerleri ve yurt içinde satış yapmayıp yalnızca yurt dışı pazaryerinden satanlar, **faaliyete başlamadan önce** kaydolur (m.5). Alıcının tüketici ya da şirket olması fark etmez.
- **Kapsam dışı:** Yalnızca e-posta, telefon veya mesajla kurulan sözleşmeler (m.2/2). Yalnızca yurt içi pazaryerinde satan, kendi sitesi olmayan satıcı m.5'te sayılmaz.
- **Bildirim:** Kayıttan sonra 30 gün içinde KEP, ödeme yöntemleri, ödeme kuruluşu, kargo ve altyapı sağlayıcı bildirilir. **Müşteri veri tabanlarının bulunduğu ülke ve adres** de istenir (m.6/1-ı); veri envanteriyle karşılaştır. Değişiklik ve faaliyetin sona ermesi de 30 gün içinde bildirilir (m.7).
- **Nasıl:** Yetkili kişi e-Devlet üzerinden yapar (m.8). Bunu kullanıcı adına yapma.
- Tebliğ sitede ETBİS rozeti veya karekodu gösterilmesini istemez; rozetin olmaması eksik değildir, olması da kaydın güncel olduğunu kanıtlamaz.
- Ceza bendinin (m.12/1-d) ETBİS'e uygulanması, tebliğin 6563 m.11'e dayanmasından çıkarılmıştır; uygulamayı avukata sor.

## Erişilebilirlik [İ]

2025/10 sayılı Cumhurbaşkanlığı Genelgesi (RG 21.06.2025/32933), 6563 kapsamında e-ticaret yapan hizmet sağlayıcılardan site ve uygulamalarını **2 yıl içinde** (Haziran 2027) Bakanlığın A seviyesi kontrol listesi ve WCAG 2.2 ile uyumlu hâle getirmesini ister. Banka, özel hastane, özel okul, yolcu taşıma ve A grubu acentelerde süre 1 yıldı ve doldu.

## Yaklaşan tarihler

1.1.2027: yeni ceza tutarları. 30.1.2027 ve 2.3.2027: Anayasa Mahkemesi'nin 6502 ve 6563'teki bazı fıkralarla ilgili iptal kararları yürürlüğe girer; ilgili maddeyi yazmadan önce güncel metni aç [R]. Haziran 2027: e-ticarette erişilebilirlik.

## Sık hatalar

- "Gizlilik politikası var, tamam": adına değil içeriğine bak.
- "Şikâyet gelince kaldırmazsan ceza": yukarıdaki 5651 notunu oku.
- Azami cezaları toplayıp tek risk rakamı vermek: gerçekçi değildir.
- "KVKK düz metin şifreye şu kadar ceza yazar": ceza m.12 üzerinden, olayın bütününe göre belirlenir.

## Ayrıca sorulabilecekler [D]

VERBİS muafiyeti, yer sağlayıcılık bildirimi, sektör kuralları (sağlık, finans, eğitim, telekom), çalışan ve kamera verisi. Bu beceri bunları taramaz.

## Kaynaklar

- 6698: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.6698.pdf
- 6563 (2027 ceza tablosu sonunda): https://www.mevzuat.gov.tr/mevzuatmetin/1.5.6563.pdf
- 6563 2027 tebliği: https://www.resmigazete.gov.tr/eskiler/2026/12/20261216-7.htm
- 6502: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.6502.pdf
- 5651: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.5651.pdf
- 6102 TTK: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.6102.pdf
- 5326 Kabahatler: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.5326.pdf
- Mesafeli Sözleşmeler Yön.: https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.20237.htm
- Abonelik Sözleşmeleri Yön.: https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.20480.htm
- Ticari Reklam Yön.: https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.20435.htm
- Ticari İletişim ve Ticari Elektronik İletiler Yön.: https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.20914.htm
- KVKK ceza tablosu: https://www.kvkk.gov.tr/Icerik/8145/6698-sayili-kisisel-verilerin-korunmasi-kanunu-kapsaminda-idari-para-cezasi-tutarlari
- ETBİS Tebliği: https://www.resmigazete.gov.tr/eskiler/2017/08/20170811-7.htm
- E-ticaret hizmet sağlayıcıları Yön. (ikincil yayın): https://www.alomaliye.com/2022/12/29/elektronik-ticaret-araci-hizmet-saglayici-ve-elektronik-ticaret-hizmet-saglayicilari/
- Erişilebilirlik Genelgesi metni (ikincil yayın): https://www.alomaliye.com/2025/06/21/web-siteleri-ve-mobil-uygulamalarin-erisilebilirligi-2025-10/
