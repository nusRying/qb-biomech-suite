from .elite_metrics import PRO_BENCHMARKS, RECOMMENDED_DRILLS
import numpy as np

class AICoach:
    """
    Biomechanical Recommendation Engine
    Performs gap analysis against elite benchmarks and provides actionable insights.
    """
    
    def __init__(self, user_metrics):
        self.user_metrics = user_metrics
        self.insights = []
        self.grade = "C"

    def analyze_performance(self):
        scores = []
        
        # 1. Shoulder Rotation Analysis
        vel = self.user_metrics.get("shoulder_rotation_velocity", 0)
        shoulder_data = PRO_BENCHMARKS["shoulder_rotation_velocity"]
        shoulder_score, shoulder_tier = self._get_tier_score(vel, shoulder_data["thresholds"])
        scores.append(shoulder_score)
        
        if shoulder_tier == "Developing":
            self.insights.append({
                "metric": "Arm Speed",
                "gap": f"{vel} deg/s vs Elite {shoulder_data['thresholds'][0]} deg/s",
                "recommendation": RECOMMENDED_DRILLS["low_shoulder_velocity"][0]
            })

        # 2. X-Factor Analysis (Hip-Shoulder Separation)
        xfactor = self.user_metrics.get("hip_shoulder_separation", 0)
        xfactor_data = PRO_BENCHMARKS["hip_shoulder_separation"]
        xfactor_score, xfactor_tier = self._get_tier_score(xfactor, xfactor_data["thresholds"])
        scores.append(xfactor_score)
        
        if xfactor_tier != "Elite":
            self.insights.append({
                "metric": "Power Transfer (X-Factor)",
                "gap": f"{xfactor}° vs Elite {xfactor_data['thresholds'][0]}°",
                "recommendation": RECOMMENDED_DRILLS["low_hip_shoulder_separation"][0]
            })

        # 3. Overall Grade Calculation
        avg_score = np.mean(scores)
        self.grade = self._map_score_to_grade(avg_score)
        
        return {
            "grade": self.grade,
            "overall_score": round(float(avg_score * 100), 1),
            "tier_breakdown": {
                "shoulder": shoulder_tier,
                "xfactor": xfactor_tier
            },
            "coach_notes": self.insights
        }

    def _get_tier_score(self, val, thresholds):
        """Map a value to a 0-1 score and a tier."""
        if val >= thresholds[0]: return 1.0, "Elite"
        if val >= thresholds[1]: return 0.85, "Collegiate"
        if val >= thresholds[2]: return 0.65, "Developing"
        return 0.4, "Developing"

    def _map_score_to_grade(self, score):
        if score >= 0.95: return "A+"
        if score >= 0.90: return "A"
        if score >= 0.80: return "B"
        if score >= 0.70: return "C"
        return "D"

# Example Usage
if __name__ == "__main__":
    test_metrics = {
        "shoulder_rotation_velocity": 850,
        "hip_shoulder_separation": 28
    }
    coach = AICoach(test_metrics)
    report = coach.analyze_performance()
    print("--- AI COACH BIOMECHANICS REPORT ---")
    print(f"Overall Grade: {report['grade']} ({report['overall_score']})")
    for note in report['coach_notes']:
        print(f"\n[!] Improvement Area: {note['metric']}")
        print(f"Gap: {note['gap']}")
        print(f"Drill: {note['recommendation']['name']}")
        print(f"Goal: {note['recommendation']['description']}")
