uniform int world;
uniform vec3 eye;
uniform sampler2D image;
in vec3 vPos;
in vec3 vNormal;
in vec4 vColor;
out vec4 pixel;

// Thin, distance-filtered hexagons inset in the arena deck.
vec3 surface(vec2 p) {
    vec2 size = vec2(1.73205, 1.0);
    vec2 a = mod(p,size)-size*.5;
    vec2 b = mod(p+size*.5,size)-size*.5;
    vec2 h = abs(dot(a,a) < dot(b,b) ? a : b);
    float d = max(h.y,dot(h,vec2(.866025,.5)));
    float line = smoothstep(.481, .505, d) * (1.0 - smoothstep(.03,.10,fwidth(d)));
    float r = length(p);
    vec3 c = mix(vec3(.168,.273,.42),vec3(.036,.09,.18),smoothstep(0.,7.3,r));
    c += vec3(.16,.32,.52) * (line*.28 + .038/(.09+abs(6.98-r)));
    c += vec3(.008,.012,.03)*cos(r*1.8);
    return c;
}

void main() {
    if (world == 0) {
        pixel = texture(image, vNormal.xy, -0.4) * vColor;
        return;
    }
    if (vNormal.y > 1.5) {
        pixel = vec4(surface(vPos.xz),1.0);
        return;
    }
    // Zero normals are intentional: the LEDs, contact shadows and effects emit
    // their own colours. All other parts share a cel-metal lighting model.
    if (dot(vNormal,vNormal) < 0.01) {
        pixel = vColor;
        return;
    }
    vec3 n = normalize(vNormal);
    vec3 v = normalize(eye - vPos);
    vec3 light = normalize(vec3(0.55, 0.86, -0.37));
    float nl = dot(n,light);
    float nv = max(dot(n,v),0.0);
    float sun = smoothstep(-0.1,0.07,nl) * 0.24 + max(nl,0.0)*0.52;
    vec3 lit = vColor.rgb * (vec3(.375,.423,.547) + sun * vec3(1.12,1.03,0.89));
    vec3 reflection = reflect(-v,n);
    float band = smoothstep(.23,.26,reflection.y)*(1.0-smoothstep(.41,.47,reflection.y));
    float rim = pow(1.0-nv, 3.5);
    float spec = pow(max(dot(n,normalize(v+light)),0.),48.);
    lit += vec3(.31,.66,1.) * (band*.19 + rim*.64);
    lit += vec3(1.,.91,.69) * (spec*.77 + smoothstep(.65,.72,spec)*.3);
    lit += vec3(.23,.42,.8) * max(.0, -nl) * .25;
    lit *= mix(.69, 1.0, smoothstep(.04,.70,vPos.y));
    pixel = vec4(lit, vColor.a);
}
