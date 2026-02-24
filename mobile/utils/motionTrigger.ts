/**
 * MotionTrigger Heuristics
 * Intelligently detects the beginning and end of a QB throwing motion 
 * to automate recording.
 */
export class MotionTrigger {
  private static lastWristY = 0;
  private static framesAboveShoulder = 0;

  /**
   * Evaluates current landmarks to determine if a recording should START.
   * Trigger: Right Wrist rises above Right Shoulder and starts moving forward.
   */
  static shouldStart(landmarks: any): boolean {
    if (!landmarks || landmarks.length < 16) return false;

    const wrist = landmarks[16]; // RIGHT_WRIST
    const shoulder = landmarks[12]; // RIGHT_SHOULDER

    // Check if wrist is higher (lower Y) than shoulder
    if (wrist.y < shoulder.y) {
      this.framesAboveShoulder++;
    } else {
      this.framesAboveShoulder = 0;
    }

    // If wrist stays above shoulder for 5 frames, we are likely in a windup
    return this.framesAboveShoulder > 5;
  }

  /**
   * Evaluates current landmarks to determine if a recording should STOP.
   * Trigger: Right Wrist drops below Right Hip (Follow through).
   */
  static shouldStop(landmarks: any): boolean {
    if (!landmarks || landmarks.length < 24) return false;

    const wrist = landmarks[16]; // RIGHT_WRIST
    const hip = landmarks[24]; // RIGHT_HIP

    // Check if wrist drops below hip (higher Y)
    return wrist.y > hip.y;
  }
}
