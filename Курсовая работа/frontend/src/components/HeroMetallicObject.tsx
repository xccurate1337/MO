import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

interface BlockDescriptor {
  mesh: THREE.Mesh;
  ix: number;
  iy: number;
  iz: number;
  homePos: THREE.Vector3;
}

function easeInOutCubic(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

// Плавный поворот грани на 90 градусов с небольшой паузой в крайней точке и возвратом
function mechanicalTwistCurve(u: number): number {
  if (u <= 0 || u >= 1) return 0;
  if (u < 0.40) {
    return easeInOutCubic(u / 0.40);
  }
  if (u <= 0.60) {
    return 1.0;
  }
  return 1.0 - easeInOutCubic((u - 0.60) / 0.40);
}

type AxisType = 'X' | 'Y' | 'Z';

interface ActiveSliceMove {
  active: boolean;
  delay: number;
  elapsed: number;
  duration: number;
  direction: number;
  angle: number;
}

export const HeroMetallicObject: React.FC = () => {
  const mountRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    const width = mount.clientWidth || 360;
    const height = mount.clientHeight || 340;

    // Сцена, камера и WebGL-рендерер
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(33, width / height, 0.1, 100);
    camera.position.set(0, 0, 6.7);

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance'
    });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.setClearColor(0x000000, 0);
    mount.appendChild(renderer.domElement);

    // Карта окружения для мягких бликов на гранях
    const envCanvas = document.createElement('canvas');
    envCanvas.width = 512;
    envCanvas.height = 256;
    const ctx = envCanvas.getContext('2d');
    if (ctx) {
      ctx.fillStyle = '#050608';
      ctx.fillRect(0, 0, 512, 256);

      const topSoftbox = ctx.createLinearGradient(0, 0, 0, 100);
      topSoftbox.addColorStop(0, 'rgba(255, 255, 255, 0.85)');
      topSoftbox.addColorStop(0.4, 'rgba(200, 215, 230, 0.25)');
      topSoftbox.addColorStop(1, 'rgba(5, 6, 8, 0)');
      ctx.fillStyle = topSoftbox;
      ctx.fillRect(80, 0, 350, 100);

      const rightStrip = ctx.createRadialGradient(380, 70, 5, 380, 70, 90);
      rightStrip.addColorStop(0, 'rgba(255, 255, 255, 0.7)');
      rightStrip.addColorStop(0.5, 'rgba(150, 170, 195, 0.15)');
      rightStrip.addColorStop(1, 'rgba(5, 6, 8, 0)');
      ctx.fillStyle = rightStrip;
      ctx.beginPath();
      ctx.arc(380, 70, 90, 0, Math.PI * 2);
      ctx.fill();

      const leftRim = ctx.createRadialGradient(100, 130, 5, 100, 130, 70);
      leftRim.addColorStop(0, 'rgba(160, 180, 205, 0.35)');
      leftRim.addColorStop(1, 'rgba(5, 6, 8, 0)');
      ctx.fillStyle = leftRim;
      ctx.beginPath();
      ctx.arc(100, 130, 70, 0, Math.PI * 2);
      ctx.fill();
    }
    const envTexture = new THREE.CanvasTexture(envCanvas);
    envTexture.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = envTexture;

    // Освещение
    scene.add(new THREE.AmbientLight(0x22262d, 0.85));

    const keyLight = new THREE.DirectionalLight(0xffffff, 2.8);
    keyLight.position.set(3.8, 5.0, 3.8);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x5a6575, 0.75);
    fillLight.position.set(-3.5, -2.0, 2.8);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0xdde5ee, 2.4);
    rimLight.position.set(-3.5, 4.0, -3.8);
    scene.add(rimLight);

    const bounceLight = new THREE.DirectionalLight(0x181c22, 0.5);
    bounceLight.position.set(0, -4.0, 0);
    scene.add(bounceLight);

    // Сборка 3x3x3 сегментов куба
    const masterGroup = new THREE.Group();
    scene.add(masterGroup);

    const cubeGroup = new THREE.Group();
    masterGroup.add(cubeGroup);

    const pivotA = new THREE.Group();
    const pivotB = new THREE.Group();
    cubeGroup.add(pivotA);
    cubeGroup.add(pivotB);

    const baseRotationX = 0.38;
    const baseRotationY = -0.48;
    const baseRotationZ = 0.14;

    const segmentSize = 0.612;
    const spacing = 0.655;
    const bevelRadius = 0.046;
    const bevelSegments = 6;

    const segmentGeometry = new RoundedBoxGeometry(
      segmentSize,
      segmentSize,
      segmentSize,
      bevelSegments,
      bevelRadius
    );

    const cubeMaterial = new THREE.MeshPhysicalMaterial({
      color: 0x0c0e12,
      roughness: 0.24,
      metalness: 0.12,
      clearcoat: 0.55,
      clearcoatRoughness: 0.18,
      reflectivity: 0.75,
      envMapIntensity: 1.1,
    });

    const blocks: BlockDescriptor[] = [];
    for (let x = -1; x <= 1; x++) {
      for (let y = -1; y <= 1; y++) {
        for (let z = -1; z <= 1; z++) {
          const mesh = new THREE.Mesh(segmentGeometry, cubeMaterial);
          const homePos = new THREE.Vector3(x * spacing, y * spacing, z * spacing);
          mesh.position.copy(homePos);
          cubeGroup.add(mesh);
          blocks.push({ mesh, ix: x, iy: y, iz: z, homePos });
        }
      }
    }

    const resetBlocksToHome = () => {
      blocks.forEach(b => {
        if (b.mesh.parent !== cubeGroup) {
          cubeGroup.add(b.mesh);
        }
        b.mesh.position.copy(b.homePos);
        b.mesh.rotation.set(0, 0, 0);
      });
      pivotA.rotation.set(0, 0, 0);
      pivotB.rotation.set(0, 0, 0);
    };

    // Реакция на движение курсора
    let mouseX = 0;
    let mouseY = 0;
    let targetX = 0;
    let targetY = 0;

    const handleMouseMove = (event: MouseEvent) => {
      const rect = mount.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      targetX = x * 0.22;
      targetY = y * 0.22;
    };

    window.addEventListener('mousemove', handleMouseMove);

    // Анимация поворота граней
    let currentAxis: AxisType = 'Y';
    let isKinematicActive = false;
    let restCooldownTimer = 0.6;

    const moveA: ActiveSliceMove = {
      active: false,
      delay: 0,
      elapsed: 0,
      duration: 2.2,
      direction: 1,
      angle: 0
    };

    const moveB: ActiveSliceMove = {
      active: false,
      delay: 0,
      elapsed: 0,
      duration: 2.2,
      direction: -1,
      angle: 0
    };

    const triggerNextKinematicEvent = () => {
      resetBlocksToHome();

      const allAxes: AxisType[] = ['X', 'Y', 'Z'];
      const candidateAxes = allAxes.filter(a => a !== currentAxis);
      currentAxis = candidateAxes[Math.floor(Math.random() * candidateAxes.length)];

      if (currentAxis === 'Y') {
        blocks.forEach(b => {
          if (b.iy === 1) pivotA.add(b.mesh);
          else if (b.iy === -1) pivotB.add(b.mesh);
        });
      } else if (currentAxis === 'X') {
        blocks.forEach(b => {
          if (b.ix === 1) pivotA.add(b.mesh);
          else if (b.ix === -1) pivotB.add(b.mesh);
        });
      } else {
        blocks.forEach(b => {
          if (b.iz === 1) pivotA.add(b.mesh);
          else if (b.iz === -1) pivotB.add(b.mesh);
        });
      }

      const modeRoll = Math.random();

      if (modeRoll < 0.35) {
        moveA.active = true;
        moveA.delay = 0;
        moveA.elapsed = 0;
        moveA.duration = 1.9 + Math.random() * 0.7;
        moveA.direction = Math.random() > 0.5 ? 1 : -1;
        moveA.angle = 0;

        moveB.active = false;
        moveB.angle = 0;
      } else if (modeRoll < 0.70) {
        moveA.active = false;
        moveA.angle = 0;

        moveB.active = true;
        moveB.delay = 0;
        moveB.elapsed = 0;
        moveB.duration = 1.9 + Math.random() * 0.7;
        moveB.direction = Math.random() > 0.5 ? 1 : -1;
        moveB.angle = 0;
      } else {
        const aStartsFirst = Math.random() > 0.5;
        const staggerDelay = 0.35 + Math.random() * 0.55;

        moveA.active = true;
        moveA.delay = aStartsFirst ? 0 : staggerDelay;
        moveA.elapsed = 0;
        moveA.duration = 2.0 + Math.random() * 0.6;
        moveA.direction = Math.random() > 0.5 ? 1 : -1;
        moveA.angle = 0;

        moveB.active = true;
        moveB.delay = aStartsFirst ? staggerDelay : 0;
        moveB.elapsed = 0;
        moveB.duration = 2.0 + Math.random() * 0.6;
        moveB.direction = Math.random() > 0.5 ? 1 : -1;
        moveB.angle = 0;
      }

      isKinematicActive = true;
    };

    let animationFrameId: number;
    const clock = new THREE.Clock();

    const animate = () => {
      animationFrameId = requestAnimationFrame(animate);
      const delta = Math.min(clock.getDelta(), 0.1);
      const elapsedTime = clock.getElapsedTime();

      mouseX += (targetX - mouseX) * 0.04;
      mouseY += (targetY - mouseY) * 0.04;

      const rotY = baseRotationY + elapsedTime * 0.13 + Math.sin(elapsedTime * 0.11) * 0.10;
      const rotX = baseRotationX + elapsedTime * 0.045 + Math.cos(elapsedTime * 0.14) * 0.08;
      const rotZ = baseRotationZ + Math.sin(elapsedTime * 0.09) * 0.07 + Math.cos(elapsedTime * 0.16) * 0.04;

      masterGroup.rotation.x = rotX + mouseY;
      masterGroup.rotation.y = rotY + mouseX;
      masterGroup.rotation.z = rotZ - mouseX * 0.35;

      masterGroup.position.y = 0.05 + Math.sin(elapsedTime * 0.55) * 0.035;
      masterGroup.position.x = Math.cos(elapsedTime * 0.40) * 0.02;

      const targetQuarterAngle = Math.PI / 2;

      if (isKinematicActive) {
        if (moveA.active) {
          moveA.elapsed += delta;
          if (moveA.elapsed >= moveA.delay) {
            const uA = (moveA.elapsed - moveA.delay) / moveA.duration;
            if (uA >= 1.0) {
              moveA.angle = 0;
              moveA.active = false;
            } else {
              moveA.angle = mechanicalTwistCurve(uA) * moveA.direction * targetQuarterAngle;
            }
          }
        }

        if (moveB.active) {
          moveB.elapsed += delta;
          if (moveB.elapsed >= moveB.delay) {
            const uB = (moveB.elapsed - moveB.delay) / moveB.duration;
            if (uB >= 1.0) {
              moveB.angle = 0;
              moveB.active = false;
            } else {
              moveB.angle = mechanicalTwistCurve(uB) * moveB.direction * targetQuarterAngle;
            }
          }
        }

        if (!moveA.active && !moveB.active) {
          isKinematicActive = false;
          resetBlocksToHome();
          restCooldownTimer = 0.5 + Math.random() * 1.3;
        }
      } else {
        restCooldownTimer -= delta;
        if (restCooldownTimer <= 0) {
          triggerNextKinematicEvent();
        }
      }

      if (currentAxis === 'Y') {
        pivotA.rotation.set(0, moveA.angle, 0);
        pivotB.rotation.set(0, moveB.angle, 0);
      } else if (currentAxis === 'X') {
        pivotA.rotation.set(moveA.angle, 0, 0);
        pivotB.rotation.set(moveB.angle, 0, 0);
      } else {
        pivotA.rotation.set(0, 0, moveA.angle);
        pivotB.rotation.set(0, 0, moveB.angle);
      }

      renderer.render(scene, camera);
    };

    animate();

    const handleResize = () => {
      if (!mount) return;
      const newW = mount.clientWidth;
      const newH = mount.clientHeight;
      camera.aspect = newW / newH;
      camera.updateProjectionMatrix();
      renderer.setSize(newW, newH);
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animationFrameId);
      if (mount && renderer.domElement) {
        mount.removeChild(renderer.domElement);
      }

      segmentGeometry.dispose();
      cubeMaterial.dispose();
      envTexture.dispose();
      renderer.dispose();
    };
  }, []);

  return (
    <div
      className="relative w-full max-w-[360px] sm:max-w-[400px] h-[330px] sm:h-[360px] flex items-center justify-center select-none mx-auto -translate-y-4 sm:-translate-y-6 lg:-translate-y-8 overflow-visible"
    >
      <div
        ref={mountRef}
        className="w-full h-full cursor-grab active:cursor-grabbing overflow-visible"
      />
    </div>
  );
};
