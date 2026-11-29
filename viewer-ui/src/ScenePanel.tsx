import { useEffect, useRef } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { ASPECT, easeFactor, fade, FOV_H_DEG, headToScene, MM, pieceSizeMm, poseToScene, quatFromMat4 } from "./scene";
import type { FrameEvent } from "./state";

const FRUSTUM_MM = 400; // drawn depth of the field of view
const TAU_MS = 80; // easing time constant of the head and the piece (V6, V8)
const MAT_MM = 220; // side of the green reading mat (V9)
const MAT_GAP_MM = 4; // mat behind the piece, on the side away from the camera

type Cells = [number, number] | null | undefined;

const toVec = (o: THREE.Vector3, rowMajor: number[]) => o.set(rowMajor[3], rowMajor[7], rowMajor[11]);
const quat = (m: number[]) => new THREE.Quaternion(...quatFromMat4(m));
// poseToScene scales its rotation part by MM; the quaternion needs the rotation alone.
const unscaled = (m: number[]) => m.map((v, i) => (i < 12 && i % 4 < 3 ? v / MM : v));

// Back of the read grid as the camera sees it: white paper with cols x rows cells.
function gridTexture(cells: Cells): THREE.CanvasTexture {
  const [rows, cols] = cells ?? [10, 10];
  const px = 24;
  const c = document.createElement("canvas");
  c.width = cols * px;
  c.height = rows * px;
  const g = c.getContext("2d")!;
  g.fillStyle = "#f4f4f0";
  g.fillRect(0, 0, c.width, c.height);
  g.strokeStyle = "#555";
  g.lineWidth = 2;
  for (let i = 0; i <= cols; i++) {
    g.beginPath();
    g.moveTo(Math.min(i * px + 1, c.width - 1), 0);
    g.lineTo(Math.min(i * px + 1, c.width - 1), c.height);
    g.stroke();
  }
  for (let j = 0; j <= rows; j++) {
    g.beginPath();
    g.moveTo(0, Math.min(j * px + 1, c.height - 1));
    g.lineTo(c.width, Math.min(j * px + 1, c.height - 1));
    g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// Rectangle in the object frame of jigsaw/pose.py: origin at the grid's cell (0, 0) corner, x along columns,
// y along rows, z = 0, in millimetres (the piece group carries the MM scale).
function rectGeometry(w: number, h: number, z = 0, x0 = 0, y0 = 0): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute([x0, y0, z, x0 + w, y0, z, x0 + w, y0 + h, z, x0, y0 + h, z], 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
  geo.setIndex([0, 2, 1, 0, 3, 2]);
  return geo;
}

function frustumLines(): THREE.LineSegments {
  const x = Math.tan((FOV_H_DEG * Math.PI) / 360) * FRUSTUM_MM * MM;
  const y = x / ASPECT;
  const z = -FRUSTUM_MM * MM;
  const c = [[-x, y, z], [x, y, z], [x, -y, z], [-x, -y, z]];
  const pts: number[] = [];
  c.forEach((p, i) => pts.push(0, 0, 0, ...p, ...p, ...c[(i + 1) % 4]));
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  return new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0x7fb8ff }));
}

const shell = () => new THREE.MeshStandardMaterial({ color: 0xe9ecef, roughness: 0.55 });
const dark = () => new THREE.MeshStandardMaterial({ color: 0x23272e, roughness: 0.4 });

// Base and body of a Reachy Mini, below the head; sizes in mm.
function robotBody(): THREE.Group {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(55 * MM, 60 * MM, 110 * MM, 40), shell());
  body.position.y = -110 * MM;
  const base = new THREE.Mesh(new THREE.CylinderGeometry(75 * MM, 75 * MM, 30 * MM, 48), dark());
  base.position.y = -180 * MM;
  g.add(body, base);
  return g;
}

// Head: a rounded box with two dark lenses on its front face (-z, where the camera looks) and two antennas.
function robotHead(): THREE.Group {
  const g = new THREE.Group();
  g.add(new THREE.Mesh(new RoundedBoxGeometry(160 * MM, 95 * MM, 95 * MM, 4, 22 * MM), shell()));
  for (const x of [-25, 25]) {
    const ring = new THREE.Mesh(new THREE.CircleGeometry(20 * MM, 32), dark());
    const lens = new THREE.Mesh(new THREE.CircleGeometry(16 * MM, 32), new THREE.MeshBasicMaterial({ color: 0x050505 }));
    for (const [m, dz] of [[ring, 0.5], [lens, 0.8]] as const) {
      m.position.set(x * MM, 0, (-47.5 - dz) * MM);
      m.rotation.y = Math.PI;
      g.add(m);
    }
  }
  for (const side of [-1, 1]) {
    const a = new THREE.Group();
    a.position.set(side * 45 * MM, 44 * MM, 10 * MM);
    a.rotation.z = (-side * 15 * Math.PI) / 180; // tilted outward
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(3 * MM, 3 * MM, 90 * MM, 12), dark());
    rod.position.y = 45 * MM;
    const tip = new THREE.Mesh(new THREE.SphereGeometry(7 * MM, 16, 12), dark());
    tip.position.y = 90 * MM;
    a.add(rod, tip);
    g.add(a);
  }
  return g;
}

// A text label drawn on a canvas, always facing the viewer.
function labelSprite(): { sprite: THREE.Sprite; set(text: string): void } {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 128;
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
  sprite.scale.set(1.6, 0.4, 1);
  sprite.renderOrder = 2;
  let shown = "";
  return {
    sprite,
    set(text) {
      if (text === shown) return;
      shown = text;
      const g = c.getContext("2d")!;
      g.clearRect(0, 0, c.width, c.height);
      g.fillStyle = "rgba(13, 16, 20, 0.85)";
      g.beginPath();
      g.roundRect(4, 4, c.width - 8, c.height - 8, 24);
      g.fill();
      g.fillStyle = "#3ddc84";
      g.font = "600 64px system-ui, sans-serif";
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText(text, c.width / 2, c.height / 2 + 2);
      tex.needsUpdate = true;
    },
  };
}

type Target = {
  head: THREE.Quaternion;
  piece: { pos: THREE.Vector3; quat: THREE.Quaternion } | null;
  nullSince: number | null; // performance.now() when the pose went null; null while a pose is present
  cells: Cells;
  label: string | null;
};

// A simple Reachy Mini whose head eases toward the latest head pose, its camera's field of view to scale,
// and the read piece on its reading mat at rvec, tvec, eased the same way and faded out when the pose is lost.
export function ScenePanel({ frame, headPose }: { frame: FrameEvent | null; headPose: number[] | null }) {
  const host = useRef<HTMLDivElement>(null);
  const target = useRef<Target>({ head: new THREE.Quaternion(), piece: null, nullSince: null, cells: null, label: null });

  useEffect(() => {
    const el = host.current!;
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(window.devicePixelRatio);
    el.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b0e12);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 2.0));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(3, 5, 4);
    scene.add(sun);
    const floor = new THREE.GridHelper(10, 20, 0x3a4350, 0x222a34);
    floor.position.y = -195 * MM;
    scene.add(floor, robotBody());

    const head = new THREE.Group(); // head frame; the camera sits at its origin and looks down -z
    head.add(robotHead(), frustumLines());
    scene.add(head);

    const piece = new THREE.Group(); // object frame of jigsaw/pose.py, in mm
    piece.scale.setScalar(MM);
    piece.visible = false;
    const paperMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, transparent: true });
    const paper = new THREE.Mesh(rectGeometry(36, 36), paperMat);
    const matMat = new THREE.MeshBasicMaterial({ color: 0x3aa655, side: THREE.DoubleSide, transparent: true });
    const mat = new THREE.Mesh(new THREE.BufferGeometry(), matMat);
    piece.add(mat, paper);
    head.add(piece);
    const label = labelSprite();
    label.sprite.visible = false;
    head.add(label.sprite);

    let shownCells = "none";
    const setCells = (cells: Cells) => {
      const key = cells ? cells.join("x") : "";
      if (key === shownCells) return;
      shownCells = key;
      const [w, h] = pieceSizeMm(cells);
      paper.geometry.dispose();
      paper.geometry = rectGeometry(w, h);
      paperMat.map?.dispose();
      paperMat.map = gridTexture(cells);
      paperMat.needsUpdate = true;
      mat.geometry.dispose();
      mat.geometry = rectGeometry(MAT_MM, MAT_MM, MAT_GAP_MM, w / 2 - MAT_MM / 2, h / 2 - MAT_MM / 2);
    };

    const view = new THREE.PerspectiveCamera(42, 1, 0.05, 100); // in front of the robot, to its right
    view.position.set(8.9, 3.4, -1.95);
    view.lookAt(0, -0.55, -1.7);

    const resize = () => {
      const { clientWidth: w, clientHeight: h } = el;
      renderer.setSize(w, h, false);
      view.aspect = w / Math.max(h, 1);
      view.updateProjectionMatrix();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(el);
    resize();

    const w = window as Window & { __sceneRenders?: number };
    w.__sceneRenders = 0;
    const forward = new THREE.Vector3();
    const center = new THREE.Vector3();
    let last = performance.now();
    let pitchShown = "";
    renderer.setAnimationLoop(() => {
      const now = performance.now();
      const k = easeFactor(now - last, TAU_MS);
      last = now;
      const t = target.current;

      head.quaternion.slerp(t.head, k);
      forward.set(0, 0, -1).applyQuaternion(head.quaternion);
      const pitch = ((Math.asin(Math.max(-1, Math.min(1, -forward.y))) * 180) / Math.PI).toFixed(1);
      if (pitch !== pitchShown) el.setAttribute("data-head-pitch", (pitchShown = pitch === "-0.0" ? "0.0" : pitch));

      const opacity = fade(t.nullSince === null ? null : now - t.nullSince);
      if (t.piece && opacity > 0) {
        setCells(t.cells);
        if (!piece.visible) {
          piece.position.copy(t.piece.pos); // a piece that reappears starts where it is, not where it was
          piece.quaternion.copy(t.piece.quat);
        } else {
          piece.position.lerp(t.piece.pos, k);
          piece.quaternion.slerp(t.piece.quat, k);
        }
      }
      piece.visible = !!t.piece && opacity > 0;
      paperMat.opacity = opacity;
      matMat.opacity = 0.9 * opacity;

      label.sprite.visible = piece.visible && t.label !== null;
      if (label.sprite.visible) {
        label.set(t.label!);
        const [pw, ph] = pieceSizeMm(t.cells);
        center.set(pw / 2, ph / 2, 0).applyMatrix4(piece.matrix.compose(piece.position, piece.quaternion, piece.scale));
        label.sprite.position.set(center.x, center.y + 0.55, center.z);
        label.sprite.material.opacity = opacity;
      }

      renderer.render(scene, view);
      w.__sceneRenders!++; // read by the W8 and V10 frame-rate tests
    });

    return () => {
      renderer.setAnimationLoop(null);
      observer.disconnect();
      renderer.dispose();
      el.removeChild(renderer.domElement);
    };
  }, []);

  useEffect(() => {
    target.current.head = headPose ? quat(headToScene(headPose)) : new THREE.Quaternion();
  }, [headPose]);

  const rvec = frame?.rvec ?? null;
  const tvec = frame?.tvec ?? null;
  const hasPose = !!(rvec && tvec);
  const d = frame?.decision;
  useEffect(() => {
    const t = target.current;
    if (rvec && tvec) {
      const m = poseToScene(rvec, tvec);
      t.piece = { pos: toVec(new THREE.Vector3(), m), quat: quat(unscaled(m)) };
      t.nullSince = null;
      t.cells = frame?.cells;
      t.label = d?.kind === "read" ? `Row ${d.row + 1}, column ${d.col + 1}` : null;
    } else if (t.nullSince === null) {
      t.nullSince = performance.now();
    }
  }, [frame?.t, rvec?.join(), tvec?.join()]);

  return (
    <section className="panel scene" aria-label="3D view">
      <div className="scene-host" ref={host} data-testid="scene" data-piece-visible={hasPose} data-head-pitch="0.0" />
      <p className="caption">{hasPose ? `Piece ${Math.round(Math.hypot(...tvec!))} mm from the camera` : "No piece pose"}</p>
    </section>
  );
}
