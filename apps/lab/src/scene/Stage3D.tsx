// The whole 3D part (three.js + react-three-fiber + drei). Loaded lazily by App so the main
// bundle stays small and phones that get the fallback never download it.
import { useEffect } from "react";
import { Canvas } from "@react-three/fiber";
import { useProgress } from "@react-three/drei";
import * as THREE from "three";
import { World } from "./World";
import { store } from "../state/store";

/** Mirrors drei's loading progress into the store (the Landing LoadBar reads it). */
function ProgressBridge() {
  const { progress, active } = useProgress();
  useEffect(() => { store.set({ loadPct: progress, loadActive: active }); }, [progress, active]);
  return null;
}

export default function Stage3D({ director, quality }: { director: boolean; quality: string }) {
  return (
    <>
      <ProgressBridge />
      <Canvas
        shadows="soft"
        dpr={director ? 1 : quality === "high" ? [1, 1.75] : quality === "medium" ? [1, 1.25] : 1}
        camera={{ fov: 62, near: 0.1, far: 500, position: [0, 1.6, 4.6] }}
        gl={{ antialias: true, powerPreference: "high-performance" }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.0; }}
      >
        <World />
      </Canvas>
    </>
  );
}
