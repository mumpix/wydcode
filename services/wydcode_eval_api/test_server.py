from __future__ import annotations

import json
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from server import APIError, CLOUD_BENCHMARK_FACT, Handler, JS_TS_REPOS, Store, canonical, sha256


ADMIN = "admin-test-token"
WORKER = "worker-test-token"


class StoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        tasks = []
        for repo_index, repo in enumerate(sorted(JS_TS_REPOS)):
            for task_index in range(2):
                tasks.append({
                    "instance_id": f"task-{repo_index}-{task_index}",
                    "repo": repo,
                    "base_commit": f"{repo_index}{task_index}" * 20,
                    "problem_statement": f"Fix bug {repo_index}-{task_index}",
                })
        catalog = root / "catalog.json"
        catalog.write_bytes(canonical({"schema_version": 1, "tasks": tasks}))
        self.store = Store(root / "eval.sqlite3", catalog, ADMIN, WORKER)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def campaign_with_models(self) -> tuple[dict, list[dict]]:
        campaign = self.store.create_campaign({"task_count": 6, "model_slots": 3}, ADMIN)
        predictor_tokens = self.store.issue_predictor_tokens(campaign["campaign_id"], ADMIN)["predictor_tokens"]
        models = []
        for index, name in enumerate(("Model Alpha", "Model Beta", "Model Gamma")):
            models.append(self.store.register(campaign["campaign_id"], {
                "registration_code": campaign["registration_code"],
                "display_name": name,
                "model_id": f"provider/model-{index}",
                "provider": "test-provider",
            }))
        for role, predictor_token in predictor_tokens.items():
            self.store.submit_prediction({
                "predictions": {f"provider/model-{index}": index + 1 for index in range(3)},
                "rationale": f"Independent {role} test prediction",
            }, predictor_token)
        bundle = self.store.prediction_bundle(campaign["campaign_id"], ADMIN)
        self.store.seal_campaign(campaign["campaign_id"], {
            "prereg_sha256": "a" * 64,
            "ranking_rule": "official_resolved_count_desc_ties_remain_ties",
            "product_floor_resolved": 5,
            "ballot_role": "descriptive_only",
            "prediction_bundle_sha256": bundle["prediction_bundle_sha256"],
            "cloud_privacy": {
                "cloud_code_transfer_disclosed": True,
                "product_default": "local_only_no_silent_fallback",
                "benchmark_fact": CLOUD_BENCHMARK_FACT,
            },
        }, ADMIN)
        return campaign, models

    def test_campaign_selects_six_distinct_repositories_and_hides_names(self) -> None:
        campaign, _ = self.campaign_with_models()
        public = self.store.campaign_public(campaign["campaign_id"])
        self.assertEqual(public["distinct_repositories"], 6)
        self.assertEqual(public["registered_models"], 3)
        self.assertNotIn("Model Alpha", json.dumps(public))
        with self.store.connect() as connection:
            count = connection.execute("SELECT count(DISTINCT repo) FROM campaign_tasks WHERE campaign_id=?", (campaign["campaign_id"],)).fetchone()[0]
        self.assertEqual(count, 6)

    def test_tasks_stay_closed_until_all_model_slots_register(self) -> None:
        campaign = self.store.create_campaign({"task_count": 6, "model_slots": 3}, ADMIN)
        model = self.store.register(campaign["campaign_id"], {
            "registration_code": campaign["registration_code"],
            "display_name": "Model Alpha",
            "model_id": "provider/model-alpha",
            "provider": "test-provider",
        })
        with self.assertRaises(APIError) as caught:
            self.store.next_task(model["participant_token"])
        self.assertEqual(caught.exception.code, "campaign_not_started")

    def test_full_registration_stays_closed_until_three_prediction_rows_seal(self) -> None:
        campaign = self.store.create_campaign({"task_count": 6, "model_slots": 3}, ADMIN)
        predictor_tokens = self.store.issue_predictor_tokens(campaign["campaign_id"], ADMIN)["predictor_tokens"]
        models = []
        for index in range(3):
            models.append(self.store.register(campaign["campaign_id"], {
                "registration_code": campaign["registration_code"],
                "display_name": f"Model {index}",
                "model_id": f"provider/model-{index}",
                "provider": "test-provider",
            }))
        public = self.store.campaign_public(campaign["campaign_id"])
        self.assertEqual(public["status"], "awaiting_seal")
        self.assertFalse(public["sealed"])
        with self.assertRaises(APIError) as blocked:
            self.store.next_task(models[0]["participant_token"])
        self.assertEqual(blocked.exception.code, "campaign_not_sealed")
        with self.assertRaises(APIError) as incomplete:
            self.store.seal_campaign(campaign["campaign_id"], {
                "prereg_sha256": "b" * 64,
                "ranking_rule": "official_resolved_count_desc_ties_remain_ties",
                "product_floor_resolved": 5,
                "ballot_role": "descriptive_only",
                "prediction_bundle_sha256": "c" * 64,
                "cloud_privacy": {"cloud_code_transfer_disclosed": True, "product_default": "local_only_no_silent_fallback",
                                  "benchmark_fact": CLOUD_BENCHMARK_FACT},
            }, ADMIN)
        self.assertEqual(incomplete.exception.code, "seal_not_allowed")
        slate = self.store.predictor_slate(predictor_tokens["<operator>"])
        self.assertEqual(len(slate["models"]), 3)
        self.assertNotIn("prediction", json.dumps(slate["models"]))

    def test_predictor_rows_are_immutable_and_not_visible_to_other_predictors(self) -> None:
        campaign = self.store.create_campaign({"task_count": 6, "model_slots": 3}, ADMIN)
        tokens = self.store.issue_predictor_tokens(campaign["campaign_id"], ADMIN)["predictor_tokens"]
        for index in range(3):
            self.store.register(campaign["campaign_id"], {
                "registration_code": campaign["registration_code"], "display_name": f"Model {index}",
                "model_id": f"provider/model-{index}", "provider": "test-provider",
            })
        row = {f"provider/model-{index}": index for index in range(3)}
        submitted = self.store.submit_prediction({"predictions": row, "rationale": "Blind human row"}, tokens["<operator>"])
        self.assertFalse(submitted["other_predictions_revealed"])
        codex_slate = json.dumps(self.store.predictor_slate(tokens["codex"]))
        self.assertNotIn("Blind human row", codex_slate)
        with self.assertRaises(APIError) as locked:
            self.store.submit_prediction({"predictions": row, "rationale": "Changed row"}, tokens["<operator>"])
        self.assertEqual(locked.exception.code, "prediction_locked")

    def test_complete_flow_saves_correct_cells_and_reveals_only_after_vote(self) -> None:
        campaign, models = self.campaign_with_models()
        submitted = []
        for model_index, model in enumerate(models):
            for task_index in range(6):
                assignment = self.store.next_task(model["participant_token"])
                self.assertFalse(assignment["done"])
                patch = (
                    "diff --git a/src/fix.js b/src/fix.js\n"
                    "--- a/src/fix.js\n+++ b/src/fix.js\n"
                    f"@@ -1 +1 @@\n-old\n+model-{model_index}-task-{task_index}\n"
                )
                result = self.store.submit(assignment["cell_id"], {"patch": patch}, model["participant_token"])
                submitted.append(result["cell_id"])
        self.assertEqual(len(set(submitted)), 18)

        for _ in range(18):
            lease = self.store.lease(WORKER)
            self.assertTrue(lease["available"])
            self.store.complete(lease["cell_id"], {
                "lease_token": lease["lease_token"],
                "status": "resolved" if lease["cell_id"] == submitted[0] else "unresolved",
                "evaluator": "test-sandbox",
                "report": {"tests": "synthetic"},
            }, WORKER)
        self.assertFalse(self.store.lease(WORKER)["available"])

        ballot = self.store.ballot(campaign["campaign_id"], campaign["reviewer_token"])
        rendered = json.dumps(ballot)
        for name in ("Model Alpha", "Model Beta", "Model Gamma", "provider/model-0"):
            self.assertNotIn(name, rendered)
        self.assertEqual(len(ballot["bugs"]), 6)
        self.assertTrue(all(len(bug["candidates"]) == 3 for bug in ballot["bugs"]))

        with self.assertRaises(APIError) as caught:
            self.store.vote(campaign["campaign_id"], {"reviewer": "<operator>", "votes": {}}, campaign["reviewer_token"])
        self.assertEqual(caught.exception.code, "incomplete_vote")

        votes = {bug["task_id"]: bug["candidates"][0]["label"] for bug in ballot["bugs"]}
        completed = self.store.vote(campaign["campaign_id"], {"reviewer": "<operator>", "votes": votes}, campaign["reviewer_token"])
        revealed = json.dumps(completed["reveal"])
        self.assertIn("Model Alpha", revealed)
        self.assertIn("Model Beta", revealed)
        self.assertIn("Model Gamma", revealed)
        self.assertTrue(completed["receipt"]["completed"])

    def test_patch_validation_rejects_escape_and_duplicate_submission(self) -> None:
        campaign, models = self.campaign_with_models()
        assignment = self.store.next_task(models[0]["participant_token"])
        bad = "diff --git a/../secret b/../secret\n--- a/../secret\n+++ b/../secret\n@@ -1 +1 @@\n-a\n+b\n"
        with self.assertRaises(APIError):
            self.store.submit(assignment["cell_id"], {"patch": bad}, models[0]["participant_token"])
        good = "diff --git a/src/a.js b/src/a.js\n--- a/src/a.js\n+++ b/src/a.js\n@@ -1 +1 @@\n-a\n+b\n"
        self.store.submit(assignment["cell_id"], {"patch": good}, models[0]["participant_token"])
        with self.assertRaises(APIError) as caught:
            self.store.submit(assignment["cell_id"], {"patch": good}, models[0]["participant_token"])
        self.assertEqual(caught.exception.code, "cell_locked")

    def test_stale_worker_lease_requeues_and_heartbeat_extends(self) -> None:
        campaign, models = self.campaign_with_models()
        assignment = self.store.next_task(models[0]["participant_token"])
        patch = "diff --git a/src/a.js b/src/a.js\n--- a/src/a.js\n+++ b/src/a.js\n@@ -1 +1 @@\n-a\n+b\n"
        self.store.submit(assignment["cell_id"], {"patch": patch}, models[0]["participant_token"])
        first = self.store.lease(WORKER)
        heartbeat = self.store.heartbeat(first["cell_id"], {"lease_token": first["lease_token"]}, WORKER)
        self.assertGreater(heartbeat["lease_expires_at"], 0)
        with self.store.connect() as connection:
            connection.execute("UPDATE cells SET lease_expires_at=0 WHERE id=?", (first["cell_id"],))
        second = self.store.lease(WORKER)
        self.assertEqual(second["cell_id"], first["cell_id"])
        self.assertEqual(second["attempt"], 2)
        with self.assertRaises(APIError) as caught:
            self.store.complete(first["cell_id"], {
                "lease_token": first["lease_token"], "status": "unresolved", "evaluator": "test"
            }, WORKER)
        self.assertEqual(caught.exception.code, "stale_lease")

    def test_vote_reveals_verifiable_selection_commitment(self) -> None:
        campaign, models = self.campaign_with_models()
        for model_index, model in enumerate(models):
            for task_index in range(6):
                assignment = self.store.next_task(model["participant_token"])
                patch = "diff --git a/a.js b/a.js\n--- a/a.js\n+++ b/a.js\n@@ -1 +1 @@\n-a\n+b%d%d\n" % (model_index, task_index)
                self.store.submit(assignment["cell_id"], {"patch": patch}, model["participant_token"])
        for _ in range(18):
            lease = self.store.lease(WORKER)
            self.store.complete(lease["cell_id"], {
                "lease_token": lease["lease_token"], "status": "unresolved", "evaluator": "test"
            }, WORKER)
        with self.assertRaises(APIError) as hidden:
            self.store.ballot(campaign["campaign_id"], "model-does-not-get-reviewer-token")
        self.assertEqual(hidden.exception.code, "unauthorized")
        ballot = self.store.ballot(campaign["campaign_id"], campaign["reviewer_token"])
        votes = {bug["task_id"]: "NONE" for bug in ballot["bugs"]}
        completed = self.store.vote(campaign["campaign_id"], {"reviewer": "Verifier", "votes": votes}, campaign["reviewer_token"])
        reveal = completed["selection_reveal"]
        calculated = sha256(canonical({
            "campaign_id": campaign["campaign_id"],
            "instances": reveal["instances"],
            "seed": reveal["seed"],
        }))
        self.assertEqual(calculated, reveal["commitment"])

    def test_real_http_health_and_admin_auth(self) -> None:
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        except PermissionError:
            self.skipTest("local socket creation is blocked by the current test sandbox")
        server.store = self.store
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(base + "/health", timeout=5) as response:
                self.assertEqual(json.loads(response.read())["status"], "ok")
            body = canonical({"task_count": 6, "model_slots": 3})
            unauthorized = urllib.request.Request(base + "/v1/admin/campaigns", data=body,
                                                  headers={"content-type": "application/json"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(unauthorized, timeout=5)
            self.assertEqual(caught.exception.code, 401)
            authorized = urllib.request.Request(base + "/v1/admin/campaigns", data=body,
                                                headers={"content-type": "application/json", "authorization": f"Bearer {ADMIN}"},
                                                method="POST")
            with urllib.request.urlopen(authorized, timeout=5) as response:
                self.assertEqual(response.status, 201)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
