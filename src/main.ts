import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Interact } from './interact';
import { Player } from './player';
import type { Place } from './types';
import { loadWorld } from './world';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const canvas = $<HTMLCanvasElement>('view');
const cover = $('cover');
const status = $('status');
/** 白天开着灯时房间里的平均亮度，曝光以它为准 */
const NORMAL = 0.88;
const touch = matchMedia('(pointer: coarse)').matches;
document.body.classList.toggle('touch', touch);
cover.classList.add('loading');

async function start() {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.5;
  let ratio = Math.min(devicePixelRatio, touch ? 1.6 : 2);
  renderer.setPixelRatio(ratio);

  const bar = $<HTMLProgressElement>('bar');
  const world = await loadWorld(renderer, touch, (v) => {
    bar.value = v;
  });
  const man = world.manifest;

  const cam = new THREE.PerspectiveCamera(68, 1, 0.03, 40);
  const player = new Player(canvas, $('stick'), man);
  const act = new Interact(world, player, cam, canvas, $('tag'));
  player.onStep = (p, v) => act.physics.push(p, v);

  // 俯视总览
  const mid = new THREE.Vector3((man.bounds.x0 + man.bounds.x1) / 2, 0.4, (man.bounds.z0 + man.bounds.z1) / 2);
  const top = new THREE.PerspectiveCamera(38, 1, 0.1, 80);
  const orbit = new OrbitControls(top, canvas);
  orbit.target.copy(mid);
  orbit.enableDamping = true;
  orbit.minDistance = 4;
  orbit.maxDistance = 30;
  orbit.maxPolarAngle = 1.35;
  orbit.enabled = false;
  let overview = false;

  function frameOverview() {
    // 竖屏时房间长边朝上，横屏时长边横放
    const long = man.bounds.z1 - man.bounds.z0;
    const wide = man.bounds.x1 - man.bounds.x0;
    const portrait = innerWidth < innerHeight;
    const [h, w] = portrait ? [long, wide] : [wide * 1.35, long];
    const t = Math.tan(THREE.MathUtils.degToRad(top.fov / 2));
    const dist = Math.max(h / 2 / t, w / 2 / (t * (innerWidth / innerHeight))) * 1.18 + 2;
    top.position.copy(mid).add(portrait ? new THREE.Vector3(0.01, dist * 0.96, dist * 0.28) : new THREE.Vector3(-dist * 0.42, dist * 0.9, 0.01));
    orbit.update();
  }

  const btn = $<HTMLButtonElement>('overview');
  const where = $('where');
  const hint = $('hint');
  let hintTimer = 0;
  function tell(text: string) {
    hint.textContent = text;
    hint.classList.remove('gone');
    clearTimeout(hintTimer);
    hintTimer = window.setTimeout(() => hint.classList.add('gone'), 7000);
  }
  const walkHelp = touch ? '左下角摇杆走动，滑动转头；点一下开关、柜门和屏幕，按住东西再拖' : 'W A S D 走动，C 蹲下，按住鼠标拖动转头；点开关、柜门、风扇，按住椅子、瓶子、毛巾可以拖';
  const topHelp = touch ? '单指旋转，双指缩放和平移' : '左键拖动旋转，滚轮缩放，右键拖动平移';

  function setOverview(on: boolean) {
    overview = on;
    world.setOverview(on);
    orbit.enabled = on;
    player.enabled = !on;
    player.release();
    act.release();
    document.body.classList.toggle('top', on);
    btn.setAttribute('aria-pressed', String(on));
    btn.textContent = on ? '回到房间' : '俯视总览';
    if (on) {
      document.exitPointerLock?.();
      frameOverview();
    }
    tell(on ? topHelp : walkHelp);
  }
  btn.onclick = () => setOverview(!overview);

  const nav = $('places');
  for (const p of man.places) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = p.name;
    b.onclick = () => go(p);
    nav.append(b);
  }
  const seatBtn = document.createElement('button');
  seatBtn.type = 'button';
  seatBtn.textContent = man.seat.name;
  seatBtn.onclick = () => {
    if (overview) setOverview(false);
    player.sit(man.seat);
    canvas.focus({ preventScroll: true });
    tell(touch ? '坐在上铺，滑动转头；推一下摇杆就下床' : '坐在上铺，拖动转头；按 W A S D 就下床');
  };
  nav.append(seatBtn);
  player.onStandUp = () => tell(walkHelp);
  function go(p: Place) {
    if (overview) setOverview(false);
    player.place(p);
    canvas.focus({ preventScroll: true });
  }

  // ---------- 灯光和时间 ----------
  const panel = $('panel');
  const panelBtn = $<HTMLButtonElement>('light');
  const hour = $<HTMLInputElement>('hour');
  const clock = $('clock');
  panelBtn.onclick = () => {
    panel.hidden = !panel.hidden;
    panelBtn.setAttribute('aria-expanded', String(!panel.hidden));
  };
  function setHour(h: number) {
    world.rig.hour = h;
    hour.value = String(h);
    const m = Math.round(h * 60) % 1440;
    clock.textContent = `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
    hour.setAttribute('aria-valuetext', clock.textContent);
  }
  hour.oninput = () => setHour(Number(hour.value));
  for (const b of document.querySelectorAll<HTMLButtonElement>('#times button')) b.onclick = () => setHour(Number(b.dataset.h));
  setHour(world.rig.hour);
  const toggles: [HTMLButtonElement, () => boolean][] = [];
  function toggle(text: string, get: () => boolean, set: (on: boolean) => void) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = text;
    b.onclick = () => set(!get());
    $('lamps').append(b);
    toggles.push([b, get]);
  }
  const { rig } = world;
  toggle('日光灯', () => rig.on.tube1, (on) => act.lamp(['tube1', 'tube2'], on));
  toggle('通道灯', () => rig.on.passage, (on) => act.lamp(['passage'], on));
  toggle('厕所灯', () => rig.on.bath, (on) => act.lamp(['bath'], on));
  toggle('屏幕', () => [...act.screens.values()].some(Boolean), (on) => {
    for (const n of act.screens.keys()) act.screen(n, on);
  });
  toggle('风扇', () => act.fans.some((f) => f.level > 0), (on) => {
    for (const f of act.fans) act.setFan(f, on ? 1 : 0);
  });
  act.onState = () => {
    for (const [b, get] of toggles) b.setAttribute('aria-pressed', String(get()));
  };
  act.onState();
  $<HTMLButtonElement>('reset').onclick = () => act.reset();

  canvas.addEventListener('dblclick', () => {
    if (touch || overview || act.hover) return;
    try {
      const r = canvas.requestPointerLock?.() as unknown as Promise<void> | undefined;
      r?.catch?.(() => tell('这个页面不能锁定鼠标，按住拖动也可以转头'));
    } catch {
      tell('这个页面不能锁定鼠标，按住拖动也可以转头');
    }
  });

  function resize() {
    renderer.setSize(innerWidth, innerHeight, false);
    for (const c of [cam, top]) {
      c.aspect = innerWidth / innerHeight;
      c.updateProjectionMatrix();
    }
    cam.fov = innerWidth < innerHeight ? 78 : 66;
    cam.updateProjectionMatrix();
    if (overview) frameOverview();
  }
  addEventListener('resize', resize);
  resize();
  player.place(man.places[1]);

  // 显卡吃力时自动降低清晰度
  let slow = 0;
  let last = performance.now();
  let room = '';
  let held = false;
  let eye = 1.5;
  let first = true;
  /** 眼睛对当前亮度的适应：平时是 1.5，暗处放大，但不会放到和白天一样亮 */
  const ahead = new THREE.Vector3();
  function see(c: THREE.Camera) {
    // 脚下和前方几处一起算：看向亮窗时收一点，在昏暗的床帘里往外看也不会白成一片
    let b = rig.brightness(c === cam ? c.position : mid);
    if (c === cam) {
      c.getWorldDirection(ahead);
      const far = (act.physics.pick(c.position, ahead, 3.2)?.dist ?? 3.2) - 0.2; // 只算到前面挡住的东西为止
      for (const k of [0.3, 0.65, 1]) b += rig.brightness(new THREE.Vector3().copy(c.position).addScaledVector(ahead, far * k));
      b /= 4;
    }
    b = Math.max(b, 1e-5);
    return 1.3 * THREE.MathUtils.clamp(Math.pow(NORMAL / b, b < NORMAL ? 0.78 : 0.3), 0.6, 58);
  }
  function frame(now: number) {
    const raw = (now - last) / 1000;
    last = now;
    const dt = Math.min(raw, 0.05);
    if (raw < 0.5) slow = raw > 0.036 ? slow + 1 : Math.max(0, slow - 1);
    if (slow > 45 && ratio > 0.75) {
      ratio = Math.max(0.75, ratio * 0.8);
      renderer.setPixelRatio(ratio);
      slow = 0;
    }
    if (held) return;
    if (overview) orbit.update();
    else player.update(player.enabled ? dt : 0, cam);
    act.update(dt, !overview && player.enabled);
    const e = see(overview ? top : cam);
    eye += (e - eye) * (first ? 1 : 1 - Math.exp(-dt * (e > eye ? 0.9 : 2.6))); // 变亮时眼睛适应得快，变暗时慢
    first = false;
    renderer.toneMappingExposure = eye;
    world.update(dt, eye, cam.position);
    const r = man.rooms.find((b) => player.pos.x >= b.x0 && player.pos.x <= b.x1 && player.pos.z >= b.z0 && player.pos.z <= b.z1);
    const name = overview ? '俯视总览' : player.seated ? man.seat.name : (r?.name ?? room);
    if (name !== room) where.textContent = room = name;
    renderer.render(world.scene, overview ? top : cam);
  }
  renderer.setAnimationLoop(frame);

  cover.classList.remove('loading');
  bar.hidden = true;
  status.textContent = '按照片还原的宿舍：两排床和书桌、大门通道、厕所、阳台，都可以走进去看。';
  $('help').textContent = walkHelp;
  const enter = $<HTMLButtonElement>('enter');
  enter.hidden = false;
  enter.onclick = () => {
    cover.classList.add('off');
    setTimeout(() => (cover.hidden = true), 600);
    $('hud').hidden = false;
    player.enabled = act.enabled = true;
    canvas.focus({ preventScroll: true });
    tell(walkHelp);
    setTimeout(() => void world.refine().catch(() => {}), 1500); // 没下载成就继续用小图
  };

  if (location.hash === '#debug') {
    // 开发用：按指定机位出图，和照片对比
    Object.assign(window, {
      room221: {
        world, player, act, cam, renderer, setHour, see,
        get eye() { return eye; },
        set eye(v: number) { eye = v; },
        shoot(m: number[], fovY: number) {
          held = true;
          const c = new THREE.PerspectiveCamera(fovY, innerWidth / innerHeight, 0.02, 40);
          c.matrixAutoUpdate = false;
          c.matrix.fromArray(m);
          c.matrixWorld.copy(c.matrix);
          renderer.render(world.scene, c);
        },
        resume: () => (held = false),
      },
    });
  }
}

start().catch((e: unknown) => {
  console.error(e);
  $('bar').hidden = true;
  status.textContent = document.createElement('canvas').getContext('webgl2')
    ? '房间没有载入成功，请检查网络后刷新页面。'
    : '这个浏览器不支持 WebGL 2，请换用新版 Chrome、Edge 或 Safari。';
});
