"""Offline asset validation for Course Learning Result Management 027."""

import re
from pathlib import Path
from unittest.mock import Mock

import pytest
from jsonpath_ng import parse

from wizbank_api_test.core.assertions import Assertor
from wizbank_api_test.core.case_normalizer import CaseNormalizer
from wizbank_api_test.core.case_selector import CaseSelector
from wizbank_api_test.core.case_validator import CaseValidator
from wizbank_api_test.core.context import Context
from wizbank_api_test.core.endpoint_registry import EndpointRegistry
from wizbank_api_test.core.extractor import Extractor
from wizbank_api_test.core.runtime_context import RuntimeContext, bind_runtime_context
from wizbank_api_test.core.variable_resolver import VariableResolver
from wizbank_api_test.utils.test_data_factory import TestDataFactory as DataFactory
from wizbank_api_test.utils.yaml_util import YamlUtil


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENDPOINT_DIR = PROJECT_ROOT / "data" / "endpoints"
CASE_FILE = PROJECT_ROOT / "data" / "cases" / "course_learning_result_management_cases.yaml"
ENDPOINT_FILE = ENDPOINT_DIR / "course_learning_result_management_endpoints.yaml"


def _normalized_cases():
    registry = EndpointRegistry(ENDPOINT_DIR)
    normalized = []
    for raw in YamlUtil.read_as_list(CASE_FILE):
        case = CaseNormalizer.normalize_case(raw, registry)
        case["_case_file"] = str(CASE_FILE)
        normalized.append(case)
    return normalized


G3_CASE_ID = "WB_LRM_COURSE_DETAIL_CLASSROOM_PARENT_001"
G3_TAG = "g3-classroom-parent"
COURSE_VERIFY_CASE_ID = "WB_LRM_COURSE_VERIFY_001"
COURSE_VERIFY_ENDPOINT_ID = "EP_COURSE_MANAGEMENT_VERIFICATION"
COURSE_VERIFY_PATH = (
    "/app/v2/admin/course/course-management/verification/"
    "{{Local_Course_Enc_Id}}"
)

_CONTEXT_REF_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def _g3_case():
    cases = {case["id"]: case for case in _normalized_cases()}
    return cases[G3_CASE_ID]


def _walk_strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)
    elif isinstance(value, str):
        yield value


def _g3_referenced_variables(case):
    data_keys = set()
    context_keys = set()
    for text in _walk_strings(case):
        for match in _CONTEXT_REF_RE.finditer(text):
            reference = match.group(1).strip()
            if reference.startswith("$data."):
                data_keys.add(reference[len("$data."):])
            else:
                context_keys.add(reference)
    for rule in case.get("validate", []):
        variable = rule.get("variable")
        if variable:
            context_keys.add(variable)
    return data_keys, context_keys


def _g3_upstream_variables(cases):
    produced = set()
    for case_id in ("WB_LRM_TCR_TREE_001", "WB_LRM_COURSE_LIST_001"):
        for variable in cases[case_id].get("extract", {}):
            produced.add(variable)
    return produced


def _g3_rules(case, rule_type, expression=None, source=None, field=None):
    return [
        rule
        for rule in case.get("validate", [])
        if rule.get("type") == rule_type
        and (expression is None or rule.get("expression") == expression)
        and (source is None or rule.get("source") == source)
        and (field is None or rule.get("field") == field)
    ]


def _g3_jsonpath_expressions(case):
    expressions = []
    list_field_sources = []
    for rule in case.get("validate", []):
        if "expression" in rule:
            expressions.append(rule["expression"])
        if rule.get("type") == "list_field_contains" and "source" in rule:
            list_field_sources.append(rule["source"])
    return expressions, list_field_sources


def _course_verification_case():
    cases = {case["id"]: case for case in _normalized_cases()}
    return cases[COURSE_VERIFY_CASE_ID]


COURSE_VERIFY_EXPECTED_ENC_ID = "{{Local_Course_Enc_Id}}"
COURSE_VERIFY_EXPECTED_TITLE = "{{$data.course_target_title}}"
SYNTHETIC_COURSE_ENC_ID = "synthetic-course-id"
SYNTHETIC_COURSE_TITLE = "Synthetic Verification Course"
SYNTHETIC_COURSE_UUID = "synthetic-course-uuid"
SYNTHETIC_COURSE_TYPE = "SELFSTUDY"


def _course_verification_case_validations():
    """Normalized YAML contract; runtime placeholders stay unresolved."""
    return [
        {"type": "status_code", "expected": 200},
        {"type": "json_path_equals", "expression": "$.code", "expected": 200},
        {
            "type": "json_path_equals",
            "expression": "$.data.enc_itm_id",
            "expected": COURSE_VERIFY_EXPECTED_ENC_ID,
        },
        {
            "type": "json_path_equals",
            "expression": "$.data.itm_title",
            "expected": COURSE_VERIFY_EXPECTED_TITLE,
        },
        {"type": "json_path_not_empty", "expression": "$.data.itm_uuid"},
        {"type": "json_path_not_empty", "expression": "$.data.itm_type"},
    ]


def _course_verification_synthetic_validations():
    """Synthetic execution contract; controlled literal values."""
    return [
        {"type": "status_code", "expected": 200},
        {"type": "json_path_equals", "expression": "$.code", "expected": 200},
        {
            "type": "json_path_equals",
            "expression": "$.data.enc_itm_id",
            "expected": SYNTHETIC_COURSE_ENC_ID,
        },
        {
            "type": "json_path_equals",
            "expression": "$.data.itm_title",
            "expected": SYNTHETIC_COURSE_TITLE,
        },
        {"type": "json_path_not_empty", "expression": "$.data.itm_uuid"},
        {"type": "json_path_not_empty", "expression": "$.data.itm_type"},
    ]


def test_all_new_cases_are_disabled():
    cases = YamlUtil.read_as_list(CASE_FILE)
    assert len(cases) == 21
    assert all(case.get("enabled") is False for case in cases)


def test_course_verification_endpoint_and_dependency_contract():
    case = _course_verification_case()

    assert case["enabled"] is False
    assert case["_endpoint_id"] == COURSE_VERIFY_ENDPOINT_ID
    assert case["method"] == "GET"
    assert case["path"] == COURSE_VERIFY_PATH
    assert CaseSelector.normalize_depends(case.get("depends_on")) == [
        "WB_LRM_COURSE_LIST_001"
    ]

    endpoints = {
        endpoint["id"]: endpoint
        for endpoint in YamlUtil.read_as_list(ENDPOINT_FILE)
    }
    endpoint = endpoints[COURSE_VERIFY_ENDPOINT_ID]
    assert endpoint["method"] == "GET"
    assert endpoint["path"] == (
        "/app/v2/admin/course/course-management/verification/{encItemId}"
    )


def test_course_verification_extractor_and_assertion_contract():
    case = _course_verification_case()
    expected = _course_verification_case_validations()

    assert case["validate"] == expected

    expected_values = [rule.get("expected") for rule in expected]
    assert COURSE_VERIFY_EXPECTED_ENC_ID in expected_values
    assert COURSE_VERIFY_EXPECTED_TITLE in expected_values
    assert SYNTHETIC_COURSE_ENC_ID not in expected_values
    assert SYNTHETIC_COURSE_TITLE not in expected_values

    synthetic_values = [
        rule.get("expected")
        for rule in _course_verification_synthetic_validations()
    ]
    assert SYNTHETIC_COURSE_ENC_ID in synthetic_values
    assert SYNTHETIC_COURSE_TITLE in synthetic_values
    assert COURSE_VERIFY_EXPECTED_ENC_ID not in synthetic_values
    assert COURSE_VERIFY_EXPECTED_TITLE not in synthetic_values

    assert case["extract"] == {
        "Local_Course_UUID": {
            "type": "json_path",
            "expression": "$.data.itm_uuid",
        },
        "Local_Course_Type": {
            "type": "json_path",
            "expression": "$.data.itm_type",
        },
    }


def test_course_verification_synthetic_negative_contract():
    def response(payload, status_code=200):
        mock = Mock()
        mock.status_code = status_code
        mock.json.return_value = payload
        return mock

    def data(**overrides):
        payload = {
            "enc_itm_id": SYNTHETIC_COURSE_ENC_ID,
            "itm_title": SYNTHETIC_COURSE_TITLE,
            "itm_uuid": SYNTHETIC_COURSE_UUID,
            "itm_type": SYNTHETIC_COURSE_TYPE,
        }
        payload.update(overrides)
        return payload

    valid_payload = {"code": 200, "data": data()}
    validations = _course_verification_synthetic_validations()
    Assertor.run_validations(response(valid_payload), validations)

    invalid_payloads = [
        ({"code": 200, "data": {k: v for k, v in data().items() if k != "itm_uuid"}},
         "$.data.itm_uuid"),
        ({"code": 200, "data": data(itm_uuid="")}, "$.data.itm_uuid"),
        ({"code": 200, "data": data(itm_type="")}, "$.data.itm_type"),
        ({"code": 200, "data": {k: v for k, v in data().items() if k != "itm_type"}},
         "$.data.itm_type"),
        ({"code": 200, "data": data(enc_itm_id="wrong-course-id")},
         "$.data.enc_itm_id"),
        ({"code": 200, "data": data(itm_title="Wrong Verification Course")},
         "$.data.itm_title"),
    ]
    for payload, expression in invalid_payloads:
        with pytest.raises(AssertionError, match=re.escape(expression)):
            Assertor.run_validations(response(payload), validations)

    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        with pytest.raises(ValueError, match="变量未找到"):
            VariableResolver.resolve(COURSE_VERIFY_PATH)

    synthetic_case = {
        "id": "SYNTHETIC_COURSE_VERIFY",
        "depends_on": ["MISSING_UPSTREAM_CASE"],
    }
    errors = CaseValidator._validate_depends_on_exists([synthetic_case])
    assert any("不存在的用例" in error for error in errors)


def test_new_case_ids_are_unique():
    cases = YamlUtil.read_as_list(CASE_FILE)
    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))


def test_new_endpoint_ids_are_unique():
    endpoints = YamlUtil.read_as_list(ENDPOINT_FILE)
    ids = [endpoint["id"] for endpoint in endpoints]
    assert len(ids) == len(set(ids)) == 10


def test_new_cases_resolve_endpoints_and_pass_validator():
    cases = _normalized_cases()
    assert all("_endpoint_id" in case for case in cases)
    CaseValidator.validate_all(cases)


def test_dependency_graph_is_acyclic_and_ordered():
    cases = {case["id"]: case for case in _normalized_cases()}
    order = {case_id: case.get("order", 9999) for case_id, case in cases.items()}

    def visit(case_id, visiting):
        if case_id in visiting:
            raise AssertionError(f"cycle at {case_id}")
        visiting.add(case_id)
        for dependency in CaseSelector.normalize_depends(cases[case_id].get("depends_on")):
            assert dependency in cases, f"missing dependency {dependency}"
            assert order[dependency] < order[case_id], (
                f"dependency order invalid: {dependency} >= {case_id}"
            )
            visit(dependency, visiting)
        visiting.remove(case_id)

    for case_id in cases:
        visit(case_id, set())


def test_runtime_context_ownership_is_shared_for_full_chain():
    cases = _normalized_cases()
    groups = CaseSelector.build_execution_groups(cases)
    assert set(groups) == {case["id"] for case in cases}
    assert len(set(groups.values())) == 1


@pytest.mark.parametrize(
    "key,env",
    [
        ("course_target_title", "COURSE_TARGET_TITLE"),
        ("course_tcr_target_title", "COURSE_TCR_TARGET_TITLE"),
        ("test_module_target_title", "TEST_MODULE_TARGET_TITLE"),
        ("assignment_module_target_title", "ASSIGNMENT_MODULE_TARGET_TITLE"),
    ],
)
def test_new_data_factory_providers_are_environment_driven(monkeypatch, key, env):
    monkeypatch.setenv(env, f"target-{key}")
    assert key in DataFactory.supported_keys()
    assert DataFactory.resolve(key) == f"target-{key}"


@pytest.mark.parametrize(
    "key",
    [
        "course_target_title",
        "course_tcr_target_title",
        "test_module_target_title",
        "assignment_module_target_title",
    ],
)
def test_new_data_factory_providers_fail_when_missing(monkeypatch, key, env=None):
    monkeypatch.delenv(
        {
            "course_target_title": "COURSE_TARGET_TITLE",
            "course_tcr_target_title": "COURSE_TCR_TARGET_TITLE",
            "test_module_target_title": "TEST_MODULE_TARGET_TITLE",
            "assignment_module_target_title": "ASSIGNMENT_MODULE_TARGET_TITLE",
        }[key],
        raising=False,
    )
    with pytest.raises(ValueError):
        DataFactory.resolve(key)


def test_json_path_equals_context_accepts_same_native_type_and_value():
    response = Mock()
    response.json.return_value = {"data": {"total": 15}}
    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        Context.set_variable("Local_Total", 15)
        Assertor.assert_json_path_equals_context(
            response,
            "$.data.total",
            "Local_Total",
        )


def test_json_path_equals_context_rejects_type_mismatch():
    response = Mock()
    response.json.return_value = {"data": {"total": 15}}
    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        Context.set_variable("Local_Total", "15")
        with pytest.raises(AssertionError):
            Assertor.assert_json_path_equals_context(
                response,
                "$.data.total",
                "Local_Total",
            )


def test_find_in_tree_extracts_nested_single_match():
    response = Mock()
    response.json.return_value = {
        "data": {
            "children": [
                {
                    "tcr_title": "Head Training Center",
                    "children": [
                        {
                            "tcr_title": "Rey-培训中心",
                            "enc_tcr_id": "nested-rey-id",
                        }
                    ],
                }
            ]
        }
    }
    value = Extractor.extract_find_in_tree(
        response,
        source="$.data.children",
        children_key="children",
        where={"field": "tcr_title", "equals": "Rey-培训中心"},
        get="enc_tcr_id",
    )
    assert value == "nested-rey-id"


@pytest.mark.parametrize(
    "payload",
    [
        {"data": {"children": []}},
        {"data": {"children": [{"tcr_title": "Other", "enc_tcr_id": "other"}]}},
        {
            "data": {
                "children": [
                    {"tcr_title": "Rey", "enc_tcr_id": "one"},
                    {"tcr_title": "Rey", "enc_tcr_id": "two"},
                ]
            }
        },
    ],
)
def test_find_in_tree_rejects_zero_or_ambiguous_matches(payload):
    response = Mock()
    response.json.return_value = payload
    with pytest.raises(ValueError):
        Extractor.extract_find_in_tree(
            response,
            source="$.data.children",
            children_key="children",
            where={"field": "tcr_title", "equals": "Rey"},
            get="enc_tcr_id",
        )


def test_tcr_case_uses_find_in_tree_contract():
    cases = {case["id"]: case for case in _normalized_cases()}
    rule = cases["WB_LRM_TCR_TREE_001"]["extract"]["Local_Tcr_Rey_Enc_Id"]
    assert rule["type"] == "find_in_tree"
    assert rule["source"] == "$.data.children"
    assert rule["children_key"] == "children"
    assert rule["where"] == {
        "field": "tcr_title",
        "equals": "{{$data.course_tcr_target_title}}",
    }
    assert rule["get"] == "enc_tcr_id"


def test_course_detail_tcr_and_title_context_cross_validation_contract():
    cases = {case["id"]: case for case in _normalized_cases()}
    validations = cases["WB_LRM_COURSE_DETAIL_001"]["validate"]
    context_rules = [
        rule
        for rule in validations
        if rule.get("type") == "json_path_equals_context"
    ]
    assert {
        (rule["expression"], rule["variable"])
        for rule in context_rules
    } == {
        ("$.data.tcr_id", "Local_Course_Tcr_Id"),
        ("$.data.itm_title", "Local_Course_Title"),
    }


def test_ass_module_extraction_from_representative_response(monkeypatch):
    monkeypatch.setenv("ASSIGNMENT_MODULE_TARGET_TITLE", "work_01")
    cases = {case["id"]: case for case in _normalized_cases()}
    rule = cases["WB_LRM_EVAL_MODULE_LIST_001"]["extract"]["Local_Ass_Res_Enc_Id"]
    assert rule["source"] == "$.data.assModuleList"
    assert rule["get"] == "res_id_encrypt"
    response = Mock()
    response.json.return_value = {
        "data": {
            "testModuleList": [
                {
                    "res_title": "18_static_sole选_CP",
                    "res_id_encrypt": "sanitized-tst-id",
                    "res_subtype": "TST",
                }
            ],
            "assModuleList": [
                {
                    "res_title": "work_01",
                    "res_id_encrypt": "sanitized-ass-id",
                    "res_subtype": "ASS",
                }
            ],
            "svyModuleList": [],
        }
    }
    resolved = VariableResolver.resolve({"Local_Ass_Res_Enc_Id": rule})
    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        Extractor.run_extractors(response, resolved)
        assert Context.get_variable("Local_Ass_Res_Enc_Id") == "sanitized-ass-id"


def test_catalog_tree_uses_selected_tcr_variable():
    """Revision 02: Catalog Tree sends the selected Rey TCR, not the root TCR."""
    cases = {case["id"]: case for case in _normalized_cases()}
    params = cases["WB_LRM_CATALOG_TREE_001"]["params"]
    assert params["encTcrId"] == "{{Local_Tcr_Rey_Enc_Id}}", (
        "Catalog Tree must use the selected Rey training center"
    )
    assert "Local_Tcr_All_Enc_Id" not in params.get("encTcrId", "")


def test_course_list_uses_selected_tcr_variable():
    """Revision 02: Course List json.tcr_id_encrypt uses selected Rey TCR."""
    cases = {case["id"]: case for case in _normalized_cases()}
    json_body = cases["WB_LRM_COURSE_LIST_001"]["json"]
    assert json_body["tcr_id_encrypt"] == "{{Local_Tcr_Rey_Enc_Id}}", (
        "Course List tcr_id_encrypt must use the selected Rey training center"
    )
    assert "Local_Tcr_All_Enc_Id" not in json_body.get("tcr_id_encrypt", "")


def test_course_list_tnd_id_encrypt_is_dynamic():
    """Revision 02: Course List uses dynamically extracted Tnd ID, not a hardcoded value."""
    cases = {case["id"]: case for case in _normalized_cases()}
    json_body = cases["WB_LRM_COURSE_LIST_001"]["json"]
    assert json_body["tnd_id_encrypt"] == "{{Local_Tnd_All_Enc_Id}}", (
        "Course List must use the dynamically extracted catalog root ID"
    )


def test_tst_user_list_request_defaults_match_frontend():
    """Revision 02: TST User List orderBy and total match frontend defaults."""
    cases = {case["id"]: case for case in _normalized_cases()}
    params = cases["WB_LRM_TST_USER_LIST_001"]["params"]
    assert params["orderBy"] == "usr_display_bil", (
        "TST User List orderBy should match front-end default"
    )
    assert params["total"] == 4, (
        "TST User List total should match front-end tableData.total"
    )
    assert params["pageNum"] == 1
    assert params["pageSize"] == 10
    assert params["usr_display_bil"] == ""
    assert params["pgr_status"] == "ALL"
    assert params["pdate"] == "$timestamp_ms"




# ============================================================
# 030 Security Contract Tests
# ============================================================

def test_all_security_cases_are_disabled_and_have_security_tags():
    cases = {case["id"]: case for case in _normalized_cases()}
    for case_id, case in cases.items():
        if not case_id.startswith("WB_LRM_SEC_"):
            continue
        assert case.get("enabled") is False, f"{case_id} must be disabled"
        tags = case.get("tags", [])
        assert "security" in tags, f"{case_id} must have security tag"
        assert case.get("order", 0) >= 220, f"{case_id} order should be >= 220"


def test_security_cases_have_security_note():
    cases = {case["id"]: case for case in _normalized_cases()}
    for case_id, case in cases.items():
        if not case_id.startswith("WB_LRM_SEC_"):
            continue
        assert "security_note" in case, f"{case_id} must document Java evidence"


def test_evaluation_endpoints_document_no_permission_verification():
    """Verify the security cases correctly document missing permissionVerification."""
    cases = {case["id"]: case for case in _normalized_cases()}
    endpoints_without_auth = {
        "WB_LRM_SEC_COURSE_AUTH_MISSING_001",
        "WB_LRM_SEC_COURSE_AUTH_MISSING_002",
        "WB_LRM_SEC_MODULE_LIST_NO_AUTH_001",
        "WB_LRM_SEC_TEST_STATS_NO_AUTH_001",
        "WB_LRM_SEC_ASS_STATUS_NO_AUTH_001",
        "WB_LRM_SEC_ASS_LIST_NO_AUTH_001",
    }
    for case_id in endpoints_without_auth:
        note = cases[case_id].get("security_note", "")
        assert "NOT called" in note or "not call" in note.lower(), (
            f"{case_id} security_note must document missing authorization"
        )


def test_perm_null_case_documents_null_dereference():
    cases = {case["id"]: case for case in _normalized_cases()}
    note = cases["WB_LRM_SEC_PERM_NULL_001"].get("security_note", "")
    assert "null" in note.lower() or "NullPointerException" in note, (
        "permissionVerification null defect must be documented"
    )


def test_total_disabled_security_cases():
    cases = [case for case in _normalized_cases() if case["id"].startswith("WB_LRM_SEC_")]
    assert len(cases) == 8, f"expected 8 security cases, found {len(cases)}"
    assert all(case.get("enabled") is False for case in cases)


def test_all_027_plus_security_cases_are_disabled():
    cases = _normalized_cases()
    assert len(cases) == 21, f"expected 21 total cases, found {len(cases)}"
    assert all(case.get("enabled") is False for case in cases)

def test_g3_case_exists_and_is_disabled():
    case = _g3_case()
    assert case["enabled"] is False


def test_g3_case_identity_contract():
    case = _g3_case()
    assert case["_endpoint_id"] == "EP_COURSE_MANAGEMENT_DETAIL"
    assert case["method"] == "GET"
    assert case["path"] == "/app/v2/admin/course/course-management/{{Local_Course_Enc_Id}}"
    assert CaseSelector.normalize_depends(case.get("depends_on")) == [
        "WB_LRM_COURSE_LIST_001"
    ]


def test_g3_tag_closure_selects_expected_cases():
    cases = _normalized_cases()
    selected = CaseSelector.build_selected_case_ids_by_tag(cases, G3_TAG)
    assert selected == {
        G3_CASE_ID,
        "WB_LRM_COURSE_LIST_001",
        "WB_LRM_CATALOG_TREE_001",
        "WB_LRM_TCR_TREE_001",
    }
    assert "WB_LRM_COURSE_DETAIL_001" not in selected


def test_g3_case_is_included_in_disabled_inclusive_static_validation():
    cases = _normalized_cases()
    assert G3_CASE_ID in {case["id"] for case in cases}
    CaseValidator.validate_all(cases)


def test_g3_jsonpath_expressions_parse():
    case = _g3_case()
    expressions, list_field_sources = _g3_jsonpath_expressions(case)
    assert expressions
    assert list_field_sources
    for expression in expressions + list_field_sources:
        parse(expression)


def test_g3_mandatory_business_assertions_are_present():
    case = _g3_case()
    assert _g3_rules(case, "json_path_equals", "$.data.itm_type")[0]["expected"] == "CLASSROOM"
    assert _g3_rules(case, "json_path_type", "$.data.itm_run_ind")[0]["expected_type"] == "int"
    assert _g3_rules(case, "json_path_equals", "$.data.itm_run_ind")[0]["expected"] == 0
    assert _g3_rules(case, "json_path_equals", "$.data.itm_content_def")[0]["expected"] == "PARENT"
    assert _g3_rules(case, "json_path_type", "$.data.itm_exam_ind")[0]["expected_type"] == "int"
    assert _g3_rules(case, "json_path_equals", "$.data.itm_exam_ind")[0]["expected"] == 0


def test_g3_relationship_assertions_follow_review_limitations():
    case = _g3_case()

    for expression in ("$.data.aeTreeNodes", "$.data.aeTreeNodesName"):
        type_rules = _g3_rules(case, "json_path_type", expression)
        assert len(type_rules) == 1
        assert type_rules[0]["expected_type"] == "list"
        assert len(_g3_rules(case, "json_path_not_empty", expression)) == 1

    for expression in (
        "$.data.userTADMIds",
        "$.data.userTADMIdsName",
        "$.data.userTADM",
    ):
        type_rules = _g3_rules(case, "json_path_type", expression)
        assert len(type_rules) == 1
        assert type_rules[0]["expected_type"] == "list"
        assert len(_g3_rules(case, "json_path_not_empty", expression)) == 1

    tadm_rules = [
        (rule["source"], rule["field"], rule["expected"], rule["match"])
        for rule in _g3_rules(case, "list_field_contains")
    ]
    assert tadm_rules == [
        ("$.data.userTADM", "usr_display_bil", "administrator_001", "any"),
        ("$.data.userTADM", "usr_display_bil", "administrator_002", "any"),
    ]

    for expression in (
        "$.data.userInstIds",
        "$.data.userInstIdsName",
        "$.data.userInst",
    ):
        type_rules = _g3_rules(case, "json_path_type", expression)
        assert len(type_rules) == 1
        assert type_rules[0]["expected_type"] == "list"
        equals_rules = _g3_rules(case, "json_path_equals", expression)
        assert len(equals_rules) == 1
        assert equals_rules[0]["expected"] == []

    instr_user_rules = _g3_rules(case, "json_path_equals", "$.data.instr_user")
    assert len(instr_user_rules) == 1
    assert instr_user_rules[0]["expected"] == ""


def test_g3_exact_producer_variable_mapping():
    cases = {case["id"]: case for case in _normalized_cases()}

    tcr_extract = cases["WB_LRM_TCR_TREE_001"]["extract"]
    assert tcr_extract["Local_Tcr_Rey_Enc_Id"] == {
        "type": "find_in_tree",
        "source": "$.data.children",
        "children_key": "children",
        "where": {
            "field": "tcr_title",
            "equals": "{{$data.course_tcr_target_title}}",
        },
        "get": "enc_tcr_id",
    }

    course_list_extract = cases["WB_LRM_COURSE_LIST_001"]["extract"]
    assert course_list_extract["Local_Course_Enc_Id"] == {
        "type": "json_path",
        "expression": "$.data.list[0].itm_id_encrypt",
    }
    assert course_list_extract["Local_Course_Title"] == {
        "type": "json_path",
        "expression": "$.data.list[0].itm_title",
    }
    assert course_list_extract["Local_Course_Tcr_Id"] == {
        "type": "json_path",
        "expression": "$.data.list[0].itm_tcr_id",
    }


def test_g3_variable_references_have_existing_provenance():
    cases = {case["id"]: case for case in _normalized_cases()}
    data_keys, context_keys = _g3_referenced_variables(cases[G3_CASE_ID])
    assert data_keys == {"course_target_title", "course_tcr_target_title"}
    assert context_keys == {
        "Local_Course_Enc_Id",
        "Local_Tcr_Rey_Enc_Id",
        "Local_Course_Tcr_Id",
        "Local_Course_Title",
    }
    assert data_keys <= DataFactory.supported_keys()
    assert context_keys <= {
        variable
        for case_id in ("WB_LRM_TCR_TREE_001", "WB_LRM_COURSE_LIST_001")
        for variable in cases[case_id].get("extract", {})
    }


def test_run_validations_dispatches_json_path_equals_context():

    response = Mock()
    response.json.return_value = {"data": {"total": 15}}
    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        Context.set_variable("Local_Total", 15)
        Assertor.run_validations(
            response,
            [
                {
                    "type": "json_path_equals_context",
                    "expression": "$.data.total",
                    "variable": "Local_Total",
                }
            ],
        )


def test_json_path_equals_context_rejects_missing_variable():
    response = Mock()
    response.json.return_value = {"data": {"total": 15}}
    with bind_runtime_context(RuntimeContext()):
        Context.clear()
        with pytest.raises(ValueError, match="variable missing"):
            Assertor.assert_json_path_equals_context(
                response,
                "$.data.total",
                "Missing_Total",
            )
