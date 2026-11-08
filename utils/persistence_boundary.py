"""R4 持久化边界保护模块。

确保所有持久化出口都经过脱敏处理。
运行时数据保持完整，仅在持久化边界进行保护。
"""

import json
from typing import Any, Optional
from wizbank_api_test.utils.redaction import SensitiveDataRedactor


class PersistenceBoundary:
    """持久化边界保护器，在所有持久化出口应用脱敏。"""

    @staticmethod
    def protect_allure_attachment(data: Any, attachment_name: str = "response") -> str:
        """保护Allure附件内容。

        Args:
            data: 原始数据（response text, dict, list等）
            attachment_name: 附件名称，用于日志

        Returns:
            脱敏后的字符串，适合附加到Allure
        """
        try:
            if isinstance(data, str):
                # 尝试解析为JSON
                try:
                    parsed = json.loads(data)
                    redacted = SensitiveDataRedactor.redact(parsed)
                    return json.dumps(redacted, ensure_ascii=False, indent=2)
                except (json.JSONDecodeError, ValueError):
                    # 不是JSON，作为字符串处理
                    return SensitiveDataRedactor._redact_string_value(data)
            elif isinstance(data, (dict, list)):
                redacted = SensitiveDataRedactor.redact(data)
                return json.dumps(redacted, ensure_ascii=False, indent=2)
            else:
                # 其他类型，转为字符串并脱敏
                return str(SensitiveDataRedactor.redact_for_display(data))
        except Exception as e:
            # 异常情况下，不暴露原始数据
            return f"<error during redaction: {type(e).__name__}>"

    @staticmethod
    def protect_assertion_message(message: str, response_data: Optional[Any] = None) -> str:
        """保护Assertion失败消息。

        Args:
            message: 原始断言消息
            response_data: 可选的响应数据对象

        Returns:
            清理后的断言消息，不包含业务值
        """
        return SensitiveDataRedactor.sanitize_assertion_message(message, response_data)

    @staticmethod
    def protect_exception_message(exception: Exception, response_data: Optional[Any] = None) -> str:
        """保护异常消息。

        Args:
            exception: 异常对象
            response_data: 可选的响应数据对象

        Returns:
            清理后的异常消息
        """
        # 获取异常类型和基本信息
        exception_type = type(exception).__name__
        
        # 清理异常消息中的业务数据
        message = str(exception.args[0] if exception.args else "")
        
        # Apply string redaction to catch business data patterns
        message = SensitiveDataRedactor._redact_string_value(message)
        
        # 移除response片段
        if "response=" in message.lower():
            if response_data is not None:
                type_info = SensitiveDataRedactor.redact_for_display(response_data, preserve_structure=False)
                message = message.replace("response=", f"response={type_info}")
        
        return f"{exception_type}: {message}"

    @staticmethod
    def protect_url(url: str) -> str:
        """保护URL中的敏感参数。

        Args:
            url: 原始URL

        Returns:
            脱敏后的URL
        """
        return SensitiveDataRedactor._redact_string_value(url)

    @staticmethod
    def protect_headers(headers: dict) -> dict:
        """保护HTTP headers。

        Args:
            headers: 原始headers字典

        Returns:
            脱敏后的headers字典
        """
        return SensitiveDataRedactor.redact(headers)

    @staticmethod
    def protect_query_params(params: dict) -> dict:
        """保护查询参数。

        Args:
            params: 原始参数字典

        Returns:
            脱敏后的参数字典
        """
        return SensitiveDataRedactor.redact(params)

    @staticmethod
    def protect_runtime_context_snapshot(snapshot: dict) -> dict:
        """保护RuntimeContext快照（如果需要持久化）。

        Args:
            snapshot: RuntimeContext快照

        Returns:
            脱敏后的快照，仅保留元数据
        """
        # RuntimeContext包含variables, cases, effects
        # 只保留结构信息，不保留业务值
        protected = {
            "variables": {},
            "cases": {},
            "effects": {},
        }
        
        if "variables" in snapshot:
            # 只保留变量名，不保留值
            protected["variables"] = {
                "count": len(snapshot["variables"]),
                "keys": list(snapshot["variables"].keys()),
            }
        
        if "cases" in snapshot:
            # 保留case状态信息
            protected["cases"] = {
                "count": len(snapshot["cases"]),
                "passed_cases": [
                    case_id for case_id, state in snapshot["cases"].items()
                    if state.get("passed", False)
                ],
            }
        
        if "effects" in snapshot:
            # 保留effect状态，但不保留restore_payload中的业务数据
            protected["effects"] = {
                "count": len(snapshot["effects"]),
                "states": {
                    case_id: {
                        "state": effect.get("state"),
                        "applied": effect.get("applied", False),
                    }
                    for case_id, effect in snapshot["effects"].items()
                },
            }
        
        return protected

    @staticmethod
    def protect_log_message(message: str) -> str:
        """保护日志消息中的敏感信息。

        Args:
            message: 原始日志消息

        Returns:
            清理后的日志消息
        """
        # 脱敏URL参数
        message = SensitiveDataRedactor._redact_string_value(message)
        
        # 移除response片段
        if "response=" in message.lower():
            # 替换为类型信息
            message = message.replace(
                "response=",
                "response=<REDACTED>"
            )
        
        return message

    @staticmethod
    def protect_stdout_stderr(text: str) -> str:
        """保护stdout/stderr输出。

        Args:
            text: 原始输出文本

        Returns:
            清理后的输出文本
        """
        # 移除JSON对象和数组中的业务数据
        import re
        
        # 匹配JSON对象
        text = re.sub(
            r'\{[^{}]*"(?:enc_|tnd_|tcr_|itm_|res_|usr_|etc_|usg_|que_|obj_)[^{}]*\}',
            '{...<BUSINESS_DATA_REDACTED>...}',
            text
        )
        
        # 匹配JSON数组
        text = re.sub(
            r'\[[^\]]*"?(?:enc_|tnd_|tcr_|itm_|res_|usr_|etc_|usg_|que_|obj_)[^\]]*\]',
            '[...<BUSINESS_DATA_REDACTED>...]',
            text
        )
        
        # 脱敏URL参数
        text = SensitiveDataRedactor._redact_string_value(text)
        
        return text
