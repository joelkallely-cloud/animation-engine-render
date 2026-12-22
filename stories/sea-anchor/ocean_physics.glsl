void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 P, vec3 n, float nl, float a, float grit) {
    // Nautical Blueprint Physics Cutaway Wall & Tank Floor (k == 41).
    if (k == 41) {
        vec3 base = vec3(0.045, 0.16, 0.42) * (0.70 + 0.30 * sat(nl + 0.4));
        vec2 g1 = abs(fract(P.xy * 0.5 - 0.5) - 0.5) * 2.0;
        vec2 g2 = abs(fract(P.xy * 2.0 - 0.5) - 0.5) * 2.0;
        float majorLine = 1.0 - smoothstep(0.015, 0.048, min(g1.x, g1.y));
        float minorLine = 1.0 - smoothstep(0.025, 0.075, min(g2.x, g2.y));
        // Horizontal datum waterline reference at y = 1.65 (mean sea level in cutaway).
        float waterline = exp(-sq((P.y - 1.65) * 16.0));
        col = base + vec3(0.22, 1.15, 1.85) * (0.28 * minorLine + 0.90 * majorLine + 1.25 * waterline);

        // Floor XZ grid as well for the tank platform.
        if (abs(n.y) > 0.7) {
            vec2 gf = abs(fract(P.xz * 0.5 - 0.5) - 0.5) * 2.0;
            float fline = 1.0 - smoothstep(0.02, 0.06, min(gf.x, gf.y));
            col = base + vec3(0.22, 1.15, 1.85) * 0.85 * fline;
        }
    }

    // Live 3D Sine-Wave Ocean & Side-Profile Cutaway Cross-Section (k == 49).
    if (k == 49) {
        float depthFade = sat((P.y + 1.2) / 3.4);
        vec3 deepSea = vec3(0.04, 0.18, 0.48);
        vec3 crestSea = vec3(0.16, 0.92, 1.48);
        col = mix(deepSea, crestSea, depthFade * 0.85);

        // Side-profile cutaway horizontal depth strata & vertical phase grid on the front slice.
        if (abs(n.z) > 0.5) {
            float strata = 1.0 - smoothstep(0.03, 0.10, abs(fract(P.y * 1.5) - 0.5));
            float phaseLine = 1.0 - smoothstep(0.02, 0.08, abs(fract(P.x * 0.5 - tm * 0.25) - 0.5));
            col += vec3(0.18, 0.95, 1.35) * (0.42 * strata + 0.30 * phaseLine);
        } else if (n.y > 0.35) {
            // Top wave surface foam streaks & sun glint.
            float foam = smoothstep(2.15, 2.75, P.y) * (0.65 + 0.35 * sin(P.x * 2.2 - tm * 3.0 + a * 5.0));
            col = mix(col, vec3(1.15, 1.35, 1.55), foam * 0.72);
        }
    }

    // Glowing Electric-Cyan Sine-Wave Crest Profile & Physics Axes (k == 55).
    if (k == 55) {
        col = vec3(0.45, 2.45, 3.20) * (0.85 + 0.20 * sat(nl + 0.5));
    }

    // Vivid Glowing Crimson RED Force Vectors (Plunging Slam / Bending Shear) (k == 32).
    if (k == 32) {
        float pulse = 0.88 + 0.18 * sin(tm * 12.0);
        col = vec3(4.20, 0.18, 0.22) * pulse * (0.85 + 0.25 * sat(nl + 0.5));
    }

    // Vivid Glowing Emerald GREEN Force Vectors (Buoyancy Lift / Sea-Anchor Equilibrium) (k == 56).
    if (k == 56) {
        float pulse = 0.90 + 0.15 * sin(tm * 8.0);
        col = vec3(0.24, 3.40, 0.95) * pulse * (0.85 + 0.25 * sat(nl + 0.5));
    }

    // High-visibility Orange Parachute Sea Anchor / Drogue Canopy (k == 59).
    if (k == 59) {
        float rib = 0.82 + 0.25 * step(0.5, fract((P.y + P.z) * 3.5));
        col = vec3(2.90, 1.05, 0.14) * rib * (0.78 + 0.30 * sat(nl + 0.4));
    }

    // Maritime Yellow/Black Hazard Trim (k == 58).
    if (k == 58) {
        float stripe = step(0.5, fract((P.x + P.z + P.y) * 2.4));
        vec3 hy = vec3(1.45, 1.05, 0.08);
        vec3 hb = vec3(0.12, 0.12, 0.18);
        col = mix(hb, hy, stripe) * (0.75 + 0.30 * sat(nl + 0.2));
    }

    // Hero Cargo Ship Hull & Superstructure (k == 70).
    if (k == 70) {
        float seam = 1.0 - smoothstep(0.03, 0.09, abs(fract(P.x * 1.1) - 0.5));
        vec3 steel = mix(vec3(0.24, 0.34, 0.48), vec3(0.62, 0.72, 0.85), sat(nl * 0.5 + 0.55));
        col = steel * (0.88 + 0.14 * seam);
    }

    // Rival Fast Vessel Sleek Racing Hull (k == 71).
    if (k == 71) {
        vec3 hull = mix(vec3(0.88, 0.18, 0.20), vec3(1.18, 0.42, 0.38), sat(nl * 0.5 + 0.5));
        float stripe = smoothstep(0.35, 0.55, abs(n.y));
        col = mix(hull, vec3(1.15, 1.18, 1.25), stripe * 0.45);
    }

    // In-World Physics Telemetry Monitors (k == 45).
    if (k == 45) {
        float u = fract(P.x * 0.35 + 0.5);
        float v = fract((P.y - 1.0) * 0.45);
        float wave = 0.5 + 0.28 * sin(u * 12.0 - tm * 4.5);
        float trace = exp(-sq((v - wave) * 14.0));
        vec3 traceCol = (P.x > 7.5) ? vec3(4.0, 0.25, 0.20) : vec3(0.25, 3.2, 1.05);
        col = vec3(0.05, 0.12, 0.24) + traceCol * trace;
    }
}
