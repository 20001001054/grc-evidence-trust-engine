"""Central paths, limits and version identifiers.

Version strings are recorded on stored records so evaluation runs are
reproducible (roadmap NFR: reproducibility).
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = Path(os.environ.get("TRUST_ENGINE_DATA_DIR", PROJECT_ROOT / "data"))

DB_PATH = DATA_DIR / "trust_engine.db"
EVIDENCE_STORE = DATA_DIR / "evidence_store"

CONTROLS_FILE = CONFIG_DIR / "controls.yaml"
TAXONOMY_FILE = CONFIG_DIR / "issue_taxonomy.yaml"
FIELDS_FILE = CONFIG_DIR / "evidence_fields.yaml"
REPORTS_DIR = PROJECT_ROOT / "reports"
DATASET_DIR = PROJECT_ROOT / "dataset"

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".csv", ".txt"}

EXTRACTOR_VERSION = "extract-0.1.0"
RULE_VERSION = "rules-1.1.0"
MODEL_VERSION = "tfidf-relevance-1.1.0"  # local TF-IDF; no external AI service
