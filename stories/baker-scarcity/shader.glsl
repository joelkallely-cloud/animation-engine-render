void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Slightly dim Hero Bakery when viewed through glass partition from Rival Bakery in Shot 2.
    if (tm > 16.0 && tm < 24.0 && P.x < 6.4) {
        if (k < 80) {
            col *= 0.58;
        }
    }

    // Continuous stage floor (k == 31, P.y < 0.18) preserving actor contact shadows.
    if (k == 31 && P.y < 0.18) {
        if (P.x < -6.5) {
            // Analogy Corner: dark warm stage floor + bright spotlight circle on Concert Stage (-13.6, -0.4).
            float plank = fract(P.x * 1.4);
            float seam = 1.0 - smoothstep(0.02, 0.05, min(plank, 1.0 - plank));
            col = mix(vec3(0.30, 0.21, 0.15), vec3(0.20, 0.13, 0.09), seam) * (0.72 + 0.28 * sat(nl + 0.25));
            float rSpot = length(P.xz - vec2(-13.5, -0.4));
            float spot = exp(-sq(rSpot * 0.68));
            col += vec3(0.85, 0.62, 0.25) * spot * 0.72;
        } else if (P.x > 6.5) {
            // Rival Discount Bakery: cool grey-slate checkerboard floor.
            float cx = floor(P.x * 1.15);
            float cz = floor(P.z * 1.15);
            float chk = mod(cx + cz, 2.0);
            vec3 c1 = vec3(0.86, 0.88, 0.92);
            vec3 c2 = vec3(0.26, 0.31, 0.40);
            col = mix(c2, c1, chk) * (0.74 + 0.28 * sat(nl + 0.2));
        } else {
            // Hero Artisan Bakery: warm cream & terracotta tiles + 8 AM morning queue sidewalk strip (z > 1.35).
            if (P.z > 1.35) {
                float lane = smoothstep(0.0, 0.18, P.z - 1.35);
                float chev = exp(-sq((fract((P.x - tm * 0.45) * 0.55) - 0.5) * 9.0));
                vec3 stone = vec3(0.24, 0.26, 0.32) * (0.78 + 0.24 * sat(nl + 0.25));
                float qGlow = smoothstep(42.0, 50.0, tm);
                col = mix(col, stone + vec3(0.14, 0.88, 1.15) * chev * 0.45 * qGlow, lane);
            } else {
                float cx = floor(P.x * 1.25);
                float cz = floor(P.z * 1.25);
                float chk = mod(cx + cz, 2.0);
                vec3 creamTile = vec3(0.96, 0.91, 0.80);
                vec3 terraTile = vec3(0.76, 0.44, 0.30);
                col = mix(terraTile, creamTile, chk) * (0.75 + 0.28 * sat(nl + 0.22));
            }
        }
    }

    // Giant Analytics Chart Board (k == 45): dark slate OLED chart grid with crossover glow.
    if (k == 45) {
        vec2 g = abs(fract(P.xy * 1.15) - 0.5) * 2.0;
        float grid = 1.0 - smoothstep(0.02, 0.06, min(g.x, g.y));
        vec3 bg = vec3(0.045, 0.075, 0.135);
        vec3 lineCol = vec3(0.14, 0.42, 0.68);
        if (tm > 44.0) {
            float crossBoost = smoothstep(44.0, 49.0, tm);
            lineCol = mix(lineCol, vec3(0.12, 0.95, 0.55), crossBoost * 0.65);
        }
        float zeroAxis = exp(-sq((P.y - 3.60) * 22.0));
        col = bg + lineCol * (0.28 * grid) + vec3(0.42, 0.55, 0.72) * zeroAxis * 0.45;
    }

    // Glowing Emerald Green (Profit line, Craft tag, Sold-Out craft badge).
    if (k == 80) {
        col = vec3(0.12, 1.42, 0.54) * (0.86 + 0.20 * sat(nl + 0.4));
    }
    // Glowing Electric Cyan (Crowd Queue Bar active segments).
    if (k == 81) {
        col = vec3(0.14, 1.18, 1.48) * (0.86 + 0.20 * sat(nl + 0.4));
    }
    // Blazing Crimson Red (Waste line, trash alarm, Rival rotting waste heap).
    if (k == 82) {
        col = vec3(1.62, 0.14, 0.12) * (0.86 + 0.24 * sat(nl + 0.4));
    }
    // Dim Dark Slate (unlit bar segments / empty shelf indicator).
    if (k == 83) {
        col = vec3(0.11, 0.14, 0.20) * (0.76 + 0.24 * sat(nl + 0.3));
    }
    // Warm Amber-Gold (highlight glow / 8 AM queue top / stage light).
    if (k == 84) {
        col = vec3(1.48, 0.84, 0.14) * (0.86 + 0.22 * sat(nl + 0.4));
    }
    // Fresh Golden-Brown Artisan Bread Loaf Crust.
    if (k == 85) {
        float score = exp(-sq((fract(P.x * 3.2 + P.z * 1.4) - 0.5) * 7.0));
        vec3 crust = mix(vec3(0.68, 0.34, 0.09), vec3(0.96, 0.62, 0.22), sat(nl * 0.5 + 0.6));
        col = mix(crust, vec3(1.06, 0.84, 0.48), score * 0.45) + 0.04 * grit;
    }
    // Stale / Rotting Discount Bread (turns sickly grey-olive-red in Beat 6).
    if (k == 86) {
        float rotFactor = smoothstep(32.0, 36.5, tm);
        vec3 cheap = vec3(0.56, 0.48, 0.36);
        vec3 rotten = vec3(0.32, 0.36, 0.20) + vec3(0.55, 0.06, 0.04) * (0.5 + 0.5 * sin(P.x * 7.0 + P.y * 9.0));
        col = mix(cheap, rotten, rotFactor) * (0.75 + 0.30 * sat(nl + 0.25));
    }
}
