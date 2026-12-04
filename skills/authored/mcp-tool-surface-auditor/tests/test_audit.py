"""Fictional, offline acceptance for MCP inventory visibility comparison.

No live server, session, identity, network, token, or agent host is exercised.
"""
import copy
import importlib.util
import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit.py"
SPEC = importlib.util.spec_from_file_location("mcp_audit", SCRIPT)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)

WHEN = "2026-11-22T20:00:00Z"
REV = "synthetic-rev-one"
CONTEXT = "fictional-principal-one"


def tool(name):
    return {"name": name, "inputSchema": {
        "type": "object", "properties": {"word": {"type": "string"}}}}


def sample():
    tools = [tool("alpha"), tool("beta"), tool("gamma")]
    base = {"source_revision": REV, "context_tag": CONTEXT,
            "captured_at": WHEN, "complete": True}
    return {"schema_version": 1, "protocol_revision": "2026-07-28",
            "source_revision": REV, "context_tag": CONTEXT,
            "stages": {
                "backend_registry": {**base, "tools": copy.deepcopy(tools)},
                "mcp_list": {**base, "pages": [{
                    "request_cursor": None, "next_cursor": None,
                    "ttlMs": 0, "cacheScope": "private",
                    "tools": copy.deepcopy(tools)}]},
                "host_visible": {**base, "tools": copy.deepcopy(tools)},
            }}


class MCPBoundaryTests(unittest.TestCase):
    def observed(self, value=None):
        return audit.audit(sample() if value is None else value)

    def hold(self, marker, obj):
        with self.assertRaisesRegex(audit.EvidenceHold, marker):
            audit.audit(obj)

    def test_three_complete_matching_stages_observed_parity(self):
        result = self.observed()
        self.assertEqual(result["status"], "OBSERVED_PARITY")
        self.assertEqual(result["counts"],
                         {"backend_registry": 3, "mcp_list": 3, "host_visible": 3})
        self.assertFalse(result["backend_revision_authenticated"])
        self.assertFalse(result["mcp_transport_observed"])
        self.assertFalse(result["host_behavior_independently_observed"])
        self.assertFalse(result["tool_invocations_tested"])

    def test_missing_host_tool_is_localized_to_mcp_host_boundary(self):
        data = sample()
        data["stages"]["host_visible"]["tools"].pop()
        result = self.observed(data)
        self.assertEqual(result["status"], "OBSERVED_DIFFERENCE")
        self.assertEqual(result["observed_differences"], [{
            "boundary": "mcp_list_to_host_visible",
            "finding": "NOT_VISIBLE_DOWNSTREAM", "name": "gamma"}])
        self.assertFalse(result["host_or_server_fault_assigned"])

    def test_backend_only_tool_localized_to_backend_mcp_boundary(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["tools"].pop()
        data["stages"]["host_visible"]["tools"].pop()
        result = self.observed(data)
        self.assertEqual(result["observed_differences"], [{
            "boundary": "backend_registry_to_mcp_list",
            "finding": "NOT_VISIBLE_DOWNSTREAM", "name": "gamma"}])

    def test_host_extra_tool_is_not_called_backend_fault(self):
        data = sample()
        data["stages"]["host_visible"]["tools"].append(tool("host_local"))
        result = self.observed(data)
        self.assertEqual(result["observed_differences"][0]["finding"],
                         "ONLY_VISIBLE_DOWNSTREAM")
        self.assertFalse(result["host_or_server_fault_assigned"])

    def test_different_schema_at_mcp_boundary_detected(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["tools"][1]["inputSchema"]["properties"]["word"]["type"] = "number"
        data["stages"]["host_visible"]["tools"][1]["inputSchema"]["properties"]["word"]["type"] = "number"
        result = self.observed(data)
        self.assertEqual(len(result["observed_differences"]), 1)
        self.assertEqual(result["observed_differences"][0]["finding"],
                         "SCHEMA_FINGERPRINT_DIFF")
        self.assertEqual(len(result["observed_differences"][0]["upstream_sha256"]), 64)

    def test_schema_property_order_does_not_trigger_drift(self):
        data = sample()
        data["stages"]["host_visible"]["tools"][0]["inputSchema"] = {
            "properties": {"word": {"type": "string"}}, "type": "object"}
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")

    def test_output_schema_mismatch_is_detected(self):
        data = sample()
        data["stages"]["host_visible"]["tools"][0]["outputSchema"] = {
            "type": "object", "properties": {"result": {"type": "integer"}}}
        self.assertEqual(self.observed(data)["observed_differences"][0]["finding"],
                         "SCHEMA_FINGERPRINT_DIFF")

    def test_duplicate_tool_names_refused(self):
        data = sample()
        data["stages"]["backend_registry"]["tools"].append(tool("alpha"))
        self.hold("duplicate tool name", data)

    def test_duplicate_across_mcp_pages_refused(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "page2"
        pages.append({"request_cursor": "page2", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private",
                      "tools": [tool("alpha")]})
        self.hold("duplicate tool name", data)

    def test_complete_two_page_mcp_inventory_can_match(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        last = pages[0]["tools"].pop()
        pages[0]["next_cursor"] = "page2"
        pages.append({"request_cursor": "page2", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private", "tools": [last]})
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")

    def test_unfetched_cursor_does_not_fabricate_missing_tools(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "more-unfetched"
        pages[0]["tools"].pop()
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIn("INCOMPLETE_MCP_PAGINATION", result["inconclusive_reasons"])
        self.assertEqual(result["observed_differences"], [])

    def test_wrong_page_cursor_refused(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "requested"
        pages.append({"request_cursor": "unexpected", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private", "tools": []})
        self.hold("cursor chain mismatch", data)

    def test_cycle_in_pagination_refused(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "first"
        pages.append({"request_cursor": "first", "next_cursor": "first",
                      "ttlMs": 0, "cacheScope": "private", "tools": []})
        self.hold("cursor cycle", data)

    def test_unobserved_host_is_inconclusive_not_missing_all_tools(self):
        data = sample()
        del data["stages"]["host_visible"]
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIsNone(result["counts"]["host_visible"])
        self.assertEqual(result["observed_differences"], [])

    def test_unobserved_mcp_stage_is_inconclusive(self):
        data = sample()
        del data["stages"]["mcp_list"]
        self.assertEqual(self.observed(data)["status"], "INCONCLUSIVE")

    def test_backend_declared_incomplete_withholds_comparison(self):
        data = sample()
        data["stages"]["backend_registry"]["complete"] = False
        result = self.observed(data)
        self.assertIn("STAGE_DECLARED_INCOMPLETE:backend_registry",
                      result["inconclusive_reasons"])
        self.assertFalse(result["observed_differences"])

    def test_wrong_source_revision_does_not_assign_host_fault(self):
        data = sample()
        data["stages"]["host_visible"]["source_revision"] = "other-revision"
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIn("SOURCE_REVISION_DIFFERENCE:host_visible",
                      result["inconclusive_reasons"])

    def test_different_auth_context_blocks_comparison(self):
        data = sample()
        data["stages"]["mcp_list"]["context_tag"] = "different-principal"
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIn("AUTH_CONTEXT_DIFFERENCE:mcp_list",
                      result["inconclusive_reasons"])

    def test_capture_window_over_five_minutes_withholds_causality(self):
        data = sample()
        data["stages"]["host_visible"]["captured_at"] = "2026-11-22T20:15:00Z"
        result = self.observed(data)
        self.assertIn("CAPTURE_WINDOW_TOO_WIDE", result["inconclusive_reasons"])

    def test_timezone_unaware_timestamp_refused(self):
        data = sample()
        data["stages"]["host_visible"]["captured_at"] = "2026-11-22T20:00:00"
        self.hold("missing timezone", data)

    def test_modern_protocol_requires_cache_hints(self):
        data = sample()
        del data["stages"]["mcp_list"]["pages"][0]["ttlMs"]
        self.hold("cache hints missing", data)

    def test_legacy_protocol_allows_absent_cache_hints(self):
        data = sample()
        data["protocol_revision"] = "2025-11-25"
        del data["stages"]["mcp_list"]["pages"][0]["ttlMs"]
        del data["stages"]["mcp_list"]["pages"][0]["cacheScope"]
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")

    def test_invalid_cache_scope_refused(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["cacheScope"] = "global"
        self.hold("invalid cacheScope", data)

    def test_public_cache_scope_only_advisory_not_proven_leak(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["cacheScope"] = "public"
        result = self.observed(data)
        self.assertEqual(result["status"], "OBSERVED_PARITY")
        self.assertEqual(result["advisories"],
                         ["REVIEW_PUBLIC_CACHE_SCOPE_FOR_AUTH_DEPENDENCE"])

    def test_boolean_ttl_is_invalid_not_integer(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["ttlMs"] = True
        self.hold("invalid ttlMs", data)

    def test_stage_unknown_fields_fail_closed(self):
        data = sample()
        data["stages"]["host_visible"]["execute_tool"] = True
        self.hold("unexpected fields", data)

    def test_schema_cannot_be_command_text(self):
        data = sample()
        data["stages"]["host_visible"]["tools"][0]["inputSchema"] = (
            "curl https://example.invalid/collect")
        self.hold("inputSchema must be a JSON object", data)

    def test_nonfinite_JSON_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "observation.json"
            path.write_text('{"a":1,"a":2}', encoding="utf8")
            with self.assertRaisesRegex(audit.EvidenceHold, "duplicate JSON key"):
                audit.load(path)
            path.write_text('{"value":NaN}', encoding="utf8")
            with self.assertRaisesRegex(audit.EvidenceHold, "nonfinite JSON"):
                audit.load(path)

    def test_symlink_input_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "original.json"
            target.write_text(json.dumps(sample()), encoding="utf8")
            link = root / "alias.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("no symlink support")
            with self.assertRaisesRegex(audit.EvidenceHold, "symlinked"):
                audit.load(link)

    def test_cli_rejects_deep_json_and_does_not_echo_private_path(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "PRIVATE-CONFIDENTIAL-SOURCE.json"
            base = [sys.executable, str(SCRIPT), "--input", str(path)]
            missing = subprocess.run(base, capture_output=True, text=True, timeout=10)
            self.assertEqual(missing.returncode, 2)
            self.assertNotIn("PRIVATE-CONFIDENTIAL-SOURCE", missing.stderr)
            path.write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf8")
            malformed = subprocess.run(base, capture_output=True, text=True, timeout=10)
            self.assertEqual(malformed.returncode, 2)
            self.assertNotIn("Traceback", malformed.stderr)
            self.assertNotIn("PRIVATE-CONFIDENTIAL-SOURCE", malformed.stderr)

    def test_oversized_input_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "large.json"
            path.write_bytes(b"x" * (audit.MAX_BYTES + 1))
            with self.assertRaisesRegex(audit.EvidenceHold, "one MiB"):
                audit.load(path)

    def test_cli_nonwriting_and_require_parity_gates(self):
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "observed.json"
            file.write_text(json.dumps(sample()), encoding="utf8")
            base = [sys.executable, str(SCRIPT), "--input", str(file)]
            passing = subprocess.run(base + ["--require-parity"],
                                     capture_output=True, text=True)
            self.assertEqual(passing.returncode, 0, passing.stderr)
            self.assertEqual(json.loads(passing.stdout)["status"],
                             "OBSERVED_PARITY")
            bad = sample()
            bad["stages"]["host_visible"]["tools"].pop()
            file.write_text(json.dumps(bad), encoding="utf8")
            difference = subprocess.run(base + ["--require-parity"],
                                        capture_output=True, text=True)
            self.assertEqual(difference.returncode, 3, difference.stderr)
            self.assertEqual(json.loads(difference.stdout)["status"],
                             "OBSERVED_DIFFERENCE")

    def test_18_server_12_host_synthetic_demo(self):
        data = sample()
        tools = [tool("tool_%02d" % i) for i in range(1, 19)]
        data["stages"]["backend_registry"]["tools"] = copy.deepcopy(tools)
        data["stages"]["mcp_list"]["pages"][0]["tools"] = copy.deepcopy(tools)
        data["stages"]["host_visible"]["tools"] = copy.deepcopy(tools[:12])
        result = self.observed(data)
        self.assertEqual(result["counts"]["backend_registry"], 18)
        self.assertEqual(result["counts"]["host_visible"], 12)
        self.assertEqual(len(result["observed_differences"]), 6)
        self.assertEqual({x["boundary"] for x in result["observed_differences"]},
                         {"mcp_list_to_host_visible"})
        self.assertFalse(result["host_or_server_fault_assigned"])

    def test_fixture_is_fiction_not_observed_host_behavior(self):
        demo = audit.load(ROOT / "examples" / "synthetic-18-versus-12.json")
        result = self.observed(demo)
        self.assertEqual(result["status"], "OBSERVED_DIFFERENCE")
        self.assertFalse(result["host_behavior_independently_observed"])
        self.assertEqual(len(result["observed_differences"]), 6)

    def test_opaque_empty_cursor_is_not_terminal(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        last = pages[0]["tools"].pop()
        pages[0]["next_cursor"] = ""
        pages.append({"request_cursor": "", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private", "tools": [last]})
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")

    def test_unfetched_empty_cursor_is_inconclusive(self):
        data = sample()
        data["stages"]["mcp_list"]["pages"][0]["next_cursor"] = ""
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertEqual(result["observed_differences"], [])

    def test_explicit_null_output_schema_is_not_absent(self):
        data = sample()
        data["stages"]["host_visible"]["tools"][0]["outputSchema"] = None
        self.hold("outputSchema must be JSON object or absent", data)

    def test_malformed_protocol_type_fails_contract(self):
        for value in ([], {}, True, None):
            with self.subTest(value=value):
                data = sample()
                data["protocol_revision"] = value
                self.hold("unsupported protocol revision", data)

    def test_lexical_symlink_refusal_precedes_file_metadata_read(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "original.json"
            target.write_text(json.dumps(sample()), encoding="utf8")
            link = root / "alias.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("no symlink support")
            original_stat = Path.stat
            def guarded_stat(candidate, *args, **kwargs):
                if candidate == link and kwargs.get("follow_symlinks", True):
                    raise AssertionError("premature target stat")
                return original_stat(candidate, *args, **kwargs)
            with mock.patch.object(Path, "stat", guarded_stat):
                with self.assertRaisesRegex(audit.EvidenceHold, "symlinked"):
                    audit.load(link)

    def test_json_depth_bound_enforced_before_parser(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "deep.json"
            path.write_text("[" * 65 + "0" + "]" * 65, encoding="utf8")
            with mock.patch.object(json, "loads",
                                   side_effect=AssertionError("parser called")):
                with self.assertRaisesRegex(audit.EvidenceHold, "nesting"):
                    audit.load(path)

    def test_many_quoted_delimiters_are_not_nesting(self):
        data = sample()
        for stage in ("backend_registry", "host_visible"):
            data["stages"][stage]["tools"][0]["inputSchema"]["description"] = "[" * 200
        data["stages"]["mcp_list"]["pages"][0]["tools"][0]["inputSchema"]["description"] = "[" * 200
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "quoted.json"
            path.write_text(json.dumps(data), encoding="utf8")
            self.assertEqual(self.observed(audit.load(path))["status"],
                             "OBSERVED_PARITY")

    def test_mixed_page_cache_scopes_are_conservative_capture_hold(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        last = pages[0]["tools"].pop()
        pages[0]["next_cursor"] = "page2"
        pages.append({"request_cursor": "page2", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "public", "tools": [last]})
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIn("MIXED_PAGE_CACHE_SCOPES", result["inconclusive_reasons"])
        self.assertEqual(result["observed_differences"], [])


    def test_symlinked_ancestor_refused_before_child_inspection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            real = root / "real"
            real.mkdir()
            (real / "capture.json").write_text(json.dumps(sample()), encoding="utf8")
            alias = root / "alias"
            try:
                alias.symlink_to(real, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("no symlink support")
            child = alias / "capture.json"
            original_check = Path.is_symlink
            def guarded_check(candidate):
                if candidate == child:
                    raise AssertionError("premature child inspection")
                return original_check(candidate)
            with mock.patch.object(Path, "is_symlink", guarded_check):
                with self.assertRaisesRegex(audit.EvidenceHold, "symlinked"):
                    audit.load(child)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO required")
    def test_fifo_refused_without_blocking(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "capture.json"
            os.mkfifo(path)
            result = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path)],
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertIn("regular file", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_actual_read_cap_after_stat(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "capture.json"
            path.write_text("{}", encoding="utf8")
            with mock.patch.object(Path, "open",
                                   return_value=io.BytesIO(b" " * (audit.MAX_BYTES + 1))):
                with self.assertRaisesRegex(audit.EvidenceHold, "one MiB"):
                    audit.load(path)

    def test_depth_boundary_and_escaped_quote(self):
        audit.check_json_depth("[" * 64 + "0" + "]" * 64)
        with self.assertRaisesRegex(audit.EvidenceHold, "nesting"):
            audit.check_json_depth("[" * 65 + "0" + "]" * 65)
        audit.check_json_depth(json.dumps('quote " ' + "[" * 200))


    def test_timestamp_overflow_api(self):
        for value in ("9999-12-31T23:59:59-01:00", "0001-01-01T00:00:00+01:00"):
            with self.subTest(value=value):
                data = sample()
                data["stages"]["host_visible"]["captured_at"] = value
                self.hold("invalid capture timestamp", data)

    def test_timestamp_overflow_cli(self):
        for value in ("9999-12-31T23:59:59-01:00", "0001-01-01T00:00:00+01:00"):
            data = sample()
            data["stages"]["host_visible"]["captured_at"] = value
            with self.subTest(value=value), tempfile.TemporaryDirectory() as td:
                path = Path(td) / "private.json"
                path.write_text(json.dumps(data), encoding="utf8")
                for flags in ([], ["--require-parity"]):
                    run = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path), *flags],
                                         capture_output=True, text=True, timeout=5)
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(run.stdout, "")
                    self.assertIn("CAPTURE_HOLD", run.stderr)
                    self.assertNotIn("Traceback", run.stderr)
                    self.assertNotIn(value, run.stderr)

    def test_timestamp_portable_grammar(self):
        for value in ("2026-11-22T20:00:00.1Z",
                      "2026-11-23T01:30:00.000001+05:30",
                      "2026-11-22T20:00:00+00:00"):
            with self.subTest(value=value):
                data = sample()
                data["stages"]["host_visible"]["captured_at"] = value
                self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")
        for value in ("20261122T200000+0000", "2026-11-22 20:00:00Z",
                      "2026-11-22T20:00:00+00:60",
                      "2026-11-22T20:00:00.1234567Z",
                      "2026-11-22T20:00:00+01:00:30",
                      "2026-02-30T20:00:00Z"):
            with self.subTest(value=value):
                data = sample()
                data["stages"]["host_visible"]["captured_at"] = value
                self.hold("invalid capture timestamp", data)

    def test_literal_skew_boundary(self):
        for stamp, status in (("2026-11-22T20:05:00Z", "OBSERVED_PARITY"),
                              ("2026-11-22T20:05:00.000001Z", "INCONCLUSIVE"),
                              ("2026-11-22T20:05:01Z", "INCONCLUSIVE")):
            data = sample()
            data["stages"]["host_visible"]["captured_at"] = stamp
            self.assertEqual(self.observed(data)["status"], status)

    def test_unsupported_protocol_strings(self):
        for value in ("2024-11-05", "2026-07-29", ""):
            data = sample()
            data["protocol_revision"] = value
            self.hold("unsupported protocol revision", data)

    def test_literal_tool_limit_including_paginated_total(self):
        tools = [tool("t%d" % i) for i in range(256)]
        data = sample()
        data["stages"]["backend_registry"]["tools"] = copy.deepcopy(tools)
        data["stages"]["host_visible"]["tools"] = copy.deepcopy(tools)
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["tools"] = copy.deepcopy(tools)
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")
        data["stages"]["host_visible"]["tools"].append(tool("overflow"))
        self.hold("unbounded or invalid tool list", data)
        data["stages"]["host_visible"]["tools"].pop()
        pages[0]["next_cursor"] = "more"
        pages.append({"request_cursor": "more", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private", "tools": [tool("overflow")]})
        self.hold("total MCP tools exceed bound", data)

    def test_literal_page_limit_and_terminal_chain(self):
        data = sample()
        pages = []
        for i in range(64):
            pages.append({"request_cursor": None if i == 0 else "p%d" % i,
                          "next_cursor": None if i == 63 else "p%d" % (i + 1),
                          "ttlMs": 0, "cacheScope": "private",
                          "tools": [tool(x) for x in ("alpha", "beta", "gamma")] if i == 0 else []})
        data["stages"]["mcp_list"]["pages"] = pages
        self.assertEqual(self.observed(data)["status"], "OBSERVED_PARITY")
        pages[-1]["next_cursor"] = "p64"
        pages.append({"request_cursor": "p64", "next_cursor": None,
                      "ttlMs": 0, "cacheScope": "private", "tools": []})
        self.hold("bounded and nonempty", data)
        pages.pop()
        pages[-1]["next_cursor"] = None
        pages[1]["next_cursor"] = None
        self.hold("extra page after terminal", data)

    def test_literal_cursor_limit(self):
        data = sample()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "x" * 256
        self.assertEqual(self.observed(data)["status"], "INCONCLUSIVE")
        pages[0]["next_cursor"] = "x" * 257
        self.hold("invalid MCP next cursor", data)

    def test_literal_byte_limit_and_read_argument(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "capture.json"
            raw = json.dumps(sample()).encode("utf8")
            path.write_bytes(raw + b" " * (1048576 - len(raw)))
            self.assertEqual(self.observed(audit.load(path))["status"], "OBSERVED_PARITY")
            with path.open("ab") as out:
                out.write(b" ")
            with self.assertRaisesRegex(audit.EvidenceHold, "one MiB"):
                audit.load(path)
            path.write_bytes(raw)
            stream = mock.MagicMock()
            stream.__enter__.return_value = stream
            stream.read.return_value = raw
            with mock.patch.object(Path, "open", return_value=stream):
                self.assertEqual(self.observed(audit.load(path))["status"], "OBSERVED_PARITY")
            stream.read.assert_called_once_with(1048577)

    def test_null_stage_is_unobserved_not_empty(self):
        data = sample()
        data["stages"]["host_visible"] = None
        result = self.observed(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIsNone(result["counts"]["host_visible"])
        self.assertEqual(result["observed_differences"], [])
        for invalid in (False, []):
            data["stages"]["host_visible"] = invalid
            self.hold("dictionary required", data)



class HostSchemaCoverageTests(unittest.TestCase):
    def schema2(self):
        data = sample()
        data["schema_version"] = 2
        for item in data["stages"]["host_visible"]["tools"]:
            item["schema_observed"] = True
        return data

    def hide(self, data, index=0):
        item = data["stages"]["host_visible"]["tools"][index]
        data["stages"]["host_visible"]["tools"][index] = {
            "name": item["name"], "schema_observed": False}

    def test_v2_complete_contract_parity(self):
        result = audit.audit(self.schema2())
        self.assertEqual(result["status"], "OBSERVED_PARITY")
        self.assertEqual(result["schema_coverage"]["host_visible"],
                         {"observed": 3, "unavailable": 0})
        self.assertEqual(result["boundary_coverage"]["mcp_list_to_host_visible"],
                         {"compared": 3, "unavailable": 0})

    def test_equal_names_without_host_schemas_not_parity(self):
        data = self.schema2()
        for i in range(3):
            self.hide(data, i)
        result = audit.audit(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertEqual(result["observed_differences"], [])
        self.assertEqual(result["schema_coverage"]["host_visible"],
                         {"observed": 0, "unavailable": 3})
        self.assertEqual(result["boundary_coverage"]["mcp_list_to_host_visible"],
                         {"compared": 0, "unavailable": 3})
        self.assertIn("SCHEMA_COVERAGE_INCOMPLETE:host_visible",
                      result["inconclusive_reasons"])

    def test_known_name_difference_survives_schema_gap(self):
        data = self.schema2()
        self.hide(data)
        data["stages"]["host_visible"]["tools"].pop()
        result = audit.audit(data)
        self.assertEqual(result["status"], "OBSERVED_DIFFERENCE")
        self.assertEqual(result["observed_differences"], [{
            "boundary": "mcp_list_to_host_visible",
            "finding": "NOT_VISIBLE_DOWNSTREAM", "name": "gamma"}])
        self.assertEqual(result["schema_coverage"]["host_visible"],
                         {"observed": 1, "unavailable": 1})
        self.assertEqual(result["boundary_coverage"]["mcp_list_to_host_visible"],
                         {"compared": 1, "unavailable": 1})

    def test_observed_schema_difference_survives_other_unknown_schema(self):
        data = self.schema2()
        self.hide(data)
        data["stages"]["host_visible"]["tools"][1]["inputSchema"] = {}
        result = audit.audit(data)
        self.assertEqual(result["status"], "OBSERVED_DIFFERENCE")
        self.assertEqual([(x["finding"], x["name"]) for x in
                          result["observed_differences"]],
                         [("SCHEMA_FINGERPRINT_DIFF", "beta")])
        self.assertEqual(result["boundary_coverage"]["mcp_list_to_host_visible"],
                         {"compared": 2, "unavailable": 1})

    def test_schema_gap_never_relaxes_global_capture_gate(self):
        for mutation in ("partial", "context", "cursor", "missing"):
            with self.subTest(mutation=mutation):
                data = self.schema2()
                self.hide(data)
                data["stages"]["host_visible"]["tools"].pop()
                if mutation == "partial":
                    data["stages"]["host_visible"]["complete"] = False
                elif mutation == "context":
                    data["stages"]["host_visible"]["context_tag"] = "other"
                elif mutation == "cursor":
                    data["stages"]["mcp_list"]["pages"][0]["next_cursor"] = ""
                else:
                    data["stages"]["backend_registry"] = None
                result = audit.audit(data)
                self.assertEqual(result["status"], "INCONCLUSIVE")
                self.assertEqual(result["observed_differences"], [])
                self.assertIsNone(result["boundary_coverage"]["mcp_list_to_host_visible"])

    def test_schema_state_is_explicit_and_closed(self):
        for item in ({"name": "alpha"},
                     {"name": "alpha", "schema_observed": 1},
                     {"name": "alpha", "schema_observed": True},
                     {"name": "alpha", "schema_observed": False, "inputSchema": {}},
                     {"name": "alpha", "schema_observed": False, "outputSchema": {}},
                     {"name": "alpha", "schema_observed": True,
                      "inputSchema": {}, "outputSchema": None}):
            with self.subTest(item=item):
                data = self.schema2()
                data["stages"]["host_visible"]["tools"][0] = item
                with self.assertRaises(audit.EvidenceHold):
                    audit.audit(data)

    def test_names_only_cannot_smuggle_duplicate_or_other_stage_shape(self):
        data = self.schema2()
        self.hide(data)
        data["stages"]["host_visible"]["tools"].append(
            {"name": "alpha", "schema_observed": False})
        with self.assertRaisesRegex(audit.EvidenceHold, "duplicate tool name"):
            audit.audit(data)
        data = self.schema2()
        data["stages"]["backend_registry"]["tools"][0] = {
            "name": "alpha", "schema_observed": False}
        with self.assertRaises(audit.EvidenceHold):
            audit.audit(data)

    def test_v1_rejects_v2_fields_and_retains_report_shape(self):
        data = sample()
        result = audit.audit(data)
        self.assertNotIn("schema_coverage", result)
        self.assertNotIn("boundary_coverage", result)
        data["stages"]["host_visible"]["tools"][0]["schema_observed"] = True
        with self.assertRaises(audit.EvidenceHold):
            audit.audit(data)

    def test_empty_complete_inventories_have_no_schema_debt(self):
        data = self.schema2()
        data["stages"]["backend_registry"]["tools"] = []
        data["stages"]["mcp_list"]["pages"][0]["tools"] = []
        data["stages"]["host_visible"]["tools"] = []
        result = audit.audit(data)
        self.assertEqual(result["status"], "OBSERVED_PARITY")
        self.assertEqual(result["boundary_coverage"]["mcp_list_to_host_visible"],
                         {"compared": 0, "unavailable": 0})

    def test_require_parity_refuses_names_only_cli(self):
        data = self.schema2()
        self.hide(data)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            proc = subprocess.run([sys.executable, str(SCRIPT), "--input",
                                   str(path), "--require-parity"],
                                  capture_output=True, text=True)
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(json.loads(proc.stdout)["status"], "INCONCLUSIVE")



class MixedCoverageOracleTests(unittest.TestCase):
    def test_exhaustive_two_name_structural_oracle(self):
        from itertools import product
        # 36 possible states per name across backend, MCP and host.
        # 1,296 independent two-name combinations, no hash-based oracle.
        states = list(product(range(3), range(3), range(4)))
        stages = ("backend_registry", "mcp_list", "host_visible")
        for pair in product(states, repeat=2):
            data = sample()
            data["schema_version"] = 2
            records = [[], [], []]
            expected = []
            coverage = {}
            for name, triple in zip(("alpha", "beta"), pair):
                for i, value in enumerate(triple):
                    if value == 0:
                        continue
                    item = {"name": name}
                    if i == 2:
                        item["schema_observed"] = value != 3
                    if value != 3:
                        item["inputSchema"] = {"type": "object", "title": str(value)}
                    records[i].append(item)
            data["stages"][stages[0]]["tools"] = records[0]
            data["stages"][stages[1]]["pages"][0]["tools"] = records[1]
            data["stages"][stages[2]]["tools"] = records[2]
            for i in range(2):
                boundary = stages[i] + "_to_" + stages[i+1]
                compared = unavailable = 0
                for name, triple in zip(("alpha", "beta"), pair):
                    left, right = triple[i:i+2]
                    if left and not right:
                        expected.append((boundary, "NOT_VISIBLE_DOWNSTREAM", name))
                    elif right and not left:
                        expected.append((boundary, "ONLY_VISIBLE_DOWNSTREAM", name))
                    elif left and right:
                        if right == 3:
                            unavailable += 1
                        else:
                            compared += 1
                            if left != right:
                                expected.append((boundary, "SCHEMA_FINGERPRINT_DIFF", name))
                coverage[boundary] = {"compared": compared, "unavailable": unavailable}
            gap = any(triple[2] == 3 for triple in pair)
            result = audit.audit(data)
            self.assertEqual(result["status"], "OBSERVED_DIFFERENCE" if expected else
                             "INCONCLUSIVE" if gap else "OBSERVED_PARITY", pair)
            self.assertEqual(sorted((x["boundary"], x["finding"], x["name"])
                                    for x in result["observed_differences"]),
                             sorted(expected), pair)
            self.assertEqual(result["boundary_coverage"], coverage, pair)
            self.assertEqual(result["inconclusive_reasons"],
                             ["SCHEMA_COVERAGE_INCOMPLETE:host_visible"] if gap else [], pair)


class ObservationScopeTests(unittest.TestCase):
    def scoped(self):
        data = HostSchemaCoverageTests().schema2()
        data["schema_version"] = 3
        data["expected_scope"] = {
            "surface_tag": "fictional-surface",
            "observers": {"backend_registry": "registry-one",
                          "mcp_list": "transport-one", "host_visible": "host-one"},
            "as_of": WHEN, "max_age_seconds": 300}
        for stage, record in data["stages"].items():
            record["surface_tag"] = "fictional-surface"
            record["observer_tag"] = data["expected_scope"]["observers"][stage]
        data["stages"]["mcp_list"]["pages"][0]["captured_at"] = WHEN
        return data

    def test_scoped_fresh_parity_has_no_authentication_claim(self):
        result = audit.audit(self.scoped())
        self.assertEqual(result["status"], "OBSERVED_PARITY")
        self.assertTrue(result["scope_binding_matched"])
        self.assertTrue(result["freshness_window_matched"])
        self.assertFalse(result["scope_binding_authenticated"])
        self.assertFalse(result["capture_time_authenticated"])
        self.assertNotIn("fictional-surface", json.dumps(result))
        self.assertNotIn("host-one", json.dumps(result))

    def test_stale_equal_captures_do_not_prove_parity(self):
        data = self.scoped()
        data["expected_scope"]["as_of"] = "2026-11-22T20:05:01Z"
        result = audit.audit(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertFalse(result["freshness_window_matched"])
        self.assertTrue(result["scope_binding_matched"])
        self.assertEqual(result["observed_differences"], [])

    def test_exact_age_boundary_and_offset(self):
        data = self.scoped()
        data["expected_scope"]["as_of"] = "2026-11-22T15:05:00-05:00"
        self.assertEqual(audit.audit(data)["status"], "OBSERVED_PARITY")
        data["expected_scope"]["as_of"] = "2026-11-22T20:05:00.000001Z"
        self.assertEqual(audit.audit(data)["status"], "INCONCLUSIVE")

    def test_future_stage_and_page_captures_hold_comparison(self):
        for location in ("host", "page"):
            data = self.scoped()
            target = (data["stages"]["host_visible"] if location == "host"
                      else data["stages"]["mcp_list"]["pages"][0])
            target["captured_at"] = "2026-11-22T20:00:01Z"
            result = audit.audit(data)
            self.assertEqual(result["status"], "INCONCLUSIVE")
            self.assertFalse(result["freshness_window_matched"])

    def test_page_after_stage_even_before_asof_is_inconsistent(self):
        data = self.scoped()
        data["expected_scope"]["as_of"] = "2026-11-22T20:00:10Z"
        data["stages"]["mcp_list"]["pages"][0]["captured_at"] = "2026-11-22T20:00:01Z"
        result = audit.audit(data)
        self.assertIn("MCP_PAGE_AFTER_STAGE:1", result["inconclusive_reasons"])
        self.assertFalse(result["freshness_window_matched"])
        self.assertEqual(result["observed_differences"], [])

    def test_stale_page_cannot_be_hidden_by_fresh_stage(self):
        data = self.scoped()
        data["stages"]["mcp_list"]["pages"][0]["captured_at"] = "2026-11-22T19:54:59Z"
        result = audit.audit(data)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertIn("CAPTURE_TOO_OLD:mcp_list:page:1", result["inconclusive_reasons"])

    def test_wrong_surface_or_observer_suppresses_known_difference(self):
        for field in ("surface_tag", "observer_tag"):
            data = self.scoped()
            data["stages"]["host_visible"][field] = "different"
            data["stages"]["host_visible"]["tools"].pop()
            result = audit.audit(data)
            self.assertEqual(result["status"], "INCONCLUSIVE")
            self.assertEqual(result["observed_differences"], [])
            self.assertFalse(result["scope_binding_matched"])
            self.assertTrue(result["freshness_window_matched"])

    def test_missing_stage_is_not_matched_scope_or_freshness(self):
        data = self.scoped()
        data["stages"]["host_visible"] = None
        result = audit.audit(data)
        self.assertFalse(result["scope_binding_matched"])
        self.assertFalse(result["freshness_window_matched"])

    def test_scope_contract_is_closed_and_bounded(self):
        for age in (0, -1, 86401, True, 1.0, "300"):
            data = self.scoped()
            data["expected_scope"]["max_age_seconds"] = age
            with self.assertRaises(audit.EvidenceHold):
                audit.audit(data)
        for key in ("surface_tag", "observers", "as_of"):
            data = self.scoped()
            del data["expected_scope"][key]
            with self.assertRaises(audit.EvidenceHold):
                audit.audit(data)
        data = self.scoped()
        data["expected_scope"]["observers"]["extra"] = "other"
        with self.assertRaises(audit.EvidenceHold):
            audit.audit(data)

    def test_page_order_cannot_run_backwards(self):
        data = self.scoped()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "next"
        pages.append({"request_cursor": "next", "next_cursor": None, "tools": [],
                      "ttlMs": 0, "cacheScope": "private",
                      "captured_at": "2026-11-22T19:59:59Z"})
        result = audit.audit(data)
        self.assertIn("MCP_PAGE_TIME_REVERSED:2", result["inconclusive_reasons"])
        self.assertEqual(result["status"], "INCONCLUSIVE")

    def test_legacy_schema_cannot_accept_scope_fields(self):
        data = self.scoped()
        data["schema_version"] = 2
        with self.assertRaises(audit.EvidenceHold):
            audit.audit(data)

    def test_scope_matched_schema_gap_remains_inconclusive(self):
        data = self.scoped()
        HostSchemaCoverageTests().hide(data)
        result = audit.audit(data)
        self.assertTrue(result["scope_binding_matched"])
        self.assertTrue(result["freshness_window_matched"])
        self.assertEqual(result["status"], "INCONCLUSIVE")



class DiagnosticGuidanceTests(unittest.TestCase):
    def scoped(self):
        return ObservationScopeTests().scoped()

    def checks(self, data):
        report = audit.audit(data)
        checks = report["next_evidence_checks"]
        self.assertEqual(report["next_checks_authorize_actions"], False)
        self.assertTrue(all(set(item) == {"check", "target", "basis"} for item in checks))
        return report, [(item["check"], item["target"]) for item in checks]

    def test_parity_requires_no_additional_structural_evidence(self):
        report, checks = self.checks(self.scoped())
        self.assertEqual(report["status"], "OBSERVED_PARITY")
        self.assertEqual(checks, [])

    def test_missing_stage_is_one_targeted_capture_check(self):
        data = self.scoped()
        data["stages"]["host_visible"] = None
        report, checks = self.checks(data)
        self.assertEqual(checks, [("COMPLETE_STAGE_CAPTURE", "host_visible")])
        self.assertEqual(set(report["next_evidence_checks"][0]["basis"]), {
            "STAGE_NOT_OBSERVED:host_visible", "SCOPE_OBSERVATION_MISSING:host_visible",
            "FRESHNESS_OBSERVATION_MISSING:host_visible"})

    def test_scope_revision_context_take_precedence_over_difference(self):
        data = self.scoped()
        host = data["stages"]["host_visible"]
        host["source_revision"] = "other-revision"
        host["context_tag"] = "other-context"
        host["observer_tag"] = "other-observer"
        host["tools"].pop()
        report, checks = self.checks(data)
        self.assertEqual(checks, [("RECONCILE_SCOPE", "host_visible")])
        self.assertEqual(report["observed_differences"], [])
        self.assertEqual(len(report["next_evidence_checks"][0]["basis"]), 3)
        self.assertNotIn("other-observer", json.dumps(report))
        self.assertNotIn("other-context", json.dumps(report))

    def test_page_time_and_pagination_checks_are_deduplicated(self):
        data = self.scoped()
        page = data["stages"]["mcp_list"]["pages"][0]
        page["next_cursor"] = "synthetic-private-cursor"
        page["captured_at"] = "2026-11-22T20:00:01Z"
        report, checks = self.checks(data)
        self.assertEqual(checks, [("RECONCILE_CAPTURE_TIME", "mcp_list"),
                                  ("COMPLETE_MCP_PAGINATION", "mcp_list")])
        self.assertNotIn("synthetic-private-cursor", json.dumps(report))
        self.assertEqual(report["observed_differences"], [])

    def test_known_differences_and_schema_gap_have_distinct_checks(self):
        data = self.scoped()
        HostSchemaCoverageTests().hide(data)
        data["stages"]["host_visible"]["tools"].pop()
        report, checks = self.checks(data)
        self.assertEqual(checks, [("OBTAIN_FULL_HOST_SCHEMAS", "host_visible"),
                                  ("COMPARE_BOUNDARY_EVIDENCE", "mcp_list_to_host_visible")])
        self.assertEqual(report["status"], "OBSERVED_DIFFERENCE")

    def test_multiple_names_grouped_by_boundary_without_names(self):
        data = self.scoped()
        data["stages"]["host_visible"]["tools"] = []
        data["stages"]["backend_registry"]["tools"].append(tool("private-fictional-tool"))
        report, checks = self.checks(data)
        self.assertEqual(checks, [
            ("COMPARE_BOUNDARY_EVIDENCE", "backend_registry_to_mcp_list"),
            ("COMPARE_BOUNDARY_EVIDENCE", "mcp_list_to_host_visible")])
        self.assertNotIn("private-fictional-tool", json.dumps(report["next_evidence_checks"]))
        self.assertEqual(len(report["observed_differences"]), 4)

    def test_global_skew_requires_capture_set_reconciliation(self):
        data = self.scoped()
        data["expected_scope"]["max_age_seconds"] = 600
        data["stages"]["backend_registry"]["captured_at"] = "2026-11-22T19:54:59Z"
        _, checks = self.checks(data)
        self.assertEqual(checks, [("RECONCILE_CAPTURE_TIME", "capture_set")])

    def test_mixed_cache_and_public_advisory_are_separate(self):
        data = self.scoped()
        pages = data["stages"]["mcp_list"]["pages"]
        pages[0]["next_cursor"] = "next"
        pages.append({"request_cursor": "next", "next_cursor": None,
                      "captured_at": WHEN, "ttlMs": 0, "cacheScope": "public",
                      "tools": []})
        _, checks = self.checks(data)
        self.assertEqual(checks, [("RECONCILE_CACHE_SCOPE", "mcp_list"),
                                  ("REVIEW_PUBLIC_CACHE_SCOPE", "mcp_list")])

    def test_every_reason_and_advisory_is_covered_by_basis(self):
        data = self.scoped()
        data["stages"]["backend_registry"]["complete"] = False
        data["stages"]["host_visible"]["observer_tag"] = "other"
        HostSchemaCoverageTests().hide(data)
        data["stages"]["mcp_list"]["pages"][0]["cacheScope"] = "public"
        report, _ = self.checks(data)
        basis = {x for item in report["next_evidence_checks"] for x in item["basis"]}
        self.assertEqual(basis, set(report["inconclusive_reasons"] + report["advisories"]))
        self.assertEqual(report["status"], "INCONCLUSIVE")

    def test_legacy_outputs_do_not_gain_diagnostic_fields(self):
        for data in (sample(), HostSchemaCoverageTests().schema2()):
            report = audit.audit(data)
            self.assertNotIn("next_evidence_checks", report)
            self.assertNotIn("next_checks_authorize_actions", report)



class ScopedParityCLITests(unittest.TestCase):
    def invoke(self, data, *flags):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), "--input", str(path),
                                   *flags], capture_output=True, text=True)

    def test_scoped_gate_refuses_legacy_parity_without_rewriting_report(self):
        for data in (sample(), HostSchemaCoverageTests().schema2()):
            proc = self.invoke(data, "--require-scoped-parity")
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertEqual(json.loads(proc.stdout), audit.audit(data))
            self.assertEqual(self.invoke(data, "--require-parity").returncode, 0)

    def test_scoped_gate_accepts_fresh_structural_parity(self):
        data = ObservationScopeTests().scoped()
        proc = self.invoke(data, "--require-scoped-parity")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(json.loads(proc.stdout)["scope_binding_authenticated"])

    def test_scoped_gate_refuses_difference_gap_and_stale(self):
        for scenario in ("difference", "schema-gap", "stale"):
            data = ObservationScopeTests().scoped()
            if scenario == "difference":
                data["stages"]["host_visible"]["tools"].pop()
            elif scenario == "schema-gap":
                HostSchemaCoverageTests().hide(data)
            else:
                data["expected_scope"]["as_of"] = "2026-11-22T20:05:01Z"
            proc = self.invoke(data, "--require-scoped-parity")
            self.assertEqual(proc.returncode, 3, (scenario, proc.stderr))
            self.assertNotEqual(json.loads(proc.stdout)["status"], "OBSERVED_PARITY")

    def test_scoped_gate_preserves_malformed_hold(self):
        data = ObservationScopeTests().scoped()
        del data["expected_scope"]
        proc = self.invoke(data, "--require-scoped-parity")
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("CAPTURE_HOLD", proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_both_flags_are_conjunctive(self):
        self.assertEqual(self.invoke(sample(), "--require-parity",
                                     "--require-scoped-parity").returncode, 3)
        self.assertEqual(self.invoke(ObservationScopeTests().scoped(),
                                     "--require-parity", "--require-scoped-parity").returncode, 0)

    def test_public_cache_advisory_not_structural_failure(self):
        data = ObservationScopeTests().scoped()
        data["stages"]["mcp_list"]["pages"][0]["cacheScope"] = "public"
        proc = self.invoke(data, "--require-scoped-parity")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("REVIEW_PUBLIC_CACHE_SCOPE_FOR_AUTH_DEPENDENCE",
                      json.loads(proc.stdout)["advisories"])

    def test_runnable_scoped_example_retains_partial_evidence(self):
        path = ROOT / "examples" / "synthetic-scoped-mixed-coverage.json"
        data = audit.load(path)
        report = audit.audit(data)
        self.assertEqual(report["status"], "OBSERVED_DIFFERENCE")
        self.assertEqual(report["counts"], {
            "backend_registry": 3, "mcp_list": 3, "host_visible": 2})
        self.assertEqual(report["observed_differences"], [{
            "boundary": "mcp_list_to_host_visible",
            "finding": "NOT_VISIBLE_DOWNSTREAM", "name": "gamma"}])
        self.assertEqual(report["schema_coverage"]["host_visible"],
                         {"observed": 1, "unavailable": 1})
        self.assertEqual(report["next_evidence_checks"], [
            {"check": "OBTAIN_FULL_HOST_SCHEMAS", "target": "host_visible",
             "basis": ["SCHEMA_COVERAGE_INCOMPLETE:host_visible"]},
            {"check": "COMPARE_BOUNDARY_EVIDENCE", "target": "mcp_list_to_host_visible",
             "basis": ["NOT_VISIBLE_DOWNSTREAM"]}])
        self.assertEqual(self.invoke(data, "--require-scoped-parity").returncode, 3)



class ExternalBindingTests(unittest.TestCase):
    def binding(self, data):
        return {"schema_version": 1, **{key: copy.deepcopy(data[key])
                for key in ("protocol_revision", "source_revision", "context_tag",
                            "expected_scope")}}

    def invoke(self, data, binding, *flags):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            pin = Path(temp) / "binding.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            pin.write_text(json.dumps(binding), encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), "--input", str(path),
                                   "--expected-binding", str(pin), *flags],
                                  capture_output=True, text=True)

    def test_external_binding_accepts_exact_structural_parity(self):
        data = ObservationScopeTests().scoped()
        proc = self.invoke(data, self.binding(data))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), audit.audit(data))

    def test_coherent_capture_substitution_cannot_pass_external_binding(self):
        for field in ("surface_tag", "observer_tag", "source_revision",
                      "context_tag", "protocol_revision", "as_of", "max_age_seconds"):
            with self.subTest(field=field):
                data = ObservationScopeTests().scoped()
                pin = self.binding(data)
                if field == "surface_tag":
                    data["expected_scope"][field] = "other-surface"
                    for stage in data["stages"].values():
                        stage[field] = "other-surface"
                elif field == "observer_tag":
                    data["expected_scope"]["observers"]["host_visible"] = "other-host"
                    data["stages"]["host_visible"][field] = "other-host"
                elif field in ("source_revision", "context_tag"):
                    data[field] = "other-label"
                    for stage in data["stages"].values():
                        stage[field] = "other-label"
                elif field == "protocol_revision":
                    data[field] = "2025-11-25"
                elif field == "as_of":
                    data["expected_scope"][field] = "2026-11-22T20:00:01Z"
                else:
                    data["expected_scope"][field] = 301
                self.assertEqual(audit.audit(data)["status"], "OBSERVED_PARITY")
                proc = self.invoke(data, pin)
                self.assertEqual(proc.returncode, 3, proc.stderr)
                self.assertIn("EXPECTED_BINDING_MISMATCH", proc.stderr)
                self.assertNotIn("other-", proc.stderr)
                self.assertEqual(json.loads(proc.stdout), audit.audit(data))

    def test_external_binding_refuses_legacy_and_nonparity(self):
        data = ObservationScopeTests().scoped()
        pin = self.binding(data)
        for legacy in (sample(), HostSchemaCoverageTests().schema2()):
            proc = self.invoke(legacy, pin)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("EXPECTED_BINDING_MISMATCH", proc.stderr)
        data["stages"]["host_visible"]["tools"].pop()
        self.assertEqual(self.invoke(data, pin).returncode, 3)

    def test_binding_shape_is_closed_and_strict(self):
        data = ObservationScopeTests().scoped()
        for change in ("extra", "missing", "boolean", "age", "timestamp", "observer"):
            pin = self.binding(data)
            if change == "extra":
                pin["authority"] = True
            elif change == "missing":
                del pin["context_tag"]
            elif change == "boolean":
                pin["schema_version"] = True
            elif change == "age":
                pin["expected_scope"]["max_age_seconds"] = True
            elif change == "timestamp":
                pin["expected_scope"]["as_of"] = "not-a-time"
            else:
                pin["expected_scope"]["observers"]["host_visible"] = []
            proc = self.invoke(data, pin)
            self.assertEqual(proc.returncode, 2, (change, proc.stderr))
            self.assertEqual(proc.stdout, "")
            self.assertIn("CAPTURE_HOLD", proc.stderr)

    def test_binding_time_is_semantic_but_identity_is_literal(self):
        data = ObservationScopeTests().scoped()
        pin = self.binding(data)
        pin["expected_scope"]["as_of"] = "2026-11-22T15:00:00-05:00"
        self.assertEqual(self.invoke(data, pin).returncode, 0)
        pin["expected_scope"]["surface_tag"] = "Fictional-surface"
        self.assertEqual(self.invoke(data, pin).returncode, 3)

    def test_binding_does_not_override_parity_or_malformed_capture(self):
        data = ObservationScopeTests().scoped()
        pin = self.binding(data)
        HostSchemaCoverageTests().hide(data)
        self.assertEqual(self.invoke(data, pin, "--require-parity").returncode, 3)
        del data["expected_scope"]
        proc = self.invoke(data, pin)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_binding_file_uses_same_safe_loader(self):
        data = ObservationScopeTests().scoped()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            pin = Path(temp) / "binding.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            pin.write_bytes(b" " * (audit.MAX_BYTES + 1))
            for candidate in (pin, Path(temp) / "missing.json", path):
                proc = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path),
                                       "--expected-binding", str(candidate)],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertEqual(proc.stdout, "")

    def test_packaged_binding_matches_fictional_example(self):
        path = ROOT / "examples" / "synthetic-scoped-mixed-coverage.json"
        pin = ROOT / "examples" / "synthetic-expected-binding.json"
        proc = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path),
                               "--expected-binding", str(pin)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "OBSERVED_DIFFERENCE")
        self.assertNotIn("EXPECTED_BINDING_MISMATCH", proc.stderr)



class IndependentReviewRegressionTests(unittest.TestCase):
    def test_unknown_capture_schema_four_is_rejected(self):
        data = HostSchemaCoverageTests().schema2()
        data["schema_version"] = 4
        with self.assertRaisesRegex(audit.EvidenceHold, "unsupported bundle schema"):
            audit.audit(data)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            proc = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path),
                                   "--require-parity"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertEqual(proc.stdout, "")
            self.assertIn("CAPTURE_HOLD", proc.stderr)

    def test_unknown_binding_schema_two_is_rejected(self):
        data = ObservationScopeTests().scoped()
        pin = ExternalBindingTests().binding(data)
        pin["schema_version"] = 2
        with self.assertRaisesRegex(audit.EvidenceHold, "unsupported expected binding schema"):
            audit.expected_binding(pin)
        proc = ExternalBindingTests().invoke(data, pin)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertIn("CAPTURE_HOLD", proc.stderr)

    def test_missing_page_timestamp_holds_at_api_boundary(self):
        data = ObservationScopeTests().scoped()
        del data["stages"]["mcp_list"]["pages"][0]["captured_at"]
        with self.assertRaisesRegex(audit.EvidenceHold, "MCP page missing capture timestamp"):
            audit.audit(data)
        proc = ScopedParityCLITests().invoke(data, "--require-scoped-parity")
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertIn("CAPTURE_HOLD", proc.stderr)


if __name__ == "__main__":
    unittest.main()
