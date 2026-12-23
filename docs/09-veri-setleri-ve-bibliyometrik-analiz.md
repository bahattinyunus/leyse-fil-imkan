# 09. Veri Setleri, Bilgi Grafı ve Bibliyometrik Analiz

![Bibliyometrik Yayın ve Atıf Eğilimleri](../assets/charts/bibliometric_trends.png)

Bu rapor, `leyse-fil-imkan` deposunun **v2.0.0** sürümünde beş doğrulanmış açık API'den toplanan **601 dış kayıt**, **22 tarihsel dönüm noktası**, **42 düğüm / 57 kenarlı bilgi grafı** ve **8.289 satırlık simülasyon veri setinin** sayısal özetini sunar.

---

## 1. Veri Korpusu Genel Tablosu

| Kaynak / Katman | Doğrulanmış Sayı | Not |
| :--- | :---: | :--- |
| **Kur'an Tematik Ayetleri** (`quran_verses.csv`) | **32** | AlQuran Cloud API — Arapça Usmânî + Diyanet TR + Sahih EN |
| **Düşünür Profilleri** (`thinkers_corpus.csv`) | **28** | Wikipedia REST (TR/EN) + Wikidata (**28/28 QID eşleşmesi**) |
| **Crossref Akademik Yayınlar** (`scholarly_works.csv`) | **338** | 8 tematik sorgudan tekilleştirilmiş gerçek DOI ve atıf sayıları (**2.432** toplam atıf) |
| **arXiv Açık Erişim Ön Baskıları** (`arxiv_papers.csv`) | **139** | 5 teknik alanda güncel makaleler (2026 dahil) |
| **Open Library Temel Kitaplar** (`classic_books.csv`) | **64** | 14 kurucu klasik ve modern referans eser |
| **Kelam Tartışması Kronolojisi** (`kalam_debate_timeline.csv`) | **22** | MS 524 – 1984 tarihsel dönüm noktaları |
| **Kavramsal Bilgi Grafı** (`concept_knowledge_graph.json`) | **42 düğüm / 57 kenar** | 5 katmanlı ontolojik ve sistemsel harita |
| **Simülasyon Çıktıları** (`data/simulations/*.csv`) | **8.289 satır** | 6 modülün parametre tarama ve Monte Carlo tabloları |

---

## 2. Kur'an Ayetleri ve Düşünür Dağılımları

### Kur'an Temaları (`n = 32`)
* **İtkân ve Kozmik Denge:** 9 ayet (*Mülk 67/3–4, Secde 32/7, Neml 27/88, Enbiyâ 21/22, Âl-i İmrân 3/190–191, Rûm 30/30, Tîn 95/4*)
* **Kader ve Ölçü:** 5 ayet (*Kamer 54/49, Furkân 25/2, Ra'd 13/8, Hicr 15/21, Şûrâ 42/27*)
* **İmtihan ve Tekâmül:** 5 ayet (*Mülk 67/2, Bakara 2/286, Enbiyâ 21/35, Ankebût 29/2, İnşirah 94/5*)
* **Tevekkül ve Sebepler:** 4 ayet (*Âl-i İmrân 3/159, Tevbe 9/51, Tegâbün 64/11, Talâk 65/3*)
* **Hayır-Şer Epistemolojisi:** 3 ayet (*Bakara 2/216, En'âm 6/59, Hadîd 57/22*)
* **Hikmet ve Rahmet:** 3 ayet (*Hûd 11/6, Talâk 65/2, İnşirah 94/6*)
* **Sünnetullah:** 3 ayet (*Ahzâb 33/62, Fâtır 35/43, Fetih 48/23*)

### Düşünür Gelenekleri (`n = 28`, 28/28 Wikidata Eşleşmeli)
* **İslam Kelamı:** 9 düşünür (Gazâlî, Süyûtî, Zebîdî, Eş'arî, Mâtürîdî, Fahreddîn er-Râzî, İbn Sînâ, İbn Rüşd, İbn Teymiyye)
* **Tasavvuf ve İrfan:** 6 düşünür (İbnü'l-Arabî, Mevlânâ, Yunus Emre, İmam Rabbânî, İbrahim Hakkı, Kuşeyrî)
* **Batı Felsefesi:** 7 düşünür (Leibniz, Boethius, Marcus Aurelius, Spinoza, Voltaire, Aquinalı Thomas, Epiktetos)
* **Sistem Mühendisliği & Karar Bilimi:** 6 düşünür (Judea Pearl, Vilfredo Pareto, Richard Bellman, Thomas Bayes, Claude Shannon, Karl Friston)

---

## 3. En Çok Atıf Alan Crossref Eserleri (Gerçek DOI Verisi)

| # | Atıf | Yıl | Başlık | Yazar(lar) | Alan | DOI |
| :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| 1 | **332** | 2008 | SARSOP: Efficient Point-Based POMDP Planning by Approximating Optimally Reachable Belief Spaces | H. Kurniawati, D. Hsu, W. S. Lee | `pomdp_belief` | [`10.15607/rss.2008.iv.009`](https://doi.org/10.15607/rss.2008.iv.009) |
| 2 | **310** | 2001 | PDE: a Pareto-frontier differential evolution approach for multi-objective optimization problems | H. A. Abbass, R. Sarker, C. Newton | `pareto_moo` | [`10.1109/cec.2001.934295`](https://doi.org/10.1109/cec.2001.934295) |
| 3 | **148** | 2012 | The Causal Foundations of Structural Equation Modeling | Judea Pearl | `causal_dag` | [`10.21236/ada557445`](https://doi.org/10.21236/ada557445) |
| 4 | **125** | 2022 | Direct and Indirect Effects | Judea Pearl | `causal_dag` | [`10.1145/3501714.3501736`](https://doi.org/10.1145/3501714.3501736) |
| 5 | **109** | 1988 | Conformational Analysis of Flexible Molecules: Location of the Global Minimum Energy Conformation by the Simulated Annealing Method | S. R. Wilson et al. | `simulated_annealing` | [`10.1016/s0040-4039(00)80498-0`](https://doi.org/10.1016/s0040-4039(00)80498-0) |
| 6 | **73** | 2005 | Finding Approximate POMDP Solutions Through Belief Compression | N. Roy, G. Gordon, S. Thrun | `pomdp_belief` | [`10.1613/jair.1496`](https://doi.org/10.1613/jair.1496) |
| 7 | **73** | 1984 | *Theodicy in Islamic Thought* | Eric Linn Ormsby | `al_ghazali_theodicy` | [`10.1515/9781400856336`](https://doi.org/10.1515/9781400856336) |
| 8 | **66** | 1994 | Counterfactual Probabilities: Computational Methods, Bounds and Applications | A. Balke, Judea Pearl | `causal_dag` | [`10.1016/b978-1-55860-332-5.50011-0`](https://doi.org/10.1016/b978-1-55860-332-5.50011-0) |
| 9 | **48** | 2011 | Determination of Pareto frontier in multi-objective maintenance optimization | A. Certa et al. | `pareto_moo` | [`10.1016/j.ress.2010.12.019`](https://doi.org/10.1016/j.ress.2010.12.019) |
| 10 | **44** | 2024 | Multi-Objective Optimization for Pareto Frontier Sensitivity Analysis in Power Systems | S. Giannelos et al. | `pareto_moo` | [`10.3390/su16145854`](https://doi.org/10.3390/su16145854) |

---

## 4. POMDP Duyarlılık Analizi (36.300 Monte Carlo Bölümü)

![POMDP Duyarlılık Isı Haritası](../assets/charts/pomdp_sensitivity_heatmap.png)

121 hücrelik (`11 × 11`) `prior_husnuzan × exit_threshold` taramasında:
* **En yüksek ortalama ödül (`+70,20`):** `prior_husnuzan = 0,74`, `exit_threshold = 0,05` (aynı hücrede *Oracle* tavanı `+71,03`, miyopik ajan `-4,13`!).
* **Hüsnüzan Etkisi:** Aynı eşikte düşük önsel güvenle (`0,25`) başlandığında erken terk oranı hızla yükselirken, dengeli yüksek önsel güven (`0,70–0,90`) erken gürültüyü süzerek hikmetli yolda kalma oranını dramatik biçimde artırır.
* **Diğer Simülasyon Taramaları:**
  * Simulated Annealing 108 koşuluk parametre taramasında **%78,7** küresel optimuma erişim başarısı.
  * 5.000 mümkün dünya örneklemesinde **51** baskılanamaz Pareto optimal dünya (**%1,0**).
  * 3.000 karşı-olgusal DAG denemesinde gecikmenin net fayda ürettiği oran **%85,4**.

---

## 5. Kavramsal Bilgi Grafı (42 Düğüm, 57 İlişki)

![Leyse fi'l-İmkân Kavramsal Bilgi Grafı](../assets/charts/knowledge_graph_map.png)

Graf, beş katmanlı bir mimari kurar:
1. **Kur'an Temaları** (6 temel eksen)
2. **Düşünürler** (Kelam, tasavvuf ve Batı felsefesinden 14 ana düğüm)
3. **Klasik & Felsefi Kavramlar** (10 merkez düğüm)
4. **Sistem Bilimi Modelleri** (6 analitik model)
5. **Python Simülasyon Modülleri** (6 çalıştırılabilir betik)

---

## İlgili Bağlantılar
* Veri Sözlüğü ve Şemalar: [`data/README.md`](../data/README.md)
* Özet JSON: [`data/processed/analytics_summary.json`](../data/processed/analytics_summary.json)
* Etkileşimli Arama ve Filtreleme Gezgini: [`web/index.html`](../web/index.html)
