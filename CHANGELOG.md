# Değişiklik Günlüğü (Changelog)

Bu dosyada `leyse-fil-imkan` deposundaki önemli geliştirmeler kronolojik olarak kayıt altına alınır.

## [1.1.0] — 2026-12-18

### Eklenenler
* **Görseller (`assets/images/`):** Depo için özel editoryal görseller (`hero-banner.jpg`, `philosophy-leibniz-cosmos.jpg`, `systems-pomdp-pareto.jpg`) eklendi.
* **Yeni Simülasyonlar (`src/`):**
  * `src/pareto_multi_objective.py`: 4 boyutlu mümkün dünyalar uzayında çok amaçlı Pareto optimalitesi simülasyonu.
  * `src/causal_dag_intervention.py`: Yönlü çevrimsiz graf (DAG) üzerinde karşı-olgusal gecikme/müdahale simülasyonu.
  * `src/run_all.py`: Dört simülasyonu tek komutla çalıştıran ve tüm grafikleri `assets/charts/` altına kaydeden birleşik CLI.
* **Grafik Çıktıları (`assets/charts/`):** Dört simülasyon için üretilmiş referans PNG grafikler.
* **Yeni Belgeler (`docs/`):**
  * `docs/06-kavram-sozlugu.md`: Kelam, tasavvuf, felsefe ve sistem mühendisliği kavram sözlüğü.
  * `docs/07-sik-sorulan-sorular.md`: Kudret, fatalizm, Voltaire eleştirisi ve indirgemecilik üzerine SSS.
* **Test ve CI:** `tests/test_simulations.py` birim testleri, `.github/workflows/ci.yml` GitHub Actions iş akışı, `CONTRIBUTING.md` ve `CHANGELOG.md`.

### İyileştirilenler
* Mevcut simülasyonlarda (`local_vs_global_optimum.py`, `pomdp_partial_observability.py`) otomatik hedef klasör oluşturma ve bellek temizliği (`plt.close`) eklendi.
* `README.md`, `docs/03` ve `docs/04` yeni görseller, grafikler ve simülasyon bağlantılarıyla zenginleştirildi.

## [1.0.0] — 2026-12-18

### Eklenenler
* İlk kapsamlı sürüm: `README.md`, `docs/01`–`05` ve iki temel Python simülasyonu (`local_vs_global_optimum.py`, `pomdp_partial_observability.py`).
