const nodemailer = require('nodemailer')
const posta = nodemailer.createTransport(process.env.SMTP_URL)

exports.kampanyaGonder = async (uyeler) => {
  for (const uye of uyeler) {
    await posta.sendMail({ to: uye.email, subject: 'Bu haftanın kampanyası', html: '<p>Kaçırmayın!</p>' })
  }
}
