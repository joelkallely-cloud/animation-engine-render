void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Dim the command room slightly when viewed through the bright noon boardroom glass in Shot 2.
    if (tm > 17.45 && tm < 29.25 && P.x < 6.45) {
        if (k < 80) {
            col *= 0.45;
        }
    }

    // Dark tech command floor (k == 41): crisp glowing cyan/blue circuit grid + red/green state tint.
    if (k == 41) {
        vec3 base = vec3(0.028, 0.068, 0.165) * (0.65 + 0.35 * sat(nl + 0.35));
        vec2 g1 = abs(fract(P.xz * 0.5 - 0.5) - 0.5) * 2.0;
        vec2 g2 = abs(fract(P.xz * 2.0 - 0.5) - 0.5) * 2.0;
        float distFade = 1.0 - smoothstep(10.0, 26.0, length(eye - P));
        float majorLine = 1.0 - smoothstep(0.015, 0.048, min(g1.x, g1.y));
        float minorLine = (1.0 - smoothstep(0.025, 0.07, min(g2.x, g2.y))) * distFade;
        vec3 gridCol = vec3(0.10, 0.55, 0.92);
        if (tm > 29.8 && tm < 44.5 && P.x > 1.2) {
            float greenOn = smoothstep(31.0, 34.0, tm);
            gridCol = mix(vec3(0.95, 0.22, 0.16), vec3(0.10, 0.95, 0.55), greenOn);
        }
        col = base + gridCol * (0.24 * minorLine + 0.85 * majorLine);

        // Split-screen floor seam along x = 0.
        float seam = exp(-sq(P.x * 16.0)) * smoothstep(5.0, 0.0, abs(P.z));
        col += vec3(0.75, 0.92, 1.15) * seam * 0.85;

        // Beat 1 alarm pulse rings around DELETE console at (0, 0.9).
        if (tm < 6.0) {
            float r0 = length(P.xz - vec2(0.0, 0.9));
            float wave = fract(r0 * 0.45 - tm * 1.15);
            float pulse = exp(-sq((wave - 0.5) * 8.0)) * smoothstep(6.0, 0.8, r0);
            col += vec3(1.55, 0.14, 0.12) * pulse * 0.85;
        }
    }

    // Boardroom checkered marble floor (x > 6.5) & Analogy doorway floor (x < -6.5) keeping k == 31 contact shadows.
    if (k == 31 && P.y < 0.18) {
        if (P.x > 6.5) {
            float cx = floor(P.x * 1.15);
            float cz = floor(P.z * 1.15);
            float chk = mod(cx + cz, 2.0);
            vec3 lightTile = vec3(0.92, 0.90, 0.84);
            vec3 darkTile = vec3(0.14, 0.18, 0.28);
            col = mix(darkTile, lightTile, chk) * (0.72 + 0.32 * sat(nl + 0.2));
        } else if (P.x < -6.5) {
            if (P.x > -10.35 && P.x < -8.35) {
                // Clean express lane with subtle emerald/cyan forward chevrons.
                float chev = exp(-sq((fract((P.z - abs(P.x + 9.35) * 0.9) * 0.8) - 0.5) * 10.0));
                col = vec3(0.12, 0.26, 0.28) * (0.75 + 0.25 * sat(nl + 0.3)) + vec3(0.15, 0.95, 0.65) * chev * 0.55;
            } else {
                // Warm wood/tile doorway jam zone.
                float plank = fract(P.z * 1.6);
                float line = 1.0 - smoothstep(0.02, 0.06, min(plank, 1.0 - plank));
                col = mix(vec3(0.64, 0.45, 0.30), vec3(0.42, 0.28, 0.18), line) * (0.75 + 0.28 * sat(nl + 0.2));
            }
        }
    }

    // Split-Screen Backdrop Panel & Telemetry Screen (k == 45).
    if (k == 45) {
        if (P.x > 6.5) {
            // Boardroom monitor: flashy cluster bar chart.
            float u = fract(P.x * 0.45);
            float v = fract(P.y * 0.75);
            float bar = step(0.15, u) * step(u, 0.85) * step(0.1, v) * step(v, 0.55 + 0.35 * sin(P.x * 3.0 + tm * 2.5));
            col = vec3(0.06, 0.12, 0.24) + vec3(0.18, 0.78, 1.15) * bar * 0.75;
        } else {
            // Split-Screen Command Wall: Left (P.x < 0) = messy red spaghetti backdrop; Right (P.x > 0) = clean calm teal.
            float isRight = smoothstep(-0.04, 0.04, P.x);
            float scan = 0.5 + 0.5 * sin(P.y * 14.0 - tm * 4.0);
            vec3 leftCol = vec3(0.16, 0.04, 0.06) + vec3(0.65, 0.08, 0.08) * 0.22 * scan;
            if (tm > 37.0 && tm < 44.5) {
                float alarm = 0.5 + 0.5 * sin(tm * 14.0);
                leftCol += vec3(0.75, 0.06, 0.06) * alarm * 0.45;
            }
            vec3 rightCol = vec3(0.03, 0.14, 0.18) + vec3(0.08, 0.55, 0.48) * 0.18 * scan;
            // Single clean glowing horizontal line across the right split-screen!
            float cleanLine = exp(-sq((P.y - 3.65) * 18.0)) * isRight;
            col = mix(leftCol, rightCol, isRight) + vec3(0.18, 1.25, 0.82) * cleanLine;
            // Glowing vertical divider line at x = 0.
            float divLine = exp(-sq(P.x * 22.0));
            col += vec3(1.1, 1.15, 1.25) * divLine;
        }
    }

    // Custom self-lit indicator materials (k == 80..83) for crisp cost meters, clean line, deadlocks & sparks!
    if (k == 80) {
        // Glowing Emerald Green (dropped server cost / clean cron job).
        col = vec3(0.12, 1.38, 0.56) * (0.85 + 0.20 * sat(nl + 0.4));
    }
    if (k == 81) {
        // Glowing Electric Cyan (single clean line / flat file checklist).
        col = vec3(0.14, 1.18, 1.48) * (0.85 + 0.20 * sat(nl + 0.4));
    }
    if (k == 82) {
        // Blazing Crimson Red (deadlocks / max cost meter / -40,000 delete).
        col = vec3(1.65, 0.12, 0.10) * (0.85 + 0.25 * sat(nl + 0.4));
    }
    if (k == 83) {
        // Dim Dark Slate (unlit meter LED bars).
        col = vec3(0.09, 0.12, 0.18) * (0.75 + 0.25 * sat(nl + 0.3));
    }
    if (k == 84) {
        // Amber-Orange (mid-drop cost meter / retry traffic).
        col = vec3(1.52, 0.72, 0.08) * (0.85 + 0.20 * sat(nl + 0.4));
    }
}
