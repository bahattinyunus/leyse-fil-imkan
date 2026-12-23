# 10. Stokastik Optimal Kontrol ve Çok Ajanlı Sistemler

Bu bölüm, v2.0.0 sürümünde depoya eklenen iki yeni sistem mühendisliği simülasyonunun matematiksel ve felsefi çerçevesini açıklar:
1. **Stokastik Optimal Kontrol (Kalman-LQR):** *Esbaba Tevessül* ($u_t$) ile *Kontrol Dışı Alan* ($w_t$) arasındaki optimal denge.
2. **Çok Ajanlı Ekosistem (MAS):** *Özgür İrade*, *Sünnetullah* ve *Ölçülü Lütuf* kısıtlarının toplumsal tekâmül ve kriz direnci üzerindeki etkisi.

> **Metodolojik Hatırlatma:** Tüm katsayı ve denklemler ontolojik bir indirgeme değil, klasik kelam ve tasavvuf kavramlarının modern kontrol teorisiyle anlaşılmasını sağlayan **pedagojik modellerdir**.

---

## 1. Stokastik Optimal Kontrol: *Tevessül + Tevekkül* (Kalman-LQR)

![Stokastik Optimal Kontrol: Kalman-LQR](../assets/charts/stochastic_control.png)

Günlük hayatta ve karmaşık sistem yönetiminde insan iki aşırı uç arasında savrulabilir:
* **Pasif Kadercilik (*Tevessül Eksikliği*):** Hiçbir tedbir almadan ($u_t = 0$) sistemin kendi kendine düzelmesini beklemek.
* **Aşırı Kontrolcülük (*Tevekkül Eksikliği*):** Her rastlantısal dalgalanmaya ve gürültüye ($v_t$) yüksek kazançlı, panik dolu tepkiler vererek tükenmişlik ve salınım maliyeti üretmek.

### A. Durum-Uzay Modeli
[`src/stochastic_control_tevekkul.py`](../src/stochastic_control_tevekkul.py) modülü, ayrık zamanlı gürültülü bir sistemi modeller:

$$x_{t+1} = a x_t + b u_t + w_t, \qquad y_t = x_t + v_t$$

* $x_t$: Gerçek sistem sapması (krizin veya hedeften uzaklaşmanın hakiki boyutu),
* $u_t$: Kontrol girdisi (*esbaba tevessül*: tedbir, emek, strateji, istişare),
* $w_t \sim \mathcal{N}(0, \sigma_w^2)$: Kontrol dışı dışsal şoklar (*kader / harici değişkenler*),
* $v_t \sim \mathcal{N}(0, \sigma_v^2)$: Gözlem gürültüsü (*cüz'î aklın algı bulanıklığı*).

Toplam maliyet fonksiyonu hem durum sapmasını hem de aşırı çaba/stres maliyetini cezalandırır:

$$J = \mathbb{E}\!\left[\sum_{t=0}^{T-1} \big(Q x_t^2 + R u_t^2\big)\right]$$

### B. Kalman Filtresi + LQR (*Tevessül + Tevekkül*)
* **Kalman Filtresi (Gürültü Süzme / *Epistemik Tevazu*):** Ham ve panik verici gözlem $y_t$'ye doğrudan tepki vermek yerine, $\hat{x}_t = \hat{x}_{t-1} + L(y_t - \hat{x}_{t-1})$ güncellemesiyle gürültüyü ($v_t$) filtreler.
* **Ayrık LQR (Ölçülü Çaba / *Esbaba Tevessül*):** Riccati denkleminden elde edilen optimal kazançla $u_t = -K \hat{x}_t$ eylemini uygular; kontrol dışı şoku ($w_t$) sıfırlamaya çalışıp sistemi patlatmaz.

### C. Sayısal Bulgular (800 Monte Carlo Denemesi, $T=40$, $\sigma_w=0.90$, $\sigma_v=1.35$)

| Politika | Ort. Toplam Maliyet | Durum Maliyeti ($Qx^2$) | Çaba Maliyeti ($Ru^2$) | Bitiş Sapması $\lvert x_T \rvert$ |
| :--- | :---: | :---: | :---: | :---: |
| **1. Pasif Kadercilik ($u_t = 0$)** | **5258.4** | 5258.4 | 0.0 | 11.37 |
| **2. Aşırı Kontrolcülük (Panik)** | **705.6** | 262.5 | 443.1 | 1.44 |
| **3. Tevessül + Tevekkül (Kalman-LQR)** | **198.7** | 166.8 | 31.9 | 1.10 |
| **4. Küllî Gözlemci (Oracle Alt Sınır)** | **120.2** | 87.2 | 33.0 | 0.80 |

*Kalman-LQR*, pasif kaderciliğe göre **%96,2**, aşırı kontrolcülüğe göre **%71,8** daha düşük toplam maliyet üretir ve teorik alt sınıra (*Oracle*) en yakın uygulanabilir stratejidir.

---

## 2. Çok Ajanlı Ekosistem: Özgür İrade, *Sünnetullah* ve Tekâmül

![Çok Ajanlı Ekosistem: İrade, Sünnetullah ve Direnç](../assets/charts/multi_agent_emergence.png)

Klasik kötülük probleminde sıkça şu soru sorulur: *"Neden hiç kimsenin hata yapamadığı, doğa yasalarının her riski anında durdurduğu bir dünya kurulmadı?"*

[`src/multi_agent_ecosystem.py`](../src/multi_agent_ecosystem.py) modülü, $N=60$ ajanın $T=50$ tur boyunca etkileşime girdiği ve $t=25$'te dışsal bir krizin (*şok*) vurduğu çok ajanlı bir toplumu **dört kozmik rejim** altında kıyaslar:

| Rejim | Yasa Tutarlılığı | Özgür İrade | Müdahale | İşbirliği | Ahlaki Erdem | Refah | Kriz Direnci | **Hikmet Skoru** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Dengeli Hikmet (Pareto\*)** | 0.92 | 0.88 | 0.18 | 0.737 | **0.555** | **0.702** | **0.855** | **0.709** |
| **2. Sıfır Özgür İrade (Otomat)** | 0.92 | 0.05 | 0.18 | 0.878 | 0.036 | 0.639 | 0.542 | 0.433 |
| **3. Kaotik Yasalar** | 0.15 | 0.88 | 0.18 | 0.396 | 0.087 | 0.145 | 0.377 | 0.232 |
| **4. Aşırı Müdahale (Sıfır Risk)** | 0.92 | 0.88 | 0.92 | 0.305 | 0.055 | 0.207 | 0.300 | 0.200 |

### Temel Çıkarımlar
1. **Özgür İrade Olmadan Erdem Doğmaz:** Zoraki işbirliği dışsal uyumu (`0.878`) artırır; ancak gerçek tercih alanı olmadığından ahlaki erdem (`0.036`) neredeyse sıfırlanır.
2. ***Sünnetullah* Olmadan Güven Kurulamaz:** Kaotik yasalarda eylem ile sonuç arasındaki bağ koptuğundan güven, işbirliği (`0.396`) ve sosyal refah (`0.145`) çöker.
3. **Sürekli Dış Müdahale Ahlaki Tehlike Yaratır:** Risklerin anında dışarıdan silinmesi (*hyper-intervention*) sorumluluk bilincini ve kriz sonrası toparlanma direncini (`0.300`) köreltir.
4. **Dengeli Hikmet:** Yüksek yasa tutarlılığı, geniş özgür irade alanı ve ölçülü lütuf/müdahalenin birlikte bulunduğu rejim, tüm boyutların harmonik toplamında (**`0.709`**) açık ara en yüksek skoru elde eder.

---

## İlgili Modüller ve Veri Setleri
* Kaynak Kodlar: [`src/stochastic_control_tevekkul.py`](../src/stochastic_control_tevekkul.py) · [`src/multi_agent_ecosystem.py`](../src/multi_agent_ecosystem.py)
* İhraç Edilen Veriler: [`data/simulations/stochastic_control_metrics.csv`](../data/simulations/stochastic_control_metrics.csv) · [`data/simulations/multi_agent_grid_metrics.csv`](../data/simulations/multi_agent_grid_metrics.csv)
