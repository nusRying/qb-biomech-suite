/**
 * Elite Drill Curriculum
 * Maps biomechanical gaps to professional training media.
 */
export const DRILL_MEDIA: Record<string, { thumbnail: string; videoUrl: string; description: string }> = {
  "Torque Squat Drills": {
    thumbnail: "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&q=80&w=300",
    videoUrl: "https://www.w3schools.com/html/mov_bbb.mp4", // Placeholder high-quality demo
    description: "Develops explosive hip-shoulder separation by loading the posterior chain."
  },
  "External Rotation ISO": {
    thumbnail: "https://images.unsplash.com/photo-1541534741688-6078c64b59d3?auto=format&fit=crop&q=80&w=300",
    videoUrl: "https://www.w3schools.com/html/movie.mp4",
    description: "Increases shoulder capsule elasticity for higher arm-speed potential."
  },
  "Wall Tilt Drills": {
    thumbnail: "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&q=80&w=300",
    videoUrl: "https://www.w3schools.com/html/mov_bbb.mp4",
    description: "Correction for lateral trunk instability during the acceleration phase."
  }
};
