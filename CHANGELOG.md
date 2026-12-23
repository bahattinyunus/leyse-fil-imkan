# Değişiklik Günlüğü (Changelog)

Bu dosyada `leyse-fil-imkan` deposundaki önemli geliştirmeler kronolojik olarak kayıt altına alınır.

## [2.0.0] — 2026-12-23

### Eklenenler
* **Çok Kaynaklı Canlı Veri Toplama Hattı (`src/data_pipeline.py`):**
  * Yalnızca Python standart kütüphanesiyle 5 açık API'den toplam **601 tekil doğrulanmış kayıt** çekildi:
    * **AlQuran Cloud API (`data/processed/quran_verses.csv`):** 32 tematik Kur'an ayeti (Arapça Usmânî + Türkçe Diyanet + İngilizce Sahih + sistem analojisi).
    * **Wikipedia REST + Wikidata API (`data/processed/thinkers_corpus.csv`):** 4 gelenekten 28 düşünür (**28/28 Wikidata QID eşleşmeli**, yaşam yılları, TR/EN özetler).
    * **Crossref REST API (`data/processed/scholarly_works.csv`):** 8 tematik sorgudan **338** tekil DOI'li akademik yayın (**2.432** toplam atıf).
    * **arXiv Atom API (`data/processed/arxiv_papers.csv`):** 5 teknik alanda **139** açık erişim ön baskı.
    * **Open Library Search API (`data/processed/classic_books.csv`):** **64** temel klasik ve modern kitap kaydı.
  * Tüm veri dosyaları için **SHA-256** özetli [`data/manifest.json`](data/manifest.json) doğrulama manifesti oluşturuldu.
* **Küratörlü Tarihsel & Bilgi Grafı Veri Setleri (`data/curated/`):**
  * `kalam_debate_timeline.json` & `.csv`: MS 524–1984 arası 22 dönüm noktası.
  * `concept_knowledge_graph.json`: 5 katmanlı, **42 düğüm ve 57 yönlü ilişkili** bilgi grafı.
* **İki Yeni Sistem Mühendisliği Simülasyonu (`src/`):**
  * `src/stochastic_control_tevekkul.py`: Ayrık Kalman Filtresi + LQR stokastik optimal kontrolü (*Pasif Kadercilik* vs. *Aşırı Kontrolcülük* vs. *Tevessül+Tevekkül* vs. *Oracle*).
  * `src/multi_agent_ecosystem.py`: $N=60$ ajanlı özgür irade, *Sünnetullah* ve kriz direnci simülasyonu (4 kozmik rejim).
* **Büyük Ölçekli Simülasyon Veri Setleri (`data/simulations/` — 8.289 satır):**
  * `sa_parameter_sweep.csv` (108), `pomdp_sensitivity_grid.csv` (121 hücre / 36.300 bölüm), `pareto_worlds_dataset.csv` (5.000), `causal_dag_counterfactuals.csv` (3.000), `stochastic_control_metrics.csv` (20), `multi_agent_grid_metrics.csv` (40).
* **Analitik Motor ve 6 Yeni Grafik (`src/dataset_analytics.py` & `assets/charts/`):**
  * `stochastic_control.png`, `multi_agent_emergence.png`, `bibliometric_trends.png`, `intellectual_timeline.png`, `pomdp_sensitivity_heatmap.png`, `knowledge_graph_map.png`.
  * Otomatik üretilen `data/processed/analytics_summary.json` ve `web/data_bundle.js`.
* **Etkileşimli Statik Web Araştırma Gezgini (`web/index.html`):**
  * Kur'an ayetleri, 28 düşünür & kronoloji, 541 akademik eser/kitap ve 6 simülasyon bulgularını sunucusuz (`file://` ve GitHub Pages uyumlu) arama/filtreleme arayüzü.
* **Yeni Belgeler:**
  * [`data/README.md`](data/README.md): Eksiksiz veri sözlüğü ve şemalar.
  * [`docs/08-tarihsel-tartisma-kronolojisi-ve-risaleler.md`](docs/08-tarihsel-tartisma-kronolojisi-ve-risaleler.md)
  * [`docs/09-veri-setleri-ve-bibliyometrik-analiz.md`](docs/09-veri-setleri-ve-bibliyometrik-analiz.md)
  * [`docs/10-stokastik-kontrol-ve-cok-ajanli-sistemler.md`](docs/10-stokastik-kontrol-ve-cok-ajanli-sistemler.md)
* **Testler (`tests/test_data_integrity.py`):**
  * Çevrimdışı SHA-256 manifest, şema, tekil DOI, bilgi grafı referansları, ayrıştırıcı birim testleri ve yeni simülasyon testleri.

### İyileştirilenler
* `src/run_all.py`: 6 simülasyonun tamamını çalıştıracak şekilde güncellendi; `--export-data` ve `--analytics` bayrakları eklendi.
* `.github/workflows/ci.yml`: Birim + veri bütünlüğü testleri ve 6 simülasyon smoke testini çalıştıracak şekilde güncellendi.
* `README.md`: v2.0.0 rozetleri, 10 bölümlük dokümantasyon haritası, 10 görsellik grafik galerisi, veri seti özeti ve web gezgini bağlantıları eklendi.

## [1.1.0] — 2026-12-18

### Eklenenler
* **Görseller (`assets/images/`):** Depo için özel editoryal görseller (`hero-banner.jpg`, `philosophy-leibniz-cosmos.jpg`, `systems-pomdp-pareto.jpg`) eklendi.
* **Yeni Simülasyonlar (`src/`):** `pareto_multi_objective.py`, `causal_dag_intervention.py`, `run_all.py`.
* **Grafik Çıktıları (`assets/charts/`):** Dört simülasyon için üretilmiş referans PNG grafikler.
* **Yeni Belgeler (`docs/`):** `06-kavram-sozlugu.md`, `07-sik-sorulan-sorular.md`.
* **Test ve CI:** `tests/test_simulations.py`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, `CHANGELOG.md`.

## [1.0.0] — 2026-12-18

### Eklenenler
* İlk kapsamlı sürüm: `README.md`, `docs/01`–`05` ve iki temel Python simülasyonu (`local_vs_global_optimum.py`, `pomdp_partial_observability.py`).
