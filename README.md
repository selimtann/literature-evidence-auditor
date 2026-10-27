# Literature Evidence Auditor

Literatür taramasında yinelenen ve eksik kaynak kayıtlarını bulmak için küçük bir Python CLI. JSON listesini alır; DOI biçimini, aynı DOI/benzer başlıkları, eksik özetleri ve geçersiz yılları işaretler. JSON ve Markdown karşılaştırma raporu üretir.

Python 3.11+ yeterlidir. Paket kurulumu, API anahtarı veya internet gerekmez.

```sh
python auditor.py examples/papers.json --out report
python -m unittest discover -s tests -v
```

Örnek veri tamamen sentetiktir; gerçek yayın olarak kullanılmaz. Komutun çıktısı `report/audit.md` ve `report/audit.json` dosyalarıdır. Kendi listen bir JSON dizisi olmalıdır:

```json
[{"title":"Yayın başlığı", "doi":"10.1234/example", "year":2025, "abstract":"Kaynak özeti"}]
```

`--strict` kullanılırsa inceleme gerektiren kayıtlar için çıkış kodu 1, bozuk dosya/biçim için 2 döner. Başarılı çalışma 0 döner. Bu seçenek kendi CI kontrolüne eklenebilir. Verilen çıktı klasöründeki `audit.md` ve `audit.json` yeniden yazılır; girdi dosyasının üzerine yazmaya izin verilmez.

| Kontrol | Anlamı | Sınırı |
| --- | --- | --- |
| DOI normalleştirme | DOI URL ve düz DOI eşleşir | DOI'nin gerçekten varlığını sorgulamaz |
| Aynı DOI | Olası yinelenen kayıt | Kaydı otomatik silmez |
| Benzer başlık | Noktalama/büyük harf farkları temizlenir | Farklı sürümler olabilir |
| Özet/yıl | Eksik veya geçersiz alanı gösterir | Makalenin kalitesini ölçmez |

Program yalnızca belirtilen JSON'u okur ve çıktı klasörüne rapor yazar. Tam metni okumaz, tez kodunu çalıştırmaz/değiştirmez. İlk sürüm AI desteğiyle hazırlanmıştır; README gerçek kapsamı ve sınırları açıklar. Testler DOI normalleştirme, tekrarlar, eksik veri, güvenli Markdown ve CLI çıkış kodlarını kapsar.

Sonraki geliştirmeler: BibTeX içe aktarma, kullanıcı onayıyla DOI çözümleme, farklı yayın sürümlerini birleştirmek için inceleme ekranı.
