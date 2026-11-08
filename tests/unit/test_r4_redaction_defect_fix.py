"""R4 Regression Test - Redaction Defect Fix
Task ID: WB_C7_R4_REDACTION_DEFECT_REPAIR_010

Verifies that the control character defects in utils/redaction.py have been fixed.
"""

import pytest
import re
from utils.redaction import SensitiveDataRedactor

class TestRedactionDefectFix:
    """Regression tests for the regex control character defects."""

    def test_line_295_no_soh_control_character(self):
        """Verify no SOH (0x01) control character in source."""
        import utils.redaction as redaction_module
        import inspect
        source = inspect.getsource(redaction_module)
        assert chr(1) not in source

    def test_line_314_no_bs_control_character(self):
        """Verify no BS (0x08) control character in source."""
        import utils.redaction as redaction_module
        import inspect
        source = inspect.getsource(redaction_module)
        assert chr(8) not in source

    def test_bearer_token_redaction_works(self):
        """Test Bearer token redaction with backreference."""
        test_input = "Bearer abc123xyz789token"
        result = SensitiveDataRedactor.redact(test_input)
        assert 'abc123xyz789token' not in result
        assert 'Bearer' in result

    def test_long_token_pattern_word_boundary(self):
        """Test 32+ char token redaction with word boundaries."""
        test_input = "User token: abcdefghijklmnopqrstuvwxyz123456 end"
        result = SensitiveDataRedactor.redact(test_input)
        assert 'abcdefghijklmnopqrstuvwxyz123456' not in result
        assert 'end' in result

    def test_short_strings_not_redacted(self):
        """Test short strings are not redacted."""
        test_input = "Short ID: abc123"
        result = SensitiveDataRedactor.redact(test_input)
        assert 'abc123' in result

    def test_original_runtime_data_unchanged(self):
        """Test original data is not modified."""
        original = "Token secretvalue123"
        result = SensitiveDataRedactor.redact(original)
        assert 'secretvalue123' in original
        assert 'secretvalue123' not in result
