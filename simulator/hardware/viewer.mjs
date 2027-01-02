// A board in three dimensions: turned with a finger, touched to learn what each part is. The models are made by hardware/models.py.
import { Box3, DirectionalLight, GLTFLoader, Group, MeshBasicMaterial, MeshoptDecoder, NeutralToneMapping, OrbitControls, PerspectiveCamera, PMREMGenerator, Raycaster, RoomEnvironment, Scene, SRGBColorSpace, CanvasTexture, Vector2, Vector3, WebGLRenderer } from './three.mjs';

const here = (path) => new URL(path, import.meta.url).href;
export const boards = await (await fetch(here('boards.json'))).json();

/** What a node of the model is: its name says it, "chip:QFN-56" with the package after the colon. */
export const PARTS = {
  esp32: ['ESP32 module', 'The processor, its flash memory and the antenna, under one shield.'],
  esp8266: ['ESP8266 module', 'The processor with Wi-Fi, its flash memory and the antenna.'],
  avr: ['ATmega328P', 'The processor of the Uno. It sits in a socket: a burnt one is changed in a minute.'],
  jack: ['Power socket', 'It takes 7 to 12 volts, when the USB cable is not there.'],
  breadboard: ['Breadboard', 'The five holes of a half row are joined inside; the long lines at the edges carry power and ground.'],
  chip: ['Chip', 'An integrated circuit: a driver, a charger, a USB bridge or a radio.'],
  transistor: ['Transistor or small chip', 'It switches power or a light when a pin says so.'],
  regulator: ['Voltage regulator', 'It makes the 3.3 volts of the chip out of the 5 of the USB cable.'],
  usb: ['USB socket', 'Power, the program and the serial line all come through here.'],
  button: ['Button', 'BOOT and RESET: held together, they put the chip in the mode that takes a new program.'],
  key: ['Key', 'Each key joins its pin to ground when it is pressed.'],
  knob: ['Knob', 'It sits on the shaft of the encoder: turn it, push it.'],
  encoder: ['Rotary encoder', 'Two contacts, A and B, open and close one after the other: which comes first says the direction.'],
  screen: ['Display', 'The picture that the program draws.'],
  display: ['Display module', 'The panel with its own circuit board.'],
  card: ['Memory card slot', 'A microSD card, on the SPI bus.'],
  socket: ['Connector', 'A socket for a battery, a speaker or another board.'],
  pins: ['Pin header', 'The pins of the chip, brought out to be wired.'],
  crystal: ['Crystal', 'It beats the time for the chip.'],
  light: ['Light', 'An LED.'],
  coil: ['Coil', 'It stores energy for the power supply, or filters the radio.'],
  small: ['Resistors and capacitors', 'They keep the supply steady and the signals clean.'],
  wire: ['Wire', 'A connection made by hand.'],
  cable: ['USB cable', 'It must be one that carries data too.'],
  board: ['Circuit board', 'Copper and fibreglass. The tracks between the parts are drawn by us, not the maker’s own.'],
  case: ['Case', 'The body of the device.'],
};
/** The parts of the model that a line of boards.json speaks of. */
const SPEAKS = [[/display|ring.*light/i, ['screen', 'display']], [/knob|wheel|ring|encoder/i, ['knob', 'encoder']], [/usb|uart/i, ['usb']], [/card/i, ['card']], [/light/i, ['light']], [/key|button/i, ['key', 'button']], [/socket|grove|battery|speaker/i, ['socket']], [/power/i, ['transistor', 'regulator']], [/ESP32/i, ['esp32']], [/chip|receiver|radio|sound|microphone|touch/i, ['chip']]];
export const of = (part) => (SPEAKS.find(([say]) => say.test(part)) ?? [0, []])[1];
// three.js takes the punctuation out of `name`: the one written in the file is in userData.
const kind = (node) => (node.userData.name ?? '').split(/[#:]/)[0];
const owner = (node) => { let n = node; while (n && !PARTS[kind(n)]) n = n.parent; return n; };
const word = (node) => { const n = owner(node); return n ? kind(n) : 'case'; };

export class Model {
  #scene = new Scene(); #camera = new PerspectiveCamera(28, 1, 1, 5000); #ray = new Raycaster(); #lit = []; #thing; #texture; #asked = 0; #frame = 0;
  /** onpick hears { word, name, what, model } of the part touched, or null; `near` is how much closer than usual to stand. */
  constructor(place, { onpick, near = 1 } = {}) {
    this.place = place; this.near = near;
    const r = this.renderer = new WebGLRenderer({ antialias: true, alpha: true });
    r.toneMapping = NeutralToneMapping; r.toneMappingExposure = 1.05; r.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.#scene.environment = new PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture; 
    // A metal shows the room whole, and this room has a white ceiling: see show().
    const key = new DirectionalLight(0xffe2b8, 1.6); key.position.set(-1, 2, 1.5); this.#scene.add(key);
    place.append(r.domElement); r.domElement.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline-offset:-3px';
    r.domElement.tabIndex = 0; r.domElement.setAttribute('role', 'img');
    this.controls = Object.assign(new OrbitControls(this.#camera, r.domElement), { enableDamping: true, enablePan: false, autoRotateSpeed: 0.9 });
    this.controls.addEventListener('start', () => { this.controls.autoRotate = false; });
    let from;
    r.domElement.addEventListener('pointerdown', (e) => { from = [e.clientX, e.clientY]; });
    r.domElement.addEventListener('pointerup', (e) => { if (from && Math.hypot(e.clientX - from[0], e.clientY - from[1]) < 6) { const got = this.#at(e); this.light(got ? [got.word] : [], got?.node); onpick?.(got && { word: got.word, name: PARTS[got.word][0], what: PARTS[got.word][1], model: got.model }); } });
    r.domElement.addEventListener('keydown', (e) => { const by = { ArrowLeft: -0.2, ArrowRight: 0.2 }[e.key]; if (by && this.#thing) { this.controls.autoRotate = false; this.#thing.rotation.y += by; e.preventDefault(); } });
    this.watch = new ResizeObserver(() => this.#size()); this.watch.observe(place);
    const draw = () => { this.#frame = requestAnimationFrame(draw); if (!place.isConnected || document.hidden) return; this.controls.update(); if (this.#texture) this.#texture.needsUpdate = true; r.render(this.#scene, this.#camera); };
    draw();
  }
  #size() { const { clientWidth: w, clientHeight: h } = this.place; if (!w || !h) return; this.renderer.setSize(w, h, false); this.#camera.aspect = w / h; this.#camera.updateProjectionMatrix(); if (this.#thing) this.#fit(); }
  #fit() {
    // As near as it can be with every corner of the thing in sight, and room for the words above and below.
    const c = this.#camera, { x, y, z } = this.extent, corners = [-1, 1].flatMap((i) => [-1, 1].flatMap((j) => [-1, 1].map((k) => new Vector3((i * x) / 2, (j * y) / 2, (k * z) / 2))));
    let away = Math.hypot(x, y, z) * 2;
    for (let i = 0; i < 6; i++) {
      c.near = away / 100; c.far = away * 10; c.position.set(-0.35, 0.95, 0.9).setLength(away); c.lookAt(0, 0, 0); c.updateProjectionMatrix(); c.updateMatrixWorld();
      away *= Math.max(...corners.map((v) => { const p = v.clone().project(c); return Math.max(Math.abs(p.x) / 0.84, Math.abs(p.y) / 0.74) / this.near; }));
    }
    this.controls.minDistance = away * 0.12; this.controls.maxDistance = away * 2.2;
  }
  /** Shows a board, in its case or bare. */
  show(board, bare = false) { return this.open(here(`models/${boards[board]?.looks ?? board}${bare ? '-board' : ''}.glb`), boards[board]?.title ?? board); }
  /** Shows any model, from its address. */
  async open(address, title) {
    const asked = ++this.#asked, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(address);
    if (asked !== this.#asked) return;
    this.light([]); if (this.#thing) { this.#scene.remove(this.#thing); this.#thing.traverse((n) => { n.geometry?.dispose(); }); }
    // The cable goes off the table: it would make the device small.
    const box = new Box3(); scene.updateMatrixWorld(true); scene.traverse((n) => { if (n.isMesh && !['cable', 'wire'].includes(word(n))) box.expandByObject(n); });
    this.extent = box.getSize(new Vector3()); scene.position.sub(box.getCenter(new Vector3()));
    this.#thing = new Group(); this.#thing.add(scene); this.#scene.add(this.#thing);
    this.parts = new Set(); const metal = new Set(); scene.traverse((n) => { if (!n.isMesh) return; this.parts.add(word(n)); if (n.material.metalness > 0.8) metal.add(n.material); });
    for (const m of metal) m.color.multiplyScalar(0.55);
    this.controls.autoRotate = !still; this.renderer.domElement.setAttribute('aria-label', title); this.#fit(); if (this.screen) this.live(this.screen);
  }
  /** The canvas of the simulator, on the glass of the display. */
  live(canvas) {
    this.screen = canvas; this.#texture = null;
    if (!canvas) return;
    this.#thing?.traverse((n) => { if (n.isMesh && word(n) === 'screen') { this.#texture = Object.assign(new CanvasTexture(canvas), { colorSpace: SRGBColorSpace, flipY: false }); n.material = new MeshBasicMaterial({ map: this.#texture, toneMapped: false }); } });
  }
  #at(e) {
    const box = this.renderer.domElement.getBoundingClientRect();
    this.#ray.setFromCamera(new Vector2(((e.clientX - box.x) / box.width) * 2 - 1, 1 - ((e.clientY - box.y) / box.height) * 2), this.#camera);
    const node = this.#thing && this.#ray.intersectObject(this.#thing, true)[0]?.object;
    if (!node) return null;
    const named = owner(node) ?? node;
    return { node: named, word: word(node), model: named.userData.name?.split(':')[1]?.replace(/#.*$/, '').replace(/_\dx.*$|_P\d.*$|_Pitch.*$/, '').replaceAll('_', ' ') };
  }
  /** Lights the parts of these kinds in amber, or one node alone. */
  light(words, node) {
    for (const [n, was] of this.#lit) n.material = was;
    this.#lit = [];
    const paint = (n) => { if (!n.isMesh || !n.material.emissive) return; this.#lit.push([n, n.material]); n.material = n.material.clone(); n.material.emissive.set(0xff9a1f); n.material.emissiveIntensity = 0.55; n.material.emissiveMap = null; };
    if (node) node.traverse(paint); else if (words.length) this.#thing?.traverse((n) => { if (words.includes(word(n))) paint(n); });
  }
  /** Lights the wires that go to a pin, by its name; says whether there are any. */
  wires(pin) {
    const some = []; this.#thing?.traverse((n) => { if ((n.userData.name ?? '').split('#')[0] === `wire:${pin}`) some.push(n); });
    this.light([]); if (!some.length) return false;
    this.light([], { traverse: (paint) => some.forEach((n) => n.traverse(paint)) });
    // It takes the colour of the light whole, and the others step back.
    for (const [n] of this.#lit) n.material.color.set(0xff9a1f);
    this.#thing.traverse((n) => { if (n.isMesh && word(n) === 'wire' && !this.#lit.some(([m]) => m === n)) { this.#lit.push([n, n.material]); n.material = Object.assign(n.material.clone(), { transparent: true, opacity: 0.16 }); } });
    return true;
  }
  close() { cancelAnimationFrame(this.#frame); this.watch.disconnect(); this.controls.dispose(); this.renderer.dispose(); this.renderer.domElement.remove(); }
}
