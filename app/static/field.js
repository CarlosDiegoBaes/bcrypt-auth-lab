const DOT = "#dfe4ff";
const EMPTY = "rgb(223 228 255 / 0.16)";
const OUTDATED = "#ffb224";
const FILL_MS = 1400;

export function createField(canvas) {
  const context = canvas.getContext("2d");
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let state = null;
  let frame = 0;

  function draw(filled) {
    const { capacity, outdated, from } = state;
    const columns = 2 ** Math.ceil(Math.log2(capacity) / 2);
    const rows = capacity / columns;
    canvas.style.aspectRatio = `${columns} / ${rows}`;
    const scale = devicePixelRatio;
    const width = Math.round(canvas.clientWidth * scale);
    const height = Math.round((width * rows) / columns);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    context.clearRect(0, 0, width, height);
    const cell = width / columns;
    const radius = cell * 0.32;
    const groups = [
      [EMPTY, filled, capacity],
      [DOT, 0, filled],
    ];
    if (outdated) groups.push([OUTDATED, 0, filled]);
    else if (from !== null) groups.push([OUTDATED, 0, Math.min(from, filled)]);
    for (const [color, start, end] of groups) {
      context.fillStyle = color;
      context.beginPath();
      for (let index = start; index < end; index += 1) {
        const x = ((index % columns) + 0.5) * cell;
        const y = (Math.floor(index / columns) + 0.5) * cell;
        const size = capacity > 1 && end - start === 1 ? cell * 0.5 : radius;
        context.moveTo(x + size, y);
        context.arc(x, y, size, 0, Math.PI * 2);
      }
      context.fill();
    }
  }

  function show(count, { outdated, from, capacity }) {
    cancelAnimationFrame(frame);
    state = { count, outdated, from, capacity };
    if (from === null || reducedMotion.matches) {
      draw(count);
      return;
    }
    const start = performance.now();
    const step = (now) => {
      const progress = Math.min(1, Math.max(0, (now - start) / FILL_MS));
      draw(Math.round(from * (count / from) ** progress));
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }

  new ResizeObserver(() => {
    if (state) draw(state.count);
  }).observe(canvas);

  return { show };
}
