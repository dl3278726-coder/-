// Compositing path for browsers where hardware acceleration is unavailable.
// The C++ rasterizer only needs to handle the 3D layers. Canvas2D can sample
// the high-resolution type and icon atlas at the full display resolution.
export function software(canvas, images, game) {
  const ctx = canvas.getContext('2d', { alpha: false, willReadFrequently: true });
  const scene = document.createElement('canvas');
  const world = scene.getContext('2d', { willReadFrequently: true });
  const cache = new Map();
  const atlas = images[0];
  const css = (color) => '#' + (((color << 8) | (color >>> 24)) >>> 0).toString(16).padStart(8, '0');
  function gradient(context, a, b, x, y, w, h) {
    if (a === b) return css(a);
    const g = context.createLinearGradient(x, y, x + w, y + h);
    g.addColorStop(0, css(a));
    g.addColorStop(1, css(b));
    return g;
  }
  function tinted(x, y, w, h, top, bottom) {
    const id = [x, y, w, h, top, bottom].join();
    if (!cache.has(id)) {
      const glyph = document.createElement('canvas');
      glyph.width = w;
      glyph.height = h;
      const c = glyph.getContext('2d', { willReadFrequently: true });
      c.drawImage(atlas, x, y, w, h, 0, 0, w, h);
      c.globalCompositeOperation = 'source-in';
      c.fillStyle = gradient(c, top, bottom, 0, 0, 0, h);
      c.fillRect(0, 0, w, h);
      if (cache.size > 370) cache.clear();
      cache.set(id, glyph);
    }
    return cache.get(id);
  }
  function drawWorld() {
    const scale = Math.min(1, Math.sqrt(1400000 / (canvas.width * canvas.height)));
    const w = Math.max(1, Math.floor(canvas.width * scale)),
      h = Math.max(1, Math.floor(canvas.height * scale));
    if (scene.width !== w || scene.height !== h) {
      scene.width = w;
      scene.height = h;
    }
    const rgba = new Uint8ClampedArray(game.memory.buffer, game.raster(w, h), w * h * 4);
    world.putImageData(new ImageData(rgba, w, h), 0, 0);
    ctx.drawImage(scene, 0, 0, canvas.width, canvas.height);
  }

  return (bytes, batches) => {
    const v = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
    const c = new Uint32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
    const W = canvas.width,
      H = canvas.height;
    let hasWorld = false;
    ctx.imageSmoothingQuality = 'medium';
    ctx.fillStyle = '#040d21';
    ctx.fillRect(0, 0, W, H);
    for (let j = 0; j < batches.length; j += 3) {
      const layer = batches[j];
      if (layer < 0) {
        if (!hasWorld) drawWorld();
        hasWorld = true;
        continue;
      }
      const start = batches[j + 1] * 7,
        end = start + batches[j + 2] * 7;
      if (layer > 0) {
        const w = W / (v[start + 10] - v[start + 3]),
          h = H / (v[start + 18] - v[start + 4]);
        ctx.globalAlpha = (c[start + 6] >>> 24) / 255;
        ctx.drawImage(images[layer], -v[start + 3] * w, -v[start + 4] * h, w, h);
        ctx.globalAlpha = 1;
        continue;
      }
      for (let a = start; a < end; ) {
        const b = a + 7,
          d = a + 14;
        const quad =
          a + 42 <= end &&
          v[a] === v[a + 21] &&
          v[a + 1] === v[a + 22] &&
          v[d] === v[a + 28] &&
          v[d + 1] === v[a + 29];
        const x = (v[a] + 1) * 0.5 * W,
          y = (1 - v[a + 1]) * 0.5 * H;
        const w = (v[b] - v[a]) * 0.5 * W,
          h = (v[a + 1] - v[d + 1]) * 0.5 * H,
          skew = (v[d] - v[b]) * 0.5 * W;
        const top = c[a + 6],
          bottom = c[d + 6];
        if (!quad || v[a + 3] === v[b + 3]) {
          ctx.fillStyle = gradient(ctx, top, bottom, x, y, top !== c[b + 6] ? w : 0, top === c[b + 6] ? h : 0);
          if (quad && Math.abs(skew) < 0.01) ctx.fillRect(x, y, w, h);
          else {
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x + w, (1 - v[b + 1]) * 0.5 * H);
            ctx.lineTo(x + w + skew, y + h);
            if (quad) ctx.lineTo(x + skew, y + h);
            ctx.closePath();
            ctx.fill();
          }
        } else {
          const u = v[a + 3] * 2048,
            sy = v[a + 4] * 2048,
            du = (v[b + 3] - v[a + 3]) * 2048,
            sh = (v[d + 4] - v[a + 4]) * 2048;
          const sx = Math.min(u, u + du),
            sw = Math.abs(du);
          ctx.save();
          if (sy === 4 && sh === 312) {
            // Portrait: UVs follow a rectangular crop behind the slanted frame.
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x + w, y);
            ctx.lineTo(x + w + skew, y + h);
            ctx.lineTo(x + skew, y + h);
            ctx.clip();
            ctx.translate(du < 0 ? Math.max(x, x + skew) + w : Math.min(x, x + skew), y);
            if (du < 0) ctx.scale(-1, 1);
            ctx.globalAlpha = top === 0xffffffff ? 1 : 0.83;
            ctx.drawImage(atlas, Math.floor(sx / 384) * 384 + 4, 4, 376, 312, 0, 0, w + Math.abs(skew), h);
          } else {
            ctx.setTransform(du < 0 ? -1 : 1, 0, skew / h, 1, du < 0 ? x + w : x, y);
            if ((top & 0xffffff) === 0xffffff && top === bottom) {
              ctx.globalAlpha = (top >>> 24) / 255;
              ctx.drawImage(atlas, sx, sy, sw, sh, 0, 0, w, h);
            } else {
              ctx.globalAlpha = (top >>> 24) / 255;
              ctx.drawImage(tinted(sx, sy, sw, sh, top | 0xff000000, bottom | 0xff000000), 0, 0, w, h);
            }
          }
          ctx.restore();
        }
        a += quad ? 42 : 21;
      }
    }
  };
}
