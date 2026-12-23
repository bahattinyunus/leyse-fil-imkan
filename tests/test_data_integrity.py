"""Veri bütünlüğü, şema, manifest ve ayrıştırıcı testleri (tamamen çevrimdışı)."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import data_pipeline  # noqa: E402


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class TestPipelineHelpers(unittest.TestCase):
    def test_deduplicate_case_insensitive(self) -> None:
        rows = [
            {"doi": "10.1000/ABC", "title": "First"},
            {"doi": "10.1000/abc", "title": "Duplicate"},
            {"doi": "10.1000/xyz", "title": "Second"},
        ]
        out = data_pipeline.deduplicate_records(rows, "doi")
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["title"], "First")

    def test_parse_crossref_item(self) -> None:
        sample = {
            "DOI": "10.1234/Test.2024",
            "title": ["Theodicy and  System Design"],
            "author": [{"given": "Ali", "family": "Veli"}],
            "issued": {"date-parts": [[2024, 5, 1]]},
            "container-title": ["Journal of Philosophy"],
            "publisher": "Academic Press",
            "type": "journal-article",
            "is-referenced-by-count": 42,
        }
        rec = data_pipeline.parse_crossref_item(sample, topic="kalam", domain="humanities")
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertEqual(rec["doi"], "10.1234/test.2024")
        self.assertEqual(rec["title"], "Theodicy and System Design")
        self.assertEqual(rec["year"], 2024)
        self.assertEqual(rec["citation_count"], 42)

    def test_parse_arxiv_xml(self) -> None:
        xml = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
          <entry>
            <id>http://arxiv.org/abs/2501.01234v2</id>
            <title>POMDP Planning\n Under Belief</title>
            <summary>Sample abstract text.</summary>
            <published>2025-01-15T12:00:00Z</published>
            <author><name>Ada Lovelace</name></author>
            <arxiv:primary_category term="cs.AI" />
            <category term="cs.AI" />
            <link title="pdf" href="https://arxiv.org/pdf/2501.01234v2" />
          </entry>
        </feed>"""
        parsed = data_pipeline.parse_arxiv_xml(xml, topic="pomdp")
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["arxiv_id"], "2501.01234")
        self.assertEqual(parsed[0]["year"], "2025")
        self.assertEqual(parsed[0]["primary_category"], "cs.AI")


class TestRepositoryDataIntegrity(unittest.TestCase):
    def test_manifest_hashes_match_files(self) -> None:
        manifest_path = REPO_ROOT / "data" / "manifest.json"
        self.assertTrue(manifest_path.exists(), "data/manifest.json eksik")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(manifest["total_files"], 10)
        for item in manifest["files"]:
            fp = REPO_ROOT / item["path"]
            self.assertTrue(fp.exists(), f"Manifest dosyası bulunamadı: {item['path']}")
            self.assertEqual(_sha256(fp), item["sha256"], f"SHA-256 uyuşmazlığı: {item['path']}")
            self.assertGreater(item["record_count"], 0, f"Boş veri dosyası: {item['path']}")

    def test_curated_timeline_and_knowledge_graph(self) -> None:
        tl = _read_csv(REPO_ROOT / "data" / "curated" / "kalam_debate_timeline.csv")
        self.assertGreaterEqual(len(tl), 20)

        kg_path = REPO_ROOT / "data" / "curated" / "concept_knowledge_graph.json"
        kg = json.loads(kg_path.read_text(encoding="utf-8"))
        node_ids = {n["id"] for n in kg["nodes"]}
        self.assertGreaterEqual(len(node_ids), 35)
        self.assertGreaterEqual(len(kg["edges"]), 50)
        for ed in kg["edges"]:
            self.assertIn(ed["source"], node_ids)
            self.assertIn(ed["target"], node_ids)

    def test_processed_external_corpora(self) -> None:
        quran = _read_csv(REPO_ROOT / "data" / "processed" / "quran_verses.csv")
        self.assertGreaterEqual(len(quran), 25)
        for r in quran:
            self.assertTrue(r["arabic"].strip())
            self.assertTrue(r["turkish_diyanet"].strip())
            self.assertTrue(r["english_sahih"].strip())

        thinkers = _read_csv(REPO_ROOT / "data" / "processed" / "thinkers_corpus.csv")
        self.assertGreaterEqual(len(thinkers), 25)
        self.assertGreaterEqual(sum(bool(r["wikidata_id"]) for r in thinkers), 20)

        scholarly = _read_csv(REPO_ROOT / "data" / "processed" / "scholarly_works.csv")
        self.assertGreaterEqual(len(scholarly), 150)
        dois = [r["doi"].lower() for r in scholarly]
        self.assertEqual(len(dois), len(set(dois)), "Tekrarlanan DOI tespit edildi")

        arxiv = _read_csv(REPO_ROOT / "data" / "processed" / "arxiv_papers.csv")
        self.assertGreaterEqual(len(arxiv), 80)

        books = _read_csv(REPO_ROOT / "data" / "processed" / "classic_books.csv")
        self.assertGreaterEqual(len(books), 40)

    def test_simulation_csv_outputs_and_web_bundle(self) -> None:
        expected_csvs = [
            "sa_parameter_sweep.csv",
            "pomdp_sensitivity_grid.csv",
            "pareto_worlds_dataset.csv",
            "causal_dag_counterfactuals.csv",
            "stochastic_control_metrics.csv",
            "multi_agent_grid_metrics.csv",
        ]
        for fname in expected_csvs:
            fp = REPO_ROOT / "data" / "simulations" / fname
            self.assertTrue(fp.exists(), f"Eksik simülasyon CSV: {fname}")
            self.assertGreater(len(_read_csv(fp)), 10)

        self.assertTrue((REPO_ROOT / "web" / "index.html").exists())
        bundle = REPO_ROOT / "web" / "data_bundle.js"
        self.assertTrue(bundle.exists())
        self.assertGreater(bundle.stat().st_size, 50_000)


if __name__ == "__main__":
    unittest.main()
