# LoopFollow2 – Türkçe arayüz

Bu klasör LoopFollow2'nin Türkçe arayüzünü sağlar. Kaynak kodu repoda **değişmez**:
çeviriler yalnızca GitHub Actions derlemesi sırasında `apply_tr.py` ile uygulanır.
Böylece ana projeden (`loopandlearn/LoopFollow`) gelen güncellemeler çakışmadan alınır;
yeni veya değişmiş metinler İngilizce kalır.

| Dosya | İçerik |
|---|---|
| `tr_map.json` | İngilizce → Türkçe metin eşlemesi. `{1}`, `{2}` uygulamanın yerleştirdiği değerlerdir. |
| `tr_display.json` | Telefonda kayıtlı tutulan adların (alarm türleri vb.) ekrandaki Türkçe karşılıkları. |
| `patches.json` | Küçük kod yamaları (kayıtlı adların gösterimi, Türkçe sesli okuma). |
| `apply_tr.py` | Uygulayıcı betik. Kod mantığında kullanılan metinlere dokunmaz. |
| `swiftlit.py` | Swift metin ayrıştırıcısı. |

Bir çeviriyi değiştirmek için `tr_map.json` içindeki ilgili satırı düzenleyip yeniden derleyin.
Yerel deneme: `python3 Translations/tr/apply_tr.py --check`
