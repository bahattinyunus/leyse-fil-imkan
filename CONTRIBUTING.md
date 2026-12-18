# Katkıda Bulunma Rehberi

Bu depo, klasik İslam düşüncesi (kelam ve tasavvuf), karşılaştırmalı felsefe ve modern sistem mühendisliği kesişiminde açık bir bilgi ve simülasyon kaynağıdır. Nitelikli her katkıya açıktır.

## Nasıl Katkıda Bulunabilirsiniz?

1. **Belgelendirme ve Kaynakça:** `docs/` altındaki incelemelere birincil kaynaklara dayalı eklemeler, yeni kavramlar (`docs/06-kavram-sozlugu.md`) veya sık sorulan sorular (`docs/07-sik-sorulan-sorular.md`) ekleyebilirsiniz.
2. **Simülasyonlar:** `src/` altına yeni analitik modeller (ör. oyun teorisi, bilgi teorisi, kontrol sistemleri) ekleyebilir veya mevcut betikleri iyileştirebilirsiniz.
3. **Çeviri ve Dil Düzeltmeleri:** Yazım, terminoloji tutarlılığı ve erişilebilirlik iyileştirmeleri yapabilirsiniz.

## Kurallar ve Kalite Standartları

* **Metodolojik Hassasiyet:** Matematiksel ve yazılımsal modeller, teolojik hakikatlerin indirgenmesi değil **yapısal birer analoji** olarak sunulmalıdır.
* **Kaynak Gösterimi:** Klasik eserlerden yapılan alıntılarda eser, cilt/bölüm veya bölüm başlığı belirtin; modern akademik atıflarda yazar, eser ve yıl bilgisi ekleyin.
* **Kod ve Testler:**
  * Python betikleri standart kütüphane + `requirements.txt` (`numpy`, `matplotlib`) ile çalışmalıdır.
  * Her simülasyon `--no-plot` ve `--save` bayraklarını desteklemelidir.
  * Değişikliklerden sonra testleri ve tüm simülasyonları doğrulayın:
    ```bash
    python -m unittest discover -s tests -v
    python src/run_all.py --no-plot
    ```
