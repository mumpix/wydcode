#!/usr/bin/env python3
"""Dependency-free blind model evaluation campaign API.

The API never executes submitted code. A separate authenticated worker leases
immutable patch cells and evaluates them in the official containerized harness.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath
import random
import re
import secrets
import sqlite3
import time
from typing import Any, Iterator
from urllib.parse import urlparse
import uuid


SCHEMA_VERSION = 1
MAX_BODY = 256 * 1024
MAX_PATCH = 128 * 1024
MAX_PATCH_FILES = 24
MAX_REPORT = 64 * 1024
LEASE_SECONDS = 2 * 60 * 60
CLOUD_BENCHMARK_FACT = (
    "SWE-bench repositories are public; hosted benchmark calls send only public benchmark code "
    "and do not change Wydcode's local-only product default or permit silent cloud fallback."
)
TOKEN_BYTES = 32
JS_TS_REPOS = {
    "babel/babel",
    "vuejs/core",
    "facebook/docusaurus",
    "immutable-js/immutable-js",
    "mrdoob/three.js",
    "preactjs/preact",
    "axios/axios",
}


def now() -> int:
    return int(time.time())


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha256(value: bytes | str) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def token_hash(value: str) -> str:
    return sha256(value)


def bearer(headers: Any) -> str:
    value = str(headers.get("authorization") or "")
    return value[7:].strip() if value.lower().startswith("bearer ") else ""


def safe_text(value: Any, field: str, maximum: int = 160) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise APIError(400, "invalid_field", f"{field} must be 1..{maximum} characters")
    if any(ord(char) < 32 for char in value):
        raise APIError(400, "invalid_field", f"{field} contains control characters")
    return value.strip()


def patch_paths(patch: str) -> list[str]:
    if not isinstance(patch, str) or not patch.strip() or len(patch.encode()) > MAX_PATCH:
        raise APIError(400, "invalid_patch", f"patch must be 1..{MAX_PATCH} bytes")
    if "GIT binary patch" in patch or "Binary files " in patch:
        raise APIError(400, "invalid_patch", "binary patches are not accepted")
    paths = re.findall(r"^diff --git a/(.+?) b/(.+?)$", patch, flags=re.MULTILINE)
    if not paths or len(paths) > MAX_PATCH_FILES:
        raise APIError(400, "invalid_patch", f"patch must modify 1..{MAX_PATCH_FILES} files")
    normalized: list[str] = []
    for left, right in paths:
        if left != right:
            raise APIError(400, "invalid_patch", "renames are not accepted in this campaign")
        path = PurePosixPath(left)
        if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] == ".git":
            raise APIError(400, "invalid_patch", "patch path escapes the repository")
        normalized.append(str(path))
    return sorted(set(normalized))


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS campaigns (
  id TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  task_count INTEGER NOT NULL,
  model_slots INTEGER NOT NULL,
  selection_seed BLOB NOT NULL,
  selection_commitment TEXT NOT NULL,
  invite_hash TEXT NOT NULL,
  reviewer_hash TEXT,
  seal_json TEXT,
  seal_sha256 TEXT,
  sealed_at INTEGER,
  catalog_sha256 TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS campaign_tasks (
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  position INTEGER NOT NULL,
  instance_id TEXT NOT NULL,
  repo TEXT NOT NULL,
  task_json TEXT NOT NULL,
  PRIMARY KEY (campaign_id, instance_id),
  UNIQUE (campaign_id, repo)
);
CREATE TABLE IF NOT EXISTS participants (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  display_name TEXT NOT NULL,
  model_id TEXT NOT NULL,
  provider TEXT NOT NULL,
  artifact_sha256 TEXT,
  token_hash TEXT NOT NULL UNIQUE,
  created_at INTEGER NOT NULL,
  UNIQUE (campaign_id, model_id)
);
CREATE TABLE IF NOT EXISTS cells (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  participant_id TEXT NOT NULL REFERENCES participants(id),
  instance_id TEXT NOT NULL,
  task_position INTEGER NOT NULL,
  status TEXT NOT NULL,
  patch TEXT,
  patch_sha256 TEXT,
  patch_paths_json TEXT,
  submission_meta_json TEXT,
  result_json TEXT,
  result_sha256 TEXT,
  lease_hash TEXT,
  leased_at INTEGER,
  lease_expires_at INTEGER,
  attempt INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  submitted_at INTEGER,
  completed_at INTEGER,
  UNIQUE (campaign_id, participant_id, instance_id)
);
CREATE INDEX IF NOT EXISTS cells_queue ON cells(status, submitted_at);
CREATE TABLE IF NOT EXISTS votes (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  reviewer TEXT NOT NULL,
  ballot_sha256 TEXT NOT NULL,
  votes_json TEXT NOT NULL,
  receipt_sha256 TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS predictors (
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  role TEXT NOT NULL,
  token_hash TEXT NOT NULL UNIQUE,
  prediction_json TEXT,
  prediction_sha256 TEXT,
  submitted_at INTEGER,
  PRIMARY KEY (campaign_id, role)
);
"""


class Store:
    def __init__(self, database: Path, catalog: Path, admin_token: str, worker_token: str):
        self.database = database
        self.catalog_path = catalog
        self.admin_hash = token_hash(admin_token)
        self.worker_hash = token_hash(worker_token)
        database.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            columns = {row[1] for row in connection.execute("PRAGMA table_info(cells)")}
            for name in ("leased_at", "lease_expires_at"):
                if name not in columns:
                    connection.execute(f"ALTER TABLE cells ADD COLUMN {name} INTEGER")
            campaign_columns = {row[1] for row in connection.execute("PRAGMA table_info(campaigns)")}
            if "reviewer_hash" not in campaign_columns:
                connection.execute("ALTER TABLE campaigns ADD COLUMN reviewer_hash TEXT")
            for name, kind in (("seal_json", "TEXT"), ("seal_sha256", "TEXT"), ("sealed_at", "INTEGER")):
                if name not in campaign_columns:
                    connection.execute(f"ALTER TABLE campaigns ADD COLUMN {name} {kind}")
        raw = catalog.read_bytes()
        self.catalog_sha256 = sha256(raw)
        payload = json.loads(raw)
        self.catalog = [row for row in payload.get("tasks", []) if row.get("repo") in JS_TS_REPOS]
        if len({row.get("repo") for row in self.catalog}) < 6:
            raise RuntimeError("catalog must contain at least six distinct JavaScript/TypeScript repositories")

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
        finally:
            connection.close()

    def require_admin(self, token: str) -> None:
        if not hmac.compare_digest(token_hash(token), self.admin_hash):
            raise APIError(401, "unauthorized", "admin bearer token required")

    def require_worker(self, token: str) -> None:
        if not hmac.compare_digest(token_hash(token), self.worker_hash):
            raise APIError(401, "unauthorized", "worker bearer token required")

    def participant(self, connection: sqlite3.Connection, token: str) -> sqlite3.Row:
        row = connection.execute("SELECT * FROM participants WHERE token_hash=?", (token_hash(token),)).fetchone()
        if row is None:
            raise APIError(401, "unauthorized", "participant bearer token required")
        return row

    def predictor(self, connection: sqlite3.Connection, token: str) -> sqlite3.Row:
        row = connection.execute("SELECT * FROM predictors WHERE token_hash=?", (token_hash(token),)).fetchone()
        if row is None:
            raise APIError(401, "unauthorized", "predictor bearer token required")
        return row

    def select_tasks(self, seed: bytes, count: int) -> list[dict[str, Any]]:
        rng = random.Random(int.from_bytes(hashlib.sha256(seed).digest(), "big"))
        by_repo: dict[str, list[dict[str, Any]]] = {}
        for row in self.catalog:
            by_repo.setdefault(str(row["repo"]), []).append(row)
        repos = sorted(by_repo)
        rng.shuffle(repos)
        selected = []
        for repo in repos[:count]:
            rows = sorted(by_repo[repo], key=lambda item: str(item["instance_id"]))
            selected.append(rows[rng.randrange(len(rows))])
        return selected

    def create_campaign(self, payload: dict[str, Any], token: str) -> dict[str, Any]:
        self.require_admin(token)
        task_count = int(payload.get("task_count", 6))
        model_slots = int(payload.get("model_slots", 3))
        if task_count != 6 or model_slots < 2 or model_slots > 8:
            raise APIError(400, "invalid_campaign", "task_count must be 6 and model_slots must be 2..8")
        seed = secrets.token_bytes(32)
        invite = secrets.token_urlsafe(24)
        reviewer_token = secrets.token_urlsafe(TOKEN_BYTES)
        campaign_id = "cmp_" + uuid.uuid4().hex
        selected = self.select_tasks(seed, task_count)
        selection = [row["instance_id"] for row in selected]
        commitment = sha256(canonical({"campaign_id": campaign_id, "instances": selection, "seed": seed.hex()}))
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "INSERT INTO campaigns (id,status,task_count,model_slots,selection_seed,selection_commitment,invite_hash,reviewer_hash,catalog_sha256,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (campaign_id, "registration", task_count, model_slots, seed, commitment,
                 token_hash(invite), token_hash(reviewer_token), self.catalog_sha256, now()),
            )
            for position, row in enumerate(selected, 1):
                public_task = {
                    "instance_id": row["instance_id"],
                    "repo": row["repo"],
                    "repo_url": f"https://github.com/{row['repo']}.git",
                    "base_commit": row["base_commit"],
                    "problem_statement": row["problem_statement"],
                    "source": "SWE-bench/SWE-bench_Multilingual",
                }
                connection.execute(
                    "INSERT INTO campaign_tasks VALUES (?,?,?,?,?)",
                    (campaign_id, position, row["instance_id"], row["repo"], canonical(public_task).decode()),
                )
            connection.commit()
        return {
            "campaign_id": campaign_id,
            "registration_code": invite,
            "reviewer_token": reviewer_token,
            "selection_commitment": commitment,
            "task_count": task_count,
            "distinct_repositories": task_count,
            "model_slots": model_slots,
            "catalog_sha256": self.catalog_sha256,
        }

    def issue_reviewer_token(self, campaign_id: str, token: str) -> dict[str, Any]:
        self.require_admin(token)
        reviewer_token = secrets.token_urlsafe(TOKEN_BYTES)
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            campaign = connection.execute("SELECT id FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            connection.execute("UPDATE campaigns SET reviewer_hash=? WHERE id=?", (token_hash(reviewer_token), campaign_id))
            connection.commit()
        return {"campaign_id": campaign_id, "reviewer_token": reviewer_token, "rotated": True}

    def issue_predictor_tokens(self, campaign_id: str, token: str) -> dict[str, Any]:
        self.require_admin(token)
        issued: dict[str, str] = {}
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            campaign = connection.execute("SELECT status FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            existing = connection.execute("SELECT count(*) FROM predictors WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
            if existing:
                raise APIError(409, "predictor_tokens_exist", "predictor tokens are single-issue credentials")
            for role in ("<operator>", "codex", "claude"):
                value = secrets.token_urlsafe(TOKEN_BYTES)
                connection.execute("INSERT INTO predictors (campaign_id,role,token_hash) VALUES (?,?,?)",
                                   (campaign_id, role, token_hash(value)))
                issued[role] = value
            connection.commit()
        return {"campaign_id": campaign_id, "predictor_tokens": issued, "tokens_returned_once": True}

    def predictor_slate(self, token: str) -> dict[str, Any]:
        with self.connect() as connection:
            predictor = self.predictor(connection, token)
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (predictor["campaign_id"],)).fetchone()
            if campaign["status"] != "awaiting_seal":
                raise APIError(409, "slate_not_ready", "model slate opens only after every slot registers")
            models = connection.execute(
                "SELECT display_name,model_id,provider,artifact_sha256 FROM participants WHERE campaign_id=? ORDER BY model_id",
                (predictor["campaign_id"],),
            ).fetchall()
        return {
            "campaign_id": predictor["campaign_id"],
            "predictor_role": predictor["role"],
            "task_identities_hidden": True,
            "other_predictions_inaccessible": True,
            "models": [dict(row) for row in models],
            "prediction_format": {"predictions": {"exact-model-id": "integer 0..6"}, "rationale": "string"},
        }

    def submit_prediction(self, payload: dict[str, Any], token: str) -> dict[str, Any]:
        predictions = payload.get("predictions")
        rationale = safe_text(payload.get("rationale"), "rationale", 2000)
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            predictor = self.predictor(connection, token)
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (predictor["campaign_id"],)).fetchone()
            if campaign["status"] != "awaiting_seal":
                raise APIError(409, "prediction_not_allowed", "prediction opens only for the complete hidden task slate")
            if predictor["submitted_at"] is not None:
                raise APIError(409, "prediction_locked", "prediction row is immutable")
            model_rows = connection.execute("SELECT model_id FROM participants WHERE campaign_id=?", (predictor["campaign_id"],)).fetchall()
            model_ids = {row["model_id"] for row in model_rows}
            if not isinstance(predictions, dict) or set(predictions) != model_ids:
                raise APIError(400, "invalid_prediction", "prediction row must cover every exact registered model_id")
            if any(type(score) is not int or score < 0 or score > campaign["task_count"] for score in predictions.values()):
                raise APIError(400, "invalid_prediction", "predicted resolved counts must be integers from 0 to 6")
            prediction = {"role": predictor["role"], "predictions": predictions, "rationale": rationale}
            prediction_sha = sha256(canonical(prediction))
            connection.execute(
                "UPDATE predictors SET prediction_json=?,prediction_sha256=?,submitted_at=? WHERE campaign_id=? AND role=?",
                (canonical(prediction).decode(), prediction_sha, now(), predictor["campaign_id"], predictor["role"]),
            )
            connection.commit()
        return {"campaign_id": predictor["campaign_id"], "role": predictor["role"],
                "prediction_sha256": prediction_sha, "immutable": True, "other_predictions_revealed": False}

    def prediction_bundle(self, campaign_id: str, token: str) -> dict[str, Any]:
        self.require_admin(token)
        with self.connect() as connection:
            campaign = connection.execute("SELECT id FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            rows = connection.execute("SELECT * FROM predictors WHERE campaign_id=? ORDER BY role", (campaign_id,)).fetchall()
            if len(rows) != 3 or any(row["prediction_json"] is None for row in rows):
                raise APIError(409, "predictions_incomplete", "all three independent prediction rows are required")
            bundle = {
                "schema_version": 1,
                "campaign_id": campaign_id,
                "rows": {row["role"]: json.loads(row["prediction_json"]) for row in rows},
                "receipts": {row["role"]: {"prediction_sha256": row["prediction_sha256"],
                                             "submitted_at": row["submitted_at"]} for row in rows},
            }
        bundle["prediction_bundle_sha256"] = sha256(canonical(bundle))
        return bundle

    def require_reviewer(self, campaign: sqlite3.Row, token: str) -> None:
        expected = str(campaign["reviewer_hash"] or "")
        if not expected or not hmac.compare_digest(token_hash(token), expected):
            raise APIError(401, "unauthorized", "reviewer bearer token required")

    def seal_campaign(self, campaign_id: str, payload: dict[str, Any], token: str) -> dict[str, Any]:
        self.require_admin(token)
        prereg_sha = str(payload.get("prereg_sha256") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", prereg_sha):
            raise APIError(400, "invalid_seal", "prereg_sha256 must be lowercase SHA-256")
        if payload.get("ranking_rule") != "official_resolved_count_desc_ties_remain_ties":
            raise APIError(400, "invalid_seal", "ranking rule must use official resolved count and preserve ties")
        if payload.get("product_floor_resolved") != 5 or payload.get("ballot_role") != "descriptive_only":
            raise APIError(400, "invalid_seal", "product floor must be 5/6 and ballot must be descriptive only")
        privacy = payload.get("cloud_privacy")
        if (not isinstance(privacy, dict) or privacy.get("cloud_code_transfer_disclosed") is not True
                or privacy.get("product_default") != "local_only_no_silent_fallback"
                or privacy.get("benchmark_fact") != CLOUD_BENCHMARK_FACT):
            raise APIError(400, "invalid_seal", "cloud benchmark privacy boundary is required")
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            if campaign["status"] != "awaiting_seal" or campaign["sealed_at"] is not None:
                raise APIError(409, "seal_not_allowed", "campaign must be fully registered and unsealed")
            participant_rows = connection.execute("SELECT model_id FROM participants WHERE campaign_id=?", (campaign_id,)).fetchall()
            model_ids = {row["model_id"] for row in participant_rows}
            if len(model_ids) != campaign["model_slots"]:
                raise APIError(409, "seal_not_allowed", "every model slot must register before sealing")
            predictor_rows = connection.execute("SELECT * FROM predictors WHERE campaign_id=? ORDER BY role", (campaign_id,)).fetchall()
            if len(predictor_rows) != 3 or any(row["prediction_json"] is None for row in predictor_rows):
                raise APIError(409, "seal_not_allowed", "three independently submitted prediction rows are required")
            bundle = {
                "schema_version": 1,
                "campaign_id": campaign_id,
                "rows": {row["role"]: json.loads(row["prediction_json"]) for row in predictor_rows},
                "receipts": {row["role"]: {"prediction_sha256": row["prediction_sha256"],
                                             "submitted_at": row["submitted_at"]} for row in predictor_rows},
            }
            bundle_sha = sha256(canonical(bundle))
            if payload.get("prediction_bundle_sha256") != bundle_sha:
                raise APIError(400, "invalid_seal", "prediction_bundle_sha256 does not match the three stored rows")
            touched = connection.execute(
                "SELECT count(*) FROM cells WHERE campaign_id=? AND (status!='pending' OR patch IS NOT NULL)",
                (campaign_id,),
            ).fetchone()[0]
            if touched:
                raise APIError(409, "seal_not_allowed", "campaign cells are not pristine")
            seal = {
                "schema_version": 1,
                "campaign_id": campaign_id,
                "prereg_sha256": prereg_sha,
                "ranking_rule": payload["ranking_rule"],
                "product_floor_resolved": 5,
                "ballot_role": "descriptive_only",
                "prediction_bundle": bundle,
                "prediction_bundle_sha256": bundle_sha,
                "cloud_privacy": privacy,
                "registered_model_ids": sorted(model_ids),
                "sealed_at": now(),
            }
            seal_sha = sha256(canonical(seal))
            connection.execute(
                "UPDATE campaigns SET status='running',seal_json=?,seal_sha256=?,sealed_at=? WHERE id=?",
                (canonical(seal).decode(), seal_sha, seal["sealed_at"], campaign_id),
            )
            connection.commit()
        return {"campaign_id": campaign_id, "status": "running", "seal_sha256": seal_sha, "prereg_sha256": prereg_sha}

    def campaign_public(self, campaign_id: str) -> dict[str, Any]:
        with self.connect() as connection:
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            registered = connection.execute("SELECT count(*) FROM participants WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
            completed = connection.execute("SELECT count(*) FROM cells WHERE campaign_id=? AND status='complete'", (campaign_id,)).fetchone()[0]
        return {
            "campaign_id": campaign_id,
            "status": campaign["status"],
            "task_count": campaign["task_count"],
            "distinct_repositories": campaign["task_count"],
            "model_slots": campaign["model_slots"],
            "registered_models": registered,
            "completed_cells": completed,
            "required_cells": campaign["task_count"] * campaign["model_slots"],
            "selection_commitment": campaign["selection_commitment"],
            "sealed": campaign["sealed_at"] is not None,
            "seal_sha256": campaign["seal_sha256"],
            "identities_hidden": True,
        }

    def register(self, campaign_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        invite = safe_text(payload.get("registration_code"), "registration_code", 128)
        display_name = safe_text(payload.get("display_name"), "display_name", 100)
        model_id = safe_text(payload.get("model_id"), "model_id", 180)
        provider = safe_text(payload.get("provider", "unknown"), "provider", 80)
        artifact_sha = payload.get("artifact_sha256")
        if artifact_sha is not None and not re.fullmatch(r"[0-9a-f]{64}", str(artifact_sha)):
            raise APIError(400, "invalid_field", "artifact_sha256 must be lowercase SHA-256")
        participant_token = secrets.token_urlsafe(TOKEN_BYTES)
        participant_id = "mdl_" + uuid.uuid4().hex
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            if campaign["status"] != "registration":
                raise APIError(409, "registration_closed", "campaign registration is closed")
            if not hmac.compare_digest(token_hash(invite), campaign["invite_hash"]):
                raise APIError(401, "unauthorized", "invalid registration code")
            count = connection.execute("SELECT count(*) FROM participants WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
            if count >= campaign["model_slots"]:
                raise APIError(409, "registration_full", "all model slots are filled")
            try:
                connection.execute(
                    "INSERT INTO participants VALUES (?,?,?,?,?,?,?,?)",
                    (participant_id, campaign_id, display_name, model_id, provider, artifact_sha,
                     token_hash(participant_token), now()),
                )
            except sqlite3.IntegrityError as error:
                raise APIError(409, "duplicate_model", "model_id already registered") from error
            tasks = connection.execute("SELECT * FROM campaign_tasks WHERE campaign_id=? ORDER BY position", (campaign_id,)).fetchall()
            order = list(tasks)
            order_seed = hmac.new(campaign["selection_seed"], participant_id.encode(), hashlib.sha256).digest()
            random.Random(int.from_bytes(order_seed, "big")).shuffle(order)
            for position, task in enumerate(order, 1):
                connection.execute(
                    "INSERT INTO cells (id,campaign_id,participant_id,instance_id,task_position,status,created_at) VALUES (?,?,?,?,?,?,?)",
                    ("cell_" + uuid.uuid4().hex, campaign_id, participant_id, task["instance_id"], position, "pending", now()),
                )
            if count + 1 == campaign["model_slots"]:
                connection.execute("UPDATE campaigns SET status='awaiting_seal' WHERE id=?", (campaign_id,))
            connection.commit()
        return {
            "participant_token": participant_token,
            "participant_id": participant_id,
            "campaign_id": campaign_id,
            "task_count": len(tasks),
            "task_order_private": True,
            "other_model_identities_visible": False,
        }

    def next_task(self, token: str) -> dict[str, Any]:
        with self.connect() as connection:
            participant = self.participant(connection, token)
            campaign = connection.execute("SELECT status FROM campaigns WHERE id=?", (participant["campaign_id"],)).fetchone()
            if campaign["status"] != "running":
                if campaign["status"] == "awaiting_seal":
                    raise APIError(409, "campaign_not_sealed", "task access opens only after the committed preregistration seal")
                raise APIError(409, "campaign_not_started", "task access opens when every model slot is registered and the campaign is sealed")
            row = connection.execute(
                "SELECT c.*,t.task_json FROM cells c JOIN campaign_tasks t ON t.campaign_id=c.campaign_id AND t.instance_id=c.instance_id "
                "WHERE c.participant_id=? AND c.status IN ('pending','assigned') ORDER BY c.task_position LIMIT 1",
                (participant["id"],),
            ).fetchone()
            if row is None:
                remaining = connection.execute("SELECT status,count(*) n FROM cells WHERE participant_id=? GROUP BY status", (participant["id"],)).fetchall()
                return {"done": True, "status_counts": {item["status"]: item["n"] for item in remaining}}
            connection.execute("UPDATE cells SET status='assigned' WHERE id=? AND status='pending'", (row["id"],))
        return {
            "done": False,
            "cell_id": row["id"],
            "position": row["task_position"],
            "task": json.loads(row["task_json"]),
            "submission": {"format": "unified_diff", "max_bytes": MAX_PATCH, "max_files": MAX_PATCH_FILES},
        }

    def submit(self, cell_id: str, payload: dict[str, Any], token: str) -> dict[str, Any]:
        patch = payload.get("patch")
        paths = patch_paths(patch)
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        safe_metadata = {
            "finish_reason": str(metadata.get("finish_reason") or "")[:40],
            "prompt_tokens": int(metadata.get("prompt_tokens") or 0),
            "completion_tokens": int(metadata.get("completion_tokens") or 0),
        }
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            participant = self.participant(connection, token)
            cell = connection.execute("SELECT * FROM cells WHERE id=?", (cell_id,)).fetchone()
            if cell is None or cell["participant_id"] != participant["id"]:
                raise APIError(404, "not_found", "cell not found")
            if cell["status"] not in ("pending", "assigned"):
                raise APIError(409, "cell_locked", "cell already submitted")
            patch_sha = sha256(patch)
            connection.execute(
                "UPDATE cells SET status='queued',patch=?,patch_sha256=?,patch_paths_json=?,submission_meta_json=?,submitted_at=? WHERE id=?",
                (patch, patch_sha, canonical(paths).decode(), canonical(safe_metadata).decode(), now(), cell_id),
            )
            connection.commit()
        return {"cell_id": cell_id, "status": "queued", "patch_sha256": patch_sha, "paths": paths, "immutable": True}

    def participant_status(self, token: str) -> dict[str, Any]:
        with self.connect() as connection:
            participant = self.participant(connection, token)
            rows = connection.execute("SELECT status,count(*) n FROM cells WHERE participant_id=? GROUP BY status", (participant["id"],)).fetchall()
            results = connection.execute("SELECT id,instance_id,status,result_json,result_sha256 FROM cells WHERE participant_id=? ORDER BY task_position", (participant["id"],)).fetchall()
        return {
            "campaign_id": participant["campaign_id"],
            "participant_id": participant["id"],
            "status_counts": {row["status"]: row["n"] for row in rows},
            "cells": [{"cell_id": row["id"], "instance_id": row["instance_id"], "status": row["status"],
                       "result": json.loads(row["result_json"]) if row["result_json"] else None,
                       "result_sha256": row["result_sha256"]} for row in results],
        }

    def lease(self, token: str) -> dict[str, Any]:
        self.require_worker(token)
        lease_token = secrets.token_urlsafe(TOKEN_BYTES)
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            timestamp = now()
            connection.execute(
                "UPDATE cells SET status='queued',lease_hash=NULL,leased_at=NULL,lease_expires_at=NULL "
                "WHERE status='evaluating' AND lease_expires_at IS NOT NULL AND lease_expires_at<?",
                (timestamp,),
            )
            cell = connection.execute(
                "SELECT c.*,t.task_json FROM cells c JOIN campaign_tasks t ON t.campaign_id=c.campaign_id AND t.instance_id=c.instance_id "
                "WHERE c.status='queued' ORDER BY c.submitted_at,c.id LIMIT 1"
            ).fetchone()
            if cell is None:
                connection.commit()
                return {"available": False}
            connection.execute(
                "UPDATE cells SET status='evaluating',lease_hash=?,leased_at=?,lease_expires_at=?,attempt=attempt+1 WHERE id=?",
                (token_hash(lease_token), timestamp, timestamp + LEASE_SECONDS, cell["id"]),
            )
            connection.commit()
        return {
            "available": True,
            "lease_token": lease_token,
            "cell_id": cell["id"],
            "instance_id": cell["instance_id"],
            "task": json.loads(cell["task_json"]),
            "patch": cell["patch"],
            "patch_sha256": cell["patch_sha256"],
            "attempt": cell["attempt"] + 1,
            "lease_expires_at": timestamp + LEASE_SECONDS,
        }

    def heartbeat(self, cell_id: str, payload: dict[str, Any], token: str) -> dict[str, Any]:
        self.require_worker(token)
        lease_token = safe_text(payload.get("lease_token"), "lease_token", 256)
        timestamp = now()
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            cell = connection.execute("SELECT status,lease_hash,lease_expires_at FROM cells WHERE id=?", (cell_id,)).fetchone()
            if cell is None:
                raise APIError(404, "not_found", "cell not found")
            if (cell["status"] != "evaluating" or cell["lease_expires_at"] is None
                    or cell["lease_expires_at"] < timestamp
                    or not hmac.compare_digest(token_hash(lease_token), str(cell["lease_hash"] or ""))):
                raise APIError(409, "stale_lease", "evaluation lease is stale")
            expires = timestamp + LEASE_SECONDS
            connection.execute("UPDATE cells SET lease_expires_at=? WHERE id=?", (expires, cell_id))
            connection.commit()
        return {"cell_id": cell_id, "status": "evaluating", "lease_expires_at": expires}

    def complete(self, cell_id: str, payload: dict[str, Any], token: str) -> dict[str, Any]:
        self.require_worker(token)
        lease_token = safe_text(payload.get("lease_token"), "lease_token", 256)
        status = str(payload.get("status") or "")
        if status not in {"resolved", "unresolved", "environment_error"}:
            raise APIError(400, "invalid_result", "status must be resolved, unresolved, or environment_error")
        report = payload.get("report") if isinstance(payload.get("report"), dict) else {}
        if len(canonical(report)) > MAX_REPORT:
            raise APIError(413, "report_too_large", f"report exceeds {MAX_REPORT} bytes")
        logs_sha = str(payload.get("logs_sha256") or "")
        if logs_sha and not re.fullmatch(r"[0-9a-f]{64}", logs_sha):
            raise APIError(400, "invalid_result", "logs_sha256 must be lowercase SHA-256")
        result = {
            "schema_version": 1,
            "status": status,
            "resolved": status == "resolved",
            "evaluator": safe_text(payload.get("evaluator", "swebench-multilingual"), "evaluator", 120),
            "image": str(payload.get("image") or "")[:240],
            "report": report,
            "logs_sha256": logs_sha,
            "completed_at": now(),
        }
        result_sha = sha256(canonical(result))
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            cell = connection.execute("SELECT * FROM cells WHERE id=?", (cell_id,)).fetchone()
            if cell is None:
                raise APIError(404, "not_found", "cell not found")
            if cell["status"] != "evaluating" or not hmac.compare_digest(token_hash(lease_token), str(cell["lease_hash"] or "")):
                raise APIError(409, "stale_lease", "evaluation lease is stale")
            connection.execute(
                "UPDATE cells SET status='complete',result_json=?,result_sha256=?,lease_hash=NULL,leased_at=NULL,lease_expires_at=NULL,completed_at=? WHERE id=?",
                (canonical(result).decode(), result_sha, now(), cell_id),
            )
            incomplete = connection.execute("SELECT count(*) FROM cells WHERE campaign_id=? AND status!='complete'", (cell["campaign_id"],)).fetchone()[0]
            if incomplete == 0:
                connection.execute("UPDATE campaigns SET status='voting' WHERE id=?", (cell["campaign_id"],))
            connection.commit()
        return {"cell_id": cell_id, "status": "complete", "result_sha256": result_sha}

    def ballot(self, campaign_id: str, token: str) -> dict[str, Any]:
        with self.connect() as connection:
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            if campaign is None:
                raise APIError(404, "not_found", "campaign not found")
            self.require_reviewer(campaign, token)
            if campaign["status"] not in ("voting", "complete"):
                raise APIError(409, "ballot_not_ready", "all model cells must finish before voting")
            tasks = connection.execute("SELECT * FROM campaign_tasks WHERE campaign_id=? ORDER BY position", (campaign_id,)).fetchall()
            participants = connection.execute("SELECT id FROM participants WHERE campaign_id=? ORDER BY id", (campaign_id,)).fetchall()
            bugs = []
            for task in tasks:
                cells = connection.execute("SELECT * FROM cells WHERE campaign_id=? AND instance_id=?", (campaign_id, task["instance_id"])).fetchall()
                rng_seed = hmac.new(campaign["selection_seed"], task["instance_id"].encode(), hashlib.sha256).digest()
                cells = list(cells)
                random.Random(int.from_bytes(rng_seed, "big")).shuffle(cells)
                labels = [chr(ord("A") + index) for index in range(len(cells))]
                public_task = json.loads(task["task_json"])
                bugs.append({
                    "task_id": task["instance_id"],
                    "repo": task["repo"],
                    "problem_statement": public_task["problem_statement"],
                    "candidates": [{"label": label, "patch": cell["patch"], "patch_sha256": cell["patch_sha256"]}
                                   for label, cell in zip(labels, cells)],
                })
            ballot = {
                "schema_version": 1,
                "campaign_id": campaign_id,
                "selection_commitment": campaign["selection_commitment"],
                "task_count": len(tasks),
                "candidate_count_per_task": len(participants),
                "model_identities_hidden": True,
                "bugs": bugs,
            }
            ballot["ballot_sha256"] = sha256(canonical(ballot))
            return ballot

    def vote(self, campaign_id: str, payload: dict[str, Any], token: str) -> dict[str, Any]:
        reviewer = safe_text(payload.get("reviewer", "anonymous"), "reviewer", 100)
        supplied = payload.get("votes")
        if not isinstance(supplied, dict):
            raise APIError(400, "invalid_vote", "votes must be an object")
        ballot = self.ballot(campaign_id, token)
        allowed = {bug["task_id"]: {candidate["label"] for candidate in bug["candidates"]} | {"NONE"} for bug in ballot["bugs"]}
        if set(supplied) != set(allowed) or any(supplied[task] not in labels for task, labels in allowed.items()):
            raise APIError(400, "incomplete_vote", "vote once on every bug before reveal")
        receipt = {
            "schema_version": 1,
            "campaign_id": campaign_id,
            "ballot_sha256": ballot["ballot_sha256"],
            "reviewer": reviewer,
            "votes": supplied,
            "completed": True,
            "created_at": now(),
        }
        receipt_sha = sha256(canonical(receipt))
        reveal: dict[str, dict[str, Any]] = {}
        with self.connect() as connection:
            campaign = connection.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
            for bug in ballot["bugs"]:
                cells = connection.execute(
                    "SELECT c.*,p.display_name,p.model_id,p.provider FROM cells c JOIN participants p ON p.id=c.participant_id "
                    "WHERE c.campaign_id=? AND c.instance_id=?", (campaign_id, bug["task_id"]),
                ).fetchall()
                rng_seed = hmac.new(campaign["selection_seed"], bug["task_id"].encode(), hashlib.sha256).digest()
                cells = list(cells)
                random.Random(int.from_bytes(rng_seed, "big")).shuffle(cells)
                reveal[bug["task_id"]] = {
                    chr(ord("A") + index): {
                        "display_name": cell["display_name"],
                        "model_id": cell["model_id"],
                        "provider": cell["provider"],
                        "result": json.loads(cell["result_json"]),
                    }
                    for index, cell in enumerate(cells)
                }
            connection.execute(
                "INSERT INTO votes VALUES (?,?,?,?,?,?,?)",
                ("vote_" + uuid.uuid4().hex, campaign_id, reviewer, ballot["ballot_sha256"],
                 canonical(supplied).decode(), receipt_sha, now()),
            )
        return {
            "receipt": receipt,
            "receipt_sha256": receipt_sha,
            "selection_reveal": {
                "seed": bytes(campaign["selection_seed"]).hex(),
                "commitment": campaign["selection_commitment"],
                "instances": [bug["task_id"] for bug in ballot["bugs"]],
            },
            "experiment_seal": json.loads(campaign["seal_json"]),
            "experiment_seal_sha256": campaign["seal_sha256"],
            "reveal": reveal,
        }


class Handler(BaseHTTPRequestHandler):
    server_version = "WydcodeEval/1"

    @property
    def store(self) -> Store:
        return self.server.store  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: Any) -> None:
        print(json.dumps({"time": now(), "remote": self.client_address[0], "message": format % args}), flush=True)

    def send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = canonical(payload)
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.send_header("cache-control", "no-store")
        self.send_header("x-content-type-options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("content-length") or 0)
        except ValueError as error:
            raise APIError(400, "invalid_body", "invalid content length") from error
        if length < 0 or length > MAX_BODY:
            raise APIError(413, "body_too_large", f"request body exceeds {MAX_BODY} bytes")
        try:
            value = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError as error:
            raise APIError(400, "invalid_json", "request body must be JSON") from error
        if not isinstance(value, dict):
            raise APIError(400, "invalid_json", "request body must be an object")
        return value

    def dispatch(self) -> tuple[int, dict[str, Any]]:
        path = urlparse(self.path).path.rstrip("/") or "/"
        parts = path.strip("/").split("/")
        token = bearer(self.headers)
        if self.command == "GET" and path == "/":
            return 200, {
                "service": "wydcode-blind-evaluation",
                "schema_version": SCHEMA_VERSION,
                "execution": "official SWE-bench containers inside a separate disposable VM",
                "catalog": "SWE-bench/SWE-bench_Multilingual JavaScript/TypeScript",
                "model_flow": [
                    "POST /v1/campaigns/{campaign_id}/register",
                    "GET /v1/tasks/next (participant bearer)",
                    "POST /v1/cells/{cell_id}/submit (participant bearer)",
                    "GET /v1/participant/status (participant bearer)",
                ],
                "predictor_flow": [
                    "GET /v1/predictor/slate (role-specific predictor bearer)",
                    "POST /v1/predictor/prediction (role-specific predictor bearer; immutable)",
                ],
                "submission": {"format": "unified_diff", "max_bytes": MAX_PATCH, "max_files": MAX_PATCH_FILES},
                "blinding": "model identities, competing patches, and results are inaccessible to participants",
            }
        if self.command == "GET" and path == "/health":
            return 200, {"status": "ok", "service": "wydcode-eval", "schema_version": SCHEMA_VERSION}
        if self.command == "POST" and path == "/v1/admin/campaigns":
            return 201, self.store.create_campaign(self.read_json(), token)
        if self.command == "POST" and len(parts) == 5 and parts[:2] == ["v1", "admin"] and parts[2] == "campaigns" and parts[4] == "reviewer-token":
            return 201, self.store.issue_reviewer_token(parts[3], token)
        if self.command == "POST" and len(parts) == 5 and parts[:2] == ["v1", "admin"] and parts[2] == "campaigns" and parts[4] == "predictor-tokens":
            return 201, self.store.issue_predictor_tokens(parts[3], token)
        if self.command == "GET" and len(parts) == 5 and parts[:2] == ["v1", "admin"] and parts[2] == "campaigns" and parts[4] == "prediction-bundle":
            return 200, self.store.prediction_bundle(parts[3], token)
        if self.command == "POST" and len(parts) == 5 and parts[:2] == ["v1", "admin"] and parts[2] == "campaigns" and parts[4] == "seal":
            return 201, self.store.seal_campaign(parts[3], self.read_json(), token)
        if self.command == "GET" and len(parts) == 3 and parts[:2] == ["v1", "campaigns"]:
            return 200, self.store.campaign_public(parts[2])
        if self.command == "POST" and len(parts) == 4 and parts[:2] == ["v1", "campaigns"] and parts[3] == "register":
            return 201, self.store.register(parts[2], self.read_json())
        if self.command == "GET" and path == "/v1/tasks/next":
            return 200, self.store.next_task(token)
        if self.command == "GET" and path == "/v1/participant/status":
            return 200, self.store.participant_status(token)
        if self.command == "GET" and path == "/v1/predictor/slate":
            return 200, self.store.predictor_slate(token)
        if self.command == "POST" and path == "/v1/predictor/prediction":
            return 201, self.store.submit_prediction(self.read_json(), token)
        if self.command == "POST" and len(parts) == 4 and parts[:2] == ["v1", "cells"] and parts[3] == "submit":
            return 202, self.store.submit(parts[2], self.read_json(), token)
        if self.command == "POST" and path == "/v1/worker/lease":
            return 200, self.store.lease(token)
        if self.command == "POST" and len(parts) == 5 and parts[:2] == ["v1", "worker"] and parts[2] == "cells" and parts[4] == "heartbeat":
            return 200, self.store.heartbeat(parts[3], self.read_json(), token)
        if self.command == "POST" and len(parts) == 5 and parts[:2] == ["v1", "worker"] and parts[2] == "cells" and parts[4] == "complete":
            return 200, self.store.complete(parts[3], self.read_json(), token)
        if self.command == "GET" and len(parts) == 4 and parts[:2] == ["v1", "campaigns"] and parts[3] == "ballot":
            return 200, self.store.ballot(parts[2], token)
        if self.command == "POST" and len(parts) == 4 and parts[:2] == ["v1", "campaigns"] and parts[3] == "votes":
            return 201, self.store.vote(parts[2], self.read_json(), token)
        raise APIError(404, "not_found", "endpoint not found")

    def handle_request(self) -> None:
        try:
            status, payload = self.dispatch()
            self.send_json(status, payload)
        except APIError as error:
            self.send_json(error.status, {"error": error.code, "message": error.message})
        except Exception as error:
            print(json.dumps({"time": now(), "error": type(error).__name__, "detail": str(error)[:1000]}), flush=True)
            self.send_json(500, {"error": "internal_error", "message": "request failed"})

    do_GET = handle_request
    do_POST = handle_request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("WYDCODE_EVAL_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("WYDCODE_EVAL_PORT", "8091")))
    parser.add_argument("--database", type=Path, default=Path(os.environ.get("WYDCODE_EVAL_DB", "data/eval.sqlite3")))
    parser.add_argument("--catalog", type=Path, default=Path(os.environ.get("WYDCODE_EVAL_CATALOG", "data/multilingual-js-ts.json")))
    args = parser.parse_args()
    admin_token = os.environ.get("WYDCODE_EVAL_ADMIN_TOKEN")
    worker_token = os.environ.get("WYDCODE_EVAL_WORKER_TOKEN")
    if not admin_token or not worker_token or hmac.compare_digest(admin_token, worker_token):
        raise SystemExit("distinct WYDCODE_EVAL_ADMIN_TOKEN and WYDCODE_EVAL_WORKER_TOKEN are required")
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.store = Store(args.database, args.catalog, admin_token, worker_token)  # type: ignore[attr-defined]
    print(json.dumps({"status": "ready", "host": args.host, "port": args.port, "catalog_sha256": server.store.catalog_sha256}), flush=True)  # type: ignore[attr-defined]
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
