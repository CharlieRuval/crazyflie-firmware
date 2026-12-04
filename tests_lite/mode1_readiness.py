"""Oracle for the proposed readiness contract. Used only by host tests."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class ReadinessLimits:
    max_update_age_ms: int
    max_position_age_ms: int
    max_position_variance: float
    min_accepted_positions: int


@dataclass(frozen=True)
class EstimatorEvidence:
    ekf_active: bool
    alignment_confirmed: bool
    reset_pending: bool
    generation: int
    position_generation: int
    update_age_ms: int
    position_age_ms: int
    accepted_positions: int
    state: tuple[float, ...]
    position_variance: tuple[float, float, float]

    def ready(self, limits: ReadinessLimits) -> bool:
        return (
            self.ekf_active and self.alignment_confirmed and not self.reset_pending
            and self.generation == self.position_generation
            and 0 <= self.update_age_ms < limits.max_update_age_ms
            and 0 <= self.position_age_ms < limits.max_position_age_ms
            and self.accepted_positions >= limits.min_accepted_positions
            and len(self.state) == 10  # World position and velocity, then quaternion.
            and all(math.isfinite(value) for value in self.state)
            and all(0 <= value <= limits.max_position_variance for value in self.position_variance)
            and abs(sum(value * value for value in self.state[6:]) - 1) <= 0.01
        )
