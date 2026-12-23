"""
Leyse fi'l-İmkân Çok Kaynaklı Veri Toplama Hattı (Data Ingestion Pipeline)
==========================================================================
Yalnızca Python standart kütüphanesi kullanarak 5 doğrulanmış açık API'den
tematik, tarihsel ve bibliyometrik veri çeker, temizler, tekilleştirir ve
SHA-256 bütünlük manifestiyle birlikte `data/` dizinine kaydeder.

Kaynaklar:
  1. quran       : AlQuran Cloud API (Arapça Usmânî + Diyanet TR + Sahih EN)
  2. thinkers    : Wikipedia REST API (TR & EN) + Wikidata API (QID, tarih, etiket)
  3. crossref    : Crossref REST API (DOI, atıf sayısı, dergi, yıl)
  4. arxiv       : arXiv Atom API (POMDP, Pareto, SA, Causal DAG, Active Inference)
  5. openlibrary : Open Library Search API (klasik birincil ve ikincil eserler)

Kullanım:
    python src/data_pipeline.py --all
    python src/data_pipeline.py --sources quran thinkers
    python src/data_pipeline.py --sources crossref arxiv openlibrary --out data
    python src/data_pipeline.py --manifest-only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

USER_AGENT = "leyse-fil-imkan-research/2.0 (https://github.com/bahattinyunus/leyse-fil-imkan)"
REPO_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# 1. Tematik Kur'an Ayetleri Tanımları (32 Ayet)
# ---------------------------------------------------------------------------
QURAN_VERSES: List[Tuple[str, str, str]] = [
    ("2:216", "hayir_ser_epistemoloji", "Lokal maliyet (şer algısı) vs. küresel fayda (hayır); DAG karşı-olgusal analizi"),
    ("2:286", "imtihan_ve_tekamul", "Kapasite kısıtlı optimizasyon; sistem faili taşıyamayacağı yükle sınamaz"),
    ("3:159", "tevekkul_ve_sebep", "İstişare + karar (u_t) sonrası kontrol dışı değişkenleri (w_t) tevekkülle bırakma"),
    ("3:190", "itkan_kozmik_duzen", "Gözlemlenebilir kozmik düzenin rasyonel örüntü olarak okunması"),
    ("3:191", "itkan_kozmik_duzen", "Hiçbir sistem bileşeninin gaye dışı (bâtıl) yaratılmamış olması"),
    ("6:59", "hayir_ser_epistemoloji", "Tam durum uzayının (S / Gayb) yalnızca Küllî İlim tarafından bilinmesi"),
    ("9:51", "tevekkul_ve_sebep", "Harici şoklar (w_t) karşısında güven ve sistem kararlılığı"),
    ("11:6", "hikmet_ve_rahmet", "Her canlının yaşam kaynağının küllî denge içinde gözetilmesi"),
    ("13:8", "kader_ve_olcu", "Her değişkenin hassas ölçü ve sınır (miktar) ile tanımlanması"),
    ("15:21", "kader_ve_olcu", "Kaynak tahsisinde bilinen kesin oran ve ölçülülük"),
    ("21:22", "itkan_kozmik_duzen", "Çoklu rakip merkez olsaydı sistem tutarlılığının çökeceği (tek amaçlı bütünlük)"),
    ("21:35", "imtihan_ve_tekamul", "Zıt durumların (hayır ve şer) tekâmül ve imtihan mekanizması olarak işlevi"),
    ("25:2", "kader_ve_olcu", "Yaratılış ve oranlamanın (takdir) eksiksiz nedensel düzeni"),
    ("27:88", "itkan_kozmik_duzen", "İtkân: her şeyin sapasağlam ve kusursuz biçimde kurgulanması"),
    ("29:2", "imtihan_ve_tekamul", "Sınavsız/bariyersiz sabit konforun ahlaki tekâmül üretmemesi"),
    ("30:30", "itkan_kozmik_duzen", "Fıtratın değişmez ve tutarlı temel tasarım mimarisi"),
    ("32:7", "itkan_kozmik_duzen", "Her varlığın kendi işlevi içinde en güzel/yetkin biçimde (ahsen) yaratılması"),
    ("33:62", "sunnetullah", "Geçiş dinamiklerinin T(s'|s,a) / Sünnetullah'ın değişmez tutarlılığı"),
    ("35:43", "sunnetullah", "Kozmik ve toplumsal yasaların keyfî sapmaya kapalı oluşu"),
    ("42:27", "kader_ve_olcu", "Sınırsız ve ölçüsüz kaynağın sistem dengesizliğine (taşkınlığa) yol açması"),
    ("48:23", "sunnetullah", "Sürekli nedensellik ilkesi ve öngörülebilir düzen"),
    ("54:49", "kader_ve_olcu", "Her olay ve varlığın deterministik/hassas bir ölçü (kader) ile var edilmesi"),
    ("57:22", "hayir_ser_epistemoloji", "Tarihsel ve gelecekteki durumların bütüncül durum uzayında kayıtlı oluşu"),
    ("64:11", "tevekkul_ve_sebep", "Stokastik olaylar karşısında epistemik kabullenme ve kalbî denge"),
    ("65:2", "hikmet_ve_rahmet", "Darboğaz ve krizlerden beklenmedik çıkış yollarının (küresel çözüm) doğması"),
    ("65:3", "tevekkul_ve_sebep", "Tevekkül ve her şey için konulmuş hassas zamanlama/ölçü (kader)"),
    ("67:2", "imtihan_ve_tekamul", "Hayat ve ölümün en güzel ameli (Pareto ahlaki değer) ortaya çıkaran sınama oluşu"),
    ("67:3", "itkan_kozmik_duzen", "Katmanlı kozmik uyum ve tasarım hatasızlığı (itkân)"),
    ("67:4", "itkan_kozmik_duzen", "Tekrarlı gözlem ve denetimde dahi sistematik kusur bulunamaması"),
    ("94:5", "imtihan_ve_tekamul", "Zorluk (ΔE > 0) ile eşzamanlı/ardışık kolaylık ve sıçrama dinamiği"),
    ("94:6", "hikmet_ve_rahmet", "Zorluk-kolaylık dengesinin pekiştirilmesi; geçici maliyetin kalıcı olmaması"),
    ("95:4", "itkan_kozmik_duzen", "İnsanın en yetkin ve dengeli biçimde (ahsen-i takvîm) donatılması"),
]

# ---------------------------------------------------------------------------
# 2. Düşünürler Listesi (28 Düşünür — 4 Gelenek)
# ---------------------------------------------------------------------------
THINKERS_SPEC: List[Dict[str, str]] = [
    # İslam Kelamı
    {"slug": "al_ghazali", "name": "İmam Gazâlî", "tradition": "islam_kelami", "en_title": "Al-Ghazali", "tr_title": "Gazâlî", "role": "Leyse fi'l-imkân ilkesinin kurucusu (İhyâ)"},
    {"slug": "al_suyuti", "name": "Celâleddîn es-Süyûtî", "tradition": "islam_kelami", "en_title": "Al-Suyuti", "tr_title": "Süyûtî", "role": "Teşyîdü'l-Erkân ile Gazâlî savunucusu"},
    {"slug": "murtada_al_zabidi", "name": "Murtazâ ez-Zebîdî", "tradition": "islam_kelami", "en_title": "Murtada al-Zabidi", "tr_title": "Murtaza ez-Zebidi", "role": "İthâf şerhiyle 5 asırlık tartışmanın sentezcisi"},
    {"slug": "al_ashari", "name": "Ebü'l-Hasan el-Eş'arî", "tradition": "islam_kelami", "en_title": "Al-Ash'ari", "tr_title": "Eş'arî", "role": "Eş'arî kelam okulunun kurucusu"},
    {"slug": "al_maturidi", "name": "Ebû Mansûr el-Mâtürîdî", "tradition": "islam_kelami", "en_title": "Abu Mansur al-Maturidi", "tr_title": "Mâtürîdî", "role": "Hikmet ve akıl vurgulu Mâtürîdî kelamının kurucusu"},
    {"slug": "fakhr_al_din_al_razi", "name": "Fahreddîn er-Râzî", "tradition": "islam_kelami", "en_title": "Fakhr al-Din al-Razi", "tr_title": "Fahreddin er-Râzî", "role": "Küllî hikmet ve kelam-felsefe sentezcisi"},
    {"slug": "avicenna", "name": "İbn Sînâ", "tradition": "islam_kelami", "en_title": "Avicenna", "tr_title": "İbn-i Sina", "role": "İnâyet nazariyesi ve zorunlu varlık metafiziği"},
    {"slug": "averroes", "name": "İbn Rüşd", "tradition": "islam_kelami", "en_title": "Averroes", "tr_title": "İbn Rüşd", "role": "Nedensellik ve inâyet delili düşünürü"},
    {"slug": "ibn_taymiyyah", "name": "İbn Teymiyye", "tradition": "islam_kelami", "en_title": "Ibn Taymiyyah", "tr_title": "İbn Teymiyye", "role": "İrade-i mutlaka ve hikmet dengesi üzerine kritik yorumcu"},
    # Tasavvuf ve İrfan
    {"slug": "ibn_arabi", "name": "Muhyiddîn İbnü'l-Arabî", "tradition": "tasavvuf_irfan", "en_title": "Ibn Arabi", "tr_title": "İbn Arabi", "role": "Esmâ-i Hüsnâ aynası ve tecelli metafiziği"},
    {"slug": "rumi", "name": "Mevlânâ Celâleddîn-i Rûmî", "tradition": "tasavvuf_irfan", "en_title": "Rumi", "tr_title": "Mevlânâ Celâleddîn-i Rûmî", "role": "Zıtların birliği ve olgunlaşma (Mesnevî)"},
    {"slug": "yunus_emre", "name": "Yunus Emre", "tradition": "tasavvuf_irfan", "en_title": "Yunus Emre", "tr_title": "Yunus Emre", "role": "Rıza makamı ve hüsnüzan irfanı"},
    {"slug": "ahmad_sirhindi", "name": "İmam Rabbânî (Ahmed Sirhindî)", "tradition": "tasavvuf_irfan", "en_title": "Ahmad Sirhindi", "tr_title": "İmam-ı Rabbani", "role": "Perdeli lütuf ve nefs terbiyesi (Mektûbât)"},
    {"slug": "ibrahim_hakki", "name": "Erzurumlu İbrahim Hakkı", "tradition": "tasavvuf_irfan", "en_title": "İbrahim Hakkı Erzurumi", "tr_title": "Erzurumlu İbrahim Hakkı", "role": "Tefviznâme ve Marifetname müellifi"},
    {"slug": "al_qushayri", "name": "İmam Kuşeyrî", "tradition": "tasavvuf_irfan", "en_title": "Al-Qushayri", "tr_title": "Kuşeyrî", "role": "Risâle'de rıza ve tevekkül tasnifi"},
    # Batı Felsefesi
    {"slug": "leibniz", "name": "Gottfried Wilhelm Leibniz", "tradition": "bati_felsefesi", "en_title": "Gottfried Wilhelm Leibniz", "tr_title": "Gottfried Wilhelm Leibniz", "role": "Mümkün Dünyaların En İyisi (Théodicée)"},
    {"slug": "boethius", "name": "Boethius", "tradition": "bati_felsefesi", "en_title": "Boethius", "tr_title": "Boethius", "role": "Providentia ve Fatum ayrımı"},
    {"slug": "marcus_aurelius", "name": "Marcus Aurelius", "tradition": "bati_felsefesi", "en_title": "Marcus Aurelius", "tr_title": "Marcus Aurelius", "role": "Stoacı Logos ve bütün-parça uyumu"},
    {"slug": "spinoza", "name": "Baruch Spinoza", "tradition": "bati_felsefesi", "en_title": "Baruch Spinoza", "tr_title": "Baruch Spinoza", "role": "Nedensellik ağı ve epistemik kusur eleştirisi"},
    {"slug": "voltaire", "name": "Voltaire", "tradition": "bati_felsefesi", "en_title": "Voltaire", "tr_title": "Voltaire", "role": "Candide ile yüzeysel iyimserlik eleştirisi"},
    {"slug": "thomas_aquinas", "name": "Aquinalı Thomas", "tradition": "bati_felsefesi", "en_title": "Thomas Aquinas", "tr_title": "Thomas Aquinas", "role": "Skolastik ilâhî inayet ve kötülük felsefesi"},
    {"slug": "epictetus", "name": "Epiktetos", "tradition": "bati_felsefesi", "en_title": "Epictetus", "tr_title": "Epiktetos", "role": "Kontrol dikotomisi (u_t vs. w_t analojisi)"},
    # Sistem Mühendisliği ve Karar Bilimi
    {"slug": "judea_pearl", "name": "Judea Pearl", "tradition": "sistem_muhendisligi", "en_title": "Judea Pearl", "tr_title": "Judea Pearl", "role": "Nedensellik ağları (DAG) ve karşı-olgusal çıkarım"},
    {"slug": "vilfredo_pareto", "name": "Vilfredo Pareto", "tradition": "sistem_muhendisligi", "en_title": "Vilfredo Pareto", "tr_title": "Vilfredo Pareto", "role": "Çok amaçlı Pareto optimalitesi"},
    {"slug": "richard_bellman", "name": "Richard E. Bellman", "tradition": "sistem_muhendisligi", "en_title": "Richard E. Bellman", "tr_title": "Richard Bellman", "role": "Dinamik programlama ve MDP/POMDP temelleri"},
    {"slug": "thomas_bayes", "name": "Thomas Bayes", "tradition": "sistem_muhendisligi", "en_title": "Thomas Bayes", "tr_title": "Thomas Bayes", "role": "Bayesyen inanç güncellemesi (b_t)"},
    {"slug": "claude_shannon", "name": "Claude Shannon", "tradition": "sistem_muhendisligi", "en_title": "Claude Shannon", "tr_title": "Claude Shannon", "role": "Bilgi teorisi, entropi ve sinyal-gürültü oranı"},
    {"slug": "karl_friston", "name": "Karl J. Friston", "tradition": "sistem_muhendisligi", "en_title": "Karl Friston", "tr_title": "Karl Friston", "role": "Aktif çıkarım ve belirsizlik altında kontrol"},
]

# ---------------------------------------------------------------------------
# 3. Crossref Akademik Sorguları (8 Tematik Alan)
# ---------------------------------------------------------------------------
CROSSREF_QUERIES: List[Tuple[str, str, str]] = [
    ("al_ghazali_theodicy", "al-Ghazali theodicy best of all possible worlds", "humanities"),
    ("leibniz_theodicy", "Leibniz theodicy best possible worlds compossibility", "humanities"),
    ("islamic_kalam", "Islamic kalam Ashari Maturidi divine wisdom providence", "humanities"),
    ("sufism_metaphysics", "Ibn Arabi Rumi metaphysics Sufism cosmos", "humanities"),
    ("pomdp_belief", "POMDP partial observability belief state planning", "systems_ai"),
    ("pareto_moo", "multi-objective optimization Pareto frontier tradeoff", "systems_ai"),
    ("simulated_annealing", "simulated annealing global optimum local minimum", "systems_ai"),
    ("causal_dag", "causal DAG counterfactual intervention Judea Pearl", "systems_ai"),
]

# ---------------------------------------------------------------------------
# 4. arXiv Ön Baskı Sorguları (5 Teknik Alan)
# ---------------------------------------------------------------------------
ARXIV_QUERIES: List[Tuple[str, str]] = [
    ("pomdp", "all:POMDP+AND+all:belief"),
    ("pareto_moo", "all:Pareto+AND+all:multi-objective+AND+all:optimization"),
    ("simulated_annealing", "all:%22simulated+annealing%22+AND+all:%22global+optimum%22"),
    ("causal_counterfactual", "all:counterfactual+AND+all:causal+AND+all:DAG"),
    ("active_inference", "all:%22active+inference%22+AND+all:Bayesian"),
]

# ---------------------------------------------------------------------------
# 5. Open Library Temel Kitap Sorguları (14 Eser)
# ---------------------------------------------------------------------------
OPENLIBRARY_QUERIES: List[Tuple[str, str]] = [
    ("ihya_ghazali", "Ihya Ulum al-Din Ghazali"),
    ("ormsby_theodicy", "Theodicy in Islamic Thought Ormsby"),
    ("leibniz_theodicee", "Essais de Theodicee Leibniz"),
    ("boethius_consolation", "Consolation of Philosophy Boethius"),
    ("marcus_meditations", "Meditations Marcus Aurelius"),
    ("spinoza_ethics", "Ethics Baruch Spinoza"),
    ("rumi_masnavi", "Masnavi Rumi"),
    ("ibn_arabi_fusus", "Fusus al-Hikam Ibn Arabi"),
    ("voltaire_candide", "Candide Voltaire"),
    ("pearl_causality", "Causality Judea Pearl"),
    ("meadows_systems", "Thinking in Systems Donella Meadows"),
    ("bellman_dp", "Dynamic Programming Richard Bellman"),
    ("ghazali_deliverance", "Al-Munqidh min al-Dalal Ghazali"),
    ("sirhindi_maktubat", "Maktubat Ahmad Sirhindi"),
]


# ---------------------------------------------------------------------------
# Yardımcı Ağ ve Dosya Fonksiyonları
# ---------------------------------------------------------------------------
def http_get_bytes(url: str, timeout: int = 20, retries: int = 3, delay: float = 0.35) -> bytes:
    """Nazik hız sınırlamalı ve üstel geri çekilmeli HTTP GET isteği."""
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            if delay > 0:
                time.sleep(delay)
            return data
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code == 404:
                raise
            wait = min(8.0, (1.5 ** attempt) * 0.8)
            time.sleep(wait)
        except Exception as exc:
            last_err = exc
            wait = min(8.0, (1.5 ** attempt) * 0.8)
            time.sleep(wait)
    raise RuntimeError(f"GET başarısız ({url}): {last_err}")


def http_get_json(url: str, timeout: int = 20, retries: int = 3, delay: float = 0.3) -> Dict[str, Any]:
    raw = http_get_bytes(url, timeout=timeout, retries=retries, delay=delay)
    return json.loads(raw.decode("utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_csv(path: Path, rows: Sequence[Dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def parse_wikidata_year(entity: Dict[str, Any], prop: str) -> Optional[int]:
    """Wikidata P569/P570 tarih iddiasından tam sayı yılı çıkarır (MÖ negatif)."""
    claims = entity.get("claims", {}).get(prop, [])
    for claim in claims:
        snak = claim.get("mainsnak", {})
        datavalue = snak.get("datavalue", {})
        val = datavalue.get("value", {})
        if isinstance(val, dict) and "time" in val:
            t_str = val["time"]
            m = re.match(r"^([+-])(\d{1,5})-", t_str)
            if m:
                sign = -1 if m.group(1) == "-" else 1
                year = int(m.group(2))
                return sign * year
    return None


def deduplicate_records(records: Sequence[Dict[str, Any]], key_field: str) -> List[Dict[str, Any]]:
    """Verilen anahtar alana göre kayıtları büyük/küçük harf duyarsız tekilleştirir."""
    seen: set[str] = set()
    out: List[Dict[str, Any]] = []
    for rec in records:
        raw_key = str(rec.get(key_field, "")).strip().lower()
        if not raw_key or raw_key in seen:
            continue
        seen.add(raw_key)
        out.append(rec)
    return out


# ---------------------------------------------------------------------------
# Saf Ayrıştırıcı Fonksiyonlar (Birim Testlere Uygun)
# ---------------------------------------------------------------------------
def parse_crossref_item(item: Dict[str, Any], topic: str, domain: str) -> Optional[Dict[str, Any]]:
    doi = str(item.get("DOI", "")).strip().lower()
    titles = item.get("title") or []
    title = clean_whitespace(titles[0]) if titles else ""
    if not doi or not title:
        return None

    authors_raw = item.get("author") or []
    authors_list = []
    for a in authors_raw[:8]:
        given = clean_whitespace(a.get("given", ""))
        family = clean_whitespace(a.get("family", ""))
        full = f"{given} {family}".strip() or clean_whitespace(a.get("name", ""))
        if full:
            authors_list.append(full)

    issued_parts = (item.get("issued") or {}).get("date-parts") or []
    year: Optional[int] = None
    if issued_parts and isinstance(issued_parts[0], list) and issued_parts[0]:
        try:
            year = int(issued_parts[0][0])
        except (TypeError, ValueError):
            year = None

    venue_list = item.get("container-title") or []
    venue = clean_whitespace(venue_list[0]) if venue_list else clean_whitespace(item.get("publisher", ""))

    return {
        "doi": doi,
        "title": title,
        "authors": "; ".join(authors_list),
        "year": year if year is not None else "",
        "venue": venue,
        "publisher": clean_whitespace(item.get("publisher", "")),
        "type": clean_whitespace(item.get("type", "")),
        "citation_count": int(item.get("is-referenced-by-count") or 0),
        "topic": topic,
        "domain": domain,
        "url": item.get("URL") or f"https://doi.org/{doi}",
    }


def parse_arxiv_xml(xml_bytes: bytes, topic: str) -> List[Dict[str, Any]]:
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(xml_bytes)
    papers: List[Dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        id_el = entry.find("atom:id", ns)
        title_el = entry.find("atom:title", ns)
        if id_el is None or title_el is None:
            continue
        abs_url = clean_whitespace(id_el.text or "")
        arxiv_id = abs_url.rsplit("/", 1)[-1]
        arxiv_id = re.sub(r"v\d+$", "", arxiv_id)
        if not arxiv_id:
            continue

        title = clean_whitespace(title_el.text or "")
        summary_el = entry.find("atom:summary", ns)
        summary = clean_whitespace(summary_el.text or "") if summary_el is not None else ""
        if len(summary) > 650:
            summary = summary[:647].rstrip() + "..."

        published_el = entry.find("atom:published", ns)
        published_date = clean_whitespace(published_el.text or "")[:10] if published_el is not None else ""
        year = published_date[:4] if len(published_date) >= 4 else ""

        authors = [
            clean_whitespace(a.findtext("atom:name", default="", namespaces=ns))
            for a in entry.findall("atom:author", ns)[:8]
        ]
        authors = [a for a in authors if a]

        prim_el = entry.find("arxiv:primary_category", ns)
        primary_category = prim_el.attrib.get("term", "") if prim_el is not None else ""
        categories = [c.attrib.get("term", "") for c in entry.findall("atom:category", ns) if c.attrib.get("term")]

        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"
        for link in entry.findall("atom:link", ns):
            if link.attrib.get("title") == "pdf" and link.attrib.get("href"):
                pdf_url = link.attrib["href"]
                break

        papers.append(
            {
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": "; ".join(authors),
                "published_date": published_date,
                "year": year,
                "primary_category": primary_category,
                "categories": "; ".join(categories[:6]),
                "summary": summary,
                "abs_url": f"https://arxiv.org/abs/{arxiv_id}",
                "pdf_url": pdf_url,
                "topic": topic,
            }
        )
    return papers


# ---------------------------------------------------------------------------
# Toplayıcı 1: AlQuran Cloud (Kur'an Tematik Korpusu)
# ---------------------------------------------------------------------------
def fetch_quran_corpus(out_dir: Path, timeout: int = 20) -> List[Dict[str, Any]]:
    print("[1/5] Kur'an tematik ayet korpusu çekiliyor (AlQuran Cloud API)...")
    records: List[Dict[str, Any]] = []
    for ref, theme, analogy in QURAN_VERSES:
        url = f"https://api.alquran.cloud/v1/ayah/{ref}/editions/quran-uthmani,tr.diyanet,en.sahih"
        try:
            payload = http_get_json(url, timeout=timeout, delay=0.18)
            editions = payload.get("data") or []
            if len(editions) < 3:
                print(f"  ! Eksik baskı: {ref}")
                continue
            ar_ed, tr_ed, en_ed = editions[0], editions[1], editions[2]
            surah = ar_ed.get("surah") or {}
            records.append(
                {
                    "ref": ref,
                    "surah_number": surah.get("number", ""),
                    "ayah_number": ar_ed.get("numberInSurah", ""),
                    "surah_name_ar": surah.get("name", ""),
                    "surah_name_en": surah.get("englishName", ""),
                    "surah_translation_en": surah.get("englishNameTranslation", ""),
                    "revelation_type": surah.get("revelationType", ""),
                    "juz": ar_ed.get("juz", ""),
                    "theme": theme,
                    "systems_analogy": analogy,
                    "arabic": clean_whitespace(ar_ed.get("text", "")),
                    "turkish_diyanet": clean_whitespace(tr_ed.get("text", "")),
                    "english_sahih": clean_whitespace(en_ed.get("text", "")),
                    "source": "api.alquran.cloud",
                }
            )
        except Exception as exc:
            print(f"  ! Ayet hatası ({ref}): {exc}")

    write_json(
        out_dir / "raw" / "quran_verses.json",
        {
            "source": "https://api.alquran.cloud/v1/ayah/{ref}/editions/quran-uthmani,tr.diyanet,en.sahih",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "count": len(records),
            "records": records,
        },
    )
    fields = [
        "ref", "surah_number", "ayah_number", "surah_name_en", "surah_name_ar",
        "revelation_type", "juz", "theme", "systems_analogy",
        "arabic", "turkish_diyanet", "english_sahih",
    ]
    write_csv(out_dir / "processed" / "quran_verses.csv", records, fields)
    print(f"  -> {len(records)} ayet kaydedildi.")
    return records


# ---------------------------------------------------------------------------
# Toplayıcı 2: Wikipedia REST + Wikidata (İki Dilli Düşünür Korpusu)
# ---------------------------------------------------------------------------
def _fetch_wiki_summary(lang: str, title: str, timeout: int) -> Optional[Dict[str, Any]]:
    encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    try:
        return http_get_json(url, timeout=timeout, retries=2, delay=0.15)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            return None
    except Exception:
        return None

    # 404 durumunda Wikipedia arama API'si ile başlığı bul
    q = urllib.parse.quote(title)
    search_url = f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&srlimit=1"
    try:
        sdata = http_get_json(search_url, timeout=timeout, retries=2, delay=0.15)
        hits = sdata.get("query", {}).get("search", [])
        if hits:
            best = hits[0]["title"]
            encoded_best = urllib.parse.quote(best.replace(" ", "_"), safe="")
            return http_get_json(
                f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{encoded_best}",
                timeout=timeout,
                retries=2,
                delay=0.15,
            )
    except Exception:
        return None
    return None


def fetch_thinkers_corpus(out_dir: Path, timeout: int = 20) -> List[Dict[str, Any]]:
    print("[2/5] Düşünür korpusu çekiliyor (Wikipedia REST + Wikidata API)...")
    records: List[Dict[str, Any]] = []
    qids_to_fetch: List[str] = []

    for spec in THINKERS_SPEC:
        en_sum = _fetch_wiki_summary("en", spec["en_title"], timeout=timeout) or {}
        tr_sum = _fetch_wiki_summary("tr", spec["tr_title"], timeout=timeout) or {}
        qid = en_sum.get("wikibase_item") or tr_sum.get("wikibase_item") or ""
        if qid:
            qids_to_fetch.append(qid)

        en_url = (en_sum.get("content_urls") or {}).get("desktop", {}).get("page", "")
        tr_url = (tr_sum.get("content_urls") or {}).get("desktop", {}).get("page", "")
        en_extract = clean_whitespace(en_sum.get("extract", ""))
        tr_extract = clean_whitespace(tr_sum.get("extract", ""))
        if len(en_extract) > 520:
            en_extract = en_extract[:517].rstrip() + "..."
        if len(tr_extract) > 520:
            tr_extract = tr_extract[:517].rstrip() + "..."

        records.append(
            {
                "slug": spec["slug"],
                "name": spec["name"],
                "tradition": spec["tradition"],
                "role_in_repo": spec["role"],
                "wikidata_id": qid,
                "label_en": "",
                "label_tr": "",
                "label_ar": "",
                "description_en": clean_whitespace(en_sum.get("description", "")),
                "description_tr": clean_whitespace(tr_sum.get("description", "")),
                "birth_year": "",
                "death_year": "",
                "sitelinks_count": 0,
                "wikipedia_en_title": en_sum.get("title", ""),
                "wikipedia_tr_title": tr_sum.get("title", ""),
                "wikipedia_en_url": en_url,
                "wikipedia_tr_url": tr_url,
                "summary_en": en_extract,
                "summary_tr": tr_extract,
            }
        )

    # Wikidata toplu sorgusu (10'arlı gruplar, sadeleştirilmiş)
    unique_qids = list(dict.fromkeys([q for q in qids_to_fetch if q]))
    wd_map: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(unique_qids), 10):
        batch = unique_qids[i : i + 10]
        ids_param = "|".join(batch)
        wd_url = (
            "https://www.wikidata.org/w/api.php?action=wbgetentities"
            f"&ids={ids_param}&format=json&props=labels|descriptions|claims|sitelinks&languages=en|tr|ar"
        )
        try:
            wd_data = http_get_json(wd_url, timeout=timeout, delay=0.3)
            entities = wd_data.get("entities", {})
            for qid, ent in entities.items():
                labels = ent.get("labels", {})
                descs = ent.get("descriptions", {})
                wd_map[qid] = {
                    "label_en": (labels.get("en") or {}).get("value", ""),
                    "label_tr": (labels.get("tr") or {}).get("value", ""),
                    "label_ar": (labels.get("ar") or {}).get("value", ""),
                    "description_en": (descs.get("en") or {}).get("value", ""),
                    "description_tr": (descs.get("tr") or {}).get("value", ""),
                    "birth_year": parse_wikidata_year(ent, "P569"),
                    "death_year": parse_wikidata_year(ent, "P570"),
                    "sitelinks_count": len(ent.get("sitelinks", {})),
                }
        except Exception as exc:
            print(f"  ! Wikidata grup hatası ({batch}): {exc}")

    for rec in records:
        info = wd_map.get(rec["wikidata_id"])
        if info:
            rec["label_en"] = info["label_en"]
            rec["label_tr"] = info["label_tr"]
            rec["label_ar"] = info["label_ar"]
            if not rec["description_en"]:
                rec["description_en"] = info["description_en"]
            if not rec["description_tr"]:
                rec["description_tr"] = info["description_tr"]
            rec["birth_year"] = info["birth_year"] if info["birth_year"] is not None else ""
            rec["death_year"] = info["death_year"] if info["death_year"] is not None else ""
            rec["sitelinks_count"] = info["sitelinks_count"]

    write_json(
        out_dir / "raw" / "thinkers_wikidata.json",
        {
            "sources": ["wikipedia.org REST API v1", "wikidata.org wbgetentities API"],
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "count": len(records),
            "records": records,
        },
    )
    fields = [
        "slug", "name", "tradition", "role_in_repo", "wikidata_id",
        "label_tr", "label_en", "label_ar", "birth_year", "death_year",
        "sitelinks_count", "description_tr", "description_en",
        "wikipedia_tr_url", "wikipedia_en_url", "summary_tr", "summary_en",
    ]
    write_csv(out_dir / "processed" / "thinkers_corpus.csv", records, fields)
    print(f"  -> {len(records)} düşünür kaydedildi (Wikidata eşleşen: {sum(bool(r['wikidata_id']) for r in records)}).")
    return records


# ---------------------------------------------------------------------------
# Toplayıcı 3: Crossref REST API (Akademik Literatür Korpusu)
# ---------------------------------------------------------------------------
def fetch_crossref_corpus(out_dir: Path, rows_per_query: int = 45, timeout: int = 25) -> List[Dict[str, Any]]:
    print("[3/5] Akademik literatür korpusu çekiliyor (Crossref REST API)...")
    all_records: List[Dict[str, Any]] = []
    select = "DOI,title,author,issued,publisher,container-title,is-referenced-by-count,type,URL,subject"
    for topic, query, domain in CROSSREF_QUERIES:
        q_enc = urllib.parse.quote_plus(query)
        url = f"https://api.crossref.org/works?query={q_enc}&rows={rows_per_query}&select={select}"
        try:
            data = http_get_json(url, timeout=timeout, delay=0.35)
            items = data.get("message", {}).get("items", [])
            parsed_count = 0
            for item in items:
                rec = parse_crossref_item(item, topic=topic, domain=domain)
                if rec:
                    all_records.append(rec)
                    parsed_count += 1
            print(f"  - {topic}: {parsed_count} kayıt alındı")
        except Exception as exc:
            print(f"  ! Crossref hatası ({topic}): {exc}")

    unique_records = deduplicate_records(all_records, "doi")
    unique_records.sort(key=lambda r: (-int(r.get("citation_count") or 0), str(r.get("title", ""))))

    write_json(
        out_dir / "raw" / "scholarly_crossref.json",
        {
            "source": "https://api.crossref.org/works",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "queries": [t for t, _, _ in CROSSREF_QUERIES],
            "count": len(unique_records),
            "records": unique_records,
        },
    )
    fields = [
        "doi", "title", "authors", "year", "venue", "publisher",
        "type", "citation_count", "topic", "domain", "url",
    ]
    write_csv(out_dir / "processed" / "scholarly_works.csv", unique_records, fields)
    print(f"  -> Toplam tekil Crossref eseri: {len(unique_records)}")
    return unique_records


# ---------------------------------------------------------------------------
# Toplayıcı 4: arXiv Atom API (Açık Erişimli Sistem / AI Ön Baskıları)
# ---------------------------------------------------------------------------
def fetch_arxiv_corpus(out_dir: Path, max_per_query: int = 30, timeout: int = 25) -> List[Dict[str, Any]]:
    print("[4/5] arXiv açık erişim makaleleri çekiliyor (arXiv Atom API)...")
    all_records: List[Dict[str, Any]] = []
    for topic, search_expr in ARXIV_QUERIES:
        url = (
            f"https://export.arxiv.org/api/query?search_query={search_expr}"
            f"&start=0&max_results={max_per_query}&sortBy=relevance&sortOrder=descending"
        )
        try:
            xml_bytes = http_get_bytes(url, timeout=timeout, delay=0.5)
            parsed = parse_arxiv_xml(xml_bytes, topic=topic)
            all_records.extend(parsed)
            print(f"  - {topic}: {len(parsed)} makale alındı")
        except Exception as exc:
            print(f"  ! arXiv hatası ({topic}): {exc}")

    unique_records = deduplicate_records(all_records, "arxiv_id")
    unique_records.sort(key=lambda r: str(r.get("published_date", "")), reverse=True)

    write_json(
        out_dir / "raw" / "arxiv_papers.json",
        {
            "source": "https://export.arxiv.org/api/query",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "queries": [t for t, _ in ARXIV_QUERIES],
            "count": len(unique_records),
            "records": unique_records,
        },
    )
    fields = [
        "arxiv_id", "title", "authors", "published_date", "year",
        "primary_category", "categories", "topic", "abs_url", "pdf_url", "summary",
    ]
    write_csv(out_dir / "processed" / "arxiv_papers.csv", unique_records, fields)
    print(f"  -> Toplam tekil arXiv makalesi: {len(unique_records)}")
    return unique_records


# ---------------------------------------------------------------------------
# Toplayıcı 5: Open Library Search API (Temel Klasik ve Modern Kitaplar)
# ---------------------------------------------------------------------------
def fetch_openlibrary_corpus(out_dir: Path, limit_per_query: int = 5, timeout: int = 20) -> List[Dict[str, Any]]:
    print("[5/5] Temel kitap kayıtları çekiliyor (Open Library Search API)...")
    all_records: List[Dict[str, Any]] = []
    for topic, query in OPENLIBRARY_QUERIES:
        q_enc = urllib.parse.quote_plus(query)
        url = (
            f"https://openlibrary.org/search.json?q={q_enc}&limit={limit_per_query}"
            "&fields=key,title,author_name,first_publish_year,edition_count,language,subject"
        )
        try:
            data = http_get_json(url, timeout=timeout, delay=0.25)
            docs = data.get("docs", [])
            for doc in docs:
                ol_key = str(doc.get("key", "")).strip()
                title = clean_whitespace(doc.get("title", ""))
                if not ol_key or not title:
                    continue
                authors = "; ".join((doc.get("author_name") or [])[:5])
                langs = "; ".join((doc.get("language") or [])[:6])
                subjects = "; ".join((doc.get("subject") or [])[:6])
                all_records.append(
                    {
                        "ol_key": ol_key,
                        "title": title,
                        "authors": authors,
                        "first_publish_year": doc.get("first_publish_year") or "",
                        "edition_count": int(doc.get("edition_count") or 0),
                        "languages": langs,
                        "subjects": subjects,
                        "query_topic": topic,
                        "url": f"https://openlibrary.org{ol_key}",
                    }
                )
        except Exception as exc:
            print(f"  ! Open Library hatası ({topic}): {exc}")

    unique_records = deduplicate_records(all_records, "ol_key")
    unique_records.sort(key=lambda r: (-int(r.get("edition_count") or 0), str(r.get("title", ""))))

    write_json(
        out_dir / "raw" / "openlibrary_books.json",
        {
            "source": "https://openlibrary.org/search.json",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "count": len(unique_records),
            "records": unique_records,
        },
    )
    fields = [
        "ol_key", "title", "authors", "first_publish_year", "edition_count",
        "languages", "subjects", "query_topic", "url",
    ]
    write_csv(out_dir / "processed" / "classic_books.csv", unique_records, fields)
    print(f"  -> Toplam tekil kitap kaydı: {len(unique_records)}")
    return unique_records


# ---------------------------------------------------------------------------
# Manifest Üreticisi (SHA-256 + Kayıt Sayısı + Şema)
# ---------------------------------------------------------------------------
def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _inspect_file(path: Path) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "path": path.relative_to(REPO_ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": _sha256_file(path),
    }
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            columns = list(reader.fieldnames or [])
            count = sum(1 for _ in reader)
        info["format"] = "csv"
        info["record_count"] = count
        info["columns"] = columns
    elif path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8") as f:
            obj = json.load(f)
        info["format"] = "json"
        if isinstance(obj, dict):
            if "records" in obj and isinstance(obj["records"], list):
                info["record_count"] = len(obj["records"])
            elif "milestones" in obj and isinstance(obj["milestones"], list):
                info["record_count"] = len(obj["milestones"])
            elif "nodes" in obj and isinstance(obj["nodes"], list):
                info["record_count"] = len(obj["nodes"])
                info["edge_count"] = len(obj.get("edges", []))
            else:
                info["record_count"] = len(obj)
            info["keys"] = list(obj.keys())
        elif isinstance(obj, list):
            info["record_count"] = len(obj)
    return info


def write_manifest(data_dir: Path) -> Dict[str, Any]:
    files_info: List[Dict[str, Any]] = []
    for folder in ("raw", "processed", "curated", "simulations"):
        target = data_dir / folder
        if not target.exists():
            continue
        for p in sorted(target.iterdir()):
            if p.is_file() and p.suffix.lower() in {".csv", ".json"}:
                files_info.append(_inspect_file(p))

    summary_counts: Dict[str, int] = {}
    total_processed_rows = 0
    for item in files_info:
        rel = item["path"]
        cnt = int(item.get("record_count", 0))
        if rel.startswith("data/processed/") and item["format"] == "csv":
            summary_counts[Path(rel).stem] = cnt
            total_processed_rows += cnt
        elif rel.startswith("data/curated/") and item["format"] == "csv":
            summary_counts[Path(rel).stem] = cnt
        elif rel.startswith("data/simulations/") and item["format"] == "csv":
            summary_counts[Path(rel).stem] = cnt

    manifest = {
        "project": "leyse-fil-imkan",
        "version": "2.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_files": len(files_info),
        "total_bytes": sum(i["bytes"] for i in files_info),
        "total_processed_rows": total_processed_rows,
        "summary_counts": summary_counts,
        "files": files_info,
    }
    write_json(data_dir / "manifest.json", manifest)
    print(f"Manifest güncellendi: {data_dir / 'manifest.json'} ({len(files_info)} dosya, {manifest['total_bytes'] / 1024:.1f} KB)")
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Leyse fi'l-İmkân çok kaynaklı veri toplama hattı.")
    parser.add_argument("--all", action="store_true", help="Tüm 5 API kaynağını sırayla çek")
    parser.add_argument(
        "--sources",
        nargs="+",
        choices=["quran", "thinkers", "crossref", "arxiv", "openlibrary"],
        default=None,
        help="Belirli kaynakları çek",
    )
    parser.add_argument("--out", type=str, default=str(REPO_ROOT / "data"), help="Çıktı klasörü (varsayılan: data)")
    parser.add_argument("--timeout", type=int, default=25, help="HTTP zaman aşımı (sn)")
    parser.add_argument("--manifest-only", action="store_true", help="Ağ isteği yapmadan yalnızca manifest.json üret")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.manifest_only:
        write_manifest(out_dir)
        return

    selected = args.sources
    if args.all or not selected:
        selected = ["quran", "thinkers", "crossref", "arxiv", "openlibrary"]

    t0 = time.time()
    if "quran" in selected:
        fetch_quran_corpus(out_dir, timeout=args.timeout)
    if "thinkers" in selected:
        fetch_thinkers_corpus(out_dir, timeout=args.timeout)
    if "crossref" in selected:
        fetch_crossref_corpus(out_dir, timeout=args.timeout)
    if "arxiv" in selected:
        fetch_arxiv_corpus(out_dir, timeout=args.timeout)
    if "openlibrary" in selected:
        fetch_openlibrary_corpus(out_dir, timeout=args.timeout)

    write_manifest(out_dir)
    print(f"Tamamlandı ({time.time() - t0:.1f} sn).")


if __name__ == "__main__":
    main()
