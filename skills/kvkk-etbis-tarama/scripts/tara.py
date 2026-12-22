#!/usr/bin/env python3
"""Türkiye uyum taraması: kodda ve canlı sitede kanıt toplar. Salt okunur, bağımlılıksız (Python 3.9+).

  python tara.py PROJE_YOLU [--url https://site.com] [--haric KLASOR] [--json rapor.json] [--hata-kodu]
  python tara.py --url https://site.com

Çıktı bir hüküm değil, dosya:satır kanıtlı aday listesidir. Değerler maskelenir.
"""
import argparse, bisect, json, os, re, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from fnmatch import fnmatch
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urldefrag, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener

# ---------------------------------------------------------------- dosya seçimi
SKIP_DIRS = {"node_modules", "bower_components", "vendor", "venv", "site-packages", "__pycache__", "Pods", "graphify-out"}
KOK_SKIP = {"dist", "build", "out", "target", "coverage", "storage", "obj", "bin", "docs"}  # yalnızca proje kökünde
KOD = set(".js .jsx .ts .tsx .mjs .cjs .vue .svelte .astro .php .phtml .py .rb .go .java .kt .kts .cs .vb .dart .swift .m .rs .ex .exs .scala .sql .prisma .graphql .rules".split())
SABLON = set(".html .htm .ejs .hbs .twig .erb .haml .slim .cshtml .razor .aspx .ascx .jsp .ftl .tpl .j2 .jinja .jinja2 .liquid .pug .mustache .njk .leaf .heex .xhtml .xaml".split())
METIN = set(".json .arb .yml .yaml .xml .strings .po .properties .resx .toml .ini .config .md .mdx .txt".split())
AYAR = {".yml", ".yaml", ".properties", ".toml", ".ini", ".config", ".json", ".xml"}
IKILI = set(".png .jpg .jpeg .gif .webp .avif .ico .svg .woff .woff2 .ttf .otf .eot .mp4 .mp3 .wav .pdf .zip .gz .jar .lock .map .css .scss .sass .less .csv .log .snap .pyc .dll .exe .so .bin .db .sqlite".split())
SKIP_FILES = re.compile(r"(package-lock|composer\.lock|pnpm-lock|yarn\.lock|\.min\.|readme|changelog|claude\.md|agents\.md|^documentation)", re.I)
# Proje notları kanıt sayılmaz; .md/.txt yalnızca yayınlanan içerik klasörlerinden okunur.
MD_ICERIK = re.compile(r"(^|/)(content|contents|legal|yasal|hukuki|pages|posts|blog|_pages)/", re.I)
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|__mocks__|spec|e2e|fixtures)(/|$)|\.(test|spec|stories)\.|_test\.|(^|/)test_[^/]*\.py$", re.I)
MAX_SIZE = 3_000_000

# Birebir karakter eşlemesi: konumlar bozulmadan ş/ğ/ı farkı ortadan kalkar.
TR = str.maketrans("İIıŞşĞğÜüÖöÇçÂâÎîÛû", "iiissgguuooccaaiiuu")
def norm(s): return s.translate(TR).lower()

# ---------------------------------------------------------------- imzalar (norm() uygulanmış metinde)
P = r"(?:password|passwd|parola|sifre|pwd)"
HASHY = r"hash(?!_?(?:set|map|table|code|router))|gen_salt|bcrypt|scrypt|argon|pbkdf|make_password|set_password|create_user\b|createuser(?:async)?\(|password_?encoder|encoder\.encode|has_secure_password|devise|digest"
MANAGED = r"supabase\.auth|firebase_?auth|firebase/auth|@clerk|auth0|cognito|signinwithpassword|createuserwithemail|keycloak"
ALAN = r"(?:e_?-?mail|e_?posta|telefon|phone|gsm|ad_?soyad|full_?name|first_?name|last_?name|soyad|tckn|tc_?kimlik|tc_?no|adres|address|birth\w*|dogum\w*)"
TIP = r"(?:string|text|citext|n?varchar2?|char|charfield|textfield|emailfield|phonenumberfield|datefield|column|varying|datetime|dateonly)"

SIG = {
 # 1 şifre ve sır
 "sifre_hash": r"bcrypt|gen_salt\(|argon2|password_hash\s*\(|password_verify\s*\(|hash::(?:make|check)|make_password|check_password|set_password\(|create_user\(|abstract(?:base)?user\b|scrypt|pbkdf2|generate_password_hash|passwordhasher|password_?encoder|has_secure_password|identityuser\b|[\"']password[\"']\s*=>\s*[\"']hashed[\"']",
 "sifre_yonetilen": MANAGED + r"|next-auth|@auth/core|better-auth|laravel/(?:fortify|breeze|jetstream)",
 "sifre_alani": r"type=[\"']password[\"']|asp-for=[\"']\w*" + P + r"|password_field|obscuretext:\s*true|securetextentry|securefield\(|\b" + P + r"\b[\"']?\s*(?:" + TIP + r"\b|:\s*" + TIP + r"\b|=\s*models\.|:\s*\{)|" + TIP + r"\b\??\s*\(?[\"']?" + P + r"\b",
 "sifre_zayif_hash": r"\b(?:md5|sha\d{1,3}|base64_encode|btoa|b64encode)\s*\([^)\n]{0,120}" + P + r"|\bhash\(\s*[\"'](?:md5|sha\d+)[\"']\s*,[^;\n]{0,120}" + P + r"|createhash\([\"'](?:md5|sha\d+)[\"']\)[^;\n]{0,120}" + P + r"|(?:md5|sha\d{1,3})\.(?:create|new|hexdigest|hashdata|sum\d*)[^;\n]{0,120}" + P,
 "sifre_hashsiz_ayar": r"nooppasswordencoder|\{noop\}|unsalted(?:md5|sha1)passwordhasher|plaintextpassword(?:encoder|hasher)",
 "sifre_sorguda": r"\bwhere\b[^;\n]{0,200}\b" + P + r"\s*=\s*(?:['\"?:@$%{]|\w+\.)|\b(?:or|and)?where\s*\(\s*[\"']" + P + r"[\"']\s*,|\bfind\w{0,20}by\w{0,40}andpassword\b|\.(?:filter|filter_by|find_by!?|findone|findoneby|findfirst|findunique|where|objects\.get)\s*\(\s*\{?(?:(?!select|omit|projection|attributes|include|=>)[^;)]){0,200}[\s,({]" + P + r"\s*(?:=(?!=|\s*(?:none|null|true|false))|:(?!\s*(?:-?[01]\b|true|false|null|\{))|[,}])",
 "sifre_cihazda": r"(?:setstring|setitem|putstring|userdefaults[^\n]{0,60}\bset)\s*\(\s*[\"']?[^,\n]{0,40}" + P,
 "sir_kodda": r"\bsk_live_\w{8,}|\brk_live_\w{8,}|\bakia[0-9a-z]{16}\b|\bsg\.[\w-]{16,}\.[\w-]{16,}|[\"']re_(?=[a-z_]*\d)[a-z0-9]{8,}_[a-z0-9]{12,}[\"']|\bgh[pousr]_\w{30,}|\bxox[abpr]-[\w-]{10,}|\bsk-(?:ant|proj)-[\w-]{16,}|-----begin (?:rsa |ec |openssh )?private key-----(?:\\+[rn]|\s)*[a-z0-9+/]{20,}",
 # 2 kvkk
 "veri_formu": r"type=[\"'](?:email|tel)[\"']|<(?:input|textarea|select|x-[\w.-]+|field|form\w*)\b[^>]{0,400}?\b(?:name|id|formcontrolname|v-model[\w.]*|wire:model[\w.]*|ng-model)=[\"'{][\w.\[\]]{0,40}" + ALAN + r"|asp-for=[\"'][\w.]{0,40}" + ALAN + r"|\b(?:email_field|telephone_field|phone_field)\b|text_field\s*\(?\s*:\s*" + ALAN + r"|navigator\.geolocation|geolocator\.|keyboardtype\s*[:=]\s*[{\"']*(?:textinputtype\.)?(?:email|phone)|(?:labeltext|hinttext|placeholder)\s*[:=]\s*[{\"']+[^\"'\n]{0,30}(?:e-?posta|e-?mail|telefon|phone)|textfield\(\s*\"[^\"\n]{0,30}(?:e-?posta|e-?mail|telefon|phone)",
 "veri_formu_dinamik": r"<(?:input|textarea|select)\b[^>]{0,400}?wire:model[\w.]*=[\"']\{\{",
 "veri_model": r"\b\w{0,20}" + ALAN + r"\w{0,12}[\"']?\s*(?:\?\s*)?(?:" + TIP + r"\b|:\s*(?:" + TIP + r"|\{\s*type)|=\s*(?:models|db|serializers|forms|sa)\.|=\s*(?:column|mapped_column|field)\()|\b(?:" + TIP + r"|t\.\w+|add_column)\b\??\s*\(?[^\n(){}]{0,30}[\"':\s]" + ALAN + r"\b",
 "ozel_nitelikli": r"\b(?:tckn|tc_?kimlik\w*|kan_?grubu|saglik_?(?:bilgi|verisi|durumu)\w*|hastalik\w*|parmak_?izi|biyometrik\w*|adli_?sicil|religion|blood_?type|yuz_?tanima|sendika_?uyel\w*)\b",
 "aydinlatma": r"aydinlatma[\s_-]*(?:metni|yukumlulugu)|kvkk[\s_/-]*(?:aydinlatma|metni)|/(?:kvkk|aydinlatma)[\w-]{0,40}/?[\"'`]|kisisel\s+veri\w*\s+(?:korunmasi|islenmesi)[^\n]{0,60}(?:bilgilendirme|metni|hakkinda)|/kisisel-veri[\w-]*",
 "gizlilik": r"gizlilik[\s_-]*(?:politikasi|sozlesmesi|bildirimi)|privacy[\s_-]*(?:policy|notice)|[\"'/]gizlilik[\w-]{0,40}[\"']",
 "metin_linki": r"/(?:privacy|gizlilik|kvkk|aydinlatma|kisisel-veri)|\b(?:kvkk|privacy|aydinlatma)_?(?:url|link|path|route|page)\b",
 "riza_onisaretli": r"<input\b(?=[^>]{0,500}type=[\"']checkbox)(?=[^>]{0,500}(?:kvkk|riza|consent|izin|marketing|bulten|kampanya))[^>%?]{0,500}\s(?:default)?checked(?=[\s/>]|=[\"'](?:checked|true)?[\"']|=\{true\})",
 "izleyici": r"googletagmanager\.com|google-analytics\.com|\bgtag\(|\bfbq\(|connect\.facebook\.net|clarity\.ms|static\.hotjar|analytics\.tiktok|mc\.yandex|<googleanalytics|<googletagmanager|react-ga4?\b|posthog|mixpanel|@segment/|@amplitude|amplitude[_-](?:js|flutter)|amplitude\.(?:init|track|getinstance)|firebase_analytics|firebase/analytics|appsflyer|adjust_sdk|facebook_app_events",
 "izleyici_cerezsiz": r"cloudflareinsights\.com",
 "cerez_onayi": r"cookie[\s_-]*(?:consent|banner|onay|izin|bar|notice|modal|popup|preferences|settings)|cerez\w{0,6}[^\n]{0,80}(?:kabul|reddet)|has_?consent|consent_?(?:given|manager)|cerez[\s_-]*(?:onay|izin|banner|tercih|politika)|cookiebot|onetrust|gtag\([\"']consent[\"']|klaro|requesttrackingauthorization|app_tracking_transparency",
 "hesap_silme": r"(?:delete|remove|destroy|close)[\s_-]?(?:my[\s_-]?)?(?:account|user)|account[\s_-]?delet\w*|hesa(?:p|b)\w{0,6}[\s_-]*(?:sil|kapat)|anonymi[sz]e(?!_?ip)|anonimlestir",
 "saklama": r"retention|saklama[\s_-]*sure|\bprunable\b|expireafterseconds|delete\s+from[^;\n]{0,160}interval|imha[\s_-]*politika|sub(?:day|week|month|year)s?\([^)\n]*\)\)+\s*(?:->(?!delete|forcedelete)\w+\([^)\n]*\)\s*){0,3}->(?:force)?delete\(",
 "herkese_acik": r"allow\s+(?:[\w,\s]{0,40}\b)?(?:write|create|update|delete)\b[\w,\s]{0,40}:\s*if\s+true|disable\s+row\s+level\s+security",
 "herkese_okunur": r"allow\s+(?:read|get|list)[\s,\w]{0,20}:\s*if\s+true",
 "acik_depolama": r"acl[\"']?\s*[:=]\s*[\"']public-read|publicread\b|storepublicly|disk\([\"']public[\"']\)|public:\s*true[^\n]{0,60}bucket|createbucket\([^)\n]{0,80}public:\s*true",
 "gorusme_kaydi": r"call_?recording|recording_?(?:url|enabled)|ses_?kaydi|gorusme_?kaydi|\brecord=[\"']true",
 "gorusme_bildirimi": r"kayit\s+altina|kaydedil(?:mekte|iyor|ecek)|call\s+(?:may\s+be|is\s+being)\s+recorded",
 # 3 ticari ileti
 "ileti_gonderim": r"nodemailer|sendmail\s*\(|\bmail::|phpmailer|resend\.emails|@sendgrid|sgmail|mailgun|mailchimp|brevo|sendinblue|netgsm|iletimerkezi|twilio|send_mail\s*\(|smtplib|client-ses|actionmailer|mailkit|smtpclient|javamailsender|onesignal|messaging\(\)\.send",
 "ileti_pazarlama": r"\b(?:newsletters?|campaigns?|kampanya(?!_?(?:indirim|kod|fiyat|tutar))\w{0,12}|bulten\w{0,12}|toplu_?(?:sms|mail|eposta)\w*|bulk_?(?:sms|e?mail)\w*)\b",
 "ileti_zayif": r"\b(?:promosyon\w{0,8}|marketing|promo_?mail)\b",
 "ileti_ret": r"list-unsubscribe|/[\w/{}$:.-]{0,60}(?:unsubscribe|opt-?out)|route\([\"'][\w.-]*unsubscribe|unsubscribe[\s_-]?(?:url|link|page|token)|\{\{?\s*\$?unsubscribe|\*\|unsub|>\s*unsubscribe|\bto unsubscribe|abonelikten[\s_-]*(?:cik|ayril)|bulten\w{0,12}[\s_-]*(?:cik|ayril)|listeden[\s_-]*cik|(?:iptal|ret)\s+icin\s+[\"']?ret\b|\bret\s+yaz",
 "ileti_ret_zayif": r"unsubscribe|opt[\s_-]?out|ret[\s_-]*bildirimi",
 "ileti_iys": r"iys\.org|\biys[_-]?(?:api|brand|marka|kod|code|recipient|alici|sync|consent|client|service|servis|token|filter|kayit|aktar)\w*",
 "ileti_iys_kelime": r"\biys\b|ileti yonetim sistemi",
 "ileti_onay": r"ticari[\s_-]*elektronik[\s_-]*ileti|marketing_?(?:consent|opt_?in|permission|approved|allowed)|pazarlama[\s_-]*izn|sms_?izni|ileti_?izni|ileti_?onay|opt_?in(?:_at|_date|_source)?\b",
 "ileti_varsayilan": r"opt_?out(?!_?(?:count|at|reason|date))\w{0,10}[^\n;,]{0,60}default\w{0,5}[\s(:=]{1,4}(?:false|0)\b|\b(?:marketing|newsletter|bulten|kampanya|sms)_?(?:consent|opt_?in|permission|allowed|izni?|onayi?)\w{0,6}[^\n;,]{0,60}default\w{0,5}[\s(:=]{1,4}(?:true|1)\b",
 # 4 künye
 "kunye_sayfa": r"\bkunye\b|[\"'/](?:iletisim|contact|kunye|hakkimizda)[\"'/]",
 "kunye_unvan": r"\b(?:ltd\.?\s*sti|limited\s+sirketi|anonim\s+sirketi|sahis\s+(?:sirketi|firmasi)|ticaret\s+unvani)|\ba\.\s?s\.(?=\W|$)",
 "kunye_sicil": r"\bmersis\b|vergi\s*(?:no|numarasi|dairesi)\b|ticaret\s*sicil",
 "kunye_adres": r"\b(?:mah|mahallesi|cad|caddesi|sok|sokak|sk|bulvari)\b\.?[^\n]{0,60}\bno\b\s*[:.]?\s*\d",
 "kunye_telefon": r"href=[\"'{`]{0,3}tel:|\+90[\s(]*\d|\b0\s?\(?(?:2|3|4|5|8)\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}",
 "kunye_eposta": r"mailto:|\b(?:info|destek|iletisim|kvkk|support)@[\w-]+\.\w+",
 "kunye_kep": r"\bkep\b[^\n]{0,30}@|@\w*\.?kep\.tr",
 "etbis": r"\betbis\b|eticaret\.gov\.tr",
 "islem_rehberi": r"islem[\s_-]*rehberi",
 # 5 kullanıcı içeriği
 "icerik_yukleme": r"multer|type=[\"']file[\"']|move_uploaded_file|->store(?:as|publicly)?\s*\(|\.storage\.from\(|image_picker|imagepicker|uploadfile\b|iformfile|putobjectcommand|filefield|imagefield|has_one_attached",
 "icerik_topluluk": r"\b(?:class|model|table|interface|type|entity)\s+(?:if\s+not\s+exists\s+)?[\"'`\w.]{0,30}?(?:yorum|comment|review|forum|gonderi|ilan|listing|topic)(?:s|es|lar|ler|i)?\b|[\"'`/](?:yorum(?:lar)?|yorum-?(?:yap|ekle)|comments?|gonderiler|ilanlar|ilan-?ver|forum|reviews?)[\"'`/]|\b(?:yorum|ilan)\s*(?:yap|ekle|ver)\b",
 "icerik_sikayet": r"sikayet[\s_-]*(?:et|formu|bildir)|\b(?:report|flag)[\s_-]?(?:content|post|user|comment|abuse|listing|review)|content_?reports?|icerik[\s_-]*(?:bildir|sikayet|kaldir)|uyar[\s_-]*kaldir|\bmoderation\b|\bmoderator\b",
 "degerlendirme": r"\b(?:review|rating|yildiz|puan|degerlendirme|urun_?yorum)\w{0,12}\b",
 "yas_kontrol": r"dogum_?tarihi|birth_?(?:date|day)|date_?of_?birth|yas_?(?:dogrula|siniri|kontrol)\w*|age_?(?:gate|verif\w*|check)|(?:onbes|15|18)\s*yas",
 "cocuk": r"\b(?:cocuk(?:lar)?|ogrenci(?:ler)?|veli_?(?:onay|izin|ad)\w*|parental|kids|anaokulu|kres)\b",
 # 6 ödeme ve satış
 "odeme": r"iyzico|iyzipay|paytr|\bparampos\b|craftgate|sipay|\bstripe\b|paddle\b|lemonsqueezy|kapida_?\s?odeme|havale|sepet(?:e|im|i|_|\b)|\badd_?to_?cart|\bcheckout\b(?!\s*[@:])|siparis_?(?:ver|tamamla|olustur)",
 "odeme_magaza": r"revenuecat|purchases_flutter|in_app_purchase|storekit|billingclient",
 "abonelik": r"\babonelik(?!ten)\w{0,8}|subscription[\s_.-]?(?:plan|status|id|end|start|price|tier|period)\w{0,8}|\bsubscriptions?\.(?:create|retrieve|update)|mode:\s*[\"']subscription|\brecurring\b|aylik\s+(?:plan|paket)|auto_?renew|billing_?(?:cycle|period|interval)|newsubscription\(",
 "yenileme_metni": r"otomatik\s+(?:olarak\s+)?yenilen|otomatik\s+yenileme|her\s+(?:ay|yil)\s+[^\n]{0,30}(?:tahsil|cekil|yenilen)|renews?\s+automatically|auto-renew",
 "on_bilgilendirme": r"on[\s_-]*bilgilendirme",
 "mesafeli": r"mesafeli[\s_-]*satis|mesafeli[\s_-]*sozlesme",
 "cayma": r"cayma[\s_-]*hakki|iptal[\s_-]*(?:ve[\s_-]*)?iade",
 "iptal_yolu": r"abonelig\w{0,8}[\s_-]*(?:iptal|sonlandir)|abonelik[\s_-]*iptal|cancel_?-?subscription|subscriptions?[.:>-]+cancel|billing_?portal",
 "indirim": r"\b(?:eski_?fiyat|old_?price|compare_?at|indirimsiz\w*|original_?price|indirimli_?fiyat|discounted_?price|sale_?price)\w{0,8}",
 "fiyat_gecmisi": r"price_?histor\w*|fiyat_?gecmis\w*|lowest_?price|en_?dusuk_?fiyat",
 "kart_verisi": r"\b(?:cvv|cvc|cvv2|kart_?no|kart_?numarasi|card_?number|cardnumber)\b",
}
RX = {k: re.compile(v) for k, v in SIG.items()}
ORNEK = re.compile(r"your|example|ornek|x{4}|placeholder|dummy|buraya")
YER_TUTUCU = re.compile(r"\[[^\]\n]{0,60}(?:doldurulacak|buraya|eklenecek)[^\]\n]{0,30}\]|lorem ipsum|(?<!yeni )\b(?:icerigi|icerik|met(?:in|ni))\b[^\n.]{0,60}\beklenecek")
YONETIM = re.compile(r"(^|/)(?:admin|filament|nova|panel|backoffice|yonetim)\w*/", re.I)
# Künyede örnek değer. "Örnek Mah." gerçekten var olduğu için tek başına şüpheli sayılmaz.
SAHTE = {"kunye_adres": re.compile(r"\b(?:demo|deneme|test|lorem|ornek)\s+(?:cad|sok|sk\b|bulv)|\b(?:demo|deneme|test|lorem)\s+mah"),
         "kunye_telefon": re.compile(r"000[\s.-]?00[\s.-]?00|555[)\s.-]*555[\s.-]?55[\s.-]?55|123[\s.-]?45[\s.-]?67"),
         "kunye_eposta": re.compile(r"@(?:example|ornek|demo|test|domain|siteniz)\.")}
ARAYUZ = SABLON | {".jsx", ".tsx", ".vue", ".svelte", ".astro"}  # test verisi ve betiklerdeki örnekler gürültü olur
def kunye_turu(k, low, m):
    """'gercek', 'sahte' veya 'ipucu' (form alanındaki örnek)"""
    if k not in SAHTE: return "gercek"
    bas = low.rfind("\n", 0, m.start()) + 1
    if re.search(r"placeholder\s*[:=][^>\n]*$", low[max(bas, m.start() - 80):m.start()]): return "ipucu"
    return "sahte" if SAHTE[k].search(low[max(bas, m.start() - 40):m.end() + 30].split("\n")[0]) else "gercek"
# Boş kalırsa sorun olan sayfalar
YASAL_YOL = re.compile(r"kvkk|aydinlatma|gizlilik|privacy|kisisel|mesafeli|sozlesme|iade|cayma|cerez|cookie|kosul|terms|bilgilendirme|islem-?rehber")
KVKK_YOL = re.compile(r"kvkk|aydinlatma|kisisel")

# Envanter: hangi veri, hangi servis. Raporda aydınlatma metniyle karşılaştırılır.
VERI = {"e-posta": r"e_?-?mail|e_?-?posta", "telefon": r"telefon|phone|\bgsm\b", "ad soyad": r"ad_?soyad|full_?name|first_?name|soyad|musteri_?ad|customer_?name",
        "adres": r"\badres\w{0,6}\b|(?<!ip_)(?<!mac_)(?<!e)address(?:_?line|es)?\b", "TC kimlik no": r"\btckn\b|tc_?kimlik|\btc_?no\b", "doğum tarihi": r"dogum_?tarih|birth_?da|date_?of_?birth",
        "konum": r"geolocation|geolocator|\blatitude\b|\benlem\b|cllocation", "IP adresi": r"ip_?addr|remote_?addr|client_?ip|x-forwarded-for",
        "ses kaydı": r"call_?recording|ses_?kaydi|gorusme_?kaydi", "sağlık verisi": r"kan_?grubu|hastalik|saglik_?(?:bilgi|durum|verisi)|\bpatient\b"}
SERVIS = {"OpenAI": r"api\.openai|openai-php|openai\\laravel|(?:from|import|require\()\s*[\"']?openai\b|new openai\(|@ai-sdk/openai|langchain_openai|openai_api_key", "Anthropic": r"api\.anthropic|@anthropic-ai/|(?:from|import)\s+anthropic\b|new anthropic\(|@ai-sdk/anthropic|langchain_anthropic|anthropic_api_key", "Google Gemini": r"generativelanguage|@google/genai|google\.generativeai", "Supabase": r"supabase", "Firebase": r"firebase", "AWS": r"amazonaws|@aws-sdk|\bboto3\b", "Cloudflare Web Analytics": r"cloudflareinsights", "Cloudflare R2": r"r2\.cloudflarestorage|r2\.dev",
          "Stripe": r"api\.stripe|@stripe|\bstripe\(", "Sentry": r"@sentry|sentry_sdk|sentry_flutter", "SendGrid": r"sendgrid", "Mailgun": r"mailgun", "Resend": r"\bresend\.emails|from [\"']resend", "Mailchimp": r"mailchimp", "Twilio": r"twilio", "OneSignal": r"onesignal",
          "Google Analytics/Tag Manager": r"googletagmanager|google-analytics|\bgtag\(|react-ga", "Meta Pixel": r"\bfbq\(|connect\.facebook\.net", "Hotjar": r"hotjar", "Microsoft Clarity": r"clarity\.ms", "TikTok Pixel": r"analytics\.tiktok", "Yandex Metrica": r"mc\.yandex",
          "PostHog": r"posthog", "Mixpanel": r"mixpanel", "Google Fonts": r"fonts\.(?:googleapis|gstatic)", "reCAPTCHA": r"recaptcha", "YouTube gömme": r"youtube\.com/embed", "WhatsApp Cloud API": r"graph\.facebook\.com|whatsapp_?(?:business|cloud|token)", "Vercel": r"@vercel/", "RevenueCat": r"revenuecat|purchases_flutter"}
VERI = {k: re.compile(v) for k, v in VERI.items()}; SERVIS = {k: re.compile(v) for k, v in SERVIS.items()}

# KVKK m.10 ve Aydınlatma Tebliği unsurları
UNSUR = {"veri sorumlusunun kimliği": r"veri sorumlusu", "işleme amacı": r"\bamac", "kime ve neden aktarıldığı": r"aktar(?:il|im|ma|abil|iyor)|paylas(?:il|iyor|abil|im)",
         "toplama yöntemi": r"(?:otomatik|elektronik|fiziki|kagit)[^.]{0,80}(?:yol|yontem|ortam)|toplama yontem", "hukuki sebep": r"hukuki sebe|hukuki dayana|hukuka uygunluk sebe|mesru menfaat|5\s*(?:inci|\.)\s*madde|madde\s*5\b|m\.\s*5\b",
         "m.11 hakları": r"11\s*(?:inci|\.)\s*madde|madde\s*11\b|m\.\s*11\b|ilgili kisi(?:nin|lerin)? hak", "başvuru yolu": r"basvuru"}
UNSUR = {k: re.compile(v) for k, v in UNSUR.items()}

AD = r"\w{0,30}" + P + r"\w{0,30}"
CMP = re.compile(AD + r"[\"'\]()]*\s*(?:===?|!==?)\s*(?![\"'`]|null|undefined|none|nil|true|false|\d|string\.)[\w$.>\[\]'\":(?-]{0,60}?" + AD + r"|" + AD + r"(?:\(\))?\.equals\(\s*(?!null|[\"'])[\w.$(]{0,60}" + AD + r"|\.equals\([^;\n]{0,60}?" + AD + r"[^;\n]{0,60}?" + AD + r"|str(?:case)?cmp\([^;\n]{0,80}?" + AD + r"[^;\n]{0,80}?" + AD)
SIFRE_ADI = re.compile(AD)
# Şifre adından bunlar çıkınca geriye bir şey kalıyorsa (re_, 2, confirm, check, hash, type...) kayıtlı şifreyle karşılaştırma değildir.
EK = re.compile(r"_|^(?:get|set)|" + P + r"|user|kullanici|uye|admin|musteri|customer|db|stored|saved|kayitli|input|entered|girilen|gelen|plain|raw|form|login|posted|request|req|str|text|value|deger")
ESKI = re.compile(r"^(?:old|current|eski|mevcut)$")
def karsilastirma(l):
    """'kesin', 'aday' veya None"""
    for m in CMP.finditer(l):
        if re.search(r"hash|crypt|encoder|verify", m[0]): continue
        kalan = [EK.sub("", a) for a in SIFRE_ADI.findall(m[0])]
        if len(kalan) < 2: continue
        if not any(kalan): return "kesin"
        if "" in kalan and any(ESKI.match(k) for k in kalan if k): return "aday"
    return None
CMP_SABIT = re.compile(P + r"[\"'\])]*\s*[=!]==?\s*(?-i:[A-Z][A-Z0-9_]{3,})\b", re.I)
SEED = re.compile(r"seed", re.I); SEED_SIFRE = re.compile(r"\b" + P + r"[\"']?\s*(?:=>|:|=)\s*[\"'](?!\$2|\$arg)[^\"'\n]{3,}[\"']")
SAVE = re.compile(r"\b(?:create|insert|insertone|insert_one|save|updateorcreate|insertorupdate)\s*\(|insert\s+into\s+[\w.\"`]+\s*\([^)]{0,300}\b" + P + r"\b")
SAVE_P = re.compile(r"[{,(]\s*" + P + r"\s*[,})]|['\"]?\b" + P + r"['\"]?\s*(?::(?!:)|=>)\s*(?!true|false|string|z\.|\{)['\"$\w]")
HAM = r"(?:\$?request|\$?req|\$_post|\$_request|params|\$?input|dto|model|form|cmd|command|payload|body|viewmodel|m|vm|cleaned_data)"
ATA = re.compile(r"(?:->|\.|[{,(]\s*|^\s*)[\"']?" + P + r"[\"']?\s*(?:=>|=(?!=)|:(?!:))\s*(?:await\s+)?" + HAM + r"(?:\b|(?<=\$))[\s.\[(>'\"-]", re.M)
ATA_SQL = re.compile(r"\b(?:insert\s+into|update)\s[^;\n]{0,200}\bset\b[^;\n]{0,200}\b" + P + r"\s*=\s*(?:[?:$%'\"@]|\{)")
ATA_OK = re.compile(r"\b(?:const|let|var|final|string|auto)\s+\w*" + P + r"\w*\s*[=:]|create_?user|authenticate|attempt|sign_?in|log_?in\(|compare|verify|check|validat|rules|fetch\(|axios|schema|settings|databases?\b|smtp|\bmail\w*\.|nodemailer|transport|redis|db_")
SETTER = re.compile(r"\.setpassword\(\s*\w{1,30}(?:\.get|\.)" + P + r"\b")
LOG = re.compile(r"(?:console\.\w+|\bprint(?:ln|f)?|logg?er?\.\w+|\blog\.\w+|error_log|log::\w+|var_dump|debugprint|system\.out\.print\w*|console\.write\w*)\s*\(([^\n]{0,300})")
LOG_VERI = re.compile(r"\breq(?:uest)?\.body\b(?!\.\w)|request->all\(\)|\btckn\b|\bcvv\b|kart_?no|card_?number")

# ---------------------------------------------------------------- maskeleme
ACIK = {"aydinlatma", "gizlilik", "metin_linki", "cerez_onayi", "kunye_sayfa", "kunye_unvan", "kunye_sicil", "kunye_kep", "etbis", "islem_rehberi", "yenileme_metni", "on_bilgilendirme", "mesafeli", "cayma", "iptal_yolu",
        "ileti_ret", "ileti_ret_zayif", "ileti_iys", "ileti_iys_kelime", "ileti_onay", "gorusme_bildirimi", "icerik_sikayet", "yer_tutucu", "hesap_silme", "saklama", "izleyici"}
IZINLI = set("password passwd parola sifre pwd email e-mail eposta e-posta tel text checkbox file telefon phone name ad id post get users user kullanici kullanicilar musteri md5 sha1 sha256 base64 hex utf8 utf-8 submit true false public public-read kvkk consent subscription payment".split())
LIT = re.compile(r"(['\"`])((?:\\.|(?!\1).){0,400}?)\1")
GIZLI_ANAHTAR = re.compile(r"((?:" + P + r"|pass|secret|token|salt|\bsid|_sid|credential|key|auth)\w*[\"']?\s*(?:=>|[:=])\s*)(?![\"'`$({\[]|\s)([^\s,;)}]{4,})", re.I)

def mask(s, siki=True, ayar=False):
    """siki: bilinen kısa kelimeler dışındaki bütün metin değerlerini gizle."""
    s = " ".join(s.split())
    def lit(m):
        ic = m[2]
        if not ic or norm(ic) in IZINLI: return m[0]
        if not siki and not re.search(r"(?=\S*\d)(?=\S*[A-Za-z])[\w.+/=-]{12,}", ic): return m[0]
        degis = " ".join(re.findall(r"\$\{[^}]{0,60}\}", ic))
        return m[1] + "***" + degis + m[1]
    if siki or re.search(P + r"|secret|token|api_?key", norm(s)): siki = True
    s = LIT.sub(lit, s)
    if siki: s = re.sub(r"(['\"`])(?!\*\*\*)[^'\"`]{6,}$", r"\1***", s)  # kesilmiş, kapanmamış değer
    if ayar:  # tırnaksız değerlerin tamamı
        s = re.sub(r"^(\s*(?:-\s+)?[\w.\-/\"']+\s*[:=]\s*)(?![\"'{\[*]).+$", r"\1***", s)
        s = GIZLI_ANAHTAR.sub(r"\1***", s)
        if siki: s = re.sub(r">[^<>]{3,}(?=<|$)", ">***", s)
    else: s = GIZLI_ANAHTAR.sub(lambda m: m[1] + ("***" if re.search(r"\d", m[2]) and not re.search(r"[.(\[>]", m[2]) else m[2]), s)
    s = re.sub(r"(://[^/\s:@]+:)[^@\s/]+@", r"\1***@", s)
    s = re.sub(r"[\w.+-]+@(?=[\w-]+\.)", "***@", s)
    s = re.sub(r"\bTR\d{2}(?:\s?\d){15,24}", "***", s, flags=re.I)
    s = re.sub(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)", "***", s)
    s = re.sub(r"(?<!\d)\+?(?:90)?[\s(]*0?[\s(]*\d{3}[)\s.-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}(?!\d)", " ***", s)
    s = re.sub(r"\b\d{9,}\b", "***", s)
    s = re.sub(r"\b(?:sk|rk|pk|re|gh[pousr]|xox[abpr]|SG|AKIA)[-_.]?[\w.-]{12,}", "***", s)
    return s[:157] + "..." if len(s) > 160 else s

def strip_strings(s):
    """Düz metni at, ${x} / {x} içindeki değişkenleri tut."""
    return re.sub(r"(['\"`])(.*?)\1", lambda m: " ".join(re.findall(r"\{([^}]*)\}", m[2])), s)

# ---------------------------------------------------------------- kod taraması
class Bulgu:
    def __init__(self):
        self.h, self.n, self.f = {}, {}, {}
        self.veri, self.servis, self.metinler, self.bos = {}, {}, [], []
    def add(self, k, yer, metin, ayar=False):
        self.n[k] = self.n.get(k, 0) + 1
        self.f.setdefault(k, set()).add(re.sub(r":\d+$", "", yer))
        v = self.h.setdefault(k, [])
        if len(v) < 6: v.append({"yer": yer, "satir": mask(metin, k not in ACIK, ayar)})
    def ekle(self, o):
        for k, n in o.n.items():
            self.n[k] = self.n.get(k, 0) + n; self.f.setdefault(k, set()).update(o.f[k])
            v = self.h.setdefault(k, []); v += o.h[k][:max(0, 6 - len(v))]
        for bu, su in ((self.veri, o.veri), (self.servis, o.servis)):
            for k, v in su.items(): bu.setdefault(k, []).extend(v)
        self.metinler += o.metinler
    def dosyalar(self, *ks): return set().union(*(self.f.get(k, set()) for k in ks))
    def __contains__(self, k): return k in self.h

YORUM = re.compile(r"(\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|/\*.*?\*/|<!--.*?-->|\{\{--.*?--\}\}|<%--.*?--%>|@\*.*?\*@|\{#.*?#\}", re.S)
SATIR_YORUM = re.compile(r"^[ \t]*(?://|#(?!\{|\[)|--\s).*$", re.M)
def yorumsuz(t, ext):
    """Yorumları boşlukla değiştirir; satır numaraları korunur."""
    if ext in {".md", ".mdx", ".txt", ".json", ".arb", ".po"}: return t
    bos = lambda m: m[0] if m.lastindex else re.sub(r"[^\n]", " ", m[0])
    return SATIR_YORUM.sub(lambda m: " " * len(m[0]), YORUM.sub(bos, t))

def oku(p):
    b = p.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16", "replace")
    if b[1:200:2].count(0) > len(b[1:200:2]) * 0.6: return b.decode("utf-16-le", "replace")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("cp1254", "replace")

def scan_text(b, yer, t, ext=".html", kod=True, envanter=True):
    """t: yorumları ayıklanmış özgün metin. yer(satır_no) -> kanıt adresi."""
    satir = t.split("\n"); low = norm(t)
    if YER_TUTUCU.search(low):  # doldurulmamış alan, istenen bilginin varlığına kanıt olamaz
        ls = low.split("\n")
        for i, l in enumerate(ls):
            if YER_TUTUCU.search(l): b.add("yer_tutucu", yer(i), satir[i]); ls[i] = " " * len(l)
        low = "\n".join(ls)
    bas = [0]
    for s in satir: bas.append(bas[-1] + len(s) + 1)
    no = lambda pos: bisect.bisect_right(bas, pos) - 1
    ayar = ext in AYAR
    def goster(m):
        i = no(m.start())
        if len(satir[i]) <= 400: return i, satir[i]
        return i, "(uzun satır)" + (" " + t[m.start():m.end()][:60] if k in ACIK else "")
    for k, rx in RX.items():
        if not kod and (k.startswith("sifre_") or k == "odeme" and ayar): continue
        son = -1
        for m in rx.finditer(low):
            if k == "sir_kodda" and ORNEK.search(m[0]): continue
            i, g = goster(m); tur = kunye_turu(k, low, m)
            if tur != "gercek":
                if tur == "sahte" and (not kod or ext in ARAYUZ or ".blade." in yer(i)): b.add("kunye_sahte", yer(i), g, ayar)
                continue
            if i != son: b.add(k, yer(i), g, ayar)
            son = i
    if envanter:
        for ad, rx in VERI.items():
            m = rx.search(low)
            if m: b.veri.setdefault(ad, []).append(yer(no(m.start())))
        for ad, rx in SERVIS.items():
            m = rx.search(low)
            if m: b.servis.setdefault(ad, []).append(yer(no(m.start())))
    if not kod or not re.search(P + r"|tckn|\bcvv\b|kart_?no|card_?number|\bbody\b|request->all", low): return
    ll = low.split("\n")
    yakin = lambda i, once=12, sonra=9: "\n".join(ll[max(0, i - once):i + sonra])
    for i, l in enumerate(ll):
        if len(l) > 2000: continue
        m = LOG.search(l)
        if m:
            if re.search(r"\b" + P + r"\b", strip_strings(m[1])): b.add("sifre_log", yer(i), satir[i])
            if LOG_VERI.search(strip_strings(m[1])): b.add("veri_log", yer(i), satir[i])
        if not re.search(P, l) and not SAVE.search(l): continue
        kr = karsilastirma(l)
        if CMP_SABIT.search(satir[i]): b.add("sifre_sabit", yer(i), satir[i])
        elif kr: b.add("sifre_duz_karsilastirma" if kr == "kesin" else "sifre_eskiyle_karsilastirma", yer(i), satir[i])
        guvenli = re.search(HASHY + "|" + MANAGED, yakin(i))
        if guvenli: continue
        if SEED.search(yer(i)) and SEED_SIFRE.search(l): b.add("sifre_sabit", yer(i), satir[i])
        if SETTER.search(l) or ATA_SQL.search(l) or ATA.search(l) and not ATA_OK.search(l) or SAVE.search(l) and SAVE_P.search("\n".join(ll[i:i + 9])):
            b.add("sifre_duz_kayit", yer(i), satir[i])

def dosya_tara(is_):
    """Tek dosya -> (durum, ad, Bulgu). Ayrı süreçte çalışabilir."""
    yol, rel, ext = is_
    try:
        if os.path.getsize(yol) > MAX_SIZE: return "atla", rel, None
        t = oku(Path(yol)).replace("\r\n", "\n")
    except OSError: return "atla", rel, None
    if ext in {".js", ".mjs", ".cjs"} and len(t) > 50_000 and t.count("\n") < len(t) / 1000: return "atla", rel + " (küçültülmüş)", None
    b = Bulgu(); t = yorumsuz(t, ext); kod = ext in KOD | SABLON
    scan_text(b, lambda i: f"{rel}:{i + 1}", t, ext, kod, kod)
    nt = norm(t)
    if len(nt) > 1200 and re.search(r"aydinlatma|gizlilik|privacy|kvkk", norm(rel)) and RX["aydinlatma"].search(nt): b.metinler.append((rel, nt))
    return "ok", rel, b

def isle(isler):
    """Büyük projede dosyaları süreçlere böler; olmazsa tek süreçle devam eder."""
    n = min(6, (os.cpu_count() or 2) // 2)
    if len(isler) >= 300 and n > 1:
        try:
            with ProcessPoolExecutor(n) as ex: return list(ex.map(dosya_tara, isler, chunksize=20))
        except (OSError, RuntimeError, ImportError): pass
    return [dosya_tara(x) for x in isler]

def git_yoksay(root):
    """.gitignore'a uyan, izlenmeyen dosya ve klasörler (klasörler / ile biter). Git yoksa boş."""
    try: r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "-o", "-i", "--exclude-standard", "--directory"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired): return set()
    return set() if r.returncode else {x for x in r.stdout.decode("utf-8", "replace").split("\0") if x not in ("", "./")}

def scan_code(root, haric=()):
    root = Path(root).resolve(); yoksay, yok = git_yoksay(root), []; haric = [h.replace("\\", "/").strip("/") for h in haric]
    disla = lambda rel, ad: any(fnmatch(rel, h) or fnmatch(ad, h) for h in haric)
    b = Bulgu(); test, isler, atla, uzanti, klasor, t0 = [], [], [], {}, set(), time.time(); gizli, belge = [], 0
    for d, ds, fs in os.walk(root):
        kok = Path(d) == root; tut = []
        for x in sorted(ds):
            if x in SKIP_DIRS or kok and x in KOK_SKIP: klasor.add(Path(d, x).relative_to(root).as_posix())
            elif disla(Path(d, x).relative_to(root).as_posix(), x): klasor.add(Path(d, x).relative_to(root).as_posix())
            elif x.startswith("."):
                if x != ".git": gizli.append(Path(d, x).relative_to(root).as_posix())
            elif Path(d, x).relative_to(root).as_posix() + "/" in yoksay: yok.append(Path(d, x).relative_to(root).as_posix() + "/")
            else: tut.append(x)
        ds[:] = tut
        for f in sorted(fs):
            p = Path(d, f); rel = p.relative_to(root).as_posix(); ext = p.suffix.lower()
            if disla(rel, f): continue
            if rel in yoksay and ext in KOD | SABLON | METIN: yok.append(rel); continue
            if ext not in KOD | SABLON | METIN:
                if ext and ext not in IKILI and not f.startswith("."): uzanti[ext] = uzanti.get(ext, 0) + 1
            elif SKIP_FILES.search(f) or ext in {".md", ".txt"} and not MD_ICERIK.search(rel): belge += 1
            elif TEST_PATH.search(rel): test.append(rel)
            else: isler.append((str(p), rel, ext))
    if len(isler) >= 300: print(f"  {len(isler)} dosya taranıyor...", file=sys.stderr, flush=True)
    for durum, rel, x in isle(isler):
        if durum == "ok": b.ekle(x)
        else: atla.append(rel)
    git = gizli_dosyalar(root, b)
    return b, {"dosya": len(isler) - len(atla), "test_dosyasi_atlandi": len(test), "test_klasorleri": sorted({r.rsplit("/", 1)[0] if "/" in r else "." for r in test})[:12], "belge_atlandi": belge, "gizli_klasorler": gizli[:12], "gitin_yoksaydiklari": sorted(yok)[:20], "okunamayan_veya_buyuk": atla[:20], "atlanan_klasorler": sorted(klasor)[:20],
               "taninmayan_uzantilar": dict(sorted(uzanti.items(), key=lambda x: -x[1])[:12]), "git": git, "sure_sn": round(time.time() - t0, 1)}

def gizli_dosyalar(root, b):
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, timeout=30)
        if r.returncode: raise OSError
        izlenen = r.stdout.decode("utf-8", "replace").split("\0"); git = any(izlenen)
    except (OSError, subprocess.TimeoutExpired): izlenen, git = [], False
    for f in izlenen:
        ad = Path(f).name
        if re.fullmatch(r"\.env(\..+)?", ad) and not re.search(r"example|sample|dist|template|ornek", ad): b.add("env_git", f, "(içerik okunmadı)")
        elif re.fullmatch(r"(?i)(?:appsettings\.prod\w*\.json|.*service-?account.*\.json|(?!.*(?:cacert|ca-cert|public|\.pub|fullchain|cert\.pem)).*\.pem|(?!debug\.).*\.(?:p12|pfx|jks|keystore)|id_rsa)", ad): b.add("env_git", f, "(içerik okunmadı; gizli değer içerebilir)")
    return git

# ---------------------------------------------------------------- canlı site
CERCEVE = {"nav", "header", "footer", "aside"}
class Sayfa(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.links, self.text, self.ham, self.skip, self.a = [], [], [], 0, None
        self.ana, self.cerceve, self.main_var, self.ana_metin, self.dis_metin, self.ana_link = 0, 0, False, [], [], []
    def handle_starttag(self, t, a):
        d = {k: (v or "") for k, v in a}
        self.ham.append(f"<{t} " + " ".join(k + (f'="{v[:300]}"' if v else "") for k, v in d.items()) + ">")
        if t in ("script", "style"): self.skip += 1
        if t == "main": self.ana += 1; self.main_var = True
        if t in CERCEVE: self.cerceve += 1
        if t in ("a", "iframe", "embed", "object") and (self.ana or not self.cerceve): self.ana_link.append((bool(self.ana), t, d.get("href", "")))
        if t == "a": self.links.append([d.get("href", ""), ""]); self.a = self.links[-1]
    def handle_endtag(self, t):
        if t in ("script", "style") and self.skip: self.skip -= 1
        if t == "a": self.a = None
        if t == "main" and self.ana: self.ana -= 1
        if t in CERCEVE and self.cerceve: self.cerceve -= 1
        if t in ("p", "div", "li", "br", "td", "h1", "h2", "h3", "footer"): self.text.append("\n")
    def handle_data(self, d):
        if self.skip: self.ham.append(d[:20000])
        else:
            self.text.append(d)
            if self.ana: self.ana_metin.append(d)
            elif not self.cerceve: self.dis_metin.append(d)
            if self.a: self.a[1] += d[:80]
    def icerik(self):
        """<main> içi; yoksa menü, üst ve alt bilgi dışındaki metin. (metin, metnin başka yerde olma ihtimali)"""
        t = " ".join("".join(self.ana_metin if self.main_var else self.dis_metin).split())
        ls = [(e, h) for ana, e, h in self.ana_link if ana or not self.main_var]
        return t, not t or any(e != "a" or re.search(r"\.(?:pdf|docx?)\b", h, re.I) for e, h in ls) or len(ls) > 2

# Yalnızca okunacak sayfalar. Silme/iptal/çıkış gibi GET ile işlem yapabilecek adreslere gidilmez.
ILGILI = re.compile(r"kvkk|aydinlatma|gizlilik|privacy|iletisim|contact|hakkimizda|about|kunye|mesafeli|sozlesme|iade|cayma|cerez|cookie|kayit|register|signup|fiyat|pricing|paket|terms|kosul|sikayet|bilgilendirme|islem[\s_-]*rehber|erisilebilirlik|kisisel|ulasin|hukuk|yasal|legal")
TEHLIKE = re.compile(r"\bsil\b|/sil|delete|remove|log-?out|sign-?out|cikis|kapat|satin|dondur|yeniden|gonder|kayit-?ol|indir|unsubscribe|abonelikten|iptal(?!\w*[-_](?:ve[-_])?iade)|cancel|fesh|fesih|confirm|onayla|dogrula|verify|activate|aktif|kabul|reddet|accept|sepet|cart|\bekle|\badd\b|/kur\b|alarm|/api/")

def kaynak(u):
    p = urlparse(u); h = (p.hostname or "").lower()
    return (h[4:] if h.startswith("www.") else h), p.port or {"http": 80, "https": 443}.get(p.scheme)
def ayni(u, v):
    a, b = kaynak(u), kaynak(v)
    return a[0] == b[0] and (a[1] == b[1] or {a[1], b[1]} == {80, 443})

def scan_url(url, limit=15, sure=120):
    if not re.match(r"[a-z][a-z0-9+.-]*://", url, re.I): url = "https://" + url
    if urlparse(url).scheme not in ("http", "https"): raise ValueError("yalnızca http/https adresi verilebilir")
    b, jar = Bulgu(), CookieJar(); taban = [url]
    class Yon(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, yeni):
            if urlparse(yeni).scheme not in ("http", "https") or not ayni(yeni, taban[0]): raise OSError("başka siteye yönlendi: " + (urlparse(yeni).hostname or "?"))
            return super().redirect_request(req, fp, code, msg, hdrs, yeni)
    op = build_opener(HTTPCookieProcessor(jar), Yon)
    q, seen, pages, hata, son_an = [url], set(), [], [], time.time() + sure
    info = {"sayfalar": pages, "hatalar": hata}
    while q and len(seen) < limit and time.time() < son_an:
        u = q.pop(0)
        if u in seen: continue
        seen.add(u); bas = time.time()
        try:
            with op.open(Request(quote(u, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": "Mozilla/5.0 (uyum-tarama)", "Accept-Language": "tr"}), timeout=max(1, min(15, son_an - time.time()))) as r:
                if "html" not in r.headers.get("Content-Type", ""): continue
                parca, boy = [], 0
                while boy < 3_000_000 and time.time() < min(son_an, bas + 30):
                    x = r.read1(65536)
                    if not x: break
                    parca.append(x); boy += len(x)
                ham, cs, son = b"".join(parca), r.headers.get_content_charset(), r.geturl()
                if r.headers.get("cf-ray"): b.servis.setdefault("Cloudflare (CDN)", []).append(son)
        except HTTPError as e: hata.append(f"{u} -> {e.code}"); continue
        except Exception as e: hata.append(f"{u} -> {e if isinstance(e, OSError) and 'yönlendi' in str(e) else type(e).__name__}"); continue
        m = re.search(rb"<meta[^>]{0,200}charset=[\"']?([\w-]+)", ham[:4096], re.I)
        try: html = ham.decode(cs or (m[1].decode() if m else "utf-8"), "replace")
        except LookupError: html = ham.decode("utf-8", "replace")
        if any(x["url"].rstrip("/") == son.rstrip("/") for x in pages): continue
        s = Sayfa(); s.feed(html); metin = "".join(s.text); icerik, belirsiz = s.icerik()
        if not pages: info["https"], info["ilk_yanit_cerezleri"] = son.startswith("https://"), sorted(c.name for c in jar)
        pages.append({"url": son, "metin_uzunlugu": len(metin.strip()), "icerik_uzunlugu": len(icerik)})
        if YASAL_YOL.search(norm(urlparse(son).path)) and (len(icerik) < 300 or YER_TUTUCU.search(norm(icerik)) and len(icerik) < 600): b.bos.append((son, len(icerik), not belirsiz))
        scan_text(b, lambda i, son=son: son, metin, ".html", False, False)
        # öznitelik ve script izleri yalnızca etiketlerde görünür
        ham_metin = "\n".join(s.ham); hn = norm(ham_metin)
        for k in ("izleyici", "izleyici_cerezsiz", "cerez_onayi", "veri_formu", "sifre_alani", "kunye_telefon", "kunye_eposta", "riza_onisaretli", "aydinlatma", "gizlilik", "metin_linki"):
            m = next((m for m in RX[k].finditer(hn) if kunye_turu(k, hn, m) == "gercek"), None)
            if m: b.add(k, son, ham_metin[hn.rfind("\n", 0, m.start()) + 1:].split("\n", 1)[0][:300])
        for ad, rx in SERVIS.items():
            if rx.search(hn): b.servis.setdefault(ad, []).append(son)
        nm = norm(icerik)
        if len(nm) > 1200 and re.search(r"aydinlatma|gizlilik|privacy|kvkk", norm(urlparse(son).path)): b.metinler.append((son, nm))
        for h, yazi in s.links:
            try: v = urldefrag(urljoin(son, h))[0]; uygun = v.startswith("http") and ayni(v, url) and not urlparse(v).query
            except ValueError: continue
            yol = norm(urlparse(v).path)
            if uygun and v not in seen and not TEHLIKE.search(yol) and (ILGILI.search(yol) or ILGILI.search(norm(yazi))): q.append(v)
        # sayfa hakkı önce yasal sayfalara, en son blog yazılarına gider
        q.sort(key=lambda v: 2 if re.search(r"/(?:blog|haber\w*|news|makale\w*)/", urlparse(v).path) else 0 if YASAL_YOL.search(norm(urlparse(v).path)) or re.search(r"iletisim|contact|kunye", norm(urlparse(v).path)) else 1)
    info["js_ile_ciziliyor_olabilir"] = bool(pages) and pages[0]["metin_uzunlugu"] < 400
    return b, info

# ---------------------------------------------------------------- değerlendirme
def karar(b, canli, git=True, https=True):
    """EKSİK: güçlü iz. İNCELE: aday. İZ VAR: karşılığına benzer iz. İZ YOK: tetikleyen iz görülmedi (kapsam dışı demek değildir)."""
    R = []
    def ekle(no, ad, durum, neden, *ks):
        R.append({"no": no, "madde": ad, "durum": durum, "neden": neden, "kanit": {k: {"toplam": b.n[k], "ornek": b.h[k]} for k in ks if k in b}})
    var = lambda *ks: any(k in b for k in ks)
    ayni_dosya = lambda x, y: bool(b.dosyalar(x) & b.dosyalar(y))
    kisalt = lambda xs, n=15: ", ".join(xs[:n]) + (f" (+{len(xs) - n})" if len(xs) > n else "")

    if canli:
        if not https: ekle("1c", "HTTPS", "EKSİK", "Site şifrelenmemiş bağlantıyla açılıyor.")
    else:
        kotu = ["sifre_duz_karsilastirma", "sifre_sorguda", "sifre_hashsiz_ayar"]; aday = ["sifre_eskiyle_karsilastirma", "sifre_duz_kayit", "sifre_zayif_hash", "sifre_cihazda", "sifre_log", "sifre_sabit"]
        iyi = ["sifre_hash", "sifre_yonetilen"]
        if var(*kotu): d, n = "EKSİK", "Şifre düz metin olarak karşılaştırılıyor, sorgulanıyor veya hash'siz ayarlanmış görünüyor."
        elif var(*aday): d, n = "İNCELE", "Hash'siz kayıt, zayıf hash, cihazda saklama, koda yazılmış şifre veya şifrenin loglanması ihtimali var."
        elif var(*iyi): d, n = "İZ VAR", "Güçlü hash veya yönetilen kimlik servisi izi var; bütün kayıt/sıfırlama yollarını doğrula."
        elif var("sifre_alani"): d, n = "İNCELE", "Şifre alanı var, hash izi yok; kimlik doğrulama başka depoda olabilir."
        else: d, n = "İZ YOK", "Şifre izi bulunamadı. Projede giriş varsa ilgili dosyaları elle bul ve oku."
        ekle("1a", "Şifrelerin saklanması", d, n, *kotu, *aday, *iyi, "sifre_alani")
        if var("env_git"): ekle("1b", "Git'teki gizli dosyalar", "EKSİK", "Gizli değer taşıyabilecek dosya git'te izleniyor; içinde gerçek anahtar varsa değiştirilmeli.", "env_git")
        else: ekle("1b", "Git'teki gizli dosyalar", "İZ VAR" if git else "İNCELE", "İzlenen .env veya anahtar dosyası yok (geçmiş commit'lere bakılmadı)." if git else "Bu klasörde git'e eklenmiş dosya görülmedi; bakılamadı.")
        if var("sir_kodda"): ekle("1c", "Koda yazılmış gizli anahtar", "EKSİK", "Canlı anahtar biçiminde değer var. Koddan çıkar ve sağlayıcıda yenile.", "sir_kodda")

    if var("herkese_acik"): ekle("1d", "Herkese açık veri kuralı", "EKSİK", "Veritabanı kuralı herkese erişim veriyor görünüyor.", "herkese_acik")
    elif var("herkese_okunur"): ekle("1d", "Herkese açık veri kuralı", "İNCELE", "Bu koleksiyonu herkes okuyabiliyor; içinde kişisel veri var mı?", "herkese_okunur")
    if var("acik_depolama"): ekle("1e", "Herkese açık dosya depolama", "İNCELE", "Bu alana kişisel belge, ses veya fotoğraf yazılıyor mu? Adresi bilen açabilir mi?", "acik_depolama")

    toplar = var("veri_formu", "veri_formu_dinamik", "veri_model", "ozel_nitelikli", "sifre_alani")
    if toplar:
        kb = [x for x in b.bos if KVKK_YOL.search(norm(urlparse(x[0]).path))]
        bos = bool(kb) and not any(KVKK_YOL.search(norm(ad)) for ad, _ in b.metinler)  # bağlantı var ama açtığı sayfa boş
        ay = var("aydinlatma") and not bos
        ekle("2a", "KVKK aydınlatma metni", "İZ VAR" if ay else ("EKSİK" if any(x[2] for x in kb) else "İNCELE") if bos else "EKSİK" if (var("veri_formu") or canli) and not var("gizlilik") else "İNCELE",
             "Metin izi var; veri alınan yerde gösterildiğini ve m.10 unsurlarını doğrula." if ay else
             "Aydınlatma sayfası var ama içeriği boş görünüyor: " + kb[0][0] if bos else
             "Kişisel veri alınıyor, aydınlatma metni izi yok." + (" Gizlilik politikası var; tek başına yetmeyebilir, içeriğini oku." if var("gizlilik") else "")
             + (" Alan adları döngüyle yazılan form var; hangi verileri aldığını oku." if var("veri_formu_dinamik") else "")
             + ("" if var("veri_formu", "veri_formu_dinamik") or canli else " Yalnızca veri modeli görüldü; arayüz başka depoda olabilir."), "veri_formu", "veri_formu_dinamik", "veri_model", "aydinlatma", "gizlilik")
        yok = sorted(b.dosyalar("veri_formu", "veri_formu_dinamik") - b.dosyalar("aydinlatma", "gizlilik", "metin_linki"))
        if yok and ay: ekle("2a+", "Metne bağlantı vermeyen formlar", "İNCELE", "Sitede metin olması yetmez; dışarıdan kişilerin doldurduğu formlara bak: " + kisalt(yok, 25))
    else: ekle("2a", "KVKK aydınlatma metni", "İZ YOK", "Kişisel veri alanı görülmedi. Form veya model varsa elle bul.")
    for ad, t in b.metinler[:6]:
        yok = [k for k, rx in UNSUR.items() if not rx.search(t)]
        ekle("2a*", f"Metnin içeriği ({ad})", "İNCELE" if yok else "İZ VAR", ("Metinde izi görülmeyen m.10 unsurları: " + ", ".join(yok) + ". " if yok else "m.10 unsurlarının hepsinin izi var. ") + "Metni okuyarak doğrula.")
    if var("ozel_nitelikli"): ekle("2b", "Kimlik no / özel nitelikli veri", "İNCELE", "Gerçekten gerekli mi, nasıl korunuyor, erişim kimde?", "ozel_nitelikli")
    if var("riza_onisaretli"): ekle("2c", "Önceden işaretli onay kutusu", "EKSİK", "Onay etkin bir hareketle verilmeli.", "riza_onisaretli")
    if var("izleyici"): ekle("2d", "Çerez ve izleyici onayı", "İNCELE" if var("cerez_onayi") else "EKSİK",
        "Onay izi var; izleyicinin onaydan ÖNCE ve Reddet'ten SONRA çalışmadığını tarayıcıda doğrula." if var("cerez_onayi") else "İzleme kodu var, onay mekanizması izi yok.", "izleyici", "cerez_onayi")
    elif var("izleyici_cerezsiz"): ekle("2d", "Çerez ve izleyici onayı", "İNCELE", "Cloudflare Web Analytics var. Çerez kullanmadığını belirtir; tarayıcıda ölçerek doğrula ve metinde yazıldığına bak.", "izleyici_cerezsiz", "cerez_onayi")
    if b.servis: ekle("2e", "Yurt dışına aktarım ve dış servisler", "İNCELE", "Hangi kişisel verinin gittiğini, metinde yazıp yazmadığını ve KVKK m.9 dayanağını belirle: " + ", ".join(sorted(b.servis)))
    if not canli:
        if var("sifre_alani", "sifre_hash", "sifre_yonetilen"): ekle("2f", "Hesap silme ve saklama süresi", "İZ VAR" if var("hesap_silme") and var("saklama") else "İNCELE",
            ("Hesap silme izi var. " if var("hesap_silme") else "Hesap/veri silme izi yok. ") + ("Saklama süresi izi var." if var("saklama") else "Otomatik silme veya saklama süresi izi yok."), "hesap_silme", "saklama")
        if var("veri_log"): ekle("2g", "Loglara yazılan kişisel veri", "İNCELE", "İstek gövdesi, kimlik veya kart bilgisi loglanıyor olabilir.", "veri_log")
        if var("gorusme_kaydi"): ekle("2h", "Görüşme kaydı", "İNCELE", ("Bildirim izi var; her kanalda kayıttan önce okunduğunu doğrula." if var("gorusme_bildirimi") else "Kayıt izi var, arayana bildirim izi yok.") + " Kayıtlara oturumsuz erişilebiliyor mu?", "gorusme_kaydi", "gorusme_bildirimi")

    paz = var("ileti_pazarlama")
    if canli and (paz or var("ileti_onay")): ekle("3", "Ticari ileti", "İNCELE", "Sitede pazarlama/bülten izi var; gönderilen gerçek bir iletiyi ve kayıt formundaki onayı incele.", "ileti_pazarlama", "ileti_onay")
    elif not canli and var("ileti_gonderim") and (paz or var("ileti_zayif")):
        guclu = paz and ayni_dosya("ileti_gonderim", "ileti_pazarlama")
        ks = ("ileti_gonderim", "ileti_pazarlama", "ileti_zayif", "ileti_ret", "ileti_ret_zayif", "ileti_onay", "ileti_iys")
        # Yönetim panelindeki "abonelikten ayrılanlar" listesi alıcıya ret yolu vermez.
        if any(not YONETIM.search(f) for f in b.dosyalar("ileti_ret")): ekle("3a", "İletide ret yolu", "İZ VAR", "Ret yolu izi var; bağlantının çalıştığını ve gönderimi durdurduğunu doğrula.", *ks)
        elif var("ileti_ret", "ileti_ret_zayif"): ekle("3a", "İletide ret yolu", "İNCELE", "Yalnızca sütun, işlev veya yönetim paneli izi var. Alıcının iletiden ulaşacağı bağlantı ya da adres görülmedi.", *ks)
        else: ekle("3a", "İletide ret yolu", "EKSİK" if guclu else "İNCELE", "Pazarlama iletisi izi var, ret yolu izi yok." if guclu else "Gönderim ve pazarlama izleri ayrı dosyalarda; kampanya gerçekten gönderiliyor mu?", *ks)
        ekle("3b", "Önceden alınmış onay ve İYS", "İZ VAR" if var("ileti_onay") and var("ileti_iys") and not var("ileti_varsayilan") else "İNCELE",
             ("Varsayılan değer izinli görünüyor: hiç onay vermemiş kişiye gönderim yapılıyor mu? " if var("ileti_varsayilan") else "") +
             ("Onay kaydı izi var." if var("ileti_onay") else "Onay kaydı izi yok; ret etmemiş olmak onay sayılmaz.") + (" İYS bağlantısı izi var." if var("ileti_iys") else " İYS yalnızca kelime olarak geçiyor; aktarım izi yok." if var("ileti_iys_kelime") else " İYS izi yok."), "ileti_varsayilan", "ileti_onay", "ileti_iys", "ileti_iys_kelime")
    elif not canli: ekle("3", "Ticari ileti", "İZ YOK", "Pazarlama iletisi izi bulunmadı; Mailchimp/Brevo gibi bir panelden gönderim yapılıyor mu, kullanıcıya sor.", "ileti_gonderim")

    ku = {"kunye_unvan": "unvan", "kunye_adres": "adres", "kunye_telefon": "telefon", "kunye_eposta": "e-posta", "kunye_sicil": "MERSİS/vergi/sicil no"}
    satis = var("odeme") or canli and var("abonelik", "mesafeli")
    if satis: ku["kunye_kep"] = "KEP adresi"
    yok = [v for k, v in ku.items() if k not in b]; web = canli or var("kunye_sayfa", "veri_formu", "odeme")
    ekle("4", "Künye ve iletişim bilgisi", "İZ YOK" if not web else "İZ VAR" if not yok else "EKSİK" if canli and len(yok) >= 3 else "İNCELE",
         "Arayüz izi yok." if not web else "Bütün temel bilgilerin izi var." if not yok else "İzi bulunamayan: " + ", ".join(yok) + ". Bilgi veritabanından/ayardan geliyor olabilir.", "kunye_sayfa", *ku)
    if var("kunye_sahte"): ekle("4a", "Örnek görünen iletişim bilgisi", "İNCELE", "Adres, telefon veya e-posta şablondan kalmış görünüyor. Künyede sayılmadı; gerçek mi, doğrula.", "kunye_sahte")
    if satis:
        ekle("4b", "ETBİS kaydı", "İNCELE", "Kayıt koddan anlaşılamaz, kullanıcıya sor: kendi sitesinden veya uygulamasından satış yapan, satışa başlamadan önce ETBİS'e kaydolmalı."
             + (" Sitede ETBİS izi var; kaydın bu alan adını kapsadığını doğrula." if var("etbis") else ""), "etbis")
        ekle("4c", "İşlem rehberi", "İZ VAR" if var("islem_rehberi") else "İNCELE",
             "İzi var; ana sayfadan doğrudan ulaşıldığını doğrula." if var("islem_rehberi") else "Kendi sitesinden satışta ana sayfadan ulaşılan 'işlem rehberi' gerekir; izi yok.", "islem_rehberi")

    if not canli:
        if var("icerik_topluluk"):
            ekle("5a", "Kullanıcı içeriği ve şikâyet yolu", "İZ VAR" if var("icerik_sikayet") else "İNCELE",
                 "Bildirim/moderasyon izi var; talebin birine ulaştığını ve içeriği kaldırabildiğini doğrula." if var("icerik_sikayet") else
                 "Kullanıcı içeriği izi var, şikâyet yolu izi yok. İçerik başkalarına açık mı, önce onu belirle.", "icerik_topluluk", "icerik_yukleme", "icerik_sikayet")
        else: ekle("5a", "Kullanıcı içeriği ve şikâyet yolu", "İZ YOK", "Herkese açık kullanıcı içeriği izi yok.", "icerik_yukleme")
        if var("icerik_topluluk", "cocuk"): ekle("5b", "Yaş sınırı ve çocuk verisi", "İNCELE", "Ürün sosyal ağ tanımına giriyorsa 15 yaş kuralı uygulanır; çocuk verisinde veli onayına bak." + (" Yaş izi var." if var("yas_kontrol") else " Yaş kontrolü izi yok."), "yas_kontrol", "cocuk")

    if var("odeme", "odeme_magaza") or canli and var("abonelik", "mesafeli"):
        ist = {"on_bilgilendirme": "ön bilgilendirme", "mesafeli": "mesafeli satış sözleşmesi", "cayma": "cayma/iade"}
        yok = [v for k, v in ist.items() if k not in b]
        ekle("6a", "Satış öncesi bilgilendirme", "İZ VAR" if not yok else "EKSİK" if len(yok) == 3 and not canli and var("odeme") and var("veri_formu", "abonelik") else "İNCELE",
             ("Bütün başlıkların izi var; ödeme düğmesinden ÖNCE gösterildiğini doğrula." if not yok else "İzi bulunamayan: " + ", ".join(yok) + ".") + " Önce satışın tüketiciye mi (B2C) şirkete mi (B2B) olduğunu belirle." + (" Mağaza içi satın alma izi var; ödemeyi mağaza yürütüyor olabilir." if var("odeme_magaza") else ""), "odeme", "odeme_magaza", *ist)
        if var("abonelik"):
            yok = [v for k, v in {"yenileme_metni": "yenileme açıklaması", "iptal_yolu": "iptal yolu"}.items() if k not in b]
            ekle("6b", "Abonelik yenileme ve iptal", "İNCELE", ("İzi bulunamayan: " + ", ".join(yok) + ". " if yok else "") + "Süreli abonelik onaysız uzatılamaz; iptal, abone olmaktan zor olamaz.", "abonelik", "yenileme_metni", "iptal_yolu")
        if var("indirim"): ekle("6c", "İndirimde önceki fiyat", "İNCELE", "Üstü çizili fiyat son 10 gündeki en düşük fiyat mı?" + (" Fiyat geçmişi izi var." if var("fiyat_gecmisi") else " Fiyat geçmişi izi yok."), "indirim", "fiyat_gecmisi")
        if var("degerlendirme"): ekle("6d", "Ürün yorumları", "İNCELE", "Yorumu yalnız satın alan yazabiliyor mu, olumsuz yorumlar da yayınlanıyor mu, kurallar gösteriliyor mu?", "degerlendirme")
        ekle("8", "Erişilebilirlik", "İNCELE", "E-ticaret sağlayıcısıysa 2025/10 sayılı Genelge'nin 2 yıllık süresi Haziran 2027'de doluyor; ayrı bir WCAG denetimi öner.")
    elif not canli: ekle("6a", "Satış öncesi bilgilendirme", "İZ YOK", "Ödeme veya sepet izi yok.")
    if var("kart_verisi"): ekle("6e", "Kart verisi", "İNCELE", "Kart numarası/CVV kendi sunucundan geçiyor veya saklanıyor mu? CVV hiçbir koşulda saklanmamalı.", "kart_verisi")
    if var("yer_tutucu"): ekle("7", "Doldurulmamış metin", "EKSİK" if canli else "İNCELE", "Metinde şablondan kalmış, doldurulmamış yer var.", "yer_tutucu")
    if b.bos: ekle("7a", "Boş yasal sayfa", "EKSİK" if any(x[2] for x in b.bos) else "İNCELE", "Menü ve alt bilgi dışında neredeyse metin yok: " + kisalt([f"{u} ({n} karakter)" for u, n, _ in b.bos])
        + ("" if all(x[2] for x in b.bos) else ". Bazılarında metin PDF'te olabilir veya JS ile çiziliyor olabilir; tarayıcıda aç"))
    return R

def yaz(baslik, info, R, b):
    print(f"\n## {baslik}\n{json.dumps(info, ensure_ascii=False)}")
    if b.veri: print("\nVERİ ENVANTERİ (alan adı izleri): " + "; ".join(f"{k} ({len(v)} dosya, ör. {v[0]})" for k, v in b.veri.items()))
    if b.servis: print("DIŞ SERVİSLER: " + "; ".join(f"{k} (ör. {v[0]})" for k, v in sorted(b.servis.items())))
    for r in sorted(R, key=lambda r: ["EKSİK", "İNCELE", "İZ VAR", "İZ YOK"].index(r["durum"])):
        print(f"\n[{r['durum']}] {r['no']} {r['madde']}: {r['neden']}")
        for k, v in r["kanit"].items():
            print(f"  {k} ({v['toplam']})")
            for e in v["ornek"][:3]: print(f"    {e['yer']}  {e['satir']}")

def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("yol", nargs="?", help="proje klasörü"); a.add_argument("--url", help="kendi canlı siteniz"); a.add_argument("--json", help="ayrıntılı çıktı dosyası")
    a.add_argument("--haric", action="append", default=[], metavar="DESEN", help="taranmayacak klasör veya dosya; tekrarlanabilir (ör. --haric eski --haric '*.yedek.php')")
    a.add_argument("--hata-kodu", action="store_true", help="EKSİK varsa 1 ile çık (CI için)")
    o = a.parse_args(); rapor, hepsi = {}, []
    if not o.yol and not o.url: a.error("proje yolu veya --url gerekli")
    if o.json and not Path(o.json).resolve().parent.is_dir(): a.error("--json için klasör yok: " + str(Path(o.json).resolve().parent))
    if o.url and "://" in o.url and urlparse(o.url).scheme not in ("http", "https"): a.error("yalnızca http/https adresi verilebilir")
    if o.yol:
        root = Path(o.yol).resolve()
        if not root.is_dir(): a.error(f"klasör yok: {root}")
        b, info = scan_code(root, o.haric); R = karar(b, False, info["git"]); hepsi += R
        rapor["kod"] = {"bilgi": info, "veri": b.veri, "servis": b.servis, "sonuc": R}; yaz(f"KOD: {root.name}", info, R, b)
        if not info["dosya"]: print("\nUYARI: taranacak dosya bulunamadı; sonuçlar anlamsız.")
    if o.url:
        b, info = scan_url(o.url); R = karar(b, True, https=info.get("https", True)) if info["sayfalar"] else []; hepsi += R
        rapor["canli"] = {"bilgi": info, "servis": b.servis, "sonuc": R}; yaz(f"CANLI: {o.url}", info, R, b)
        if not R: print("\nUYARI: site okunamadı; bu, eksik olduğu anlamına gelmez.")
        elif info["js_ile_ciziliyor_olabilir"]: print("\nUYARI: ilk sayfada metin çok az; site JS ile çiziliyor olabilir. Tarayıcıyla doğrula.")
    if o.json: Path(o.json).write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if o.hata_kodu and any(r["durum"] == "EKSİK" for r in hepsi) else 0

if __name__ == "__main__": sys.exit(main())
