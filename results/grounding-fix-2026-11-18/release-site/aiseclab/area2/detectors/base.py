from typing import Protocol
from aiseclab.area2.models import DetectionInput, DetectionResult, error_result


class Detector(Protocol):
    name: str
    def detect(self, item: DetectionInput) -> DetectionResult: ...


def detect_safely(detector, item):
    try:
        result = detector.detect(item)
        if not isinstance(result, DetectionResult):
            raise TypeError('Detector must return DetectionResult')
        # Reject custom-detector output that cannot be persisted or round-tripped.
        DetectionResult.from_dict(result.to_dict())
        return result
    except Exception as exc:
        return error_result(getattr(detector, 'name', type(detector).__name__), exc)
