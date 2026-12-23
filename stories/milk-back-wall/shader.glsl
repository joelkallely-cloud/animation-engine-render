void deform(inout vec3 p, inout vec3 n) {}

// Distance from 2D point p to line segment a-b, plus longitudinal parameter s in [0,1].
vec2 segDist(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    float denom = max(dot(ab, ab), 1e-6);
    float s = clamp(dot(p - a, ab) / denom, 0.0, 1.0);
    return vec2(length(p - (a + ab * s)), s);
}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Continuous store floor (k == 31, P.y < 0.18).
    if (k == 31 && P.y < 0.18) {
        if (P.x > 6.2) {
            // Rival QuickMart: cool slate-grey tile floor (subtle red tint during Beat 6 struggle).
            float cx = floor(P.x * 1.15);
            float cz = floor(P.z * 1.15);
            float chk = mod(cx + cz, 2.0);
            vec3 c1 = vec3(0.76, 0.80, 0.86);
            vec3 c2 = vec3(0.22, 0.27, 0.36);
            col = mix(c2, c1, chk) * (0.76 + 0.26 * sat(nl + 0.22));
            // Short straight red dotted sprint line from front door to front milk cooler.
            vec2 dShort = segDist(P.xz, vec2(9.2, 4.6), vec2(9.2, 1.7));
            float lenShort = 2.9 * dShort.y;
            float dashS = smoothstep(0.42, 0.22, abs(fract(lenShort * 1.8 - tm * 1.4) - 0.5) * 2.0);
            float lineS = smoothstep(0.20, 0.06, dShort.x) * dashS;
            col = mix(col, vec3(1.35, 0.24, 0.18), lineS * 0.85);
        } else {
            // Hero Grocery Market: clean deep-slate architectural blueprint floor so glowing path pops!
            float cx = floor(P.x * 1.05);
            float cz = floor(P.z * 1.05);
            float chk = mod(cx + cz, 2.0);
            vec2 g = abs(fract(P.xz * 1.05) - 0.5) * 2.0;
            float grid = 1.0 - smoothstep(0.02, 0.06, min(g.x, g.y));
            vec3 baseA = vec3(0.11, 0.15, 0.22);
            vec3 baseB = vec3(0.14, 0.19, 0.27);
            col = mix(baseA, baseB, chk) + vec3(0.12, 0.28, 0.44) * grid * 0.38;
            col *= (0.82 + 0.22 * sat(nl + 0.35));

            // Entry mat glow near front door (-5.0, +4.6).
            vec2 dEnt = abs(P.xz - vec2(-5.0, 4.6));
            float entMat = (1.0 - smoothstep(0.75, 0.90, dEnt.x)) * (1.0 - smoothstep(0.45, 0.58, dEnt.y));
            col = mix(col, vec3(0.18, 0.72, 0.48), entMat * 0.55);

            // Meandering S-curve footpath from Entry (-5.0, 4.6) past 12 aisles to Back Milk Cooler (3.6, -4.9).
            // Waypoints:
            //   W0=(-5.0, 4.6) -> W1=(-5.0, 3.6) -> W2=(3.6, 3.6)
            //   -> W3=(3.6, 0.2) -> W4=(-4.8, 0.2)
            //   -> W5=(-4.8, -3.2) -> W6=(3.6, -3.2) -> W7=(3.6, -4.9)
            vec2 W0 = vec2(-5.0, 4.6);
            vec2 W1 = vec2(-5.0, 3.6);
            vec2 W2 = vec2( 3.6, 3.6);
            vec2 W3 = vec2( 3.6, 0.2);
            vec2 W4 = vec2(-4.8, 0.2);
            vec2 W5 = vec2(-4.8,-3.2);
            vec2 W6 = vec2( 3.6,-3.2);
            vec2 W7 = vec2( 3.6,-4.9);

            float bestD = 999.0;
            float bestArc = 0.0;
            float acc = 0.0;

            vec2 d;
            float l;

            l = length(W1 - W0); d = segDist(P.xz, W0, W1);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W2 - W1); d = segDist(P.xz, W1, W2);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W3 - W2); d = segDist(P.xz, W2, W3);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W4 - W3); d = segDist(P.xz, W3, W4);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W5 - W4); d = segDist(P.xz, W4, W5);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W6 - W5); d = segDist(P.xz, W5, W6);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            l = length(W7 - W6); d = segDist(P.xz, W6, W7);
            if (d.x < bestD) { bestD = d.x; bestArc = acc + d.y * l; }
            acc += l;

            float normArc = bestArc / max(acc, 1.0);
            // Smooth reveal of the dotted footpath: subtle early preview, full bright snake during top-down!
            float reveal = 0.0;
            if (tm < 12.0) {
                reveal = 0.35 + 0.65 * clamp(tm / 8.0, 0.0, 1.0);
            } else {
                reveal = 1.0;
            }
            float pathMask = smoothstep(reveal + 0.04, reveal - 0.02, normArc);

            // Soft glowing floor corridor under the dots.
            float halo = exp(-sq(bestD * 2.1)) * pathMask;
            col += vec3(0.08, 0.42, 0.68) * halo * 0.42;

            // Animated bright dotted circles along the footpath!
            float dotSpacing = 0.92;
            float phase = (bestArc / dotSpacing) - tm * 2.2;
            float alongDot = (fract(phase) - 0.5) * dotSpacing;
            float dotDist = length(vec2(bestD, alongDot));
            float dotCore = smoothstep(0.24, 0.11, dotDist) * pathMask;
            vec3 dotCol = mix(vec3(0.18, 1.15, 1.55), vec3(1.55, 1.05, 0.22), smoothstep(0.2, 0.85, normArc));
            col = mix(col, dotCol, dotCore * 0.95);

            // Glowing impulse ring halos at +$4 (-1.2, 3.6), +$6 (-0.6, 0.2), +$15 (0.2, -3.2).
            float p4  = exp(-sq((length(P.xz - vec2(-1.2,  3.6)) - (0.68 + 0.10 * sin(tm * 5.0))) * 6.5));
            float p6  = exp(-sq((length(P.xz - vec2(-0.6,  0.2)) - (0.68 + 0.10 * sin(tm * 5.0 + 1.5))) * 6.5));
            float p15 = exp(-sq((length(P.xz - vec2( 0.2, -3.2)) - (0.74 + 0.10 * sin(tm * 5.0 + 3.0))) * 6.0));
            col += vec3(1.55, 0.92, 0.14) * p4  * 0.55 * pathMask;
            col += vec3(1.55, 0.48, 0.72) * p6  * 0.55 * pathMask;
            col += vec3(0.14, 1.48, 0.62) * p15 * 0.62 * pathMask;

            // Icy-blue halo around the Back-Wall Milk Cooler (3.6, -5.0).
            float rMilk = length(P.xz - vec2(3.6, -5.0));
            col += vec3(0.22, 0.95, 1.55) * exp(-sq(rMilk * 0.68)) * 0.60;
        }
    }

    // Giant Analytics Board background (k == 45).
    if (k == 45) {
        vec2 g = abs(fract(P.xy * 1.15) - 0.5) * 2.0;
        float grid = 1.0 - smoothstep(0.02, 0.06, min(g.x, g.y));
        col = vec3(0.05, 0.08, 0.14) + vec3(0.16, 0.52, 0.78) * grid * 0.28;
    }

    // Glowing Emerald Green (+38% basket bar, +$15 glow).
    if (k == 80) {
        col = vec3(0.12, 1.48, 0.56) * (0.88 + 0.18 * sat(nl + 0.4));
    }
    // Glowing Electric Cyan (milk cooler glow / accents).
    if (k == 81) {
        col = vec3(0.16, 1.18, 1.56) * (0.88 + 0.18 * sat(nl + 0.4));
    }
    // Blazing Crimson Red (loss / rival flat meter / warning).
    if (k == 82) {
        col = vec3(1.62, 0.16, 0.14) * (0.88 + 0.22 * sat(nl + 0.4));
    }
    // Dim Dark Slate.
    if (k == 83) {
        col = vec3(0.12, 0.16, 0.24) * (0.78 + 0.22 * sat(nl + 0.3));
    }
    // Warm Amber-Gold (+$4 snacks / gold badges).
    if (k == 84) {
        col = vec3(1.56, 0.92, 0.14) * (0.88 + 0.20 * sat(nl + 0.4));
    }
    // Crisp Icy Milk White-Blue (milk cartons & cooler glass).
    if (k == 85) {
        col = vec3(0.82, 1.12, 1.38) * (0.90 + 0.14 * sat(nl + 0.5));
    }
    // Warm Golden Bakery shelf tone.
    if (k == 86) {
        col = vec3(0.92, 0.58, 0.22) * (0.78 + 0.28 * sat(nl + 0.25));
    }
    // Coral-Pink Snack/Treats shelf tone.
    if (k == 87) {
        col = vec3(0.94, 0.34, 0.48) * (0.80 + 0.26 * sat(nl + 0.25));
    }
    // Cool Mint-Teal Beverage shelf tone.
    if (k == 88) {
        col = vec3(0.20, 0.76, 0.74) * (0.80 + 0.26 * sat(nl + 0.25));
    }
    // Crisp glowing "+$4" price tag face (k == 89): deep amber-brown bg + bright cream/gold SDF glyphs.
    if (k == 89) {
        vec3 dP = P - vec3(-1.2, 1.85, 3.05);
        float cp = cos(0.45), sp = sin(0.45);
        float lx = dP.x;
        float ly = dP.y * cp - dP.z * sp;
        vec2 uv = vec2(lx / 1.44 + 0.5, 0.5 - ly / 0.64);
        float g = 0.0;
        // '+' centered at (0.20, 0.50)
        if (abs(uv.x - 0.20) < 0.095 && abs(uv.y - 0.50) < 0.055) g = 1.0;
        if (abs(uv.x - 0.20) < 0.028 && abs(uv.y - 0.50) < 0.175) g = 1.0;
        // '$' centered at (0.48, 0.50)
        if (abs(uv.x - 0.48) < 0.022 && abs(uv.y - 0.50) < 0.30) g = 1.0;
        if (abs(uv.y - 0.30) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.y - 0.50) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.y - 0.70) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.x - 0.40) < 0.028 && uv.y > 0.28 && uv.y < 0.52) g = 1.0;
        if (abs(uv.x - 0.56) < 0.028 && uv.y > 0.48 && uv.y < 0.72) g = 1.0;
        // '4' centered at (0.78, 0.50)
        if (abs(uv.x - 0.83) < 0.032 && abs(uv.y - 0.50) < 0.26) g = 1.0;
        if (abs(uv.y - 0.55) < 0.052 && uv.x > 0.67 && uv.x < 0.88) g = 1.0;
        if (uv.y > 0.24 && uv.y < 0.58) {
            float diagX = mix(0.82, 0.69, clamp((uv.y - 0.24) / 0.34, 0.0, 1.0));
            if (abs(uv.x - diagX) < 0.032) g = 1.0;
        }
        vec3 bg = vec3(0.42, 0.22, 0.03);
        vec3 fg = vec3(1.18, 1.12, 0.92);
        col = mix(bg, fg, g);
    }
}
