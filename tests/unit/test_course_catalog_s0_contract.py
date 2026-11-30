from pathlib import Path
import hashlib
import shutil
import socket

import pytest
import requests.sessions
import yaml

from wizbank_api_test.core.case_loader import CaseLoader
from wizbank_api_test.core.case_normalizer import CaseNormalizer
from wizbank_api_test.core.case_validator import CaseValidator
from wizbank_api_test.core.endpoint_registry import EndpointRegistry


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENDPOINT_DIR = PROJECT_ROOT / "data" / "endpoints"
CASE_DIR = PROJECT_ROOT / "data" / "cases"
S0_ENDPOINT_FILE = ENDPOINT_DIR / "course_catalog_s0_endpoints.yaml"
S0_CASE_FILE = CASE_DIR / "course_catalog_s0_cases.yaml"

EXPECTED_ENDPOINT_HASH = (
    "438C55BB2AC60E509BC46ABBC63256D5052E78E9FD1AE5AB4CC7B56F58AE97EF"
)
EXPECTED_CASE_HASH = (
    "D49FF5D3A5D6D3092046599B3B7EFAE6F4E25A72ED6F6CB22C36825757733797"
)

S0_ENDPOINT_PATHS = {
    "EP_COURSE_CATALOG_INDEX_LIST": (
        "GET",
        "/app/v2/admin/course/course-catalog/list",
    ),
    "EP_COURSE_CATALOG_AEITEM_SEARCH": (
        "GET",
        "/app/v2/admin/course/course-catalog/list/aeitem/search",
    ),
    "EP_COURSE_CATALOG_ADVANCED_AEITEM_SEARCH": (
        "POST",
        "/app/v2/admin/course/course-catalog/list/aeitem/advanced_search",
    ),
    "EP_COURSE_CATALOG_TREE_GENERAL": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree",
    ),
    "EP_COURSE_CATALOG_TREE_LIST_BY_TCR": (
        "GET",
        "/app/v2/admin/course/course-catalog/tree/list",
    ),
    "EP_TRAINING_CENTER_TREE_LIST": (
        "GET",
        "/app/v2/training/training_center/tree/list",
    ),
}


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network access is forbidden in S0 contract tests")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(requests.sessions.Session, "send", blocked)


def _read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _s0_cases():
    return _read_yaml(S0_CASE_FILE)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_s0_yaml_identity_and_registry_census():
    assert _sha256(S0_ENDPOINT_FILE) == EXPECTED_ENDPOINT_HASH
    assert _sha256(S0_CASE_FILE) == EXPECTED_CASE_HASH

    endpoints = []
    for path in sorted(ENDPOINT_DIR.glob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            endpoints.extend(row for row in data if isinstance(row, dict))

    cases = []
    for path in sorted(CASE_DIR.rglob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            cases.extend(row for row in data if isinstance(row, dict))

    experiments = []
    for path in sorted((PROJECT_ROOT / "data" / "experiments").glob("*.yaml")):
        data = _read_yaml(path)
        if isinstance(data, list):
            experiments.extend(row for row in data if isinstance(row, dict))

    endpoint_ids = [row.get("id") for row in endpoints if row.get("id")]
    signatures = [
        (row.get("method"), row.get("path"))
        for row in endpoints
        if row.get("method") and row.get("path")
    ]
    case_ids = [row.get("id") for row in cases if row.get("id")]

    assert len(endpoint_ids) == 44
    assert len(set(endpoint_ids)) == 44
    assert len(set(signatures)) == 44
    assert len(case_ids) == 68
    assert len(set(case_ids)) == 68
    assert sum(row.get("enabled") is not False for row in cases) == 36
    assert sum(row.get("enabled") is False for row in cases) == 32
    assert len(experiments) == 4

    s0_rows = [row for row in endpoints if row.get("id") in S0_ENDPOINT_PATHS]
    assert len(s0_rows) == 6
    assert {(row["id"], row["method"], row["path"]) for row in s0_rows} == {
        (endpoint_id, method, path)
        for endpoint_id, (method, path) in S0_ENDPOINT_PATHS.items()
    }
    assert all(row["host"] == "Host-be" and row["auth"] == "admin" for row in s0_rows)


def test_s0_disabled_cases_normalize_and_pass_validator():
    registry = EndpointRegistry(ENDPOINT_DIR)
    normalized = []
    for row in _s0_cases():
        normalized.append(CaseNormalizer.normalize_case(row, registry))

    assert len(normalized) == 6
    assert all(row["enabled"] is False for row in normalized)
    assert all("depends_on" not in row for row in normalized)
    assert {row["_endpoint_id"] for row in normalized} == set(S0_ENDPOINT_PATHS)
    CaseValidator.validate_all(normalized)


def test_s0_request_and_assertion_contracts():
    cases = {row["id"]: row for row in _s0_cases()}

    index = cases["WB_CATALOG_INDEX_LIST_001"]
    assert index["params"] == {
        "encTcrId": "",
        "pageNum": 1,
        "pageSize": 10,
        "orderBy": "tnd_id desc",
    }
    assert "json" not in index and "data" not in index and "files" not in index

    ta_search = cases["WB_CATALOG_AEITEM_SEARCH_TA_001"]
    assert "learnerFlag" not in ta_search["params"]
    assert "isLearner" not in ta_search["params"]
    assert ta_search["params"]["itm_code"] == "s0-static-ta-search"
    assert ta_search["params"]["itm_exam_ind"] == ""
    assert ta_search["params"]["enc_tcr_id"] == ""
    assert ta_search["params"]["enc_tnd_id"] == ""

    advanced = cases["WB_CATALOG_ADVANCED_AEITEM_SEARCH_001"]
    assert set(advanced["json"]) == {
        "itm_code",
        "itm_title",
        "itm_title_accurate",
        "itm_type",
        "itm_status_on",
        "itm_status_off",
        "tcrIds",
        "tndIds",
        "page_num",
        "page_size",
        "sort_field",
        "sort_mode",
    }
    assert advanced["json"]["tcrIds"] == []
    assert advanced["json"]["tndIds"] == []
    assert "tcrIdsLong" not in advanced["json"]
    assert "tndIdsLong" not in advanced["json"]
    assert "enc_tcr" not in advanced["json"]
    assert "enc_tnd" not in advanced["json"]

    tree_general = cases["WB_CATALOG_TREE_GENERAL_TA_001"]
    assert "params" not in tree_general
    assert "json" not in tree_general

    tree_list = cases["WB_CATALOG_TREE_LIST_001"]
    assert tree_list["params"] == {"encTcrId": "", "tndStatus": "ALL"}

    training = cases["WB_TRAINING_CENTER_TREE_LIST_001"]
    assert "params" not in training
    assert "json" not in training

    allowed = set(CaseValidator.VALIDATION_RULE_ALLOWED_KEYS)
    for case in cases.values():
        for rule in case.get("validate", []):
            assert rule["type"] in allowed
            if rule["type"] == "json_path_type":
                assert rule.get("expected_type") in {
                    "dict",
                    "list",
                    "str",
                    "int",
                    "float",
                    "bool",
                    "none",
                }


def test_case_loader_excludes_disabled_s0_cases(tmp_path):
    shutil.copyfile(S0_CASE_FILE, tmp_path / S0_CASE_FILE.name)
    loaded = CaseLoader.load_cases(tmp_path, ENDPOINT_DIR)
    assert loaded == []
