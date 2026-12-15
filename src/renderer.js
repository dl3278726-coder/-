const WIDTH = 960;
const HEIGHT = 540;

function makeShader(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const error = gl.getShaderInfoLog(shader);
    gl.deleteShader(shader);
    throw new Error(`GLSL compile error: ${error}`);
  }
  return shader;
}

function hexToRgb(hex) {
  const clean = hex.replace("#", "");
  const value = clean.length === 3
    ? clean.split("").map((part) => part + part).join("")
    : clean;
  const number = Number.parseInt(value, 16);
  return [(number >> 16) & 255, (number >> 8) & 255, number & 255];
}

export function createRenderer(canvas) {
  let gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false });
  let ctx = null;
  let program = null;
  let buffer = null;
  let positionLocation = -1;
  let colorLocation = -1;
  let resolutionLocation = null;
  let vertices = [];
  const colorCache = new Map();

  if (gl) {
    try {
      const vertexSource = `#version 300 es
        in vec2 aPosition;
        in vec4 aColor;
        uniform vec2 uResolution;
        out vec4 vColor;
        void main() {
          vec2 clip = (aPosition / uResolution) * 2.0 - 1.0;
          gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);
          vColor = aColor;
        }
      `;
      const fragmentSource = `#version 300 es
        precision mediump float;
        in vec4 vColor;
        out vec4 outColor;
        void main() { outColor = vColor; }
      `;
      const vertexShader = makeShader(gl, gl.VERTEX_SHADER, vertexSource);
      const fragmentShader = makeShader(gl, gl.FRAGMENT_SHADER, fragmentSource);
      program = gl.createProgram();
      gl.attachShader(program, vertexShader);
      gl.attachShader(program, fragmentShader);
      gl.linkProgram(program);
      gl.deleteShader(vertexShader);
      gl.deleteShader(fragmentShader);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        throw new Error(`GLSL link error: ${gl.getProgramInfoLog(program)}`);
      }
      buffer = gl.createBuffer();
      positionLocation = gl.getAttribLocation(program, "aPosition");
      colorLocation = gl.getAttribLocation(program, "aColor");
      resolutionLocation = gl.getUniformLocation(program, "uResolution");
      gl.useProgram(program);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.enableVertexAttribArray(positionLocation);
      gl.vertexAttribPointer(positionLocation, 2, gl.FLOAT, false, 24, 0);
      gl.enableVertexAttribArray(colorLocation);
      gl.vertexAttribPointer(colorLocation, 4, gl.FLOAT, false, 24, 8);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.disable(gl.DEPTH_TEST);
    } catch (error) {
      console.error("WebGL2 renderer could not initialize:", error);
      gl = null;
    }
  }

  if (!gl) {
    ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Neither WebGL2 nor Canvas 2D is available.");
    console.info("Using Canvas 2D fallback renderer.");
  }

  function rgba(hex, alpha = 1) {
    let base = colorCache.get(hex);
    if (!base) {
      base = hexToRgb(hex).map((channel) => channel / 255);
      colorCache.set(hex, base);
    }
    return [base[0], base[1], base[2], alpha];
  }

  function vertex(x, y, color) {
    vertices.push(x, y, color[0], color[1], color[2], color[3]);
  }

  function triangle(a, b, c, color) {
    if (gl) {
      vertex(a[0], a[1], color);
      vertex(b[0], b[1], color);
      vertex(c[0], c[1], color);
    } else {
      ctx.fillStyle = `rgba(${Math.round(color[0] * 255)}, ${Math.round(color[1] * 255)}, ${Math.round(color[2] * 255)}, ${color[3]})`;
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.lineTo(c[0], c[1]);
      ctx.closePath();
      ctx.fill();
    }
  }

  function rect(x, y, width, height, colorHex, alpha = 1) {
    if (width <= 0 || height <= 0) return;
    const color = rgba(colorHex, alpha);
    if (!gl) {
      ctx.fillStyle = `rgba(${Math.round(color[0] * 255)}, ${Math.round(color[1] * 255)}, ${Math.round(color[2] * 255)}, ${alpha})`;
      ctx.fillRect(x, y, width, height);
      return;
    }
    const x2 = x + width;
    const y2 = y + height;
    triangle([x, y], [x2, y], [x2, y2], color);
    triangle([x, y], [x2, y2], [x, y2], color);
  }

  function polygon(points, colorHex, alpha = 1) {
    if (!points || points.length < 3) return;
    const color = rgba(colorHex, alpha);
    if (!gl) {
      ctx.fillStyle = `rgba(${Math.round(color[0] * 255)}, ${Math.round(color[1] * 255)}, ${Math.round(color[2] * 255)}, ${alpha})`;
      ctx.beginPath();
      ctx.moveTo(points[0][0], points[0][1]);
      for (let i = 1; i < points.length; i += 1) ctx.lineTo(points[i][0], points[i][1]);
      ctx.closePath();
      ctx.fill();
      return;
    }
    for (let i = 1; i < points.length - 1; i += 1) {
      triangle(points[0], points[i], points[i + 1], color);
    }
  }

  function ellipse(cx, cy, rx, ry, colorHex, alpha = 1, segments = 22) {
    if (rx <= 0 || ry <= 0) return;
    const color = rgba(colorHex, alpha);
    if (!gl) {
      ctx.fillStyle = `rgba(${Math.round(color[0] * 255)}, ${Math.round(color[1] * 255)}, ${Math.round(color[2] * 255)}, ${alpha})`;
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      return;
    }
    for (let i = 0; i < segments; i += 1) {
      const a0 = (i / segments) * Math.PI * 2;
      const a1 = ((i + 1) / segments) * Math.PI * 2;
      triangle(
        [cx, cy],
        [cx + Math.cos(a0) * rx, cy + Math.sin(a0) * ry],
        [cx + Math.cos(a1) * rx, cy + Math.sin(a1) * ry],
        color,
      );
    }
  }

  function begin() {
    vertices = [];
    if (gl) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0.035, 0.03, 0.055, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(program);
      gl.uniform2f(resolutionLocation, WIDTH, HEIGHT);
    } else {
      ctx.clearRect(0, 0, WIDTH, HEIGHT);
    }
  }

  function finish() {
    if (!gl || vertices.length === 0) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.DYNAMIC_DRAW);
    gl.drawArrays(gl.TRIANGLES, 0, vertices.length / 6);
  }

  return { begin, finish, rect, polygon, ellipse, mode: gl ? "webgl2" : "canvas2d" };
}

function mixHex(a, b, t) {
  const ca = hexToRgb(a);
  const cb = hexToRgb(b);
  const mixed = ca.map((value, index) => Math.round(value + (cb[index] - value) * t));
  return `#${mixed.map((value) => value.toString(16).padStart(2, "0")).join("")}`;
}

function drawBackdrop(r, time, part = 3) {
  const top = part === 5 ? "#35222d" : part === 4 ? "#142032" : "#171124";
  const bottom = part === 5 ? "#140f18" : part === 4 ? "#0c111a" : "#0d0c15";
  for (let y = 0; y < HEIGHT; y += 27) {
    r.rect(0, y, WIDTH, 28, mixHex(top, bottom, y / HEIGHT));
  }

  // Moon glow and the moon itself.
  r.ellipse(746, 123, 109, 109, "#a887bc", 0.035);
  r.ellipse(746, 123, 78, 78, "#bc9bcb", 0.045);
  r.ellipse(746, 123, 47, 47, "#ecd8be", 0.92);
  r.ellipse(733, 112, 37, 38, "#f5e6cc", 0.48);
  r.ellipse(767, 139, 7, 5, "#c5a88e", 0.19, 16);
  r.ellipse(727, 143, 4, 6, "#b69b87", 0.17, 14);
  r.ellipse(755, 100, 5, 4, "#b69b87", 0.16, 14);

  for (let i = 0; i < 66; i += 1) {
    const x = (i * 149 + (i % 5) * 31) % WIDTH;
    const y = (i * 67 + (i % 7) * 13) % 334;
    const twinkle = 0.18 + ((Math.sin(time * (0.7 + (i % 4) * 0.13) + i * 3) + 1) * 0.18);
    const size = i % 11 === 0 ? 2.2 : (i % 3 === 0 ? 1.4 : 1);
    r.ellipse(x, y, size, size, i % 8 === 0 ? "#f4cf87" : "#d8cae9", twinkle, 8);
  }

  if (part === 4) {
    // Morioh's quiet low-rise streets, telephone lines, and storefront lights.
    r.polygon([[0, 371], [0, 337], [125, 314], [224, 339], [337, 306], [467, 343], [602, 309], [756, 340], [898, 310], [960, 327], [960, 398]], "#172333", 0.95);
    const widths = [69, 82, 64, 91, 73, 86, 66, 94, 74, 83, 68, 92, 76, 88];
    const facades = ["#202c3a", "#253143", "#1d2a39", "#293344"];
    let bx = -4;
    for (let i = 0; i < widths.length; i += 1) {
      const width = widths[i];
      const height = 42 + ((i * 29 + 31) % 67);
      const topY = 383 - height;
      r.rect(bx, topY, width, height, facades[i % facades.length]);
      r.rect(bx + 3, topY - 3, width - 6, 3, "#354052", 0.9);
      if (i % 4 === 1) r.polygon([[bx + 9, topY], [bx + width / 2, topY - 12], [bx + width - 9, topY]], "#323d4d");
      const cols = Math.floor(width / 18);
      const rows = Math.floor(height / 17);
      for (let row = 0; row < rows; row += 1) {
        for (let col = 0; col < cols; col += 1) {
          if ((i * 5 + row * 3 + col * 7) % 4 === 0) {
            r.rect(bx + 8 + col * 17, topY + 10 + row * 17, 4, 6, row === rows - 1 ? "#ddbd79" : "#b9c9d3", 0.28);
          }
        }
      }
      if (i % 3 === 0) {
        r.rect(bx + 7, topY + height - 21, width - 14, 17, "#334052");
        r.rect(bx + 11, topY + height - 18, Math.max(8, width - 22), 8, "#e5bd72", 0.22);
      }
      bx += width - 2;
    }
    for (const poleX of [86, 468, 849]) {
      r.rect(poleX, 249, 3, 145, "#263344");
      r.rect(poleX - 18, 269, 39, 2, "#354458");
      r.rect(poleX - 12, 264, 2, 11, "#425267");
      r.rect(poleX + 9, 264, 2, 11, "#425267");
    }
    r.polygon([[0, 281], [235, 290], [485, 276], [730, 289], [960, 278]], "#5a6572", 0.42);
    r.polygon([[0, 295], [248, 304], [498, 290], [744, 303], [960, 292]], "#101722", 0.5);
    r.rect(0, 394, WIDTH, 146, "#30333a");
    r.rect(0, 394, WIDTH, 4, "#8b9290", 0.66);
    r.rect(0, 405, WIDTH, 2, "#5b6065", 0.72);
    r.rect(0, 423, WIDTH, 117, "#202630");
    r.rect(0, 423, WIDTH, 2, "#414955", 0.8);
    for (let x = 36; x < WIDTH; x += 120) {
      r.rect(x, 409, 2, 12, "#72777b", 0.62);
      r.rect(x + 2, 414, 24, 2, "#e0c67e", 0.19);
    }
    for (let x = 32; x < WIDTH; x += 154) r.rect(x, 479, 58, 2, "#d1c6a5", 0.38);
    r.rect(0, 530, WIDTH, 10, "#171c25", 0.72);
    return;
  }

  if (part === 5) {
    // Warm rooftops, water, and a distant Italian dome for Golden Wind.
    r.ellipse(190, 341, 320, 62, "#ba7861", 0.12, 22);
    r.rect(0, 345, WIDTH, 45, "#263f4c", 0.9);
    r.rect(0, 365, WIDTH, 2, "#d2a077", 0.25);
    r.rect(0, 380, WIDTH, 2, "#8d6570", 0.28);
    const widths = [74, 88, 66, 93, 72, 84, 69, 96, 76, 87, 68, 91, 74, 82];
    const facades = ["#45303a", "#503641", "#49333c", "#3e303b"];
    let bx = -6;
    for (let i = 0; i < widths.length; i += 1) {
      const width = widths[i];
      const height = 43 + ((i * 31 + 19) % 64);
      const topY = 387 - height;
      r.rect(bx, topY, width, height, facades[i % facades.length]);
      r.rect(bx + 3, topY - 3, width - 6, 3, "#71504d", 0.88);
      if (i % 3 === 0) r.polygon([[bx + 8, topY], [bx + width / 2, topY - 11], [bx + width - 8, topY]], "#604246", 0.95);
      if (i % 4 === 2) r.rect(bx + width * 0.46, topY - 15, 3, 15, "#5d4245", 0.95);
      const cols = Math.floor(width / 19);
      const rows = Math.floor(height / 17);
      for (let row = 0; row < rows; row += 1) {
        for (let col = 0; col < cols; col += 1) {
          if ((i * 3 + row * 5 + col * 7) % 4 === 0) {
            r.rect(bx + 8 + col * 18, topY + 10 + row * 16, 5, 7, "#e6bc78", 0.32);
          }
        }
      }
      bx += width - 3;
    }
    r.ellipse(792, 344, 78, 42, "#60454a", 0.98, 22);
    r.ellipse(792, 338, 62, 39, "#87605a", 0.92, 22);
    r.rect(714, 342, 156, 49, "#4c3942", 0.98);
    r.rect(714, 378, 156, 13, "#332b36");
    for (const x of [738, 774, 810, 846]) r.rect(x, 353, 12, 26, "#d9a972", 0.35);
    r.rect(0, 391, WIDTH, 149, "#40333a");
    r.rect(0, 391, WIDTH, 4, "#a67b70", 0.62);
    r.rect(0, 406, WIDTH, 2, "#72545a", 0.8);
    r.rect(0, 470, WIDTH, 70, "#2c2831");
    for (let x = 30; x < WIDTH; x += 128) {
      r.rect(x, 410, 44, 1, "#dfbd91", 0.32);
      r.rect(x + 17, 410, 1, 42, "#8f6c68", 0.27);
    }
    r.rect(0, 530, WIDTH, 10, "#1e1a23", 0.72);
    return;
  }

  // Far Cairo skyline, built from chunky silhouettes.
  r.polygon([[638, 380], [804, 286], [958, 380]], "#181522");
  r.polygon([[804, 286], [958, 380], [869, 380]], "#211b2b", 0.8);
  const widths = [58, 71, 62, 79, 55, 73, 67, 82, 57, 75, 65, 71, 60, 80, 64];
  let bx = -5;
  for (let i = 0; i < widths.length; i += 1) {
    const width = widths[i];
    const height = 43 + ((i * 37 + 21) % 72);
    const x = bx;
    const topY = 374 - height;
    const buildingColor = ["#201b2b", "#211b2c", "#241e30", "#1d1927"][i % 4];
    r.rect(x, topY, width, height, buildingColor);
    r.rect(x + 3, topY - 3, Math.max(width - 6, 8), 3, "#2d2535", 0.82);
    if (i % 3 === 1) {
      r.rect(x + width * 0.46, topY - 17, 3, 17, "#292338");
      r.polygon([[x + width * 0.37, topY - 16], [x + width * 0.47, topY - 27], [x + width * 0.57, topY - 16]], "#30253a");
    } else if (i % 4 === 0) {
      r.polygon([[x + width * 0.2, topY], [x + width * 0.5, topY - 12], [x + width * 0.8, topY]], "#292338");
    }
    const cols = Math.floor(width / 15);
    const rows = Math.floor(height / 17);
    for (let row = 0; row < rows; row += 1) {
      for (let col = 0; col < cols; col += 1) {
        if ((i * 7 + row * 3 + col * 5) % 4 === 0) {
          r.rect(x + 8 + col * 15, topY + 11 + row * 17, 3, 5, "#d4ae75", 0.22);
        }
      }
    }
    bx += width - 3;
  }

  // Low rooftop and a few old Cairo roof details.
  r.rect(0, 394, WIDTH, 146, "#28212a");
  r.rect(0, 394, WIDTH, 3, "#80616a", 0.7);
  r.rect(0, 402, WIDTH, 2, "#43313d", 0.8);
  r.rect(0, 482, WIDTH, 58, "#211c26");
  for (let x = 18; x < WIDTH; x += 84) {
    r.rect(x, 406, 1, 124, "#59434c", 0.36);
    r.rect(x + 2, 407, 1, 124, "#0d0b13", 0.46);
  }
  for (let y = 431; y < 540; y += 48) {
    r.rect(0, y, WIDTH, 1, "#58424b", 0.25);
    for (let x = (y % 2) * 27; x < WIDTH; x += 151) r.rect(x, y - 9, 1, 10, "#58424b", 0.22);
  }
  r.rect(0, 530, WIDTH, 10, "#17151f", 0.65);
}

function starPoints(cx, cy, outer, inner, count = 5, rotation = -Math.PI / 2) {
  const points = [];
  for (let i = 0; i < count * 2; i += 1) {
    const radius = i % 2 === 0 ? outer : inner;
    const angle = rotation + (i * Math.PI) / count;
    points.push([cx + Math.cos(angle) * radius, cy + Math.sin(angle) * radius]);
  }
  return points;
}

function drawJotaro(r, x, y, s, alpha = 1) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  const outline = "#171522";
  const coat = "#29304b";
  const coatLight = "#44456a";
  const pants = "#25243a";
  const skin = "#c48d7a";
  const hat = "#23243a";
  const metal = "#d9bd79";

  r.ellipse(x + 8 * s, y + 20.5 * s, 7 * s, 1.5 * s, "#08070d", 0.5 * alpha, 16);
  // Long coat and legs.
  p(3, 9, 10, 7, outline);
  p(4, 9, 8, 6, coat);
  p(2, 10, 2, 5, outline);
  p(12, 10, 2, 5, outline);
  p(3, 15, 5, 5, outline);
  p(9, 15, 4, 5, outline);
  p(4, 16, 3, 4, pants);
  p(10, 16, 2, 4, pants);
  p(3, 20, 5, 1, outline);
  p(9, 20, 4, 1, outline);
  p(3, 8, 10, 2, coatLight);
  p(4, 11, 2, 4, coatLight);
  p(9, 11, 2, 3, "#343955");
  p(7, 11, 2, 4, "#191824");
  p(7, 11, 1, 3, metal);
  // Head, cap, collar.
  p(5, 4, 6, 5, outline);
  p(6, 4, 5, 4, skin);
  p(5, 3, 7, 2, hat);
  p(4, 3, 2, 3, hat);
  p(5, 2, 7, 1, outline);
  p(7, 1, 6, 2, hat);
  p(11, 3, 3, 1, outline);
  p(5, 8, 2, 1, "#d8b08b");
  p(10, 6, 1, 1, "#201a25");
  p(5, 9, 3, 1, outline);
  p(9, 9, 3, 1, outline);
  p(12, 10, 1, 1, metal);
  // A tiny star pin catches the moonlight.
  p(10, 10, 1, 1, "#f4d88f");
}

function drawStand(r, x, y, s, alpha = 0.42) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  r.ellipse(x + 8 * s, y + 20.7 * s, 6.8 * s, 1.5 * s, "#07060d", 0.34, 16);
  p(4, 7, 8, 8, "#4f3a83");
  p(3, 8, 2, 5, "#694ea8");
  p(11, 8, 2, 5, "#694ea8");
  p(5, 3, 6, 4, "#654a9b");
  p(4, 2, 8, 2, "#7c5bc0");
  p(3, 3, 2, 3, "#8560c4");
  p(11, 3, 2, 3, "#8560c4");
  p(2, 7, 2, 5, "#654a9b");
  p(12, 7, 2, 5, "#654a9b");
  p(4, 15, 4, 5, "#46356f");
  p(9, 15, 4, 5, "#46356f");
  p(3, 20, 5, 1, "#302650");
  p(8, 20, 5, 1, "#302650");
  p(5, 8, 1, 4, "#b698e7", alpha * 0.5);
  p(10, 8, 1, 3, "#b698e7", alpha * 0.5);
  p(7, 10, 2, 3, "#29203d", alpha * 0.75);
  p(7, 4, 1, 1, "#f0d789", alpha * 0.9);
  p(10, 4, 1, 1, "#f0d789", alpha * 0.9);
}

function drawJosuke(r, x, y, s, alpha = 1) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  const outline = "#171522";
  const coat = "#315173";
  const coatLight = "#557da1";
  const pants = "#28334a";
  const skin = "#c9907c";
  const hair = "#20171d";

  r.ellipse(x + 8 * s, y + 20.5 * s, 7 * s, 1.5 * s, "#08070d", 0.5 * alpha, 16);
  p(3, 9, 10, 7, outline);
  p(4, 9, 8, 6, coat);
  p(2, 10, 2, 5, outline);
  p(12, 10, 2, 5, outline);
  p(3, 15, 5, 5, outline);
  p(9, 15, 4, 5, outline);
  p(4, 16, 3, 4, pants);
  p(10, 16, 2, 4, pants);
  p(3, 20, 5, 1, outline);
  p(9, 20, 4, 1, outline);
  p(3, 8, 10, 2, coatLight);
  p(4, 11, 2, 4, coatLight);
  p(9, 11, 2, 3, "#3b6488");
  p(7, 10, 2, 5, "#271d2a");
  p(7, 10, 2, 1, "#d84c58");
  p(7, 12, 2, 1, "#d84c58");
  p(10, 10, 2, 2, "#e8c97d");
  p(5, 4, 6, 5, outline);
  p(6, 4, 5, 4, skin);
  p(5, 3, 7, 2, hair);
  p(4, 3, 2, 3, hair);
  p(5, 2, 7, 2, hair);
  p(7, 1, 6, 2, hair);
  p(11, 3, 3, 1, outline);
  p(5, 8, 2, 1, "#d8b08b");
  p(10, 6, 1, 1, "#201a25");
  p(5, 9, 3, 1, outline);
  p(9, 9, 3, 1, outline);
}

function drawCrazyDiamond(r, x, y, s, alpha = 0.42) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  r.ellipse(x + 8 * s, y + 20.7 * s, 6.8 * s, 1.5 * s, "#07060d", 0.34, 16);
  p(4, 7, 8, 8, "#694574");
  p(3, 8, 2, 5, "#875b8e");
  p(11, 8, 2, 5, "#875b8e");
  p(5, 3, 6, 4, "#80527e");
  p(4, 2, 8, 2, "#a96e9f");
  p(3, 3, 2, 3, "#9a6595");
  p(11, 3, 2, 3, "#9a6595");
  p(2, 7, 2, 5, "#815377");
  p(12, 7, 2, 5, "#815377");
  p(4, 15, 4, 5, "#4f3e68");
  p(9, 15, 4, 5, "#4f3e68");
  p(3, 20, 5, 1, "#352a4b");
  p(8, 20, 5, 1, "#352a4b");
  p(5, 8, 1, 4, "#9fd5d0", alpha * 0.7);
  p(10, 8, 1, 3, "#9fd5d0", alpha * 0.7);
  p(7, 10, 2, 3, "#342641", alpha * 0.8);
  p(7, 4, 1, 1, "#f0d789", alpha * 0.9);
  p(10, 4, 1, 1, "#f0d789", alpha * 0.9);
  p(7, 1, 4, 2, "#e4c27d");
}

function drawGiorno(r, x, y, s, alpha = 1) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  const outline = "#211922";
  const coat = "#ba6d8d";
  const coatLight = "#e39ab4";
  const pants = "#59445d";
  const skin = "#d9a080";
  const gold = "#f0cc76";

  r.ellipse(x + 8 * s, y + 20.5 * s, 7 * s, 1.5 * s, "#08070d", 0.5 * alpha, 16);
  p(3, 9, 10, 7, outline);
  p(4, 9, 8, 6, coat);
  p(2, 10, 2, 5, outline);
  p(12, 10, 2, 5, outline);
  p(3, 15, 5, 5, outline);
  p(9, 15, 4, 5, outline);
  p(4, 16, 3, 4, pants);
  p(10, 16, 2, 4, pants);
  p(3, 20, 5, 1, outline);
  p(9, 20, 4, 1, outline);
  p(3, 8, 10, 2, coatLight);
  p(4, 11, 2, 4, coatLight);
  p(9, 11, 2, 3, "#a6597b");
  p(7, 10, 2, 5, outline);
  p(7, 10, 1, 3, gold);
  p(6, 4, 6, 5, outline);
  p(6, 4, 5, 4, skin);
  p(5, 3, 8, 2, gold);
  p(4, 2, 4, 2, "#f6df91");
  p(9, 1, 5, 2, "#eac86f");
  p(4, 4, 2, 3, "#e4c875");
  p(12, 4, 2, 3, "#efd27d");
  p(5, 8, 2, 1, "#e0b08d");
  p(10, 6, 1, 1, outline);
  p(5, 9, 3, 1, outline);
  p(9, 9, 3, 1, outline);
  p(6, 10, 2, 2, gold);
  p(11, 10, 2, 2, gold);
  r.ellipse(x + 7.5 * s, y + 3.2 * s, 1.7 * s, 1.6 * s, "#f4d984", 0.94 * alpha, 10);
  r.ellipse(x + 10.5 * s, y + 3.1 * s, 1.7 * s, 1.6 * s, "#f4d984", 0.94 * alpha, 10);
  r.ellipse(x + 13 * s, y + 3.8 * s, 1.5 * s, 1.5 * s, "#f4d984", 0.94 * alpha, 10);
}

function drawGoldExperience(r, x, y, s, alpha = 0.42) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  r.ellipse(x + 8 * s, y + 20.7 * s, 6.8 * s, 1.5 * s, "#07060d", 0.34, 16);
  p(4, 7, 8, 8, "#a57b3a");
  p(3, 8, 2, 5, "#c59c50");
  p(11, 8, 2, 5, "#c59c50");
  p(5, 3, 6, 4, "#d4b45f");
  p(4, 2, 8, 2, "#ead17c");
  p(3, 3, 2, 3, "#d4b45f");
  p(11, 3, 2, 3, "#d4b45f");
  p(2, 7, 2, 5, "#b18a42");
  p(12, 7, 2, 5, "#b18a42");
  p(4, 15, 4, 5, "#65503f");
  p(9, 15, 4, 5, "#65503f");
  p(3, 20, 5, 1, "#352c30");
  p(8, 20, 5, 1, "#352c30");
  p(5, 8, 1, 4, "#9bd08f", alpha * 0.74);
  p(10, 8, 1, 4, "#9bd08f", alpha * 0.74);
  p(7, 10, 2, 3, "#514239", alpha * 0.86);
  p(7, 4, 1, 1, "#fff0ad", alpha * 0.94);
  p(10, 4, 1, 1, "#fff0ad", alpha * 0.94);
  p(7, 1, 4, 2, "#edd47b");
  r.ellipse(x + 4.2 * s, y + 10 * s, 1.4 * s, 1.4 * s, "#eff1aa", 0.56 * alpha, 8);
  r.ellipse(x + 12.1 * s, y + 12 * s, 1.2 * s, 1.2 * s, "#eff1aa", 0.56 * alpha, 8);
}

function drawDio(r, x, y, s, alpha = 1) {
  const p = (cx, cy, w, h, color, opacity = alpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  r.ellipse(x + 8.5 * s, y + 21 * s, 8 * s, 1.7 * s, "#08070d", 0.52 * alpha, 16);
  // Boots and fitted trousers.
  p(5, 16, 4, 4, "#352b39");
  p(10, 16, 4, 4, "#352b39");
  p(4, 20, 5, 1, "#17141e");
  p(10, 20, 5, 1, "#17141e");
  p(5, 15, 9, 2, "#574134");
  // Broad shoulders, chest and long gold coat.
  p(3, 8, 12, 9, "#9b773c");
  p(2, 9, 3, 7, "#c29a4c");
  p(13, 9, 3, 7, "#c29a4c");
  p(4, 8, 10, 7, "#c5a052");
  p(6, 9, 6, 5, "#e0bb63");
  p(7, 10, 3, 5, "#746045");
  p(7, 11, 2, 1, "#ecd084");
  p(7, 13, 2, 1, "#ecd084");
  p(4, 14, 2, 2, "#85653c");
  p(12, 14, 2, 2, "#85653c");
  // Face and extravagant blond hair.
  p(6, 4, 6, 5, "#17141e");
  p(7, 4, 5, 4, "#d9a578");
  p(5, 3, 8, 2, "#e6c16b");
  p(4, 2, 4, 2, "#eacb7b");
  p(6, 1, 5, 2, "#f2d989");
  p(10, 2, 5, 2, "#e7c36f");
  p(4, 4, 2, 3, "#d5ad61");
  p(12, 4, 2, 3, "#d9b765");
  p(8, 6, 1, 1, "#30202a");
  p(11, 6, 1, 1, "#30202a");
  p(8, 8, 4, 1, "#efd187");
  p(7, 9, 1, 1, "#f4dda0");
  p(12, 9, 2, 2, "#e8c96f");
  // Belt and gold shoulder accents.
  p(4, 14, 10, 1, "#e9ce82");
  p(3, 9, 2, 1, "#f0d484");
  p(13, 9, 2, 1, "#f0d484");
  p(9, 15, 1, 1, "#e9ce82");
}

function drawEnemy(r, x, y, s, enemy) {
  if (!enemy || enemy.style === "dio") {
    drawDio(r, x, y, s, 1);
    return;
  }
  const main = enemy.color || "#8b718f";
  const accent = enemy.accent || "#d6c08b";
  const dark = "#17141e";

  if (enemy.style === "bird") {
    r.ellipse(x + 9 * s, y + 20 * s, 8 * s, 1.7 * s, "#08070d", 0.5, 16);
    r.polygon([[x + 2 * s, y + 12 * s], [x + 7 * s, y + 8 * s], [x + 12 * s, y + 12 * s], [x + 8 * s, y + 16 * s]], main);
    r.polygon([[x + 8 * s, y + 12 * s], [x + 15 * s, y + 9 * s], [x + 13 * s, y + 16 * s], [x + 8 * s, y + 17 * s]], accent, 0.9);
    r.rect(x + 10 * s, y + 6 * s, 5 * s, 5 * s, main);
    r.rect(x + 12 * s, y + 5 * s, 3 * s, 3 * s, accent);
    r.polygon([[x + 15 * s, y + 8 * s], [x + 19 * s, y + 9 * s], [x + 15 * s, y + 10 * s]], "#e6a957");
    r.ellipse(x + 14 * s, y + 7 * s, 1.2 * s, 1.2 * s, dark, 1, 8);
    r.rect(x + 7 * s, y + 16 * s, 1.5 * s, 4 * s, accent);
    r.rect(x + 12 * s, y + 15 * s, 1.5 * s, 4 * s, accent);
    return;
  }

  if (enemy.style === "sword") {
    r.ellipse(x + 9 * s, y + 20 * s, 7 * s, 1.5 * s, "#08070d", 0.45, 16);
    r.ellipse(x + 9 * s, y + 10 * s, 13 * s, 18 * s, main, 0.12, 20);
    r.polygon([[x + 8 * s, y + 17 * s], [x + 13 * s, y + 1 * s], [x + 15 * s, y + 2 * s], [x + 11 * s, y + 18 * s]], accent);
    r.rect(x + 7 * s, y + 17 * s, 7 * s, 1.6 * s, main);
    r.rect(x + 10 * s, y + 18 * s, 2 * s, 5 * s, "#473545");
    r.rect(x + 8 * s, y + 22 * s, 6 * s, 2 * s, accent);
    r.ellipse(x + 11 * s, y + 2 * s, 2.5 * s, 3 * s, "#fff0c1", 0.25, 12);
    return;
  }

  if (enemy.style === "bug") {
    r.ellipse(x + 9 * s, y + 19 * s, 7 * s, 1.4 * s, "#08070d", 0.45, 16);
    r.polygon([[x + 5 * s, y + 10 * s], [x + 1 * s, y + 3 * s], [x + 8 * s, y + 7 * s]], accent, 0.78);
    r.polygon([[x + 10 * s, y + 8 * s], [x + 17 * s, y + 2 * s], [x + 14 * s, y + 11 * s]], accent, 0.78);
    r.ellipse(x + 9 * s, y + 11 * s, 4.5 * s, 7 * s, main, 1, 12);
    r.ellipse(x + 9 * s, y + 5 * s, 3 * s, 3 * s, dark, 1, 10);
    r.ellipse(x + 8 * s, y + 5 * s, 1 * s, 1 * s, "#f5d993", 1, 8);
    r.ellipse(x + 10 * s, y + 5 * s, 1 * s, 1 * s, "#f5d993", 1, 8);
    for (let leg = 0; leg < 3; leg += 1) {
      r.rect(x + (4 + leg * 2) * s, y + (13 + leg) * s, s, 5 * s, dark);
      r.rect(x + (13 - leg * 2) * s, y + (13 + leg) * s, s, 5 * s, dark);
    }
    return;
  }

  if (enemy.style === "machine") {
    r.ellipse(x + 9 * s, y + 20 * s, 10 * s, 1.7 * s, "#08070d", 0.5, 16);
    r.polygon([[x + 1 * s, y + 14 * s], [x + 4 * s, y + 8 * s], [x + 14 * s, y + 8 * s], [x + 18 * s, y + 14 * s]], main);
    r.rect(x + 1 * s, y + 13 * s, 18 * s, 5 * s, main);
    r.rect(x + 5 * s, y + 9 * s, 8 * s, 4 * s, accent, 0.75);
    r.ellipse(x + 5 * s, y + 18 * s, 2.5 * s, 2.5 * s, dark, 1, 12);
    r.ellipse(x + 15 * s, y + 18 * s, 2.5 * s, 2.5 * s, dark, 1, 12);
    r.rect(x + 2 * s, y + 14 * s, 2 * s, 1.5 * s, "#f1d88f");
    return;
  }

  if (enemy.style === "rat") {
    r.ellipse(x + 9 * s, y + 20 * s, 8 * s, 1.5 * s, "#08070d", 0.48, 16);
    r.ellipse(x + 8 * s, y + 12 * s, 6 * s, 4.5 * s, main, 0.98, 14);
    r.ellipse(x + 13 * s, y + 10 * s, 4 * s, 3 * s, main, 1, 12);
    r.ellipse(x + 12 * s, y + 7 * s, 2 * s, 2 * s, accent, 1, 10);
    r.ellipse(x + 16 * s, y + 10 * s, 1 * s, 1 * s, "#f3d37d", 1, 8);
    r.polygon([[x + 16 * s, y + 11 * s], [x + 20 * s, y + 12 * s], [x + 16 * s, y + 13 * s]], "#d59b8a");
    r.polygon([[x + 4 * s, y + 13 * s], [x - 1 * s, y + 10 * s], [x + 2 * s, y + 16 * s]], accent, 0.88);
    r.polygon([[x + 8 * s, y + 15 * s], [x + 6 * s, y + 20 * s], [x + 9 * s, y + 20 * s]], main);
    r.polygon([[x + 13 * s, y + 15 * s], [x + 12 * s, y + 20 * s], [x + 15 * s, y + 20 * s]], main);
    return;
  }

  if (enemy.style === "cat") {
    r.ellipse(x + 9 * s, y + 20 * s, 8 * s, 1.5 * s, "#08070d", 0.48, 16);
    r.ellipse(x + 8 * s, y + 13 * s, 6 * s, 5 * s, main, 0.98, 16);
    r.ellipse(x + 14 * s, y + 9 * s, 4.5 * s, 4 * s, main, 1, 14);
    r.polygon([[x + 11 * s, y + 8 * s], [x + 12 * s, y + 2 * s], [x + 15 * s, y + 8 * s]], accent);
    r.polygon([[x + 15 * s, y + 8 * s], [x + 19 * s, y + 3 * s], [x + 18 * s, y + 10 * s]], accent);
    r.ellipse(x + 13 * s, y + 9 * s, 0.8 * s, 1 * s, "#e9d477", 1, 8);
    r.ellipse(x + 17 * s, y + 9 * s, 0.8 * s, 1 * s, "#e9d477", 1, 8);
    r.polygon([[x + 4 * s, y + 14 * s], [x - 3 * s, y + 11 * s], [x - 2 * s, y + 8 * s], [x + 1 * s, y + 12 * s]], main);
    r.polygon([[x + 8 * s, y + 15 * s], [x + 7 * s, y + 20 * s], [x + 10 * s, y + 20 * s]], accent);
    r.polygon([[x + 14 * s, y + 14 * s], [x + 15 * s, y + 20 * s], [x + 18 * s, y + 20 * s]], accent);
    return;
  }

  const silhouetteAlpha = enemy.style === "ghost" || enemy.style === "void" ? 0.83 : 1;
  const p = (cx, cy, w, h, color, opacity = silhouetteAlpha) => r.rect(x + cx * s, y + cy * s, w * s, h * s, color, opacity);
  r.ellipse(x + 8.5 * s, y + 20.7 * s, 7.5 * s, 1.5 * s, "#08070d", 0.48, 16);
  if (enemy.style === "sun") r.ellipse(x + 8.5 * s, y + 6 * s, 17 * s, 17 * s, accent, 0.1, 20);
  if (enemy.style === "water") {
    r.ellipse(x + 8.5 * s, y + 19 * s, 17 * s, 6 * s, main, 0.24, 20);
    r.ellipse(x + 8.5 * s, y + 19 * s, 11 * s, 3 * s, accent, 0.16, 18);
  }
  if (enemy.style === "void") r.ellipse(x + 8.5 * s, y + 11 * s, 13 * s, 16 * s, "#08070d", 0.3, 20);
  p(4, 15, 4, 5, dark);
  p(10, 15, 4, 5, dark);
  p(3, 8, 11, 8, dark);
  p(4, 8, 9, 7, main);
  p(2, 9, 3, 6, main);
  p(13, 9, 3, 6, main);
  p(7, 9, 2, 6, dark, 0.75);
  p(8, 10, 1, 4, accent, 0.85);
  p(6, 4, 6, 5, dark);
  p(7, 4, 5, 4, "#c58b73");
  p(5, 3, 8, 2, main);
  p(4, 2, 4, 2, accent);
  p(9, 1, 5, 2, accent);
  p(8, 6, 1, 1, dark);
  p(11, 6, 1, 1, dark);
  p(4, 8, 3, 1, accent);
  p(12, 8, 3, 1, accent);
  p(9, 10, 1, 3, "#fff0c1", 0.72);
  if (enemy.style === "dream" || enemy.style === "ghost") {
    r.ellipse(x + 8.5 * s, y + 3 * s, 10 * s, 10 * s, accent, 0.07, 18);
  }
}

function drawArena(r) {
  const x = 267;
  const y = 178;
  const width = 426;
  const height = 302;
  r.ellipse(480, 330, 286, 210, "#71509c", 0.12, 28);
  r.rect(x, y, width, height, "#080910", 0.98);
  r.rect(x + 5, y + 5, width - 10, height - 10, "#0e1019", 1);
  r.rect(x + 9, y + 9, width - 18, 1, "#c4a9e3", 0.48);
  r.rect(x + 9, y + height - 10, width - 18, 1, "#c4a9e3", 0.48);
  r.rect(x + 9, y + 9, 1, height - 18, "#c4a9e3", 0.34);
  r.rect(x + width - 10, y + 9, 1, height - 18, "#c4a9e3", 0.34);
  for (let i = 1; i <= 5; i += 1) {
    const gy = y + 35 + i * 38;
    r.rect(x + 12, gy, width - 24, 1, "#71738d", 0.075);
  }
  for (let i = 1; i <= 8; i += 1) {
    const gx = x + 12 + i * 44;
    r.rect(gx, y + 12, 1, height - 24, "#71738d", 0.045);
  }
  return { x: x + 13, y: y + 13, width: width - 26, height: height - 26 };
}

function drawKnife(r, bullet) {
  const angle = Math.atan2(bullet.vy, bullet.vx);
  const dx = Math.cos(angle);
  const dy = Math.sin(angle);
  const px = -dy;
  const py = dx;
  const len = bullet.length || 17;
  const half = bullet.width || 3.2;
  const tip = [bullet.x + dx * len * 0.72, bullet.y + dy * len * 0.72];
  const back = [bullet.x - dx * len * 0.48, bullet.y - dy * len * 0.48];
  const points = [
    tip,
    [bullet.x + dx * len * 0.1 + px * half, bullet.y + dy * len * 0.1 + py * half],
    [back[0] + px * half * 0.6, back[1] + py * half * 0.6],
    [back[0] - px * half * 0.6, back[1] - py * half * 0.6],
    [bullet.x + dx * len * 0.1 - px * half, bullet.y + dy * len * 0.1 - py * half],
  ];
  r.polygon(points, bullet.color || "#f3d995", 0.96);
  r.polygon([
    [bullet.x + dx * len * 0.45, bullet.y + dy * len * 0.45],
    [bullet.x + dx * len * 0.09 + px * 0.8, bullet.y + dy * len * 0.09 + py * 0.8],
    [bullet.x + dx * len * 0.09 - px * 0.8, bullet.y + dy * len * 0.09 - py * 0.8],
  ], "#fff4d1", 0.9);
}


function drawAbilityProjectile(r, bullet, time) {
  const visual = bullet.visual || (bullet.kind === "knife" ? "knife" : "orb");
  const x = bullet.x;
  const y = bullet.y;
  const radius = Math.max(2.5, bullet.radius || 5);
  const color = bullet.color || "#eac46d";
  const angle = Math.atan2(bullet.vy, bullet.vx);
  const ux = Math.cos(angle);
  const uy = Math.sin(angle);
  const nx = -uy;
  const ny = ux;
  const age = bullet.age ?? time;
  const phasedOut = bullet.motion === "phase" && (age < 0.18 || Math.floor(age * 17) % 2 === 0);
  const timeErased = bullet.motion === "skip" && bullet.didSkip && age < bullet.skipUntil;
  if (phasedOut || timeErased) return;

  const diamond = (size, tint = color, alpha = 0.96) => r.polygon([
    [x + ux * size * 1.65, y + uy * size * 1.65],
    [x + nx * size * 0.8, y + ny * size * 0.8],
    [x - ux * size * 1.1, y - uy * size * 1.1],
    [x - nx * size * 0.8, y - ny * size * 0.8],
  ], tint, alpha);
  const rotatedCard = (length, width, tint = color, alpha = 0.96) => r.polygon([
    [x + ux * length / 2 + nx * width / 2, y + uy * length / 2 + ny * width / 2],
    [x + ux * length / 2 - nx * width / 2, y + uy * length / 2 - ny * width / 2],
    [x - ux * length / 2 - nx * width / 2, y - uy * length / 2 - ny * width / 2],
    [x - ux * length / 2 + nx * width / 2, y - uy * length / 2 + ny * width / 2],
  ], tint, alpha);
  const ribbon = (length, width, tint = color, alpha = 0.95) => rotatedCard(length, width, tint, alpha);

  if (visual === "zipper") {
    r.ellipse(x, y, radius * 2.2, radius * 2.2, color, 0.12, 12);
    ribbon(radius * 4.2, Math.max(2, radius * 0.46), color, 0.98);
    ribbon(radius * 3.7, Math.max(1.2, radius * 0.12), "#292333", 0.95);
    for (const step of [-1.15, -0.38, 0.38, 1.15]) {
      const toothX = x + ux * radius * step;
      const toothY = y + uy * radius * step;
      r.ellipse(toothX, toothY, radius * 0.2, radius * 0.2, "#f4dfaa", 0.92, 8);
    }
    return;
  }

  if (visual === "iron") {
    r.ellipse(x, y, radius * 2.1, radius * 2.1, color, 0.1, 12);
    rotatedCard(radius * 3.8, radius * 0.78, color, 0.98);
    rotatedCard(radius * 0.42, radius * 1.08, "#f2d4a0", 0.8);
    return;
  }

  if (visual === "balloon") {
    r.ellipse(x - ux * radius * 0.18, y - uy * radius * 0.18, radius * 1.45, radius * 1.8, color, 0.86, 14);
    r.polygon([
      [x - ux * radius * 0.9 + nx * radius * 0.45, y - uy * radius * 0.9 + ny * radius * 0.45],
      [x - ux * radius * 1.55, y - uy * radius * 1.55],
      [x - ux * radius * 0.84 - nx * radius * 0.45, y - uy * radius * 0.84 - ny * radius * 0.45],
    ], color, 0.95);
    r.ellipse(x - ux * radius * 0.45, y - uy * radius * 0.45, radius * 0.38, radius * 0.3, "#fff0c8", 0.78, 8);
    return;
  }

  if (visual === "crystal") {
    r.ellipse(x, y, radius * 2.1, radius * 2.1, color, 0.12, 12);
    r.polygon([
      [x + ux * radius * 1.7, y + uy * radius * 1.7],
      [x + nx * radius * 0.9, y + ny * radius * 0.9],
      [x - ux * radius * 0.25, y - uy * radius * 0.25],
      [x - nx * radius * 0.85, y - ny * radius * 0.85],
      [x - ux * radius * 1.25, y - uy * radius * 1.25],
    ], color, 0.98);
    r.polygon([
      [x + ux * radius * 1.24, y + uy * radius * 1.24],
      [x + nx * radius * 0.28, y + ny * radius * 0.28],
      [x - ux * radius * 0.86, y - uy * radius * 0.86],
    ], "#fff4d1", 0.82);
    return;
  }

  if (visual === "tiny") {
    r.ellipse(x, y, radius * 2.3, radius * 2.3, color, 0.13, 12);
    r.rect(x - radius * 0.48, y - radius * 0.48, radius * 0.96, radius * 0.96, color, 0.98);
    r.ellipse(x - radius * 0.12, y - radius * 0.16, radius * 0.18, radius * 0.18, "#fff5d6", 0.92, 8);
    return;
  }

  if (visual === "fishing") {
    ribbon(radius * 5.1, Math.max(1, radius * 0.13), color, 0.88);
    r.ellipse(x + ux * radius * 2.25, y + uy * radius * 2.25, radius * 0.4, radius * 0.4, "#f2dfa8", 0.96, 8);
    r.polygon([
      [x + ux * radius * 2.3 + nx * radius * 0.4, y + uy * radius * 2.3 + ny * radius * 0.4],
      [x + ux * radius * 2.75, y + uy * radius * 2.75],
      [x + ux * radius * 2.12 - nx * radius * 0.36, y + uy * radius * 2.12 - ny * radius * 0.36],
    ], color, 0.98);
    return;
  }

  if (visual === "baby-face") {
    r.ellipse(x, y, radius * 2.35, radius * 2.35, color, 0.14, 14);
    r.polygon([
      [x + ux * radius * 1.2, y + uy * radius * 1.2],
      [x + nx * radius * 0.95, y + ny * radius * 0.95],
      [x - ux * radius * 0.95, y - uy * radius * 0.95],
      [x - nx * radius * 0.95, y - ny * radius * 0.95],
    ], color, 0.98);
    r.ellipse(x - nx * radius * 0.35, y - ny * radius * 0.35, radius * 0.2, radius * 0.2, "#221c2d", 1, 8);
    r.ellipse(x + nx * radius * 0.35, y + ny * radius * 0.35, radius * 0.2, radius * 0.2, "#221c2d", 1, 8);
    r.rect(x - ux * radius * 0.24, y - uy * radius * 0.24, radius * 0.48, radius * 0.12, "#fff1d1", 0.85);
    return;
  }

  if (visual === "armor") {
    r.ellipse(x, y, radius * 2.3, radius * 2.3, color, 0.16, 14);
    r.polygon([
      [x + ux * radius * 1.65, y + uy * radius * 1.65],
      [x + ux * radius * 0.95 + nx * radius, y + uy * radius * 0.95 + ny * radius],
      [x - ux * radius * 0.75 + nx * radius * 0.82, y - uy * radius * 0.75 + ny * radius * 0.82],
      [x - ux * radius * 1.5, y - uy * radius * 1.5],
      [x - ux * radius * 0.75 - nx * radius * 0.82, y - uy * radius * 0.75 - ny * radius * 0.82],
      [x + ux * radius * 0.95 - nx * radius, y + uy * radius * 0.95 - ny * radius],
    ], color, 0.98);
    r.polygon([[x + nx * radius * 0.38, y + ny * radius * 0.38], [x + ux * radius * 0.38, y + uy * radius * 0.38], [x - nx * radius * 0.38, y - ny * radius * 0.38], [x - ux * radius * 0.38, y - uy * radius * 0.38]], "#f4ffff", 0.75);
    return;
  }

  if (visual === "tongue") {
    ribbon(radius * 3.1, Math.max(2, radius * 0.55), color, 0.94);
    for (const step of [-0.85, -0.25, 0.36, 0.95]) {
      r.ellipse(x + ux * radius * step * 1.45, y + uy * radius * step * 1.45, radius * 0.34, radius * 0.34, "#f1c2c7", 0.82, 8);
    }
    r.polygon([[x + ux * radius * 1.8 + nx * radius * 0.5, y + uy * radius * 1.8 + ny * radius * 0.5], [x + ux * radius * 2.45, y + uy * radius * 2.45], [x + ux * radius * 1.8 - nx * radius * 0.5, y + uy * radius * 1.8 - ny * radius * 0.5]], color, 1);
    return;
  }

  if (visual === "flesh") {
    r.ellipse(x, y, radius * 2.8, radius * 2.8, color, 0.13, 16);
    r.ellipse(x - nx * radius * 0.42, y - ny * radius * 0.42, radius * 1.1, radius * 1.1, color, 0.92, 12);
    r.ellipse(x + ux * radius * 0.72, y + uy * radius * 0.72, radius * 0.82, radius * 0.82, color, 0.88, 12);
    r.ellipse(x - ux * radius * 0.32 + nx * radius * 0.2, y - uy * radius * 0.32 + ny * radius * 0.2, radius * 0.28, radius * 0.28, "#f5d9d7", 0.82, 8);
    return;
  }

  if (visual === "clock") {
    r.ellipse(x, y, radius * 2.3, radius * 2.3, color, 0.16, 14);
    r.ellipse(x, y, radius * 1.45, radius * 1.45, color, 0.98, 12);
    r.polygon([[x, y], [x + ux * radius * 0.2, y + uy * radius * 0.2], [x + ux * radius * 0.94 + nx * radius * 0.14, y + uy * radius * 0.94 + ny * radius * 0.14], [x + ux * radius * 0.77 - nx * radius * 0.12, y + uy * radius * 0.77 - ny * radius * 0.12]], "#fff2ce", 0.92);
    r.polygon([[x, y], [x - ux * radius * 0.16, y - uy * radius * 0.16], [x - nx * radius * 0.74, y - ny * radius * 0.74], [x - nx * radius * 0.52 + ux * radius * 0.12, y - ny * radius * 0.52 + uy * radius * 0.12]], "#fff2ce", 0.9);
    r.ellipse(x, y, radius * 0.18, radius * 0.18, "#281f2d", 1, 8);
    return;
  }

  if (visual === "mold") {
    r.ellipse(x, y, radius * 2.5, radius * 2.5, color, 0.16, 16);
    r.ellipse(x - nx * radius * 0.72, y - ny * radius * 0.72, radius * 0.65, radius * 0.65, color, 0.94, 10);
    r.ellipse(x + nx * radius * 0.68, y + ny * radius * 0.68, radius * 0.78, radius * 0.78, color, 0.92, 10);
    r.ellipse(x + ux * radius * 0.55, y + uy * radius * 0.55, radius * 0.52, radius * 0.52, "#d7e7a0", 0.72, 8);
    return;
  }

  if (visual === "mud") {
    r.ellipse(x, y, radius * 2.6, radius * 1.9, color, 0.18, 14);
    r.ellipse(x - ux * radius * 0.65, y - uy * radius * 0.65, radius * 1.15, radius * 0.84, color, 0.94, 12);
    r.ellipse(x + ux * radius * 0.62, y + uy * radius * 0.62, radius * 0.85, radius * 0.62, color, 0.9, 10);
    r.ellipse(x - nx * radius * 0.26, y - ny * radius * 0.26, radius * 0.28, radius * 0.25, "#dfd5a1", 0.78, 8);
    return;
  }

  if (visual === "time-erase") {
    r.ellipse(x, y, radius * 2.45, radius * 2.45, color, 0.13, 16);
    r.polygon([
      [x + ux * radius * 1.65, y + uy * radius * 1.65],
      [x + nx * radius * 0.72, y + ny * radius * 0.72],
      [x + ux * radius * 0.22, y + uy * radius * 0.22],
      [x + ux * radius * 0.64 - nx * radius * 0.26, y + uy * radius * 0.64 - ny * radius * 0.26],
      [x - ux * radius * 1.45, y - uy * radius * 1.45],
      [x - nx * radius * 0.76, y - ny * radius * 0.76],
      [x - ux * radius * 0.18, y - uy * radius * 0.18],
      [x - ux * radius * 0.62 + nx * radius * 0.26, y - uy * radius * 0.62 + ny * radius * 0.26],
    ], color, 0.98);
    r.rect(x - radius * 0.2, y - radius * 1.45, radius * 0.42, radius * 2.9, "#101018", 0.92);
    return;
  }

  if (["rapier", "stinger", "needle", "waterblade", "sword", "knife", "razor"].includes(visual)) {
    drawKnife(r, { ...bullet, length: bullet.length || (visual === "rapier" ? 22 : 16), width: bullet.width || (visual === "needle" ? 1.8 : 3) });
    if (visual === "needle") r.ellipse(x - ux * 5, y - uy * 5, 1.4, 1.4, "#fff3c4", 0.85, 8);
    return;
  }

  if (visual === "tower") {
    r.ellipse(x, y, radius * 2.3, radius * 2.3, color, 0.14, 12);
    r.polygon([
      [x + ux * radius * 1.8 + nx * radius * 0.5, y + uy * radius * 1.8 + ny * radius * 0.5],
      [x + ux * radius * 0.35 + nx * radius * 0.82, y + uy * radius * 0.35 + ny * radius * 0.82],
      [x - ux * radius * 1.45 + nx * radius * 0.3, y - uy * radius * 1.45 + ny * radius * 0.3],
      [x - ux * radius * 1.1 - nx * radius * 0.8, y - uy * radius * 1.1 - ny * radius * 0.8],
      [x + ux * radius * 0.15 - nx * radius * 0.56, y + uy * radius * 0.15 - ny * radius * 0.56],
    ], color, 0.98);
    r.polygon([
      [x + ux * radius * 0.35 + nx * radius * 0.82, y + uy * radius * 0.35 + ny * radius * 0.82],
      [x + ux * radius * 0.15 - nx * radius * 0.56, y + uy * radius * 0.15 - ny * radius * 0.56],
      [x - ux * radius * 1.1 - nx * radius * 0.8, y - uy * radius * 1.1 - ny * radius * 0.8],
    ], "#fff4d1", 0.72);
    return;
  }

  if (visual === "mirror") {
    r.ellipse(x, y, radius * 2.4, radius * 2.4, color, 0.12, 14);
    r.polygon([
      [x + ux * radius * 1.8 + nx * radius * 0.18, y + uy * radius * 1.8 + ny * radius * 0.18],
      [x + ux * radius * 0.35 + nx * radius * 0.84, y + uy * radius * 0.35 + ny * radius * 0.84],
      [x - ux * radius * 1.45 + nx * radius * 0.48, y - uy * radius * 1.45 + ny * radius * 0.48],
      [x - ux * radius * 1.7 - nx * radius * 0.25, y - uy * radius * 1.7 - ny * radius * 0.25],
      [x - ux * radius * 0.1 - nx * radius * 0.88, y - uy * radius * 0.1 - ny * radius * 0.88],
    ], color, 0.95);
    r.polygon([
      [x + ux * radius * 1.1 + nx * radius * 0.22, y + uy * radius * 1.1 + ny * radius * 0.22],
      [x - ux * radius * 0.05 + nx * radius * 0.51, y - uy * radius * 0.05 + ny * radius * 0.51],
      [x - ux * radius * 1.05 - nx * radius * 0.1, y - uy * radius * 1.05 - ny * radius * 0.1],
    ], "#fff6e2", 0.88);
    return;
  }

  if (["emerald", "ice", "steel", "clay", "chip"].includes(visual)) {
    r.ellipse(x, y, radius * 1.8, radius * 1.8, color, 0.12, 12);
    diamond(radius, color);
    diamond(radius * 0.42, "#fff4d1", 0.9);
    return;
  }

  if (visual === "flame") {
    r.ellipse(x, y, radius * 2.2, radius * 1.8, "#ff703e", 0.16, 14);
    r.polygon([
      [x + ux * radius * 1.9, y + uy * radius * 1.9],
      [x - ux * radius * 0.2 + nx * radius, y - uy * radius * 0.2 + ny * radius],
      [x - ux * radius * 1.4, y - uy * radius * 1.4],
      [x - ux * radius * 0.2 - nx * radius, y - uy * radius * 0.2 - ny * radius],
    ], color, 0.98);
    r.ellipse(x + ux * radius * 0.15, y + uy * radius * 0.15, radius * 0.42, radius * 0.42, "#fff4c7", 0.95, 10);
    return;
  }

  if (visual === "solar") {
    r.ellipse(x, y, radius * 2.7, radius * 2.7, color, 0.13, 16);
    r.polygon(starPoints(x, y, radius * 1.5, radius * 0.68, 6, angle), color, 0.96);
    r.ellipse(x, y, radius * 0.45, radius * 0.45, "#fff4cb", 1, 10);
    return;
  }

  if (visual === "electric") {
    r.ellipse(x, y, radius * 2.6, radius * 2.6, color, 0.12, 14);
    r.polygon([
      [x + ux * radius * 1.7, y + uy * radius * 1.7],
      [x + ux * radius * 0.15 + nx * radius * 0.7, y + uy * radius * 0.15 + ny * radius * 0.7],
      [x + ux * radius * 0.5 - nx * radius * 0.8, y + uy * radius * 0.5 - ny * radius * 0.8],
      [x - ux * radius * 1.6 - nx * radius * 0.25, y - uy * radius * 1.6 - ny * radius * 0.25],
      [x - ux * radius * 0.15 - nx * radius * 0.9, y - uy * radius * 0.15 - ny * radius * 0.9],
      [x - ux * radius * 0.35 + nx * radius * 0.65, y - uy * radius * 0.35 + ny * radius * 0.65],
    ], color, 1);
    return;
  }

  if (["water", "bubble", "air", "goo"].includes(visual)) {
    const scale = visual === "goo" ? 1.35 : 1;
    r.ellipse(x, y, radius * 1.85 * scale, radius * 1.85 * scale, color, visual === "goo" ? 0.82 : 0.43, 16);
    r.ellipse(x - radius * 0.25, y - radius * 0.28, radius * 0.72, radius * 0.72, color, 0.95, 14);
    r.ellipse(x - radius * 0.42, y - radius * 0.46, radius * 0.24, radius * 0.24, "#f5fbff", 0.9, 8);
    if (visual === "goo") r.ellipse(x + radius * 0.95, y + radius * 0.65, radius * 0.62, radius * 0.62, color, 0.72, 10);
    return;
  }

  if (["mist", "shadow", "cursed", "nightmare", "void", "erase"].includes(visual)) {
    r.ellipse(x, y, radius * 2.8, radius * 2.8, color, 0.12, 18);
    r.ellipse(x, y, radius * 1.5, radius * 1.5, visual === "void" || visual === "erase" ? "#08070e" : color, 0.92, 16);
    r.ellipse(x - radius * 0.3, y - radius * 0.32, radius * 0.38, radius * 0.38, "#f2e6ff", 0.5, 10);
    return;
  }

  if (["card", "page", "paper", "token", "mask", "puppet", "lock"].includes(visual)) {
    const width = visual === "page" || visual === "paper" || visual === "photo" ? radius * 2.3 : radius * 1.65;
    const length = visual === "card" || visual === "token" ? radius * 2.4 : radius * 1.8;
    rotatedCard(length, width, color, 0.96);
    rotatedCard(length * 0.58, width * 0.12, "#fff4d1", 0.76);
    if (visual === "mask" || visual === "puppet") {
      r.ellipse(x - nx * radius * 0.34, y - ny * radius * 0.34, radius * 0.18, radius * 0.18, "#201820", 0.95, 8);
      r.ellipse(x + nx * radius * 0.34, y + ny * radius * 0.34, radius * 0.18, radius * 0.18, "#201820", 0.95, 8);
    }
    return;
  }

  if (["hair", "vine", "chain", "magnet"].includes(visual)) {
    r.ellipse(x - ux * radius * 0.8, y - uy * radius * 0.8, radius * 1.2, radius * 1.2, color, 0.24, 12);
    ribbon(radius * (visual === "chain" ? 3.8 : 4.4), Math.max(1.7, radius * 0.32), color, 0.96);
    r.ellipse(x + ux * radius * 1.7, y + uy * radius * 1.7, radius * 0.48, radius * 0.48, "#fff3c5", 0.82, 8);
    return;
  }

  if (["debris", "soldier", "micro", "swarm", "tire", "footprint", "bullet"].includes(visual)) {
    if (visual === "tire") {
      r.ellipse(x, y, radius * 1.5, radius * 1.5, color, 0.96, 12);
      r.ellipse(x, y, radius * 0.7, radius * 0.7, "#17141e", 1, 10);
    } else if (visual === "swarm" || visual === "micro") {
      r.ellipse(x - radius * 0.55, y - radius * 0.2, radius * 0.48, radius * 0.48, color, 0.94, 8);
      r.ellipse(x + radius * 0.45, y + radius * 0.35, radius * 0.42, radius * 0.42, color, 0.94, 8);
      r.ellipse(x + radius * 0.1, y - radius * 0.55, radius * 0.35, radius * 0.35, "#fff2bd", 0.82, 8);
    } else if (visual === "footprint") {
      r.ellipse(x, y, radius * 1.05, radius * 1.7, color, 0.88, 10);
      r.ellipse(x + ux * radius * 0.9, y + uy * radius * 0.9, radius * 0.55, radius * 0.7, color, 0.9, 8);
    } else {
      rotatedCard(radius * 1.5, radius * 1.2, color, 0.96);
      r.rect(x - radius * 0.2, y - radius * 0.18, radius * 0.4, radius * 0.4, "#fff2c5", 0.72);
    }
    return;
  }

  if (visual === "bomb") {
    r.ellipse(x, y, radius * 2.5, radius * 2.5, color, bullet.exploding ? 0.32 : 0.14, 16);
    r.ellipse(x, y, radius * 1.25, radius * 1.25, bullet.exploding ? "#fff3c3" : "#28202a", 0.98, 12);
    r.rect(x + radius * 0.38, y - radius * 1.4, radius * 0.4, radius * 0.62, color);
    r.ellipse(x + radius * 0.72, y - radius * 1.52, radius * 0.34, radius * 0.34, "#fff1a9", 0.9, 8);
    return;
  }

  if (visual === "photo") {
    rotatedCard(radius * 2.8, radius * 2, "#fff2cc", 0.9);
    rotatedCard(radius * 2.1, radius * 1.3, color, 0.92);
    return;
  }

  r.ellipse(x, y, radius + 3, radius + 3, color, 0.2, 14);
  r.ellipse(x, y, radius, radius, color, 0.96, 14);
  r.ellipse(x - 1, y - 1, Math.max(1.6, radius * 0.38), Math.max(1.6, radius * 0.38), "#fff1c7", 0.92, 10);
}

function drawPlayerStar(r, x, y, alpha, part = 3) {
  const part4 = part === 4;
  const part5 = part === 5;
  const aura = part5 ? "#92bf79" : part4 ? "#91d9d3" : "#e8bd67";
  const core = part5 ? "#e6c56d" : part4 ? "#cf83c4" : "#bd8ff5";
  const outline = part5 ? "#25372e" : part4 ? "#263548" : "#251a3b";
  const inset = part5 ? "#d2ae5b" : part4 ? "#9cdad0" : "#f4cc72";
  r.ellipse(x, y, 25, 25, aura, 0.07 * alpha, 20);
  r.ellipse(x, y, 15, 15, core, 0.12 * alpha, 20);
  r.polygon(starPoints(x, y, 11.5, 5.1, 5), outline, alpha);
  r.polygon(starPoints(x, y, 8.5, 3.8, 5), inset, alpha);
  r.ellipse(x, y, 2.4, 2.4, "#fff2bb", alpha, 12);
}

function drawTimingMeter(r, position) {
  const x = 334;
  const y = 328;
  const width = 292;
  r.rect(x - 9, y - 35, width + 18, 79, "#07080d", 0.9);
  r.rect(x - 8, y - 34, width + 16, 1, "#d7bd83", 0.35);
  r.rect(x - 8, y + 43, width + 16, 1, "#d7bd83", 0.35);
  r.rect(x, y, width, 12, "#242131");
  r.rect(x + width * 0.43, y - 5, width * 0.14, 22, "#e9c86f", 0.2);
  r.rect(x + width * 0.43, y - 5, 1, 22, "#f3d989", 0.75);
  r.rect(x + width * 0.57, y - 5, 1, 22, "#f3d989", 0.75);
  for (let i = 0; i <= 12; i += 1) {
    const tx = x + (i / 12) * width;
    r.rect(tx, y + (i % 3 === 0 ? -7 : -3), 1, i % 3 === 0 ? 26 : 18, "#93869b", 0.68);
  }
  const markerX = x + Math.max(0.02, Math.min(0.98, position)) * width;
  r.rect(markerX - 2, y - 16, 4, 43, "#fff0af", 0.98);
  r.rect(markerX - 1, y - 18, 2, 5, "#fff9d7", 1);
  r.ellipse(markerX, y - 18, 5, 5, "#f1cf75", 0.35, 12);
}

export function drawScene(renderer, state, time, enemy) {
  const r = renderer;
  const part = enemy?.part || 3;
  r.begin();
  drawBackdrop(r, time, part);

  // Character glows and silhouettes change with the selected JoJo part.
  const bob = Math.sin(time * 2.1) * 2;
  r.polygon([[668, 393], [733, 219 + bob], [806, 393]], enemy?.color || "#a4775c", 0.045);
  r.polygon([[686, 393], [733, 257 + bob], [780, 393]], enemy?.accent || "#d7b16e", 0.05);
  if (part === 5) {
    drawGoldExperience(r, 273, 310 + bob * 0.4, 4.75, 0.38);
    drawGiorno(r, 178, 309 - bob * 0.25, 5.1, 1);
  } else if (part === 4) {
    drawCrazyDiamond(r, 273, 310 + bob * 0.4, 4.75, 0.35);
    drawJosuke(r, 178, 309 - bob * 0.25, 5.1, 1);
  } else {
    drawStand(r, 273, 310 + bob * 0.4, 4.75, 0.35);
    drawJotaro(r, 178, 309 - bob * 0.25, 5.1, 1);
  }
  drawEnemy(r, 699, 305 + bob * 0.18, 5.05, enemy);

  // Small ambient lights drift across the selected chapter's streets.
  for (let i = 0; i < 8; i += 1) {
    const x = (i * 137 + time * (9 + i * 1.2)) % WIDTH;
    const y = 355 + ((i * 37) % 42) + Math.sin(time + i) * 3;
    r.ellipse(x, y, i % 3 === 0 ? 2 : 1.2, i % 3 === 0 ? 2 : 1.2, "#f1c878", 0.23 + (i % 2) * 0.12, 8);
  }

  if (state.phase === "timing" || state.phase === "dodge") {
    r.rect(0, 0, WIDTH, HEIGHT, "#070710", 0.61);
    const arena = drawArena(r);
    if (state.phase === "timing") {
      drawTimingMeter(r, state.timingPosition);
    }
    if (state.phase === "dodge") {
      for (const bullet of state.bullets) drawAbilityProjectile(r, bullet, time);
      const invulnerableAlpha = state.player.invulnerability > 0
        ? (Math.sin(time * 36) > 0 ? 0.25 : 1)
        : 1;
      drawPlayerStar(r, state.player.x, state.player.y, invulnerableAlpha, part);
    }
    // Corners of the combat frame.
    r.rect(arena.x, arena.y, 26, 2, "#e9ca83", 0.8);
    r.rect(arena.x, arena.y, 2, 26, "#e9ca83", 0.8);
    r.rect(arena.x + arena.width - 26, arena.y + arena.height - 2, 26, 2, "#e9ca83", 0.8);
    r.rect(arena.x + arena.width - 2, arena.y + arena.height - 26, 2, 26, "#e9ca83", 0.8);
  }

  r.finish();
}
