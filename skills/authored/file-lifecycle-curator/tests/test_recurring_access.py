import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import recurring_access as access
import reconcile


def snapshot():
    return json.loads((ROOT / "examples/maintenance-current.json").read_text(encoding="utf-8"))


def config(scope):
    return {"scope": scope, "cadence": "daily", "timezone": "America/New_York",
            "store_id": "private-store", "delivery_id": "private-audience",
            "exclusions": ["secret-root"], "max_files": 50, "max_seconds": 300,
            "max_cost_units": 0, "expires_at": "2027-01-01T00:00:00-05:00",
            "report_no_change": False, "derived_writes": True, "grant_id": "grant-one"}


class RecurringAccessTests(unittest.TestCase):
    def setUp(self):
        self.current = snapshot()
        self.current["viewer_check"] = "current-authorized"
        for row in self.current["records"]:
            row["viewer_check"] = "current-authorized"
        self.scope = self.current["scope"]
        self.config = config(self.scope)
        self.kw = dict(usable_baseline=True, choice="accept", scheduler_available=True,
                       current_authority=True, config=self.config,
                       approved_config=copy.deepcopy(self.config), lookup="none")

    def setup_status(self, **changes):
        return access.setup_decision(self.scope, "2026-12-04T12:00:00-05:00",
                                     **{**self.kw, **changes})["status"]

    def candidates(self):
        rows = [r for r in self.current["records"] if r["source_revision"] is not None]
        return [dict(record_id=r["record_id"],source_revision=r["source_revision"],
                     locator_token=r["locator_token"],coverage="excerpt",
                     summary="synthetic grounded summary",citation_locator="page:1",
                     disclosure_check="current-authorized") for r in rows[:2]]

    def query(self, **changes):
        kwargs=dict(query_id="query-one",observed_snapshot_id=self.current["snapshot_id"],
                    index_scope=self.scope,candidate_query_id="query-one",
                    current_observation_verified=True,candidates=self.candidates())
        return access.retrieve(self.current, **{**kwargs, **changes})

    def test_initial_offer_not_creation(self):
        self.assertEqual(self.setup_status(choice="undecided"),"OFFER_ONE_TIME_OR_RECURRING")
        self.assertFalse(access.setup_decision(self.scope,"2026-12-04T12:00:00-05:00",**self.kw)["scheduler_created"])
    def test_decline_and_one_time_suppress_offer(self):
        for choice in ("declined","one-time"):
            self.assertEqual(self.setup_status(choice=choice),"ON_DEMAND_ONLY")
    def test_blocked_baseline_and_unavailable_scheduler(self):
        self.assertEqual(self.setup_status(usable_baseline=False),"BASELINE_HOLD")
        self.assertEqual(self.setup_status(scheduler_available=False),"ON_DEMAND_SCHEDULER_UNAVAILABLE")
    def test_exact_approval_required(self):
        altered={**self.config,"cadence":"hourly"}
        self.assertEqual(self.setup_status(approved_config=altered),"NOT_CONFIGURED_APPROVAL_REQUIRED")
    def test_approval_and_readback_do_not_coerce_bool_to_integer(self):
        changed={**self.config,"derived_writes":1}
        self.assertEqual(self.setup_status(approved_config=changed),"NOT_CONFIGURED_APPROVAL_REQUIRED")
        changed={**self.config,"max_cost_units":False}
        self.assertEqual(self.setup_status(approved_config=changed),"NOT_CONFIGURED_APPROVAL_REQUIRED")
        receipt=dict(scheduler_id="schedule-one",config=changed,enabled=True,readback_verified=True)
        self.assertEqual(self.setup_status(lookup="existing",receipt=receipt),"SCHEDULER_READBACK_HOLD")

    def test_proposal_not_configured(self):
        self.assertEqual(self.setup_status(),"APPROVED_PROPOSAL_NOT_CONFIGURED")
    def test_unknown_existing_task_prevents_duplicate_proposal(self):
        self.assertEqual(self.setup_status(lookup="unknown"),"SCHEDULER_LOOKUP_HOLD")
    def test_existing_readback_must_match(self):
        receipt=dict(scheduler_id="schedule-one",config=self.config,enabled=True,readback_verified=True)
        self.assertEqual(self.setup_status(lookup="existing",receipt=receipt),"MATCHING_SCHEDULER_READBACK_CALLER_ASSERTED")
        for key,value in (("enabled",False),("readback_verified",False),("config",{**self.config,"cadence":"weekly"})):
            self.assertEqual(self.setup_status(lookup="existing",receipt={**receipt,key:value}),"SCHEDULER_READBACK_HOLD")
        self.assertEqual(self.setup_status(receipt=receipt),"SCHEDULER_READBACK_HOLD")
    def test_expiry_and_revocation(self):
        expired={**self.config,"expires_at":"2026-12-04T12:00:00-05:00"}
        self.assertEqual(self.setup_status(config=expired,approved_config=expired),"EXPIRED_GRANT_HOLD")
        self.assertEqual(self.setup_status(current_authority=False),"ACCESS_HOLD")
    def test_derived_scope_no_source_operations(self):
        changed={**self.config,"allow_delete":True}
        with self.assertRaises(reconcile.Invalid):
            self.setup_status(config=changed,approved_config=changed)
    def test_retrieval_without_schedule(self):
        out=self.query()
        self.assertEqual(out["status"],"MATCHES_CALLER_ASSERTED")
        self.assertEqual(len(out["results"]),2)
        self.assertFalse(out["checkpoint_written"])
        self.assertFalse(out["source_operations_executed"])
    def test_revoked_candidate_suppresses_identity_summary_and_rank_gap(self):
        candidates=self.candidates()
        denied=candidates[0]
        denied["summary"]="private-secret-summary"
        denied["disclosure_check"]="denied"
        out=self.query(candidates=candidates)
        self.assertEqual(len(out["results"]),1)
        self.assertNotIn(denied["record_id"],json.dumps(out))
        self.assertNotIn("private-secret-summary",json.dumps(out))
        self.assertNotIn("omitted",json.dumps(out))
    def test_current_acl_overrides_cached_grant(self):
        candidates=self.candidates()
        for row in self.current["records"]:
            if row["record_id"]==candidates[0]["record_id"]:
                row["viewer_check"]="denied"
        self.assertEqual(len(self.query(candidates=candidates)["results"]),1)
    def test_stale_revision_and_relocated_locator_suppressed(self):
        for key,value in (("source_revision","stale-rev"),("locator_token","old-loc")):
            candidates=self.candidates();candidates[0][key]=value
            self.assertEqual(len(self.query(candidates=candidates)["results"]),1)
    def test_cross_scope_query_snapshot_and_freshness_holds(self):
        for changes in ({"index_scope":{**self.scope,"audience_id":"other-audience"}},
                        {"candidate_query_id":"wrong-query"},{"observed_snapshot_id":"wrong-shot"},
                        {"current_observation_verified":False}):
            out=self.query(**changes)
            self.assertEqual(out["status"],"RETRIEVAL_ACCESS_OR_BINDING_HOLD")
            self.assertEqual(out["results"],[])
    def test_missing_index_or_unseen_records_do_not_mean_deleted(self):
        self.assertEqual(self.query(candidates=None)["status"],"NOT_AVAILABLE")
        candidates=self.candidates()
        self.current["records"]=[]
        out=self.query(candidates=candidates)
        self.assertEqual(out["status"],"NO_CURRENTLY_DISCLOSABLE_RESULT")
        self.assertNotIn(candidates[0]["record_id"],json.dumps(out))
    def test_metadata_cannot_claim_summary(self):
        candidates=self.candidates();candidates[0]["coverage"]="metadata"
        with self.assertRaises(reconcile.Invalid): self.query(candidates=candidates)
        candidates[0].update(summary=None,citation_locator=None)
        self.assertIsNone(self.query(candidates=candidates)["results"][0]["summary"])


if __name__ == "__main__":
    unittest.main()
