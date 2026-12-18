# 04. Sistem Mühendisliği, POMDP ve Pareto Optimalitesi

![Optimizasyon Yüzeyi ve Kısmi Gözlemlenebilirlik](../assets/images/systems-pomdp-pareto.jpg)

> **Metodolojik Not:** Bu bölümdeki matematiksel ve mühendislik modelleri, teolojik hakikatleri indirgemek veya mekanikleştirmek için değil; **cüz'î akıl – küllî ilim**, **lokal kayıp – küresel kazanç** ve **çoklu hikmet kısıtları** arasındaki yapısal ilişkileri modern analitik dille görünür kılmak için birer **kavramsal analoji** olarak kullanılmaktadır.

---

## 1. Kısmi Gözlemlenebilir Markov Karar Süreçleri (POMDP)

Standart bir **MDP** (*Markov Decision Process*) modelinde ajan, ortamın gerçek durumunu ($s_t \in S$) eksiksiz bilir. Ancak insanın evrendeki epistemik konumu bir MDP değil, bir **POMDP**'dir (*Partially Observable MDP*):

$$\mathcal{M} = (S, A, T, R, \Omega, O, \gamma)$$

* **$S$ (Gerçek Durum Uzayı):** Evrenin tüm geçmiş, şimdi ve gelecek değişkenlerini içeren tam durumu (*Küllî İlim* düzlemi).
* **$A$ (Eylem Uzayı):** İnsanın özgür iradesiyle seçebileceği kararlar ve tedbirler (*esbaba tevessül*, $u_t$).
* **$T(s' \mid s, a)$ (Geçiş Dinamikleri):** Nedensellik yasaları (*sünnetullah*).
* **$\Omega$ (Gözlem Uzayı):** İnsanın duyuları, aklı ve sınırlı zaman penceresiyle algılayabildiği kesit.
* **$O(o \mid s', a)$ (Gözlem Fonksiyonu):** Gerçek durumun gürültülü ve kısmi bir yansıması (*cüz'î akıl*).
* **$R(s, a)$ (Gerçek Ödül / Hikmet Fonksiyonu):** Uzun vadeli ve bütünsel değer.
* **$\gamma \in [0, 1)$ (İndirgeme Faktörü):** Geleceğe verilen ağırlık. (İnsan zihni genellikle çok küçük bir $\gamma$ ile, yani **miyopik / anlık** değerlendirme yapar.)

### İnanç Durumu (*Belief State*) ve Hüsnüzan
Ajan gerçek durumu $s_t$'yi göremediği için, geçmiş gözlemlerine dayanarak Bayes kuralıyla bir **inanç dağılımı** $b_t(s)$ günceller:

$$b_t(s') \propto O(o_t \mid s', a_{t-1}) \sum_{s \in S} T(s' \mid s, a_{t-1}) \, b_{t-1}(s)$$

Bu modelde **hüsnüzan**, gürültülü ve kısa vadede olumsuz görünen gözlemler ($o_t < 0$) karşısında bile sistemin temel mimarisine dair **önsel (prior) güveni** koruyarak panik kararlarından kaçınmaktır. Aksi hâlde ajan, düşük bir sinyal-gürültü oranına (SNR) aşırı tepki verir ve optimal politikadan ($\pi^*$) sapar.

> Bu mekanizmanın sayısal simülasyonu için bkz: [`src/pomdp_partial_observability.py`](../src/pomdp_partial_observability.py)

![POMDP ve Bayesyen İnanç Güncellemesi](../assets/charts/pomdp_belief.png)

---

## 2. Çok Amaçlı Pareto Optimalitesi

İnsan zihninin en sık düştüğü analitik hata, evreni **tek amaçlı bir optimizasyon problemi** sanmaktır:

$$\max_{x} \; f_{\text{anlık konfor}}(x)$$

Oysa gerçeklik, birbiriyle rekabet eden birden fazla amacın aynı anda dengelendiği **çok amaçlı bir optimizasyon (MOO)** problemidir:

$$\max_{x \in \mathcal{X}} \; \mathbf{F}(x) = \big(f_1(x), \; f_2(x), \; f_3(x), \; f_4(x)\big)$$

Burada:
* $f_1$: Fiziksel yasaların kararlılığı ve öngörülebilirliği (*sünnetullah*),
* $f_2$: Milyarlarca failin özgür irade alanı (*ihtiyar*),
* $f_3$: Ahlaki olgunlaşma ve imtihan derinliği (*tekâmül*),
* $f_4$: Küllî adalet, merhamet ve denge (*hikmet*).

### Pareto Sınırı (*Pareto Frontier*)
Bir çözüm $x^*$, başka hiçbir amaç fonksiyonunu ($f_j$) **kötüleştirmeden** herhangi bir amaç fonksiyonunu ($f_i$) iyileştirmek mümkün değilse **Pareto optimal**dir:

$$\nexists \, x \in \mathcal{X} \quad \text{öyle ki} \quad \forall i, \; f_i(x) \ge f_i(x^*) \quad \text{ve} \quad \exists j, \; f_j(x) > f_j(x^*)$$

Örneğin:
* Herhangi bir fiziksel riski veya acıyı sıfırlamak için doğa yasaları her an keyfî olarak askıya alınsaydı, $f_1$ (nedensellik ve bilim yapılabilirlik) çökerdi.
* Hiçbir insanın yanlış karar veremeyeceği bir dünya kurulsaydı, $f_2$ (özgür irade) ve $f_3$ (ahlaki erdem) anlamını yitirirdi.

Gazâlî'nin *"Leyse fi'l-imkân ebda' mimmâ kân"* ilkesi, sistem mühendisliği dilinde mevcut evrenin bu çok amaçlı kısıtlar altında **Pareto sınırında** (ve ilâhî hikmetin ağırlık vektörüne göre küresel optimumda) yer almasıdır.

> Bu mekanizmanın sayısal simülasyonu için bkz: [`src/pareto_multi_objective.py`](../src/pareto_multi_objective.py)

![Çok Amaçlı Pareto Optimalitesi](../assets/charts/pareto_frontier.png)

---

## 3. Lokal Minimum Tuzağı ve Benzetimli Tavlama (*Simulated Annealing*)

Dışbükey olmayan (*non-convex*) bir maliyet yüzeyinde $J(x)$, yalnızca aşağı yöne giden açgözlü (*greedy*) bir **gradyan inişi** algoritması, karşılaştığı ilk **sığ lokal minimum** çukuruna sıkışır:

$$x_{t+1} = x_t - \eta \nabla J(x_t)$$

Bireyin "konfor alanı", kısa vadeli bir kazanç veya alışılmış bir düzen bu sığ çukura benzer. Daha derin olan **küresel optimuma** ($x^*_{\text{global}}$) ulaşabilmek için, aradaki **enerji bariyerini** ($\Delta E > 0$) aşmak — yani geçici olarak **maliyetin arttığı, sarsıcı bir dönemden geçmek** — zorunludur.

**Benzetimli Tavlama** (*Simulated Annealing*), Metropolis kriteriyle belirli bir olasılık dâhilinde geçici olarak *daha kötü* görünen bir duruma geçişi kabul eder:

$$P(\text{kabul}) = \exp\!\left(-\frac{\Delta E}{T}\right), \qquad \Delta E = J(x_{\text{yeni}}) - J(x_{\text{mevcut}}) > 0$$

* Kısa vadeli (miyopik) bir gözlemci, $\Delta E > 0$ adımını **"hata / kayıp / kriz"** olarak etiketler.
* Küresel (bütüncül) bir gözlemci ise aynı adımı, sistemi sığ bir tuzaktan kurtarıp çok daha yüksek bir seviyeye taşıyan **gerekli bir termal sıçrama** olarak okur.

> Bu mekanizmanın sayısal simülasyonu için bkz: [`src/local_vs_global_optimum.py`](../src/local_vs_global_optimum.py)

![Lokal Minimum vs. Küresel Optimum](../assets/charts/local_vs_global.png)

---

## 4. Yönlü Çevrimsiz Graflar (DAG) ve Zaman Ufku

Olaylar birbirinden bağımsız düğümler değil, zaman ekseninde birbirine bağlı bir **nedensellik ağı (DAG)** oluşturur:

```text
t₀ (Plan) ──► t₁ (Gecikme / Engel) ──► t₂ (Yön Değişikliği) ──► t₁₀ (Büyük Kazanç / Korunma)
     │
     └──────► t₁' (Sorunsuz İlerleyiş) ──► t₅ (Görünmeyen Risk) ──► t₁₀' (Yıkım)
```

İnsan $t_1$ anında yalnızca kendi düğümünün anlık ağırlığına ($w_1 < 0$) bakarak üzülür; oysa o düğüm, $t_{10}$ anındaki çok daha büyük bir kaybı önleyen veya yeni bir fırsat dalını açan **kritik bir yönlendiricidir** (*Bakara Suresi, 2/216*).

> Bu mekanizmanın sayısal simülasyonu için bkz: [`src/causal_dag_intervention.py`](../src/causal_dag_intervention.py)

![Nedensellik Ağı ve Karşı-Olgusal Müdahale](../assets/charts/causal_dag.png)

---

## 5. Kontrol Teorisi Özeti: $u_t$ ve $w_t$

Klasik ayrık zamanlı bir durum-uzay denkleminde:

$$x_{t+1} = f(x_t, \, \underbrace{u_t}_{\text{kontrol girdisi}}, \, \underbrace{w_t}_{\text{harici değişkenler}})$$

* **$u_t$ (Esbaba Tevessül):** İnsanın etki ve sorumluluk alanı. İlim, strateji, emek, tedbir ve istişare.
* **$w_t$ (Kontrol Dışı Alan):** Stokastik/harici etkenler, başkalarının iradeleri, zamanlama ve kader.
* **Sağlıklı Karar Mimarisi:** $u_t$'yi en yüksek mühendislik disipliniyle optimize etmek; $w_t$ üzerinde kontrol iddiasında bulunup kaygı üretmek yerine, sistemin bütününe **hüsnüzan ve tevekkül** ile yaklaşmaktır.
