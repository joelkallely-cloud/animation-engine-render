void deform(inout vec3 p, inout vec3 n) {}

// Distance from 2D point p to line segment a-b, plus longitudinal parameter s in [0,1].
vec2 segDist(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    float denom = max(dot(ab, ab), 1e-6);
    float s = clamp(dot(p - a, ab) / denom, 0.0, 1.0);
    return vec2(length(p - (a + ab * s)), s);
}

// Smooth value hash for organic terrazzo flecks and asphalt grain (no checkerboard!).
float hash2(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Continuous ground surface (k == 31, P.y < 0.18):
    // 1) Hero Market (x < 4.9): sunlit warm cream terrazzo with subtle stone speckles + animated dotted footpath
    // 2) Real Asphalt Street (4.9 <= x <= 7.8): dark warm asphalt + yellow center dashes + white crosswalk
    // 3) Rival QuickMart (x > 7.8): poured warm concrete sidewalk + short red sprint line
    if (k == 31 && P.y < 0.18) {
        float lightMix = 0.80 + 0.24 * sat(nl + 0.30);

        // Outdoor grassy verge beyond back windows (z < -6.5)
        if (P.z < -6.45) {
            float gn = hash2(floor(P.xz * 3.5));
            vec3 grass = mix(vec3(0.24, 0.46, 0.22), vec3(0.32, 0.56, 0.25), gn);
            col = grass * lightMix;
            return;
        }

        if (P.x >= 4.9 && P.x <= 7.8) {
            // Asphalt roadway with subtle aggregate grain
            float grain = hash2(floor(P.xz * 18.0));
            vec3 asphalt = mix(vec3(0.17, 0.18, 0.21), vec3(0.23, 0.24, 0.27), grain);
            // Yellow dashed center stripe along x = 6.35
            float cx = abs(P.x - 6.35);
            float dash = step(0.45, fract(P.z * 0.42));
            if (cx < 0.08 && dash > 0.5) asphalt = vec3(0.95, 0.76, 0.18);
            // Crisp white painted crosswalk stripes across z in [3.2, 5.2]
            if (P.z > 3.2 && P.z < 5.2) {
                float cw = step(0.46, fract(P.x * 1.65));
                if (P.x > 5.15 && P.x < 7.55 && cw > 0.5) {
                    asphalt = vec3(0.92, 0.91, 0.87);
                }
            }
            // Sidewalk curb borders at x = 4.9 and x = 7.8
            if (abs(P.x - 4.9) < 0.16 || abs(P.x - 7.8) < 0.16) {
                asphalt = vec3(0.76, 0.73, 0.68);
            }
            col = asphalt * lightMix;
        } else if (P.x > 7.8) {
            // Rival QuickMart: poured warm concrete apron with subtle expansion joints
            vec2 j = abs(fract(P.xz * 0.45) - 0.5) * 2.0;
            float joint = 1.0 - smoothstep(0.015, 0.04, min(j.x, j.y));
            float speckle = hash2(floor(P.xz * 10.0));
            vec3 conc = mix(vec3(0.68, 0.66, 0.62), vec3(0.74, 0.72, 0.67), speckle);
            conc = mix(conc, vec3(0.50, 0.48, 0.45), joint * 0.55);
            // Short red dotted sprint path from front door to front milk cooler
            vec2 dShort = segDist(P.xz, vec2(9.6, 4.6), vec2(9.6, 1.7));
            float lenShort = 2.9 * dShort.y;
            float dashS = smoothstep(0.42, 0.22, abs(fract(lenShort * 1.8 - tm * 1.4) - 0.5) * 2.0);
            float lineS = smoothstep(0.20, 0.06, dShort.x) * dashS;
            conc = mix(conc, vec3(1.18, 0.22, 0.16), lineS * 0.88);
            col = conc * lightMix;
        } else {
            // Hero Neighborhood Market: warm sunlit cream terrazzo floor with organic colored flecks!
            vec2 cell = floor(P.xz * 4.5);
            float h1 = hash2(cell);
            float h2 = hash2(cell + vec2(17.3, 9.1));
            vec3 base = vec3(0.89, 0.85, 0.76);
            vec3 fleckCol = mix(vec3(0.74, 0.66, 0.56), vec3(0.54, 0.64, 0.56), step(0.5, h2));
            if (h1 > 0.88) base = mix(base, vec3(0.78, 0.52, 0.36), 0.45);
            else if (h1 > 0.72) base = mix(base, fleckCol, 0.38);
            // Subtle warm stone grout grid
            vec2 j = abs(fract(P.xz * 0.50) - 0.5) * 2.0;
            float grout = 1.0 - smoothstep(0.01, 0.025, min(j.x, j.y));
            col = mix(base, vec3(0.74, 0.69, 0.60), grout * 0.35) * lightMix;

            // Welcome woven forest-green entry mat (-4.8, +4.6)
            vec2 dEnt = abs(P.xz - vec2(-4.8, 4.6));
            float entMat = (1.0 - smoothstep(0.78, 0.90, dEnt.x)) * (1.0 - smoothstep(0.42, 0.52, dEnt.y));
            col = mix(col, vec3(0.14, 0.42, 0.28) * lightMix, entMat * 0.92);

            // Meandering S-curve footpath from Entry (-4.8, 4.6) past 12 aisles to Back Milk Cooler (3.4, -4.9)
            vec2 W0 = vec2(-4.8, 4.6);
            vec2 W1 = vec2(-4.8, 3.6);
            vec2 W2 = vec2( 3.4, 3.6);
            vec2 W3 = vec2( 3.4, 0.2);
            vec2 W4 = vec2(-4.8, 0.2);
            vec2 W5 = vec2(-4.8,-3.2);
            vec2 W6 = vec2( 3.4,-3.2);
            vec2 W7 = vec2( 3.4,-4.9);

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
            float reveal = (tm < 12.0) ? (0.35 + 0.65 * clamp(tm / 8.0, 0.0, 1.0)) : 1.0;
            float pathMask = smoothstep(reveal + 0.04, reveal - 0.02, normArc);

            // Clean dark-teal runner band under the dots so bright dots POP on sunlit cream terrazzo!
            float runner = smoothstep(0.46, 0.34, bestD) * pathMask;
            col = mix(col, vec3(0.09, 0.25, 0.28), runner * 0.72);

            // Animated bright dotted circles along the footpath
            float dotSpacing = 0.90;
            float phase = (bestArc / dotSpacing) - tm * 2.2;
            float alongDot = (fract(phase) - 0.5) * dotSpacing;
            float dotDist = length(vec2(bestD, alongDot));
            float dotCore = smoothstep(0.24, 0.11, dotDist) * pathMask;
            vec3 dotCol = mix(vec3(0.24, 1.08, 0.96), vec3(1.48, 0.88, 0.16), smoothstep(0.2, 0.85, normArc));
            col = mix(col, dotCol, dotCore * 0.96);

            // Pulsing impulse halos at +$4 (-1.2, 3.6), +$6 (-0.6, 0.2), +$15 (0.2, -3.2)
            float p4  = exp(-sq((length(P.xz - vec2(-1.2,  3.6)) - (0.68 + 0.10 * sin(tm * 5.0))) * 6.5));
            float p6  = exp(-sq((length(P.xz - vec2(-0.6,  0.2)) - (0.68 + 0.10 * sin(tm * 5.0 + 1.5))) * 6.5));
            float p15 = exp(-sq((length(P.xz - vec2( 0.2, -3.2)) - (0.74 + 0.10 * sin(tm * 5.0 + 3.0))) * 6.0));
            col += vec3(1.45, 0.78, 0.10) * p4  * 0.52 * pathMask;
            col += vec3(1.38, 0.34, 0.52) * p6  * 0.52 * pathMask;
            col += vec3(0.14, 1.18, 0.48) * p15 * 0.58 * pathMask;

            // Cool icy-blue halo around Back-Wall Milk Cooler (3.4, -5.0)
            float rMilk = length(P.xz - vec2(3.4, -5.0));
            col += vec3(0.18, 0.86, 1.38) * exp(-sq(rMilk * 0.70)) * 0.50;
        }
    }

    // Warm Cream Plaster Interior Wall (k == 45) — replaces old dark OLED wall!
    if (k == 45) {
        float plaster = hash2(floor(P.xy * 12.0));
        vec3 creamW = mix(vec3(0.92, 0.87, 0.76), vec3(0.96, 0.92, 0.83), plaster);
        col = creamW * (0.78 + 0.24 * sat(nl + 0.25));
    }

    // Forest-Green & Cream Striped Market Awning (k == 90)
    if (k == 90) {
        float stripe = step(0.5, fract(P.x * 1.45));
        vec3 greenA = vec3(0.13, 0.40, 0.25);
        vec3 creamA = vec3(0.96, 0.92, 0.82);
        col = mix(greenA, creamA, stripe) * (0.80 + 0.22 * sat(nl + 0.28));
    }

    // Crimson & Cream Striped Rival Awning (k == 91)
    if (k == 91) {
        float stripe = step(0.5, fract(P.x * 1.45));
        vec3 redA = vec3(0.68, 0.16, 0.15);
        vec3 creamA = vec3(0.96, 0.91, 0.82);
        col = mix(redA, creamA, stripe) * (0.80 + 0.22 * sat(nl + 0.28));
    }

    // Honey Cedar Vertical Wood Wainscot / Planks (k == 92)
    if (k == 92) {
        float plank = fract(P.x * 2.2);
        float seam = 1.0 - smoothstep(0.02, 0.055, min(plank, 1.0 - plank));
        vec3 woodBase = mix(vec3(0.64, 0.42, 0.22), vec3(0.50, 0.31, 0.16), seam);
        col = woodBase * (0.78 + 0.25 * sat(nl + 0.25)) + 0.03 * grit;
    }

    // Printed Thermal Paper Receipt Scroll (k == 93) — warm ivory paper with crisp dark ink lines!
    if (k == 93) {
        vec3 paper = vec3(0.97, 0.95, 0.89);
        float row = fract(P.y * 2.8);
        float inkLine = (1.0 - smoothstep(0.12, 0.22, abs(row - 0.5))) * step(0.08, abs(P.x - 4.05));
        float edgeMask = step(0.04, fract((P.x - 3.35) / 1.4));
        col = mix(paper, vec3(0.20, 0.24, 0.22), inkLine * 0.65 * edgeMask) * (0.88 + 0.14 * sat(nl + 0.35));
    }

    // Glowing Emerald Green (+38% / $25 total band)
    if (k == 80) {
        col = vec3(0.12, 1.28, 0.52) * (0.88 + 0.18 * sat(nl + 0.4));
    }
    // Glowing Cool Dairy Cyan (milk cooler trim)
    if (k == 81) {
        col = vec3(0.18, 1.05, 1.42) * (0.88 + 0.18 * sat(nl + 0.4));
    }
    // Warm Crimson Red (rival warning / receipt stamp)
    if (k == 82) {
        col = vec3(1.42, 0.18, 0.16) * (0.88 + 0.22 * sat(nl + 0.4));
    }
    // Charcoal Slate trim
    if (k == 83) {
        col = vec3(0.20, 0.22, 0.25) * (0.80 + 0.22 * sat(nl + 0.3));
    }
    // Warm Amber-Gold (+$4 snacks / brass accents)
    if (k == 84) {
        col = vec3(1.48, 0.88, 0.16) * (0.88 + 0.20 * sat(nl + 0.4));
    }
    // Crisp Icy Milk White-Blue (milk cartons & cooler glass)
    if (k == 85) {
        col = vec3(0.84, 1.12, 1.36) * (0.90 + 0.14 * sat(nl + 0.5));
    }
    // Warm Golden Bakery shelf tone
    if (k == 86) {
        col = vec3(0.92, 0.58, 0.22) * (0.78 + 0.28 * sat(nl + 0.25));
    }
    // Coral-Pink Snack/Treats shelf tone
    if (k == 87) {
        col = vec3(0.92, 0.34, 0.46) * (0.80 + 0.26 * sat(nl + 0.25));
    }
    // Cool Mint-Teal Beverage shelf tone
    if (k == 88) {
        col = vec3(0.18, 0.72, 0.70) * (0.80 + 0.26 * sat(nl + 0.25));
    }
    // Crisp glowing "+$4" price tag face (k == 89): warm espresso-amber bg + cream SDF glyphs
    if (k == 89) {
        vec3 dP = P - vec3(-1.2, 1.85, 3.05);
        float cp = cos(0.45), sp = sin(0.45);
        float lx = dP.x;
        float ly = dP.y * cp - dP.z * sp;
        vec2 uv = vec2(lx / 1.44 + 0.5, 0.5 - ly / 0.64);
        float g = 0.0;
        if (abs(uv.x - 0.20) < 0.095 && abs(uv.y - 0.50) < 0.055) g = 1.0;
        if (abs(uv.x - 0.20) < 0.028 && abs(uv.y - 0.50) < 0.175) g = 1.0;
        if (abs(uv.x - 0.48) < 0.022 && abs(uv.y - 0.50) < 0.30) g = 1.0;
        if (abs(uv.y - 0.30) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.y - 0.50) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.y - 0.70) < 0.048 && abs(uv.x - 0.48) < 0.105) g = 1.0;
        if (abs(uv.x - 0.40) < 0.028 && uv.y > 0.28 && uv.y < 0.52) g = 1.0;
        if (abs(uv.x - 0.56) < 0.028 && uv.y > 0.48 && uv.y < 0.72) g = 1.0;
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
