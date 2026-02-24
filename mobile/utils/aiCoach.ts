import { PRO_BENCHMARKS, RECOMMENDED_DRILLS } from '../constants/benchmarks';

/**
 * AICoach Engine (TypeScript Mirror)
 * Ported from qb_biomech/pro_benchmarks/ai_coach.py
 * Enables true offline biomechanical feedback and drill recommendations.
 */
export class AICoach {
  private userMetrics: Record<string, number>;
  private insights: any[] = [];
  private grade: string = "C";

  constructor(userMetrics: Record<string, number>) {
    this.userMetrics = userMetrics;
  }

  public analyzePerformance() {
    const scores: number[] = [];

    // 1. Shoulder Rotation Analysis
    const vel = this.userMetrics["shoulder_rotation_velocity"] || 0;
    const shoulderData = PRO_BENCHMARKS.shoulder_rotation_velocity;
    const { score: shoulderScore, tier: shoulderTier } = this.getTierScore(vel, shoulderData.thresholds);
    scores.push(shoulderScore);

    if (shoulderTier === "Developing") {
      this.insights.push({
        metric: "Arm Speed",
        gap: `${vel} deg/s vs Elite ${shoulderData.thresholds[0]} deg/s`,
        recommendation: RECOMMENDED_DRILLS.low_shoulder_velocity[0]
      });
    }

    // 2. X-Factor Analysis
    const xfactor = this.userMetrics["hip_shoulder_separation"] || 0;
    const xfactorData = PRO_BENCHMARKS.hip_shoulder_separation;
    const { score: xfactorScore, tier: xfactorTier } = this.getTierScore(xfactor, xfactorData.thresholds);
    scores.push(xfactorScore);

    if (xfactorTier !== "Elite") {
      this.insights.push({
        metric: "Power (X-Factor)",
        gap: `${xfactor}° vs Elite ${xfactorData.thresholds[0]}°`,
        recommendation: RECOMMENDED_DRILLS.low_hip_shoulder_separation[0]
      });
    }

    // 3. Overall Grade Calculation
    const avgScore = scores.reduce((a, b) => a + b, 0) / scores.length;
    this.grade = this.mapScoreToGrade(avgScore);

    return {
      grade: this.grade,
      overall_score: Math.round(avgScore * 100 * 10) / 10,
      tier_breakdown: {
        shoulder: shoulderTier,
        xfactor: xfactorTier
      },
      coach_notes: this.insights
    };
  }

  private getTierScore(val: number, thresholds: number[]) {
    if (val >= thresholds[0]) return { score: 1.0, tier: "Elite" };
    if (val >= thresholds[1]) return { score: 0.85, tier: "Collegiate" };
    if (val >= thresholds[2]) return { score: 0.65, tier: "Developing" };
    return { score: 0.4, tier: "Developing" };
  }

  private mapScoreToGrade(score: number) {
    if (score >= 0.95) return "A+";
    if (score >= 0.90) return "A";
    if (score >= 0.80) return "B";
    if (score >= 0.70) return "C";
    return "D";
  }
}
