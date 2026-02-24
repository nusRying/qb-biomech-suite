import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, PerspectiveCamera, Grid, Stars } from '@react-three/drei';
import * as THREE from 'three';

/**
 * SkeletalViewer: Renders a 3D skeleton from MediaPipe landmarks.
 * @param {Array} landmarks - Array of landmarks for the current frame.
 * @param {number} scale - Scaling factor for the coordinate system.
 */
const Skeleton = ({ landmarks, sequence, activeFrame = 0, heatmapMode = false }) => {
  const group = useRef();

  // MediaPipe Skeleton Connections (Bones)
  const connections = [
    [11, 12], // Shoulders
    [13, 11], [15, 13], // Left Arm
    [14, 12], [16, 14], // Right Arm
    [23, 11], [24, 12], // Torso Vertical
    [23, 24], // Hips
    [25, 23], [27, 25], [31, 27], // Left Leg
    [26, 24], [28, 26], [32, 28], // Right Leg
  ];

  const points = useMemo(() => {
    const frameData = sequence ? sequence[activeFrame] : landmarks;
    if (!frameData) return [];
    
    // Support both raw landmarks array and FrameKeypoints object
    const lms = frameData.landmarks || frameData;
    
    return lms.map(lm => new THREE.Vector3(
      (lm.world_x || lm.x) * 2, 
      -(lm.world_y || lm.y) * 2, 
      -(lm.world_z || lm.z) * 2
    ));
  }, [landmarks, sequence, activeFrame]);

  return (
    <group ref={group}>
      {/* Joints */}
      {points.map((p, i) => (
        <mesh key={i} position={p}>
          <sphereGeometry args={[0.02, 16, 16]} />
          <meshStandardMaterial color="#10b981" emissive="#10b981" emissiveIntensity={0.5} />
        </mesh>
      ))}

      {/* Bones */}
      {connections.map(([a, b], i) => {
        if (!points[a] || !points[b]) return null;
        const start = points[a];
        const end = points[b];
        const distance = start.distanceTo(end);
        
        // Heatmap Logic: Calculate intensity based on distance delta if moving (simulated) or static
        let boneColor = "#64748b";
        let boneEmissive = "#000000";
        if (heatmapMode) {
          const intensity = Math.min(1, Math.max(0, (distance - 0.2) * 2 + Math.sin(activeFrame * 0.2 + i) * 0.5));
          boneColor = new THREE.Color().lerpColors(new THREE.Color("#3b82f6"), new THREE.Color("#ef4444"), intensity).getStyle();
          boneEmissive = boneColor;
        }

        return (
          <mesh 
            key={i} 
            position={start.clone().lerp(end, 0.5)} 
            quaternion={new THREE.Quaternion().setFromUnitVectors(
              new THREE.Vector3(0, 1, 0),
              end.clone().sub(start).normalize()
            )}
          >
            <cylinderGeometry args={[0.008, 0.008, distance, 8]} />
            <meshStandardMaterial 
              color={boneColor} 
              emissive={boneEmissive}
              emissiveIntensity={heatmapMode ? 0.8 : 0}
              opacity={heatmapMode ? 1 : 0.6} 
              transparent 
            />
          </mesh>
        );
      })}
    </group>
  );
};

export default function SkeletalViewer({ landmarks, sequence, activeFrame = 0, height = "400px" }) {
  // Generate high-fidelity mock sequence if none exists (S-curve motion)
  const displaySequence = useMemo(() => {
    if (sequence) return sequence;
    return Array.from({ length: 60 }, (_, f) => 
      Array.from({ length: 33 }, (_, i) => ({
        id: i,
        world_x: ((Math.random() - 0.5) * 0.05) + Math.sin(f * 0.1) * 0.1,
        world_y: ((Math.random() - 0.5) * 0.05) + Math.cos(f * 0.1) * 0.2,
        world_z: (Math.random() - 0.5) * 0.1,
      }))
    );
  }, [sequence]);

  const frameToRender = sequence ? activeFrame : (Math.floor(Date.now() / 32) % 60);

  return (
    <div style={{ width: '100%', height, borderRadius: '16px', overflow: 'hidden', backgroundColor: '#020617', border: '1px solid #1e293b' }}>
      <Canvas shadows>
        <PerspectiveCamera makeDefault position={[0, 0, 3]} />
        <OrbitControls enableDamping dampingFactor={0.05} />
        
        {/* Scenery */}
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} intensity={1} />
        <spotLight position={[-10, 10, 10]} angle={0.15} penumbra={1} intensity={1} castShadow />
        
        <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />
        <Grid 
          infiniteGrid 
          fadeDistance={10} 
          sectionSize={1} 
          cellSize={0.2} 
          sectionColor="#1e293b" 
          cellColor="#0f172a" 
        />

        <Skeleton sequence={displaySequence} activeFrame={frameToRender} heatmapMode={landmarks === 'heatmap'} />
      </Canvas>
    </div>
  );
}
