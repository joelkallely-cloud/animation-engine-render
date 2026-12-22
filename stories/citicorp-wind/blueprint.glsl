void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Seamless dark-night mood on the Citicorp plaza side during Shot 2 (office_secret, light="noon").
    if (tm > 18.35 && tm < 37.35 && P.x < 5.8) {
        if (k != 46 && k != 52 && k != 72 && k != 34) {
            col *= mix(vec3(0.28, 0.34, 0.56), vec3(0.42, 0.48, 0.70), sat(nl * 0.5 + 0.5));
        }
    }

    // Blueprint deck & Citicorp Plaza (k == 41): deep blueprint cobalt + glowing cyan grid + red evac rings.
    if (k == 41) {
        vec3 base = vec3(0.032, 0.135, 0.335) * (0.65 + 0.35 * sat(nl + 0.35));
        vec2 g1 = abs(fract(P.xz * 0.5 - 0.5) - 0.5) * 2.0;
        vec2 g2 = abs(fract(P.xz * 2.0 - 0.5) - 0.5) * 2.0;
        float distFade = 1.0 - smoothstep(10.0, 28.0, length(eye - P));
        float majorLine = 1.0 - smoothstep(0.015, 0.048, min(g1.x, g1.y));
        float minorLine = (1.0 - smoothstep(0.025, 0.07, min(g2.x, g2.y))) * distFade;
        col = base + vec3(0.08, 0.48, 0.78) * (0.28 * minorLine + 0.85 * majorLine);

        // Plaza blueprint compass ring around Citicorp base (0, 0).
        float r0 = length(P.xz);
        float ring = exp(-sq((r0 - 2.65) * 9.0)) + 0.7 * exp(-sq((r0 - 4.1) * 8.0));
        col += vec3(0.15, 0.75, 1.05) * ring * 0.85;

        // Beat 5 (31.2..37.4s): pulsing red evacuation perimeter rings on the blueprint floor.
        if (tm > 31.0 && tm < 37.5) {
            float ev = smoothstep(31.2, 32.2, tm);
            float wave = fract(r0 * 0.42 - tm * 0.85);
            float pulse = exp(-sq((wave - 0.5) * 7.0)) * smoothstep(7.5, 1.2, r0);
            float outer = exp(-sq((r0 - 4.6) * 6.0));
            col += vec3(1.55, 0.14, 0.12) * ev * (0.75 * pulse + 0.9 * outer);
        }

        // Wind-tunnel table blueprint crosshairs & 45-deg diagonal wind guide lines around (-11.5, -0.3).
        vec2 wp = P.xz - vec2(-11.5, -0.3);
        float rw = length(wp);
        if (rw < 4.5) {
            float wring = exp(-sq((rw - 1.55) * 10.0)) + exp(-sq((rw - 2.55) * 9.0));
            float diag = exp(-sq(abs(wp.x + wp.y) * 9.0)) * smoothstep(3.4, 0.5, rw);
            col += vec3(0.18, 0.85, 1.15) * (0.8 * wring + 0.65 * diag);
        }
    }

    // Inspection office high-contrast checkered floor (k == 31 on floor right of glass wall).
    if (k == 31 && P.x > 6.2 && P.y < 0.18) {
        float cx = floor(P.x * 1.15);
        float cz = floor(P.z * 1.15);
        float chk = mod(cx + cz, 2.0);
        vec3 lightTile = vec3(0.92, 0.90, 0.84);
        vec3 darkTile = vec3(0.14, 0.18, 0.28);
        col = mix(darkTile, lightTile, chk) * (0.72 + 0.32 * sat(nl + 0.2));
    }

    // Industrial yellow/black hazard stripes (k == 58).
    if (k == 58) {
        float stripe = step(0.5, fract((P.x + P.z + P.y) * 2.4));
        vec3 hazardY = vec3(1.05, 0.76, 0.06);
        vec3 hazardB = vec3(0.10, 0.10, 0.14);
        col = mix(hazardB, hazardY, stripe) * (0.70 + 0.35 * sat(nl + 0.2));
    }

    // Skyscraper architectural steel panels & glowing windows (k == 70).
    if (k == 70) {
        if (P.x > -4.5 && P.x < 4.5 && P.y > 3.1) {
            // Hero Citicorp Tower: horizontal floor bands + illuminated grid windows.
            float fy = fract(P.y * 1.35);
            float fx = fract((P.x + P.z) * 1.35);
            float winMask = step(0.20, fy) * step(fy, 0.76) * step(0.18, fx) * step(fx, 0.82);
            float rnd = hash(floor(vec2(P.x + P.z, P.y) * 1.35));
            float lit = step(0.32, rnd);
            vec3 metal = mix(vec3(0.34, 0.42, 0.54), vec3(0.76, 0.82, 0.90), sat(nl * 0.5 + 0.55));
            vec3 winCol = mix(vec3(0.14, 0.24, 0.38), vec3(1.15, 0.88, 0.44), lit);
            col = mix(metal, winCol, winMask * 0.88);
            if (tm > 18.35 && tm < 37.35) col *= 0.48;
        } else if (P.x < -7.5) {
            // Wind-tunnel 3D prism: glowing cyan blueprint wireframe edges & floor ribs.
            float fy = abs(fract(P.y * 2.2) - 0.5);
            float fx = abs(fract((P.x + P.z) * 1.4) - 0.5);
            float grid = 1.0 - smoothstep(0.03, 0.09, min(fy, fx));
            col = vec3(0.08, 0.22, 0.46) * (0.65 + 0.35 * sat(nl + 0.3)) + vec3(0.25, 0.95, 1.30) * grid;
        }
    }

    // In-world animated telemetry monitors (k == 45).
    if (k == 45) {
        if (P.x > 6.5) {
            // Inspection office monitor: green OK gauge that flickers amber/red near 29-31s.
            float bar = smoothstep(-0.35, 0.35, sin(P.y * 7.0));
            float warn = smoothstep(28.5, 30.2, tm);
            vec3 okCol = vec3(0.15, 1.15, 0.52);
            vec3 badCol = vec3(1.35, 0.22, 0.14);
            col = vec3(0.06, 0.11, 0.20) + mix(okCol, badCol, warn) * (0.35 + 0.55 * bar);
        } else if (P.x < -7.5) {
            // Wind-tunnel telemetry monitor: live animated red exponential load spike!
            float u = fract(P.x * 0.35 + 0.5);
            float v = fract((P.y - 1.5) * 0.45);
            float curve = exp(-sq((v - (0.2 + 0.65 * pow(u, 2.2))) * 14.0));
            float scan = 0.5 + 0.5 * sin(P.y * 18.0 - tm * 8.0);
            float border = step(0.88, max(abs(u - 0.5) * 2.0, abs(v - 0.5) * 2.0));
            col = vec3(0.04, 0.10, 0.22) + vec3(0.1, 0.55, 0.85) * 0.22 * scan;
            col += vec3(1.6, 0.16, 0.12) * (curve * 1.1 + border * (0.6 + 0.4 * sin(tm * 12.0)));
        }
    }

    // Cereal box graphic stripes (k == 59 when on the analogy workbench).
    if (k == 59 && P.x < -17.0) {
        float stripe = sin(P.y * 16.0);
        col = mix(vec3(0.98, 0.58, 0.08), vec3(0.98, 0.92, 0.72), smoothstep(-0.15, 0.15, stripe));
        if (abs(P.y - 2.38) < 0.22 && abs(P.x + 21.5) < 0.25) {
            col = vec3(0.92, 0.16, 0.18);
        }
    }

    // Vivid pure-crimson 3D vector arrows (k == 32).
    if (k == 32) {
        col = vec3(1.55, 0.06, 0.08) * (0.85 + 0.25 * sat(nl + 0.5));
    }

    // Background Manhattan skyline silhouettes (k == 25 with P.z < -5.5): dark midnight massing + subtle lit specks.
    if (k == 25 && P.z < -5.5) {
        float wy = fract(P.y * 1.4);
        float wx = fract((P.x + P.z) * 1.4);
        float speck = step(0.30, wy) * step(wy, 0.68) * step(0.28, wx) * step(wx, 0.72) * step(0.76, hash(floor(vec2(P.x + P.z, P.y) * 1.4)));
        col = mix(vec3(0.05, 0.08, 0.18), vec3(0.95, 0.78, 0.40), speck);
    }
}
