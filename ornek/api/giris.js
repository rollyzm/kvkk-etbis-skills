// Bilerek hatalı örnek kod. Gerçek projede kullanmayın.
app.post('/giris', async (req, res) => {
  const uye = await db.uye.bul(req.body.email)
  if (!uye || uye.sifre !== req.body.sifre) return res.status(401).end()
  res.json({ id: uye.id })
})
