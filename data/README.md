# Veri Sözlüğü (`data/`)

Bu klasör, **Leyse fi'l-İmkân** deposunun v2.0.0 sürümünde canlı API'lerden çekilen doğrulanmış korpusları, küratörlü tarihsel veri setlerini ve büyük ölçekli simülasyon tarama çıktılarını barındırır.

Tüm veri dosyalarının kesin kayıt sayıları, bayt boyutları ve **SHA-256** bütünlük özetleri [`manifest.json`](manifest.json) dosyasında kayıtlıdır ve `tests/test_data_integrity.py` tarafından çevrimdışı doğrulanır.

---

## Klasör Yapısı

| Klasör | İçerik Türü | Dosya Sayısı | Toplam Kayıt / Rol |
| :--- | :--- | :---: | :--- |
| `data/raw/` | 5 açık API'den çekilen sadeleştirilmiş JSON arşivleri | 5 | 601 ham doğrulanmış kayıt |
| `data/processed/` | Temizlenmiş, tekilleştirilmiş analiz CSV'leri + özet JSON | 6 | 601 satır + bibliyometrik özet |
| `data/curated/` | Küratörlü kelam kronolojisi ve kavram bilgi grafı | 3 | 22 dönüm noktası, 42 düğüm / 57 kenar |
| `data/simulations/` | 6 simülasyonun büyük ölçekli CSV veri çıktıları | 6 | **8.289** simülasyon satırı |

---

## 1. Dış API Korpusları (`raw/` & `processed/`)

| Dosya (`processed/`) | Kaynak API | Kayıt | Açıklama ve Temel Alanlar |
| :--- | :--- | :---: | :--- |
| `quran_verses.csv` | [AlQuran Cloud API](https://alquran.cloud/api) | **32** | Arapça (`quran-uthmani`), Türkçe Diyanet (`tr.diyanet`) ve İngilizce Sahih (`en.sahih`) meal + tema + sistem analojisi (`ref`, `theme`, `systems_analogy`, `arabic`, `turkish_diyanet`, `english_sahih`). |
| `thinkers_corpus.csv` | [Wikipedia REST v1](https://en.wikipedia.org/api/rest_v1/) & [Wikidata](https://www.wikidata.org/) | **28** | 4 gelenekten 28 düşünür (**28/28 Wikidata QID eşleşmeli**): TR/EN özet, AR/TR/EN etiketler, P569/P570 doğum-ölüm yılları, `sitelinks_count`. |
| `scholarly_works.csv` | [Crossref REST API](https://api.crossref.org/works) | **338** | 8 tematik sorgudan DOI bazlı tekilleştirilmiş akademik yayınlar (`doi`, `title`, `authors`, `year`, `venue`, `citation_count`, `topic`, `domain`, `url`). Toplam **2.432** atıf. |
| `arxiv_papers.csv` | [arXiv Atom API](https://export.arxiv.org/api/query) | **139** | POMDP, Pareto, Simulated Annealing, Causal DAG ve Active Inference ön baskıları (`arxiv_id`, `title`, `authors`, `published_date`, `primary_category`, `abs_url`, `pdf_url`, `summary`). |
| `classic_books.csv` | [Open Library Search API](https://openlibrary.org/developers/api) | **64** | 14 kurucu eserin baskı sayısı, ilk basım yılı, diller ve konu etiketleri (`ol_key`, `title`, `authors`, `first_publish_year`, `edition_count`, `url`). |
| `analytics_summary.json` | Otomatik üretim (`src/dataset_analytics.py`) | — | Kesin sayımlar, dağılımlar, en çok atıf alan 15 Crossref eseri, en güncel 10 arXiv ön baskısı ve simülasyon özetleri. |

---

## 2. Küratörlü Veri Setleri (`curated/`)

* `kalam_debate_timeline.json` & `.csv` (**22 satır**): MS 524 (Boethius) ile 1984 (Eric L. Ormsby) arasındaki tartışma dönüm noktaları (`id`, `year`, `century`, `scholar`, `work`, `city_region`, `tradition`, `stance`, `core_thesis`, `key_concept`).
* `concept_knowledge_graph.json` (**42 düğüm, 57 yönlü kenar**): 5 katmanlı bilgi ağı (`quran_theme` → `thinker` → `classical_concept`/`philosophy_concept` → `systems_model` → `simulation_module`).

---

## 3. Simülasyon Veri Setleri (`simulations/`)

| Dosya | Satır | Açıklama |
| :--- | :---: | :--- |
| `sa_parameter_sweep.csv` | **108** | 4 başlangıç sıcaklığı × 3 adım ölçeği × 9 tohum ızgarasında Simulated Annealing vs. Gradient Descent. |
| `pomdp_sensitivity_grid.csv` | **121** | 11×11 `prior_husnuzan` × `exit_threshold` ızgarası (hücre başına 300 Monte Carlo = **36.300 bölüm**). |
| `pareto_worlds_dataset.csv` | **5.000** | 4 boyutlu mümkün dünyalar uzayı (`f1`–`f4`, `comfort_myopic`, `hikmet_score`, `is_pareto`). |
| `causal_dag_counterfactuals.csv` | **3.000** | Ortak dışsal gürültü altında gecikmeli/gecikmesiz karşı-olgusal DAG denemeleri (A–F düğümleri). |
| `stochastic_control_metrics.csv` | **20** | 5 gözlem gürültü düzeyi ($\sigma_v$) × 4 politika (Pasif, Aşırı Kontrol, Kalman-LQR, Oracle). |
| `multi_agent_grid_metrics.csv` | **40** | 4 kanonik kozmik rejim + 36 parametre ızgarası koşusu (işbirliği, erdem, refah, direnç, hikmet). |

---

## Verileri Yenileme Komutları

```bash
# Tüm 5 açık API kaynağından verileri yeniden çek ve manifest.json üret
python src/data_pipeline.py --all

# Sadece belirli kaynakları güncelle
python src/data_pipeline.py --sources quran crossref

# Tüm 6 simülasyonu çalıştır, data/simulations/ CSV'lerini ve grafikleri yenile
python src/run_all.py --export-data --analytics

# Çevrimdışı veri bütünlüğü ve SHA-256 doğrulama testleri
python -m unittest tests/test_data_integrity.py -v
```
