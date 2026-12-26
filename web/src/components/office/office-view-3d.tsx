"use client";

import { useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Html, Line } from "@react-three/drei";
import { MathUtils, type Group } from "three";
import type { Line2 } from "three-stdlib";
import { PauseIcon, PlayIcon, RotateCcwIcon, RotateCwIcon } from "lucide-react";

import type { OfficeRoomView } from "@/components/office/office-view";
import { NOT_NEEDED_COLOR_3D, STATUS_LABEL, type RoomStatus } from "@/lib/office-rooms";
import { Button } from "@/components/ui/button";

const ROTATE_STEP = Math.PI / 6;
const SPIN_SPEED = 0.25;
const ROOM_RADIUS = 3.4;

function roomColor(status: RoomStatus, color: string): string {
  return status === "not_needed" ? NOT_NEEDED_COLOR_3D : color;
}

export function OfficeView3D({
  rooms,
  supervisor,
  reduceMotion,
}: {
  rooms: OfficeRoomView[];
  supervisor: { status: RoomStatus; color: string };
  reduceMotion: boolean;
}) {
  const [targetRotation, setTargetRotation] = useState(0);
  const [spinning, setSpinning] = useState(false);

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="h-96 w-full max-w-2xl overflow-hidden rounded-2xl border border-border bg-muted/30">
        <Canvas camera={{ position: [0, 6, 9], fov: 45 }}>
          <ambientLight intensity={0.7} />
          <directionalLight position={[4, 6, 4]} intensity={1} />
          <SceneContents
            rooms={rooms}
            supervisor={supervisor}
            targetRotation={targetRotation}
            spinning={spinning && !reduceMotion}
            reduceMotion={reduceMotion}
          />
        </Canvas>
      </div>

      <div className="flex items-center gap-1" role="group" aria-label="3D view controls">
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Rotate left"
          onClick={() => setTargetRotation((r) => r - ROTATE_STEP)}
        >
          <RotateCcwIcon className="size-4" />
        </Button>
        {!reduceMotion && (
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={spinning ? "Pause rotation" : "Spin"}
            aria-pressed={spinning}
            onClick={() => setSpinning((s) => !s)}
          >
            {spinning ? <PauseIcon className="size-4" /> : <PlayIcon className="size-4" />}
          </Button>
        )}
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Rotate right"
          onClick={() => setTargetRotation((r) => r + ROTATE_STEP)}
        >
          <RotateCwIcon className="size-4" />
        </Button>
      </div>
    </div>
  );
}

function SceneContents({
  rooms,
  supervisor,
  targetRotation,
  spinning,
  reduceMotion,
}: {
  rooms: OfficeRoomView[];
  supervisor: { status: RoomStatus; color: string };
  targetRotation: number;
  spinning: boolean;
  reduceMotion: boolean;
}) {
  const groupRef = useRef<Group>(null!);

  useFrame((_, delta) => {
    const group = groupRef.current;
    if (!group) return;
    if (spinning) {
      group.rotation.y += delta * SPIN_SPEED;
    } else if (reduceMotion) {
      group.rotation.y = targetRotation;
    } else {
      group.rotation.y = MathUtils.lerp(group.rotation.y, targetRotation, Math.min(delta * 4, 1));
    }
  });

  return (
    <group ref={groupRef}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.11, 0]} receiveShadow>
        <circleGeometry args={[5.2, 48]} />
        <meshStandardMaterial color="#1e293b" />
      </mesh>

      <SupervisorNode status={supervisor.status} color={supervisor.color} />

      {rooms.map((room, i) => {
        const angle = (i / rooms.length) * Math.PI * 2;
        const position: [number, number, number] = [
          Math.cos(angle) * ROOM_RADIUS,
          0,
          Math.sin(angle) * ROOM_RADIUS,
        ];
        return (
          <RoomNode3D
            key={room.key}
            position={position}
            label={room.label}
            status={room.status}
            color={room.color3d}
            onSelect={room.onSelect}
            reduceMotion={reduceMotion}
          />
        );
      })}
    </group>
  );
}

function SupervisorNode({ status, color }: { status: RoomStatus; color: string }) {
  const isActive = status === "working";
  return (
    <group position={[0, 0, 0]}>
      <mesh position={[0, 0, 0]}>
        <cylinderGeometry args={[1, 1, 0.3, 32]} />
        <meshStandardMaterial
          color={color}
          emissive={isActive ? color : "#000000"}
          emissiveIntensity={isActive ? 0.6 : 0}
        />
      </mesh>
      <Html position={[0, 0.9, 0]} center distanceFactor={10} occlude>
        <div className="flex flex-col items-center gap-0.5 rounded-md bg-background/90 px-2 py-1 text-center shadow-sm">
          <span className="text-xs font-semibold whitespace-nowrap">Supervisor</span>
          <span className="text-[10px] whitespace-nowrap text-muted-foreground">
            {STATUS_LABEL[status]}
          </span>
        </div>
      </Html>
    </group>
  );
}

function RoomNode3D({
  position,
  label,
  status,
  color,
  onSelect,
  reduceMotion,
}: {
  position: [number, number, number];
  label: string;
  status: RoomStatus;
  color: string;
  onSelect?: () => void;
  reduceMotion: boolean;
}) {
  const isActive = status === "working";
  const resolvedColor = roomColor(status, color);
  const dashRef = useRef<Line2>(null);

  useFrame((_, delta) => {
    if (!isActive || reduceMotion) return;
    const material = dashRef.current?.material;
    if (material) material.dashOffset -= delta * 2;
  });

  return (
    <group position={position}>
      <mesh>
        <cylinderGeometry args={[0.7, 0.7, 0.25, 24]} />
        <meshStandardMaterial
          color={resolvedColor}
          emissive={isActive ? resolvedColor : "#000000"}
          emissiveIntensity={isActive ? 0.5 : 0}
        />
      </mesh>
      <Line
        ref={dashRef}
        points={[
          [0, 0.05, 0],
          [-position[0], 0.05, -position[2]],
        ]}
        color={isActive ? resolvedColor : "#475569"}
        lineWidth={isActive ? 2 : 1}
        dashed
        dashSize={0.25}
        gapSize={0.15}
      />
      <Html position={[0, 0.8, 0]} center distanceFactor={10} occlude>
        {onSelect ? (
          <button
            type="button"
            onClick={onSelect}
            aria-label={`View ${label} agent details`}
            className="flex flex-col items-center gap-0.5 rounded-md bg-background/90 px-2 py-1 text-center shadow-sm hover:bg-muted"
          >
            <span className="text-xs font-semibold whitespace-nowrap">{label}</span>
            <span className="text-[10px] whitespace-nowrap text-muted-foreground">
              {STATUS_LABEL[status]}
            </span>
          </button>
        ) : (
          <div className="flex flex-col items-center gap-0.5 rounded-md bg-background/90 px-2 py-1 text-center shadow-sm">
            <span className="text-xs font-semibold whitespace-nowrap">{label}</span>
            <span className="text-[10px] whitespace-nowrap text-muted-foreground">
              {STATUS_LABEL[status]}
            </span>
          </div>
        )}
      </Html>
    </group>
  );
}
