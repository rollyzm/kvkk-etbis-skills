"""python test_tara.py : eksikli, düzgün ve alakasız örnek projelerle tarayıcıyı dener."""
import subprocess, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tara

KOTU = {
 "login.php": "<?php\nif ($row['password'] == $_POST['password']) { login(); }\n",
 "api/kayit.js": "app.post('/kayit', async (req,res)=>{\n const { email, password } = req.body\n console.log(`giris ${password}`)\n await db.user.create({ data: { email, password } })\n})\n",
 "web/Kayit.jsx": "<input type=\"email\" name=\"email\"/>\n<input type=\"password\"/>\n<script src=\"https://www.googletagmanager.com/gtag/js\"/>\n",
 "mail.js": "const n = require('nodemailer')\nsend({subject:'Yeni kampanya'})\n",
 "odeme.js": "const I = require('iyzipay')\nconst plan = { subscription_status: 1 }\n",
 "yukle.js": "const multer = require('multer')\nrouter.get('/yorumlar')\n",
}
IYI = {
 "auth.js": "import bcrypt from 'bcrypt'\nconst h = await bcrypt.hash(password, 12)\nawait db.user.create({ data: { email, password: h } })\nif (password !== passwordConfirm) hata()\nconsole.log('password reset sent')\n",
 "Kayit.jsx": "<input type=\"email\" name=\"email\"/>\n<a href=\"/kvkk\">KVKK Aydınlatma Metni</a>\n",
 "mail.js": "require('nodemailer'); const t='Kampanya! Abonelikten çık'; // x\nconst iys = 'iys.org.tr'; const marketing_consent = 1\n",
 "odeme.jsx": "import 'iyzipay'\n<p>Aylık plan. Dönem sonunda otomatik yenilenir.</p><a>Aboneliği iptal et</a>\n<a>Ön Bilgilendirme Formu</a><a>Mesafeli Satış Sözleşmesi</a><a>Cayma Hakkı</a>\n",
 "yukle.jsx": "<input type=\"file\"/> <a href=\"/yorumlar\">yorumlar</a>\n<button>Şikâyet et</button>\n",
 "Footer.jsx": "<p>Örnek Yazılım Ltd. Şti. Vergi No 1</p>\n<p>Gül Mah. Lale Sok. No: 5</p>\n<a href=\"tel:+902123450607\">ara</a> <a href=\"mailto:info@gulyazilim.com.tr\">yaz</a> <p>KEP: ornek@hs01.kep.tr</p> <a href=\"/islem-rehberi\">İşlem Rehberi</a>\n",
}
# Her yığında düz metin şifre: (dosyalar, beklenen durum)
DUZ = {
 "laravel": ({"app/AuthController.php": "<?php\n$user->email = $request->email;\n$user->password = $request->password;\n$user->save();\n"}, "İNCELE"),
 "laravel-sorgu": ({"app/A.php": "<?php\n$u = User::where('email', $e)->where('password', $request->password)->first();\n"}, "EKSİK"),
 "django": ({"app/views.py": "Musteri.objects.create(email=e, password=request.POST['password'])\nm = Musteri.objects.filter(email=e, password=request.POST['password']).first()\n", "proj/settings.py": "INSTALLED_APPS = ['django.contrib.auth']\n"}, "EKSİK"),
 "flask": ({"app.py": "u = User(email=e, password=request.form['password'])\nif user.password == request.form.get('password'):\n  giris()\n"}, "EKSİK"),
 "dotnet": ({"AccountController.cs": "var u = new User { Email = m.Email, Password = m.Password };\nif (string.Equals(user.Password, m.Password)) SignIn();\n"}, "EKSİK"),
 "rails": ({"app/s.rb": "u = User.find_by(email: params[:email], password: params[:password])\n"}, "EKSİK"),
 "spring": ({"src/L.java": "if (user.getPassword().equals(req.getPassword())) { ok(); }\n"}, "EKSİK"),
 "admin": ({"a.js": "if (admin.password !== req.body.password) return\n"}, "EKSİK"),
 "laravel-input": ({"a.php": "<?php if ($user->password == $request->input('password')) {}\n"}, "EKSİK"),
 "php-onay": ({"a.php": "<?php if ($uye['sifre'] == $_POST['sifre']) { $_SESSION['onay'] = 1; }\n"}, "EKSİK"),
 "eski-sifre": ({"a.js": "if (user.password !== req.body.oldPassword) return\n"}, "İNCELE"),
 "django-create": ({"a.py": "Musteri.objects.create(email=request.POST['email'], password=request.POST['password'])\n"}, "İNCELE"),
 "dotnet-create": ({"a.cs": "new User { Email = model.Email, Password = model.Password };\n"}, "İNCELE"),
 "express-new": ({"a.js": "const user = new User({ email: req.body.email, password: req.body.password })\nawait user.save()\n"}, "İNCELE"),
 "pdo-set": ({"a.php": "<?php $e = $db->prepare(\"INSERT INTO uyeler SET eposta = ?, sifre = ?\");\n"}, "İNCELE"),
 "hashset": ({"a.cs": "var s = new HashSet<string>();\nvar u = new User { UserName = m.UserName, Password = m.Password };\n"}, "İNCELE"),
 "go": ({"a.go": "u := User{Email: req.Email, Password: req.Password}\n"}, "İNCELE"),
 "spring-noop": ({"S.java": "return NoOpPasswordEncoder.getInstance();\n"}, "EKSİK"),
 "django-md5": ({"settings.py": "PASSWORD_HASHERS = ['django.contrib.auth.hashers.UnsaltedMD5PasswordHasher']\n"}, "EKSİK"),
 "spring-set": ({"S.java": "u.setPassword(req.getPassword()); repo.save(u);\n"}, "İNCELE"),
 "spring-find": ({"S.java": "repo.findByEmailAndPassword(e, p);\n"}, "EKSİK"),
 "sha512": ({"a.py": "h = hashlib.sha512(password.encode())\n"}, "İNCELE"), "php-hash": ({"a.php": "<?php $h = hash('sha256', $_POST['password']);\n"}, "İNCELE"),
 "prisma-cok-satir": ({"a.ts": "prisma.user.findFirst({\n  where: {\n    email,\n    password,\n  },\n})\n"}, "EKSİK"),
 "seeder": ({"database/seeders/AdminSeeder.php": "<?php User::create(['email' => $e, 'password' => 'admin123']);\n"}, "İNCELE"),
 "utf16-bomsuz": ({"L.cs": "if (user.Password == model.Password) SignIn();\n".encode("utf-16-le")}, "EKSİK"),
 "flutter": ({"lib/giris.dart": "await prefs.setString('sifre', sifre);\n"}, "İNCELE"),
 "base64": ({"a.php": "<?php $p = base64_encode($request->password); $u->password = $p; $u->save();\n"}, "İNCELE"),
 "utf16": ({"L.cs": "if (user.Password == model.Password) SignIn();\n".encode("utf-16")}, "EKSİK"),
}
FORM = {
 "django": {"app/models.py": "class M(models.Model):\n  email = models.EmailField()\n"}, "razor": {"R.cshtml": "<input asp-for=\"Email\" />\n"},
 "blade": {"r.blade.php": "<x-text-input id=\"e\" name=\"email\" />\n"}, "flutter": {"g.dart": "TextField(decoration: InputDecoration(labelText: 'E-posta'))\n"},
 "slim": {"n.html.slim": "= f.email_field :email\n"}, "prisma": {"s.prisma": "model U {\n  email String @unique\n  telefon String?\n}\n"},
 "cok-satirli": {"a.tsx": "<input\n  className=\"x\"\n  type=\"tel\"\n/>\n"},
}

class T(unittest.TestCase):
    def kur(self, dosyalar):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        for ad, ic in dosyalar.items():
            p = Path(t.name, ad); p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(ic if isinstance(ic, bytes) else ic.encode("utf-8"))
        return Path(t.name)
    def tara(self, d):
        b, i = tara.scan_code(self.kur(d)); return b, {r["no"]: r["durum"] for r in tara.karar(b, False, i["git"])}
    def test_kotu(self):
        b, r = self.tara(KOTU)
        for no in ("1a", "2a", "2d", "3a", "6a"): self.assertEqual(r[no], "EKSİK", no)
        for no in ("3b", "4", "5a", "5b", "6b"): self.assertEqual(r[no], "İNCELE", no)
        for k in ("sifre_duz_karsilastirma", "sifre_duz_kayit", "sifre_log"): self.assertIn(k, b)
    def test_iyi(self):
        b, r = self.tara(IYI)
        for no in ("1a", "2a", "3a", "3b", "4", "4c", "5a", "6a"): self.assertEqual(r[no], "İZ VAR", (no, b.h))
        for k in ("sifre_duz_karsilastirma", "sifre_duz_kayit", "sifre_log", "sifre_sorguda"): self.assertNotIn(k, b)
        self.assertNotIn("EKSİK", r.values())
    def test_yiginlarda_duz_metin_sifre(self):
        for ad, (d, beklenen) in DUZ.items():
            with self.subTest(ad): b, r = self.tara(d); self.assertEqual(r["1a"], beklenen, b.h)
    def test_yiginlarda_veri_alani(self):
        for ad, d in FORM.items():
            with self.subTest(ad): _, r = self.tara(d); self.assertIn(r["2a"], ("EKSİK", "İNCELE"))
    def test_guvenli_kod_alarm_vermez(self):
        for ad, kod in {"a.vue": "this.passwordFieldType === 'password' ? 'text' : 'password'", "f.py": "if password1 != password2: raise E", "a.php": "<?php $u->password = Hash::make($request->password);",
                        "p.ts": "const u = await prisma.user.findFirst({ where: { email }, select: { id: true, password: true } })", "m.js": "User.findOne({ _id: req.user.id }, { password: 0 })", "x.js": "axios.get(url, { auth: { username, password } })", "w.php": "<?php User::whereNull('password')->count();",
                        "N.java": "if (password == null || password.equals(\"\")) hata();", "R.java": "if (!dto.getPassword().equals(dto.getRePassword())) hata();", "d.py": "if attrs['password'] != attrs['re_password']: raise E", "h.ts": "watch('password') !== watch('cpassword')", "k.ts": "if (password === passwordCheck) ok()", "o.js": "if (newPassword === oldPassword) hata()",
                        "v.py": "User.objects.create_user(email=e, password=request.POST['password'])", "b.py": "user = authenticate(email=e, password=request.POST['password'])", "c.js": "const password = req.body.password",
                        "S.java": "u.setPassword(passwordEncoder.encode(dto.getPassword()));", "n.js": "if (password === '') hata()"}.items():
            with self.subTest(kod): b, r = self.tara({ad: kod + "\n"}); self.assertFalse([k for k in b.h if k in ("sifre_duz_karsilastirma", "sifre_duz_kayit", "sifre_sorguda", "sifre_zayif_hash")], b.h)
    def test_etbis_yalniz_satista(self):
        _, r = self.tara(KOTU); self.assertEqual((r["4b"], r["4c"]), ("İNCELE", "İNCELE"))
        _, r = self.tara({"a.html": "<input type=\"email\"/>\n"}); self.assertNotIn("4b", r); self.assertNotIn("4c", r)
        b, _ = self.tara({**IYI, "F2.jsx": "<a href=\"https://www.eticaret.gov.tr/siteprofil/1\">ETBİS'e kayıtlıdır</a>\n"}); self.assertIn("etbis", b)
        b, _ = self.tara({**IYI, "Footer.jsx": "<p>Örnek Ltd. Şti.</p>\n"}); self.assertIn("KEP", [x["neden"] for x in tara.karar(b, False) if x["no"] == "4"][0])
    def test_alakasiz(self):
        _, r = self.tara({"topla.py": "def topla(a, b):\n    return a + b\n"})
        self.assertEqual({v for k, v in r.items() if k != "1b"}, {"İZ YOK"}); self.assertEqual(r["1b"], "İNCELE")
    def test_yorum_kanit_degil(self):
        for y in ("// TODO: aydınlatma metni ekle", "/* KVKK\n Aydınlatma Metni */", "<!-- <a href=\"/kvkk\">Aydınlatma Metni</a> -->"):
            with self.subTest(y): _, r = self.tara({"a.jsx": f"<input type=\"email\"/>\n{y}\n"}); self.assertEqual(r["2a"], "EKSİK")
        b, _ = self.tara({"a.jsx": "<input type=\"file\" accept=\"image/*\"/>\n<a href=\"/kvkk\">x</a> /* s */\n"}); self.assertIn("aydinlatma", b)
    def test_md_basligi_ve_uzun_json_okunur(self):
        for d in ({"content/kvkk.md": "# KVKK Aydınlatma Metni\n"}, {"i18n/tr.json": '{"a":"' + "x" * 5000 + '","b":"KVKK Aydınlatma Metni"}'}):
            _, r = self.tara({"a.jsx": "<input type=\"email\"/>\n", **d}); self.assertEqual(r["2a"], "İZ VAR")
    def test_kvkk_kelimesi_metin_sayilmaz(self):
        _, r = self.tara({"a.jsx": "<input type=\"email\"/>\n<p>\"KVKK'ya uygun veri güvenliği\"</p>\n"}); self.assertEqual(r["2a"], "EKSİK")
    def test_metin_unsurlari(self):
        t = "KVKK Aydınlatma Metni. Veri sorumlusu Örnek Ltd. Verileri şu amaçla işleriz. Hizmet sağlayıcılara aktarılır. Elektronik yollarla toplanır. " + "Dolgu cümlesi. " * 100
        b, _ = self.tara({"kvkk/page.tsx": t}); n = [x["neden"] for x in tara.karar(b, False) if x["no"] == "2a*"][0]
        for eksik in ("hukuki sebep", "m.11 hakları", "başvuru yolu"): self.assertIn(eksik, n)
        self.assertNotIn("toplama yöntemi", n)
    def test_yer_tutucu_kanit_degil(self):
        b, r = self.tara({"a.jsx": "<p>Vergi dairesi: [Vergi dairesi — doldurulacak]</p>\n"}); self.assertNotIn("kunye_sicil", b); self.assertEqual(r["7"], "İNCELE")
    def test_sabit_ve_ceviri_yanlis_alarm_degil(self):
        b, r = self.tara({"a.ts": "import bcrypt from 'bcryptjs'\nif (password === RETIRED_DEMO_PASSWORD) throw x\n",
                          "b.sql": "INSERT INTO translations (key, value) VALUES\n('login.password', 'Failed to create'),\n('x', 'password: yours');\n"})
        self.assertNotIn("sifre_duz_karsilastirma", b); self.assertNotIn("sifre_duz_kayit", b); self.assertEqual(r["1a"], "İNCELE")
    def test_ilgisiz_eslesmeler(self):
        b, r = self.tara({"o.ts": "import 'iyzipay'\nprivate sub: Subscription;\n", "m.js": "require('nodemailer'); send('Şifre sıfırlama'); const indirim = 10\n", "p.jsx": "<input type=\"file\"/>\naxios.post('/avatar')\n"})
        self.assertNotIn("abonelik", b); self.assertNotEqual(r.get("3a"), "EKSİK"); self.assertEqual(r["5a"], "İZ YOK")
    def test_varsayilan_izinli_isaretlenir(self):
        b, _ = self.tara({**IYI, "m.sql": "ALTER TABLE c ADD marketing_opt_out BOOLEAN NOT NULL DEFAULT false;\n"})
        self.assertIn("Varsayılan değer izinli", [x for x in tara.karar(b, False) if x["no"] == "3b"][0]["neden"])
        b, _ = self.tara({"r.ts": "UPDATE c SET marketing_opt_out = true\nUPDATE c SET marketing_opt_out = false\n"}); self.assertNotIn("ileti_varsayilan", b)
    def test_cok_surecli_sonuc_ayni(self):
        d = {f"s/a{i}.js": "const x = 1\n" for i in range(320)}; d["s/z.js"] = "if (u.password == req.body.password) x()\n"
        b, i = tara.scan_code(self.kur(d)); self.assertEqual(i["dosya"], 321); self.assertEqual(b.h["sifre_duz_karsilastirma"][0]["yer"], "s/z.js:1")
    def test_metinsiz_form_listelenir(self):
        b, _ = tara.scan_code(self.kur({"a.tsx": "<input type=\"email\"/>\n<a href=\"/kvkk\">x</a>\n", "siparis.tsx": "<input\n type=\"tel\"\n/>\n"}))
        n = [x["neden"] for x in tara.karar(b, False) if x["no"] == "2a+"]; self.assertTrue(n and "siparis.tsx" in n[0] and "a.tsx" not in n[0])
    def test_atlananlar_bildirilir(self):
        _, i = tara.scan_code(self.kur({"build/a.js": "x", "src/build/b.js": "if (u.password == req.body.password) x()", "c.xyz": "x"}))
        self.assertEqual((i["dosya"], i["atlanan_klasorler"], i["taninmayan_uzantilar"]), (1, ["build"], {".xyz": 1}))
    def test_sirlar_ciktiya_yazilmaz(self):
        # Anahtar biçimleri parçalı yazılır; depo taraması bunları gerçek anahtar sanmasın.
        d = {"pay.js": "require('stripe')('sk_" + "live_51QwAbCdEfGh1234')\nsgMail.setApiKey('SG." + "aBcDeFgHiJkLmNoPq.RsTuVwXyZaBcDeFgH')\nconst a = { ad: 'Ayşe Yılmaz', tckn: 12345678901, telefon: '0532 123 45 67' }\nconsole.log(password, 'Gizli123!')\n",
             "app.yml": "email: ayse@mail.com\nsmtp_password: Sup3rGizliParola\n", "b.php": "<?php $x = MD5('Parola2026'); $u = md5($password . 'tuzgizli');\n", "s.ts": "const password = 'cokgizli'\nif (user.password == 'yalnizkucukharf' + req.password) x()\n"}
        b, r = self.tara(d); cikti = str(b.h); self.assertEqual(r["1c"], "EKSİK")
        for s in ("51QwAb", "aBcDeF", "Ayşe", "12345678901", "123 45", "Gizli123", "ayse", "Sup3r", "Parola2026", "tuzgizli", "cokgizli", "yalnizkucukharf"): self.assertNotIn(s, cikti)
    def test_maskeleme(self):
        for s in ("tel: 0532 123 45 67", "(0532) 123 45 67", "0212 000 00 00", "0532-123-45-67", "+90 532 123 45 67", "TR33 0006 1005 1978 6457 8413 26", "5528 7900 0000 0008"):
            self.assertNotRegex(tara.mask(s), r"\d{2}", s)
        for s in ("paytr_merchant_key: Zx9Kabcd", "paytr_merchant_salt: Zx9Kabcd", "iyzico_key: sandbox-Zx9K", "netgsm.pass=Zx9Kabcd", "teslimat_adresi: Zx9K Demir, Gül Mah.", "<pass>Zx9Kabcd</pass>"):
            for siki in (True, False) if "<" not in s else (True,): self.assertNotIn("Zx9K", tara.mask(s, siki, True), s)
        b, _ = self.tara({"config/app.json": '{"a":"' + "y" * 500 + '","pass":"Sup3rGizliParola99","mailgun":"Zx9K"}'}); self.assertNotRegex(str(b.h), "Parola99|Zx9K")
    def test_dogru_koda_eksik_denmez(self):
        eposta = "<input type=\"email\"/>\n"
        for d, no in (({"a.ts": "const L = 're_enter_password_label'; M = 're_password_confirmation'; s.includes('-----BEGIN PRIVATE KEY-----'); k = 'sk_live_your_key_here'\n"}, "1c"),
                      ({"a.php": "<input type=\"checkbox\" name=\"bulten_izin\" <?= $uye['bulten_izin'] ? ' checked' : '' ?>>\n"}, "2c"), ({"a.cshtml": "<input type=\"checkbox\" name=\"consent\" checked=\"@Model.Consent\" />\n"}, "2c"),
                      ({"a.html": "<input type=\"checkbox\" name=\"izin\" {% if u.izin %} checked {% endif %}>\n"}, "2c"), ({"a.js": "let amplitude = 0\n"}, "2d"),
                      ({"CookieBar.tsx": "<p>Çerezleri</p><button>Kabul</button>\nif (ok) load('https://www.googletagmanager.com/gtm.js')\n", "l.tsx": "import CookieBar from './CookieBar'\n"}, "2d"),
                      ({"a.html": eposta + "<a href=\"/kisisel-verilerin-korunmasi\">Kişisel Verilerin Korunması ve İşlenmesi Hakkında Bilgilendirme</a>\n"}, "2a"),
                      ({"azure-pipelines.yml": "steps:\n- checkout: self\n", "a.html": eposta}, "6a"), ({"app/OrderShipped.php": "<?php Mail::to($u)->send(new X); $kampanya_indirimi = 1;\n"}, "3a"),
                      ({"s.php": "<?php netgsm('Kampanya! Ret icin RET yaz 3525'); if ($u->sms_izni && $iys) {}\n"}, "3a")):
            with self.subTest(str(d)): _, r = self.tara(d); self.assertNotEqual(r.get(no), "EKSİK")
        _, r = self.tara({"a.jsx": "<input type=\"checkbox\" name=\"kampanya\" defaultChecked />\n"}); self.assertEqual(r["2c"], "EKSİK")
        b, r = self.tara({"a.js": "const k = `-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEF`\n"}); self.assertEqual(r["1c"], "EKSİK")
    def test_duzenli_ifadeler_yavaslamaz(self):
        for t in ("<input type=\"checkbox\" name=\"izin\" " * 400, "password " * 3000, "{ email: " * 3000, "a" * 200_000):
            t0 = time.time(); tara.scan_text(tara.Bulgu(), str, t); self.assertLess(time.time() - t0, 5)

    def neden(self, d, no, canli=False):
        b, _ = self.tara(d); return next((x["neden"] for x in tara.karar(b, canli) if x["no"] == no), "")
    def test_ip_gizleme_hesap_silme_degil(self):
        for k in ("gtag('config', 'G-1', { anonymize_ip: true })", "ga('set', 'anonymizeIp', true)"): self.assertNotIn("hesap_silme", self.tara({"a.js": k + "\n"})[0])
        self.assertIn("hesap_silme", self.tara({"a.php": "<?php $user->anonymize();\n"})[0])
    def test_ornek_iletisim_bilgisi(self):
        b, r = self.tara({"F.html": "<p>Örnek Mah. Demo Cad. No 1</p>\n<p>0850 000 00 00</p>\n"})
        self.assertNotIn("kunye_adres", b); self.assertNotIn("kunye_telefon", b); self.assertEqual(r["4a"], "İNCELE")
        # Örnek Mahallesi gerçekten var; form ipucu da künye değildir
        b, r = self.tara({"F.html": "<p>Örnek Yazılım, Örnek Mah. Lale Cad. No 1</p>\n<p>0850 300 00 00</p>\n<input type=\"tel\" placeholder=\"0555 555 55 55\">\n"})
        self.assertIn("kunye_adres", b); self.assertIn("kunye_telefon", b); self.assertNotIn("4a", r)
        b, _ = self.tara({"F.html": "<input type=\"tel\" placeholder=\"0532 123 45 67\">\n", "a.tsx": "<input placeholder={t('tel', '0532 123 45 67')} />\n"}); self.assertNotIn("kunye_telefon", b); self.assertNotIn("kunye_sahte", b)
        b, _ = self.tara({"seed.ts": "const t = '0532 123 45 67'\n"}); self.assertNotIn("kunye_telefon", b); self.assertNotIn("kunye_sahte", b)
    def test_ret_yolu_sutunla_kanitlanmaz(self):
        posta = {"m.php": "<?php Mail::to($a)->send(new Bulten($kampanya));\n"}
        for d in ({"m.sql": "ALTER TABLE a ADD unsubscribed_at timestamp;\n"}, {"resources/views/admin/aboneler.blade.php": "<th>Abonelikten ayrılanlar</th>\n"}, {"a.ts": "sub.unsubscribe()\n"}):
            with self.subTest(str(d)): _, r = self.tara({**posta, **d}); self.assertEqual(r["3a"], "İNCELE")
        _, r = self.tara(posta); self.assertEqual(r["3a"], "EKSİK")
        for d in ({"routes/web.php": "<?php Route::get('/bulten/unsubscribe/{token}', X::class);\n"}, {"mail/b.blade.php": "<a href=\"{{ $unsubscribeUrl }}\">Çık</a>\n"}, {"b.html": "<a>Abonelikten ayrıl</a>\n"}, {"h.php": "<?php $h->addTextHeader('List-Unsubscribe', $u);\n"}):
            with self.subTest(str(d)): _, r = self.tara({**posta, **d}); self.assertEqual(r["3a"], "İZ VAR")
    def test_iys_kelimesi_aktarim_degil(self):
        d = {"m.php": "<?php Mail::to($a)->send(new Bulten($kampanya)); $marketing_consent = 1;\n", "s.php": "<?php $h = ['70' => 'Numara İYS listesinde yok'];\n"}
        _, r = self.tara(d); self.assertEqual(r["3b"], "İNCELE"); self.assertIn("yalnızca kelime", self.neden(d, "3b"))
        _, r = self.tara({**d, "i.php": "<?php Http::post('https://api.iys.org.tr/consents');\n"}); self.assertEqual(r["3b"], "İZ VAR")
    def test_otomatik_silme(self):
        for k in ("Log::where('created_at', '<', now()->subDays(180))->delete();", "Log::where('created_at', '<', now()->subMonths(6))\n    ->where('x', 1)\n    ->forceDelete();"): self.assertIn("saklama", self.tara({"a.php": "<?php " + k + "\n"})[0])
        self.assertNotIn("saklama", self.tara({"a.php": "<?php $n = Log::where('t', '<', now()->subDays(7))->count(); $x->delete();\n"})[0])
    def test_donguyle_yazilan_form(self):
        b, r = self.tara({"iletisim.blade.php": "@foreach ($alanlar as $field)\n<input class=\"x\" wire:model=\"{{ $field }}\">\n@endforeach\n"}); self.assertEqual(r["2a"], "İNCELE")
        b, r = self.tara({"i.blade.php": "<input wire:model.live=\"email\">\n"}); self.assertEqual(r["2a"], "EKSİK")
    def test_bot_listesi_servis_degil(self):
        b, _ = self.tara({"Sayac.php": "<?php $botlar = ['gptbot', 'openai', 'anthropic', 'anthropic-ai', 'claudebot'];\n"}); self.assertEqual(b.servis, {})
        for k, ad in (("import OpenAI from 'openai'", "OpenAI"), ("from openai import OpenAI", "OpenAI"), ("const O = require(\"openai\")", "OpenAI"), ("$k = env('OPENAI_API_KEY')", "OpenAI"), ("import Anthropic from '@anthropic-ai/sdk'", "Anthropic"), ("import anthropic", "Anthropic"), ("Http::post('https://api.anthropic.com/v1/messages')", "Anthropic")):
            with self.subTest(k): b, _ = self.tara({"a.js": k + "\n"}); self.assertIn(ad, b.servis)
    def test_gitignore_ve_haric(self):
        kotu = "if (u.password == req.body.password) x()\n"
        k = self.kur({".gitignore": "eski/\n*.gen.js\n", "eski/a.js": kotu, "x.gen.js": kotu, "v2/b.js": kotu, "a.js": "const a = 1\n", "ic/şema.js": "const b = 1\n"})
        b, i = tara.scan_code(k); self.assertEqual(i["dosya"], 5)  # git deposu değilken hepsi okunur
        subprocess.run(["git", "init", "-q", str(k)], check=True)
        b, i = tara.scan_code(k); self.assertEqual((i["dosya"], i["gitin_yoksaydiklari"]), (3, ["eski/", "x.gen.js"])); self.assertEqual(b.f["sifre_duz_karsilastirma"], {"v2/b.js"})
        b, i = tara.scan_code(k, ["v2"]); self.assertEqual(i["dosya"], 2); self.assertNotIn("sifre_duz_karsilastirma", b)
        # taranan klasörün kendisi üst depoda yok sayılmışsa sonuç boş kalmamalı
        b, i = tara.scan_code(k / "eski"); self.assertEqual(i["dosya"], 1)
        # zorla eklenmiş dosya izleniyordur, taranır
        subprocess.run(["git", "-C", str(k), "add", "-f", "x.gen.js"], check=True, capture_output=True); b, i = tara.scan_code(k); self.assertEqual(i["dosya"], 4)

    def canli(self, sayfalar):
        u, _ = self.sunucu(sayfalar); b, i = tara.scan_url(u + "/"); return b, i, {x["no"]: x["durum"] for x in tara.karar(b, True, https=True)}
    def test_bos_yasal_sayfa(self):
        kabuk = lambda ic: "<html><body><nav>" + "Menü bağlantısı KVKK Aydınlatma Metni " * 60 + f"</nav><main>{ic}</main><footer>" + "Alt bilgi " * 200 + "</footer></body></html>"
        ana = kabuk("<input type='email'><a href='/kvkk'>KVKK Aydınlatma Metni</a>" + "Merhaba. " * 60)
        b, i, r = self.canli({"/": ana, "/kvkk": kabuk("<h1>KVKK</h1><p>Bu sayfanın içeriği admin panelinden eklenecek.</p>")})
        self.assertEqual((r["2a"], r["7"], r["7a"]), ("EKSİK", "EKSİK", "EKSİK")); self.assertLess(i["sayfalar"][1]["icerik_uzunlugu"], 100); self.assertEqual(b.metinler, [])
        _, _, r = self.canli({"/": ana, "/kvkk": kabuk("<h1>KVKK Aydınlatma Metni</h1>")}); self.assertEqual((r["2a"], r["7a"]), ("EKSİK", "EKSİK"))
        _, _, r = self.canli({"/": ana, "/kvkk": kabuk("<h1>KVKK Aydınlatma Metni</h1>" + "Veri sorumlusu şirketimizdir. " * 60)}); self.assertEqual(r["2a"], "İZ VAR"); self.assertNotIn("7a", r)
        # içerik JS ile çiziliyor veya PDF'te olabilir: kesin konuşma
        for ic in ("", "<a href='/dosya/kvkk.pdf'>Metni indir</a>"):
            with self.subTest(ic): _, _, r = self.canli({"/": ana, "/kvkk": kabuk(ic)}); self.assertEqual((r["2a"], r["7a"]), ("İNCELE", "İNCELE"))
    def test_gezgin_once_yasal_sayfalar(self):
        u, istek = self.sunucu({"/": "".join(f"<a href='/blog/kvkk-{i}'>kvkk</a>" for i in range(20)) + "<a href='/blog/seo-rehberi'>SEO rehberi</a><a href='/hakkimizda'>x</a><a href='/iletisim'>x</a><a href='/islem-rehberi'>x</a><a href='/gizlilik'>x</a>"})
        tara.scan_url(u + "/"); self.assertEqual(set(istek[1:4]), {"/iletisim", "/islem-rehberi", "/gizlilik"}); self.assertEqual(istek[4], "/hakkimizda"); self.assertNotIn("/blog/seo-rehberi", istek)
    def test_cloudflare(self):
        b, _, r = self.canli({"/": "<main>" + "Merhaba. " * 60 + "</main><script src='https://static.cloudflareinsights.com/beacon.min.js'></script>"})
        self.assertIn("Cloudflare Web Analytics", b.servis); self.assertEqual(r["2d"], "İNCELE"); self.assertNotIn("Cloudflare (CDN)", b.servis)
        self.BASLIK = {"cf-ray": "8a1b-IST"}; b, _, r = self.canli({"/": "<main>Merhaba</main>"}); self.assertIn("Cloudflare (CDN)", b.servis)

    BASLIK = {}
    def sunucu(self, sayfalar):
        baslik = self.BASLIK
        istek = []
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                istek.append(self.path); v = sayfalar.get(self.path)
                if v is None: self.send_response(404); self.end_headers(); return
                if isinstance(v, str) and v.startswith("->"): self.send_response(302); self.send_header("Location", v[2:]); self.end_headers(); return
                self.send_response(200); self.send_header("Content-Type", "text/html"); [self.send_header(*x) for x in baslik.items()]; self.end_headers(); self.wfile.write(v if isinstance(v, bytes) else v.encode("utf-8"))
        s = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown); return f"http://127.0.0.1:{s.server_port}", istek
    def test_canli(self):
        u, _ = self.sunucu({"/": "<html><body><p>" + "Merhaba dünya. " * 50 + "</p><input type='email'><a href='/iletisim'>İletişim</a><script src='https://www.googletagmanager.com/x'></script></body></html>",
                            "/iletisim": "<p>Örnek Ltd. Şti.</p><p>Gül Mah. Lale Sok. No: 5</p><p>+90 212 345 06 07</p>"})
        b, info = tara.scan_url(u + "/"); r = {x["no"]: x["durum"] for x in tara.karar(b, True, https=info["https"])}
        self.assertEqual(len(info["sayfalar"]), 2); self.assertFalse(info["js_ile_ciziliyor_olabilir"])
        self.assertEqual((r["2a"], r["2d"], r["4"], r["1c"]), ("EKSİK", "EKSİK", "İNCELE", "EKSİK"))
    def test_gezgin_sinirlari(self):
        dis, dis_istek = self.sunucu({"/kvkk": "KVKK Aydınlatma Metni"})
        u, istek = self.sunucu({"/": f"<a href='{dis}/kvkk'>kvkk</a><a href='/bulten/iptal?email=a&token=1'>iptal kvkk</a><a href='/uye/sil'>kvkk sil</a><a href='/kvkk-yonlen'>kvkk</a>", "/kvkk-yonlen": f"->{dis}/kvkk"})
        tara.scan_url(u + "/"); self.assertEqual(dis_istek, []); self.assertEqual(istek, ["/", "/kvkk-yonlen"])
        with self.assertRaises(ValueError): tara.scan_url("file:///etc/hosts")
    def test_gezgin_turkce_ve_tehlikeli(self):
        kotu = ["/paket/iptal", "/sozlesme/feshet", "/sepete-ekle/paket-1", "/kayit/dogrula/abc", "/cerez/kabul", "/fiyat-alarmi/kur/5", "/signout", "/hesap/kapat", "/paket/satin-al/1", "/uyelik/dondur"]
        u, istek = self.sunucu({"/": "".join(f"<a href='{x}'>kvkk</a>" for x in kotu + ["/iletişim", "/iptal-iade-kosullari", "/p/7"]).replace("'/p/7'>kvkk", "'/p/7'>Bize Ulaşın")})
        tara.scan_url(u + "/"); self.assertEqual(istek, ["/", "/ileti%C5%9Fim", "/iptal-iade-kosullari", "/p/7"])
    def test_damlatan_sunucu(self):
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
                try:
                    for _ in range(20): self.wfile.write(b"x"); self.wfile.flush(); time.sleep(0.5)
                except OSError: pass
        s = ThreadingHTTPServer(("127.0.0.1", 0), H); s.daemon_threads = True; s.block_on_close = False
        threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        t0 = time.time(); tara.scan_url(f"http://127.0.0.1:{s.server_port}/", sure=2); self.assertLess(time.time() - t0, 5)
    def test_eski_turkce_kodlama(self):
        u, _ = self.sunucu({"/": "<html><head><meta charset=\"windows-1254\"></head><input type='email'><p>KVKK Aydınlatma Metni</p>".encode("cp1254")})
        b, _ = tara.scan_url(u + "/"); self.assertIn("aydinlatma", b)

if __name__ == "__main__": unittest.main()
