// A build in its picture, to turn and press: the live display on the glass, the knob and the keys under the pointer.
import { plane, through, turned, css } from './plane.mjs';

const make = (tag, props) => Object.assign(document.createElement(tag), props);

/** `build` is one of builds.json; `pin(n, high)` moves a wire; `finger(x, y, down)` touches the display, where the build has `touch`; `turn(clicks)` turns its encoder, and spin() comes back for each click it has made; `words` name the knob for who cannot see it. */
export function device(stage, build, photo, { pin, turn, finger, words }) {
  const bench = make('div', { className: 'bench-in' });
  const picture = make('img', { src: photo, alt: '' }), turning = make('img', { src: photo, alt: '' }), glass = make('canvas', {});
  // Until the first picture there is no plane for it, and it would lie on the corner of the board.
  glass.style.visibility = 'hidden';
  bench.append(picture, turning, glass);
  stage.replaceChildren(bench);
  const scale = () => { bench.style.transform = `scale(${stage.clientWidth / 1200})`; };
  const fit = new ResizeObserver(scale);
  fit.observe(stage);
  scale();

  const raw = new OffscreenCanvas(1, 1), [ga, gb, gc, gd] = build.view ?? [];
  if (build.round) glass.style.borderRadius = '50%';
  function show(w, h, from) {
    if (!build.screen) return;
    const image = new ImageData(w, h);
    for (let i = 0; i < w * h; i++) {
      const p = from[i];
      image.data.set([(p >> 11) * 255 / 31, (p >> 5 & 63) * 255 / 63, (p & 31) * 255 / 31, 255], i * 4);
    }
    raw.width = w; raw.height = h;
    raw.getContext('2d').putImageData(image, 0, 0);
    const [wide, high] = ga ? [w, h] : [h, w];
    if (glass.width !== 2 * wide) {
      glass.width = 2 * wide; glass.height = 2 * high;
      glass.style.transform = css(plane(build.screen, 2 * wide, 2 * high));
      glass.style.visibility = '';
    }
    const g = glass.getContext('2d');
    g.imageSmoothingEnabled = false;
    // `view` turns the panel's own rows and columns upright; what goes below zero comes back in from the far edge.
    g.setTransform(2 * ga, 2 * gb, 2 * gc, 2 * gd, ga < 0 || gc < 0 ? 2 * wide : 0, gb < 0 || gd < 0 ? 2 * high : 0);
    g.drawImage(raw, 0, 0);
  }

  if (build.touch) {
    glass.classList.add('bench-touch');
    // The browser takes the pointer back through the plane: these are the canvas's own dots, two for each of the display's.
    let down = false;
    const at = (e) => finger(e.offsetX / 2, e.offsetY / 2, down);
    glass.onpointerdown = (e) => { glass.setPointerCapture(e.pointerId); down = true; at(e); };
    glass.onpointermove = (e) => { if (down) at(e); };
    glass.onpointerup = glass.onpointercancel = (e) => { if (down) { down = false; at(e); } };
  }

  turning.hidden = !build.knob || !!build.round || !!build.wheel;
  function button(quad, n, label) {
    const b = make('button', { type: 'button', className: 'bench-key', title: label, ariaLabel: label });
    b.style.transform = css(plane(quad, 100, 100));
    const press = (down) => { b.classList.toggle('down', down); pin(n, !down); };
    b.onkeydown = (e) => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) { e.preventDefault(); press(true); } };
    b.onkeyup = (e) => { if (e.key === 'Enter' || e.key === ' ') press(false); };
    b.onblur = () => { if (b.classList.contains('down')) press(false); };
    bench.append(b);
    return [b, press];
  }
  for (const key of build.keys) {
    const [b, press] = button(key.at, key.pin, key.name);
    b.onpointerdown = (e) => { b.setPointerCapture(e.pointerId); press(true); };
    b.onpointerup = b.onpointercancel = () => press(false);
  }

  if (!build.knob) return { show, gone: () => fit.disconnect() };

  // The knob's face is cut out of the picture and turned in its own plane.
  const face = plane(build.knob, 100, 100);
  const rim = Array.from({ length: 72 }, (_, i) => through(face, 50 + 49.5 * Math.cos(i * Math.PI / 36), 50 + 49.5 * Math.sin(i * Math.PI / 36)));
  turning.style.clipPath = `polygon(${rim.map(([x, y]) => `${x}px ${y}px`).join()})`;
  let angle = 0;
  function spin(n) {
    angle += 18 * n;
    turning.style.transform = css(turned(face, angle * Math.PI / 180));
  }

  const [knob, push] = button(build.knob, build.push, words.knob);
  knob.classList.add('bench-knob');
  let held = null;
  // Round its middle, or up and down where the knob is a wheel seen from the side.
  const bearing = (e) => {
    const r = knob.getBoundingClientRect();
    if (build.wheel) return -e.clientY / 30;
    return Math.atan2(e.clientY - r.y - r.height / 2, e.clientX - r.x - r.width / 2);
  };
  knob.addEventListener('keydown', (e) => {
    const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
    if (by) { e.preventDefault(); turn(by); }
  });
  knob.onpointerdown = (e) => {
    knob.setPointerCapture(e.pointerId);
    held = { at: bearing(e), x: e.clientX, y: e.clientY, down: setTimeout(() => { held.pushed = true; push(true); }, 150) };
  };
  knob.onpointermove = (e) => {
    if (!held) return;
    if (!held.moved && !held.pushed && Math.hypot(e.clientX - held.x, e.clientY - held.y) > 6) { held.moved = true; clearTimeout(held.down); }
    if (!held.moved) return;
    const gone = bearing(e) - held.at, clicks = Math.trunc((build.wheel ? gone : Math.atan2(Math.sin(gone), Math.cos(gone))) / (Math.PI / 10));
    if (clicks) { turn(clicks); held.at += clicks * Math.PI / 10; }
  };
  knob.onpointerup = knob.onpointercancel = async () => {
    if (!held) return;
    const { moved, pushed, down } = held;
    held = null;
    clearTimeout(down);
    if (moved) return;
    if (!pushed) { push(true); await new Promise((done) => setTimeout(done, 80)); }
    push(false);
  };
  let rolled = 0;
  knob.addEventListener('wheel', (e) => {
    e.preventDefault();
    rolled += e.deltaMode ? e.deltaY * 30 : e.deltaY;
    const clicks = Math.trunc(rolled / 30);
    if (clicks) { rolled -= clicks * 30; turn(-clicks); }
  }, { passive: false });
  return { show, spin, gone: () => fit.disconnect() };
}
