// The hosts prepend their GLSL version (desktop 330 or ES 300).
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 color;
uniform mat4 viewProjection;
uniform int world;
out vec3 vPos;
out vec3 vNormal;
out vec4 vColor;

void main() {
    gl_Position = world == 0 ? vec4(position, 1.0) : viewProjection * vec4(position, 1.0);
    vPos = position;
    vNormal = normal;
    vColor = color.bgra;
}
