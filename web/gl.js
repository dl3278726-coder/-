// Stateless WebGL 2 host for the same vertex stream used by the Kivy window.
export function renderer(gl, vertex, fragment, images) {
  const program = gl.createProgram();
  function compile(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, '#version 300 es\nprecision highp float;\nprecision highp int;\n' + source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  compile(gl.VERTEX_SHADER, vertex);
  compile(gl.FRAGMENT_SHADER, fragment);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const textures = images.map((image) => {
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.generateMipmap(gl.TEXTURE_2D);
    return texture;
  });
  const matrix = gl.getUniformLocation(program, 'viewProjection');
  const eye = gl.getUniformLocation(program, 'eye');
  const world = gl.getUniformLocation(program, 'world');
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 12);
  gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 28, 24);
  for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
  gl.clearColor(0.02, 0.055, 0.13, 1);
  gl.depthFunc(gl.LEQUAL);

  return (vertices, batches, camera) => {
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.depthMask(true);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STREAM_DRAW);
    gl.uniformMatrix4fv(matrix, false, camera, 0, 16);
    gl.uniform3fv(eye, camera, 16, 3);
    for (let i = 0; i < batches.length; i += 3) {
      const layer = batches[i];
      gl.uniform1i(world, layer < 0 ? 1 : 0);
      if (layer < 0) gl.enable(gl.DEPTH_TEST);
      else {
        gl.disable(gl.DEPTH_TEST);
        gl.bindTexture(gl.TEXTURE_2D, textures[layer]);
      }
      gl.depthMask(layer === -1);
      if (layer === -1) gl.disable(gl.BLEND);
      else {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, layer === -3 ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA);
      }
      gl.drawArrays(gl.TRIANGLES, batches[i + 1], batches[i + 2]);
    }
  };
}
