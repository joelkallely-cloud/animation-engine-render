void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Factory concrete floor (k == 31, P.y < 0.22) with safety stripes around the generator pad.
    if (k == 31 && P.y < 0.22) {
        float gx = floor(P.x * 0.5);
        float gz = floor(P.z * 0.5);
        float seam = max(
            1.0 - smoothstep(0.015, 0.04, min(fract(P.x * 0.5), 1.0 - fract(P.x * 0.5))),
            1.0 - smoothstep(0.015, 0.04, min(fract(P.z * 0.5), 1.0 - fract(P.z * 0.5)))
        );
        // Slightly warmer concrete near generator, cooler slate under Rival Bay & Invoice Wall.
        vec3 base = vec3(0.21, 0.23, 0.26);
        if (P.x > 4.8) {
            base = vec3(0.16, 0.18, 0.23);
        } else if (P.x < -5.2) {
            base = vec3(0.19, 0.20, 0.24);
        }
        float mott = 0.03 * sin(gx * 2.1 + gz * 3.7) + 0.02 * grit;
        col = (base + mott) * (0.72 + 0.30 * sat(nl + 0.25));
        col = mix(col, base * 0.62, seam * 0.55);

        // Subtle warm industrial pool light directly on the generator floor zone.
        float rGen = length(P.xz - vec2(0.0, -0.2));
        float pool = exp(-sq(rGen * 0.26));
        float fixedGlow = smoothstep(43.2, 45.2, tm);
        vec3 lightTint = mix(vec3(0.45, 0.28, 0.12), vec3(0.55, 0.44, 0.20), fixedGlow);
        col += lightTint * pool * 0.48;

        // Yellow-and-charcoal safety perimeter strip around the generator bay.
        float dPad = max(abs(P.x) - 3.6, abs(P.z + 1.0) - 2.4);
        if (dPad > -0.18 && dPad < 0.06) {
            float stripe = step(0.5, fract((P.x + P.z) * 1.4));
            vec3 yel = vec3(0.92, 0.68, 0.12);
            vec3 blk = vec3(0.12, 0.13, 0.16);
            col = mix(blk, yel, stripe) * (0.76 + 0.26 * sat(nl + 0.2));
        }

        // Invoice Wall spotlight cone on floor (x = +8.0).
        float rInv = length(P.xz - vec2(8.0, 0.2));
        float invSpot = exp(-sq(rInv * 0.36));
        float invOn = smoothstep(48.0, 51.0, tm);
        col += vec3(0.75, 0.62, 0.28) * invSpot * (0.18 + 0.42 * invOn);
    }

    // Animated Buzzing Coil Schematic Screen (k == 45): oscilloscope grid + concentric hum rings.
    if (k == 45) {
        vec2 uv = vec2((P.x + 2.8) / 5.6, (P.y - 4.0) / 2.2);
        vec2 g = abs(fract(P.xy * 1.6) - 0.5) * 2.0;
        float grid = 1.0 - smoothstep(0.02, 0.07, min(g.x, g.y));
        vec3 bg = vec3(0.04, 0.08, 0.14);

        float fixedGlow = smoothstep(43.2, 45.2, tm);
        vec3 waveCol = mix(vec3(1.15, 0.32, 0.18), vec3(0.16, 1.38, 0.72), fixedGlow);
        vec3 ringCol = mix(vec3(1.25, 0.78, 0.18), vec3(0.28, 1.25, 1.45), fixedGlow);

        // Oscilloscope sine wave: centered on whichever schematic board (Rival Bay x=-8.5,y=3.95 or Generator x=0,y=5.10).
        float isRival = step(P.x, -4.0);
        float boardX = mix(0.0, -8.5, isRival);
        float boardY = mix(5.10, 3.95, isRival);
        float jitter = (1.0 - fixedGlow) * 0.18 * sin(P.x * 21.0 + tm * 29.0);
        float targetY = boardY + 0.44 * sin((P.x - boardX) * 3.1 - tm * 8.5) + jitter;
        float wave = exp(-sq((P.y - targetY) * 14.0));

        // Concentric animated buzzing hum rings emanating from fault point.
        float dFault = length(vec2(P.x - boardX, P.y - boardY));
        float rings = 0.5 + 0.5 * sin(dFault * 11.0 - tm * 12.0);
        float ringMask = smoothstep(0.84, 0.98, rings) * exp(-dFault * 0.38);

        col = bg
            + vec3(0.12, 0.38, 0.62) * grid * 0.34
            + waveCol * wave * 1.15
            + ringCol * ringMask * 0.85;
    }

    // Cast-iron steel generator casing (k == 80).
    if (k == 80) {
        float brush = 0.04 * sin(P.y * 18.0 + P.x * 6.0);
        col = vec3(0.20, 0.24, 0.30) * (0.72 + 0.38 * sat(nl + 0.22)) + brush;
    }

    // Crisp Glowing White Chalk X (k == 81).
    if (k == 81) {
        float pulse = 0.92 + 0.22 * sin(tm * 6.5);
        col = vec3(1.55, 1.62, 1.72) * pulse;
    }

    // Wound Copper Coils (k == 82) with subtle animated current shimmer.
    if (k == 82) {
        float wire = 0.5 + 0.5 * sin(P.x * 38.0);
        float fixedGlow = smoothstep(43.2, 45.2, tm);
        float shimmer = 0.14 * sin(P.y * 9.0 - tm * 10.0) * (0.4 + 0.6 * fixedGlow);
        vec3 cuDark = vec3(0.56, 0.24, 0.09);
        vec3 cuBright = vec3(0.98, 0.54, 0.22);
        col = mix(cuDark, cuBright, wire * 0.72 + 0.28) * (0.78 + 0.32 * sat(nl + 0.25));
        col += vec3(0.95, 0.55, 0.18) * max(shimmer, 0.0);
    }

    // Status Beacon / Fault Red (k == 83): pulses angry crimson when broken, green once fixed.
    if (k == 83) {
        float fixedGlow = smoothstep(43.2, 45.2, tm);
        float blink = 0.55 + 0.45 * sin(tm * 12.0);
        vec3 redCol = vec3(1.65, 0.12, 0.10) * (0.65 + 0.65 * blink);
        vec3 grnCol = vec3(0.14, 1.52, 0.58);
        col = mix(redCol, grnCol, fixedGlow);
    }

    // Glowing Gold / Invoice Trim / Payoff Highlight (k == 84).
    if (k == 84) {
        col = vec3(1.48, 1.02, 0.22) * (0.86 + 0.22 * sat(nl + 0.4));
    }

    // Dark Slate Invoice Backing (k == 85).
    if (k == 85) {
        float border = 0.03 * grit;
        col = vec3(0.08, 0.10, 0.14) * (0.82 + 0.22 * sat(nl + 0.25)) + border;
    }

    // Electric Cyan Glow (k == 86) for schematic accent lines / coil rings.
    if (k == 86) {
        float pulse = 0.85 + 0.20 * sin(tm * 8.0);
        col = vec3(0.18, 1.28, 1.62) * pulse;
    }

    // Industrial Brick Back Wall (k == 87).
    if (k == 87) {
        float row = floor(P.y * 2.2);
        float bx = fract((P.x + 0.5 * mod(row, 2.0)) * 0.85);
        float by = fract(P.y * 2.2);
        float mortar = max(1.0 - smoothstep(0.03, 0.08, min(bx, 1.0 - bx)),
                           1.0 - smoothstep(0.04, 0.10, min(by, 1.0 - by)));
        vec3 brick = vec3(0.28, 0.19, 0.16) * (0.90 + 0.16 * sin(row * 3.1 + floor(P.x * 0.85) * 5.7));
        vec3 mort = vec3(0.14, 0.13, 0.13);
        col = mix(brick, mort, mortar) * (0.72 + 0.30 * sat(nl + 0.22)) + 0.02 * grit;
    }
}
