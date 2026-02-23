import logging
from typing import List
from qb_biomech.utils import PipelineResult

logger = logging.getLogger(__name__)

class ComparisonEngine:
    """Longitudinal analysis between multiple sessions."""
    
    def compare(self, session_a: PipelineResult, session_b: PipelineResult) -> dict:
        return {"deltas": {}, "insights": []}
