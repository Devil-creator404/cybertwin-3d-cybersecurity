from __future__ import annotations

from dataclasses import dataclass

from .detector import DetectionResult


@dataclass(frozen=True)
class ResponseDecision:
    state: str
    action: str
    rationale: str
    requires_human: bool


class SafetyResponseEngine:
    """Simulated response policy with hysteresis.

    It never sends commands to a real vehicle. The output represents what a
    safety controller or security gateway could request after independent
    validation.
    """

    _ACTIONS = {
        "NORMAL": ("MONITOR", "Traffic remains within the learned baseline."),
        "DOS": (
            "RATE_LIMIT_AND_ISOLATE_ID",
            "Limit the dominant CAN ID and isolate its source at the gateway.",
        ),
        "FUZZY": (
            "FILTER_AND_QUARANTINE_SOURCE",
            "Reject invalid/rare frames and quarantine the suspected source.",
        ),
        "SPOOFING": (
            "IGNORE_FRAME_AND_CROSS_CHECK_SENSOR",
            "Ignore the suspect frame and verify the signal using a redundant source.",
        ),
        "REPLAY": (
            "REJECT_STALE_SEQUENCE",
            "Reject repeated frames and request a fresh authenticated signal.",
        ),
        "TIMING": (
            "FALLBACK_CONTROL_AND_DEGRADED_MODE",
            "Use conservative fallback values because message timing is unreliable.",
        ),
        "UNKNOWN": (
            "QUARANTINE_AND_SAFE_MODE",
            "Contain unclassified behavior and request operator review.",
        ),
    }

    def __init__(self) -> None:
        self.state = "NORMAL"
        self.consecutive_threats = 0
        self.consecutive_normal = 0

    def reset(self) -> None:
        self.state = "NORMAL"
        self.consecutive_threats = 0
        self.consecutive_normal = 0

    def decide(self, detection: DetectionResult) -> ResponseDecision:
        prediction = detection.prediction
        action, rationale = self._ACTIONS.get(prediction, self._ACTIONS["UNKNOWN"])

        if prediction == "NORMAL":
            self.consecutive_normal += 1
            self.consecutive_threats = 0
            if self.state == "CAUTION" and self.consecutive_normal >= 12:
                self.state = "NORMAL"
            elif self.state == "DEGRADED" and self.consecutive_normal >= 30:
                self.state = "CAUTION"
            return ResponseDecision(
                state=self.state,
                action=action,
                rationale=rationale,
                requires_human=self.state in {"DEGRADED", "SAFE_STOP_REQUESTED"},
            )

        self.consecutive_threats += 1
        self.consecutive_normal = 0
        if detection.severity >= 0.85:
            self.state = "DEGRADED"
        elif detection.severity >= 0.65 and self.state == "NORMAL":
            self.state = "CAUTION"

        if self.consecutive_threats >= 4 and detection.severity >= 0.85:
            self.state = "SAFE_STOP_REQUESTED"
            action = f"{action} + REQUEST_CONTROLLED_SAFE_STOP"
            rationale += " Repeated critical alerts require a controlled safe-stop decision."

        return ResponseDecision(
            state=self.state,
            action=action,
            rationale=rationale,
            requires_human=self.state in {"DEGRADED", "SAFE_STOP_REQUESTED"},
        )

