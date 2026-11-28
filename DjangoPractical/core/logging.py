"""JSON 한 줄 로그. 로그 수집기가 필드로 검색할 수 있게 한다(22편)."""
import json
import logging

from .middleware import request_id_var

_EXTRA = ("method", "path", "status", "duration_ms", "post_id", "error")


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {"level": record.levelname, "logger": record.name, "message": record.getMessage(),
                "request_id": getattr(record, "request_id", "-")}
        for key in _EXTRA:
            if hasattr(record, key):
                data[key] = getattr(record, key)
        return json.dumps(data, ensure_ascii=False)
