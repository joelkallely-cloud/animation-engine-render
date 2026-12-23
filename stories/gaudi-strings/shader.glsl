void deform(inout vec3 p, inout vec3 n) {}

// Story-specific surface detail: oak planks in the workshop, terracotta
// tiles in the nave, a warm pool of window light on the floor.
void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {
    if (k == 44 && n.y > 0.7 && p.y < 0.25) {
        float plank = floor(p.z / 0.55);
        float fz = fract(p.z / 0.55);
        float seam = smoothstep(0.43, 0.5, abs(fz - 0.5));
        float end = smoothstep(0.45, 0.5, abs(fract((p.x + plank * 1.73) / 3.1) - 0.5));
        col *= 1.0 - 0.42 * max(seam, end * 0.8);
        col *= 0.93 + 0.07 * sin(p.x * 4.0 + sin(p.z * 9.0));
        float pool = exp(-length(vec2(p.x + 7.0, p.z + 3.0)) * 0.32);
        col += vec3(0.30, 0.19, 0.06) * pool;
    }
    if (k == 25 && n.y > 0.7 && p.y < 0.25) {
        vec2 q = p.xz / 1.1;
        vec2 f = abs(fract(q) - 0.5);
        float grout = smoothstep(0.42, 0.5, max(f.x, f.y));
        col = mix(col, vec3(0.46, 0.21, 0.13), 0.58);
        col *= 1.0 - 0.5 * grout;
        col *= 0.9 + 0.1 * sin(p.x * 3.1 + p.z * 2.7);
        col += vec3(0.16, 0.09, 0.03) * exp(-length(vec2(p.x - 10.0, p.z + 5.0)) * 0.22);
    }
    if (k == 31 && n.y > 0.5) {
        col *= 0.96 + 0.04 * sin(p.x * 7.0 + p.z * 5.0);
    }
    // the compression arrows read as a bright emerald signal
    if (k == 23) {
        col = vec3(0.16, 1.15, 0.42);
    }
    if (k == 32) {
        col = vec3(1.05, 0.18, 0.16);
    }
}
