# kvkk-etbis-skills

Uygulamanızın kodunu ve canlı sitesini Türkiye mevzuatına göre tarayan Claude skill'i. Eksikleri dosya ve satır numarasıyla gösterir, nasıl düzeltileceğini yazar.

[OKUTECH](https://okutech.com.tr/) tarafından geliştirildi.

![Örnek projede bulunan beş eksik: izin sorulmadan çalışan izleyici, eksik aydınlatma metni, baştan işaretli onay kutusu, düz metin şifre, listeden çıkma yolu olmayan kampanya e-postası](assets/ornek.png)

## Kurulum

[GitHub CLI](https://cli.github.com/) ile skill olarak:

```
gh skill install rollyzm/kvkk-etbis-skills kvkk-etbis-tarama --agent claude-code --scope user
```

Ya da Claude Code içinde eklenti olarak:

```
/plugin marketplace add rollyzm/kvkk-etbis-skills
/plugin install kvkk-etbis-tarama@okutech
```

Python 3.9 veya üstü yeterlidir.

## Kullanım

Claude'a yazın:

- "Bu projede KVKK taraması yap"
- "Sitemde yasal olarak ne eksik? https://siteniz.com"

## Nasıl çalışır

Betik kodda ve sitede aday bulur. Claude her birini açıp bakar; sorun olanı rapora yazar, olmayanı eler, koddan anlaşılmayanı size sorar. Dört örnek:

![Düz metin şifre ve izinsiz izleyici rapora girer, hash'lenen şifre elenir, ETBİS kaydı size sorulur](assets/yol.png)

Siz istemeden hiçbir dosyayı değiştirmez. Çerez ölçümü için Claude'un kullanabileceği bir tarayıcı aracı gerekir.

## Neye bakar

| Kural | Bakılanlar |
|---|---|
| **[KVKK](https://www.kvkk.gov.tr/)**<br>6698 | Aydınlatma metni, çerez onayı, yurt dışı servisler, saklama ve silme, düz metin şifre, koda yazılmış anahtar, git'teki `.env`, herkese açık depolama |
| **[İYS](https://iys.org.tr/)**<br>6563 | Kampanya iletisi için önceden onay, ret yolu, İYS kaydı |
| **[ETBİS](https://ticaret.gov.tr/duyurular/elektronik-ticaret-bilgi-sistemine-etbis-kayit-ve-bildirim-esaslari)**<br>6563 | Kayıt hatırlatması, KEP ve iletişim bilgileri, işlem rehberi |
| **[Tüketici](https://tuketici.ticaret.gov.tr/)**<br>6502 | Ön bilgilendirme, mesafeli satış, cayma, abonelik iptali, indirim fiyatı, ürün yorumları |
| **[İnternet yayını](https://www.mevzuat.gov.tr/mevzuatmetin/1.5.5651.pdf)**<br>5651 | Künye, kullanıcı içeriği için şikâyet yolu, 15 yaş kuralı |

Bu proje adı geçen kurumlarla bağlantılı değildir ve onlar tarafından onaylanmamıştır.

## Bilmeniz gerekenler

- Hukuki görüş değildir. Metinleri bir avukata gösterin.
- Bulgular adaydır; yanlış alarm veya kaçan eksik olabilir.
- Şifre ve kişisel verileri çıktıda gizler, yine de paylaşmadan önce okuyun.
- Kanun maddeleri ve kaynakları [mevzuat.md](skills/kvkk-etbis-tarama/references/mevzuat.md) dosyasındadır (22.12.2026).

[MIT lisansı](LICENSE)
