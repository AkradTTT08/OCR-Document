<script>
  import { onMount, onDestroy } from "svelte";

  /**
   * "hero"      -> Photorealistic Dark Studio Faceted Quartz Crystal Stage (Login)
   * "workspace" -> Restrained ambient 3D quartz crystal behind frosted workspace panels
   */
  export let mode = "workspace";

  let canvasEl;
  let cleanupScene = null;

  onMount(() => {
    let disposed = false;

    async function initStudioCrystal() {
      if (!canvasEl || disposed) return;

      const [
        THREE,
        { EffectComposer },
        { RenderPass },
        { UnrealBloomPass },
        { OutputPass }
      ] = await Promise.all([
        import("three"),
        import("three/addons/postprocessing/EffectComposer.js"),
        import("three/addons/postprocessing/RenderPass.js"),
        import("three/addons/postprocessing/UnrealBloomPass.js"),
        import("three/addons/postprocessing/OutputPass.js")
      ]);

      if (disposed || !canvasEl) return;

      const isHero = mode === "hero";
      const bgHex = 0x030409;
      const floorY = -1.42;

      let width = canvasEl.clientWidth || window.innerWidth;
      let height = canvasEl.clientHeight || window.innerHeight;
      let dpr = Math.min(window.devicePixelRatio || 1, 2);

      const renderer = new THREE.WebGLRenderer({
        canvas: canvasEl,
        antialias: true,
        powerPreference: "high-performance",
        alpha: false
      });
      renderer.setPixelRatio(dpr);
      renderer.setSize(width, height, false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = isHero ? 1.12 : 0.72;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(bgHex);
      scene.fog = new THREE.FogExp2(bgHex, 0.058);

      const camera = new THREE.PerspectiveCamera(34, width / Math.max(1, height), 0.1, 120);
      const baseCamPos = new THREE.Vector3(isHero ? 0.0 : -0.35, 0.28, 6.85);
      const lookTarget = new THREE.Vector3(isHero ? 0.06 : 0.45, -0.30, 0);
      camera.position.copy(baseCamPos);
      camera.lookAt(lookTarget);

      // -----------------------------------------------------------------------
      // 1. HIGH-CONTRAST STUDIO LIGHT-STRIP PMREM ENVIRONMENT
      //    Pitch-black virtual studio with 4 ultra-bright thin light strips so
      //    every flat-shaded crystal facet catches razor-sharp white/icy gem flashes.
      // -----------------------------------------------------------------------
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x010205);

      const lightStrips = [
        // Blazing vertical key strip (front-left) -> sharp diamond specular bars across vertical facets
        { size: [0.55, 11.0], pos: [-5.8, 1.8, 4.6], rot: [0, 0.92, 0.12], color: 0xffffff, intensity: 9.5 },
        // Crisp overhead diagonal crown strip -> ignites the 6 slanted pyramid termination facets
        { size: [9.5, 0.48], pos: [0.8, 6.2, 2.2], rot: [1.18, -0.18, 0.24], color: 0xf8fafc, intensity: 8.5 },
        // Electric cyan-white rim strip (right-side) -> crisp chromatic bevel flash on right facets
        { size: [0.48, 9.5], pos: [6.4, 1.4, 1.6], rot: [0, -1.32, -0.08], color: 0xbae6fd, intensity: 7.2 },
        // Deep violet-white back-rim strip -> separates silhouette & creates internal dispersion highlights
        { size: [8.0, 0.55], pos: [-0.8, 2.8, -6.4], rot: [-0.32, 0.15, -0.14], color: 0xd8b4fe, intensity: 7.5 },
        // Subtle low sapphire fill strip -> illuminates lower tapered gem facets
        { size: [6.5, 0.40], pos: [3.2, -3.6, 3.8], rot: [-0.82, -0.45, 0], color: 0x818cf8, intensity: 3.2 },
        // Large dim soft boxes -> smooth tonal gradients inside each facet (real gems are never flat-filled)
        { size: [7.0, 7.0], pos: [-4.6, 2.6, 5.4], rot: [0, 0.7, 0], color: 0xa5b4fc, intensity: 2.2 },
        { size: [6.0, 6.0], pos: [5.2, -0.6, -4.8], rot: [0, -2.4, 0], color: 0x8b5cf6, intensity: 1.8 },
        { size: [5.0, 3.0], pos: [0.0, -5.5, 0.5], rot: [Math.PI / 2, 0, 0], color: 0x0ea5e9, intensity: 0.7 }
      ];

      for (const s of lightStrips) {
        const g = new THREE.PlaneGeometry(s.size[0], s.size[1]);
        const m = new THREE.MeshBasicMaterial({
          color: new THREE.Color(s.color).multiplyScalar(s.intensity),
          side: THREE.DoubleSide
        });
        const strip = new THREE.Mesh(g, m);
        strip.position.set(...s.pos);
        strip.rotation.set(...s.rot);
        envScene.add(strip);
      }

      const pmrem = new THREE.PMREMGenerator(renderer);
      pmrem.compileEquirectangularShader();
      // Low sigma (0.012) preserves razor-crisp studio strip reflections on 0.01 roughness facets
      const envRT = pmrem.fromScene(envScene, 0.012);
      scene.environment = envRT.texture;
      scene.environmentIntensity = isHero ? 1.15 : 0.65;

      envScene.traverse((obj) => {
        if (obj.geometry) obj.geometry.dispose();
        if (obj.material) obj.material.dispose();
      });
      pmrem.dispose();

      // -----------------------------------------------------------------------
      // 2. DEEP OBSIDIAN FULL-SCREEN STUDIO DOME + CONTRASTING GRIDDED TABLETOP
      //    Ultra-dark studio backdrop makes the sapphire quartz crystal POP,
      //    while a sleek smoked slate-violet perspective tabletop creates crisp
      //    spatial separation between the floor plane and the dark studio behind.
      // -----------------------------------------------------------------------
      const studioDomeGeo = new THREE.SphereGeometry(55, 48, 32);
      const studioDomeMat = new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        uniforms: {
          uHero: { value: isHero ? 1.0 : 0.45 },
          uBgColor: { value: new THREE.Color(bgHex) }
        },
        vertexShader: `
          varying vec3 vWorldPos;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          varying vec3 vWorldPos;
          uniform float uHero;
          uniform vec3 uBgColor;

          float gridLine(vec2 coord, float widthPx) {
            vec2 g = abs(fract(coord - 0.5) - 0.5) / max(fwidth(coord), vec2(0.0001));
            float line = min(g.x, g.y);
            return 1.0 - min(line / widthPx, 1.0);
          }

          void main() {
            vec3 dir = normalize(vWorldPos);
            vec2 viewXY = dir.xy / max(0.45, -dir.z + 0.55);

            // Crisp architectural backdrop grid across the ENTIRE upper dark obsidian studio wall
            vec2 wallCoord = viewXY * 11.5;
            float fineGrid = gridLine(wallCoord, 1.15);
            float majorGrid = gridLine(wallCoord * 0.25, 1.45);

            // Delicate pinpoint node markers at major grid intersections
            vec2 majorCell = abs(fract(wallCoord * 0.25 - 0.5) - 0.5) * 4.0;
            float nodeDot = exp(-dot(majorCell, majorCell) * 240.0);

            float radial = length(viewXY * vec2(0.62, 0.85));
            // Stays clearly visible edge-to-edge while gently focusing toward the crystal stage
            float wallGridMask = (0.38 + 0.62 * exp(-radial * radial * 0.45)) * smoothstep(-0.08, 0.12, dir.y);

            // Deep obsidian backdrop behind the gem so the crystal & crisp grid POP!
            vec2 crystalDir = viewXY - vec2(0.02, -0.05);
            float crystalAura = exp(-dot(crystalDir * vec2(1.9, 1.65), crystalDir * vec2(1.9, 1.65)) * 4.0);
            float refractionBand = exp(-pow((crystalDir.y + 0.02) * 5.8, 2.0)) * exp(-pow((crystalDir.x - 0.05) * 3.2, 2.0));

            vec3 auraCol = mix(vec3(0.004, 0.012, 0.044), vec3(0.015, 0.008, 0.048), smoothstep(-0.4, 0.5, viewXY.x));
            vec3 bandCol = mix(vec3(0.006, 0.12, 0.24), vec3(0.075, 0.020, 0.24), smoothstep(-0.22, 0.22, -crystalDir.y));

            // Calibrated linear-space grid luminance (cleanly visible on dark #030409 without washing out text)
            vec3 fineCol = mix(vec3(0.020, 0.036, 0.082), vec3(0.035, 0.085, 0.165), crystalAura);
            vec3 majorCol = mix(vec3(0.048, 0.078, 0.175), vec3(0.085, 0.185, 0.340), crystalAura);
            vec3 dotCol = mix(vec3(0.11, 0.18, 0.38), vec3(0.18, 0.48, 0.72), crystalAura);

            vec3 gridContrib = (fineCol * fineGrid + majorCol * majorGrid + dotCol * nodeDot * 0.85) * wallGridMask * uHero;

            vec3 col = uBgColor
              + (auraCol * crystalAura * 0.42 + bandCol * refractionBand * 0.34) * uHero
              + gridContrib;

            gl_FragColor = vec4(col, 1.0);
          }
        `
      });
      const studioDome = new THREE.Mesh(studioDomeGeo, studioDomeMat);
      studioDome.renderOrder = -10;
      scene.add(studioDome);

      // Contrasting Smoked Slate-Violet Studio Tabletop with Crisp Perspective Grid
      // Creates clean spatial separation against the pitch-obsidian upper studio wall
      const floorGeo = new THREE.PlaneGeometry(240, 240);
      const floorMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        fog: false,
        uniforms: {
          uHero: { value: isHero ? 1.0 : 0.45 },
          uCrystalX: { value: isHero ? 0.14 : 1.24 }
        },
        vertexShader: `
          varying vec3 vWorldPos;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          varying vec3 vWorldPos;
          uniform float uHero;
          uniform float uCrystalX;

          float gridLine(vec2 coord, float widthPx) {
            vec2 g = abs(fract(coord - 0.5) - 0.5) / max(fwidth(coord), vec2(0.0001));
            float line = min(g.x, g.y);
            return 1.0 - min(line / widthPx, 1.0);
          }

          void main() {
            vec2 xz = vWorldPos.xz;
            // Crisp architectural floor tile grid (0.75-unit minor + 3.0-unit major)
            float minorGrid = gridLine(xz / 0.75, 1.05);
            float majorGrid = gridLine(xz / 3.0, 1.32);

            // Luminous node crosshairs at major intersections
            vec2 majorCell = abs(fract(xz / 3.0 - 0.5) - 0.5) * 3.0;
            float crossDot = exp(-dot(majorCell, majorCell) * 260.0);

            // Smooth atmospheric horizon blend (clean separation between tabletop & dark upper wall, never jagged!)
            float distFromStage = length((xz - vec2(uCrystalX, 0.6)) * vec2(0.55, 0.92));
            float surfaceMask = exp(-distFromStage * distFromStage * 0.011) * smoothstep(-19.0, -3.2, xz.y);
            float gridMask = exp(-distFromStage * distFromStage * 0.015) * smoothstep(-16.0, -2.6, xz.y);

            // Distinct smoked indigo-violet studio tabletop surface (lighter & richer than pitch-obsidian wall above!)
            vec2 rel = xz - vec2(uCrystalX, 0.22);
            float underCrystal = exp(-dot(rel, rel) * 0.36);
            float specSweep = smoothstep(-0.3, 0.8, rel.x)
              * exp(-rel.x * 0.28)
              * exp(-pow((rel.y - 0.08 + rel.x * 0.06) * 0.92, 2.0));

            // Subtle luminous horizon rim glow right along the far table plane for architectural depth
            float horizonRim = exp(-pow((xz.y + 7.2) * 0.28, 2.0)) * exp(-pow((xz.x - uCrystalX) * 0.14, 2.0));

            vec3 tableBase = vec3(0.014, 0.016, 0.044);
            vec3 crystalPool = vec3(0.018, 0.042, 0.115) * underCrystal;
            vec3 specTint = mix(vec3(0.28, 0.065, 0.48), vec3(0.03, 0.38, 0.54), smoothstep(-0.9, 0.9, -rel.y));
            vec3 tableSurface = (tableBase + crystalPool + specTint * specSweep * 0.18 + vec3(0.022, 0.032, 0.085) * horizonRim) * uHero;

            // Crisp bright silver-indigo perspective grid lines + caustic color catch
            vec3 baseGridCol = vec3(0.09, 0.135, 0.30);
            vec3 crystalLineTint = vec3(0.10, 0.44, 0.80);
            vec3 lineCol = baseGridCol + crystalLineTint * underCrystal * 0.95 + specTint * specSweep * 1.25;
            float gridStrength = (minorGrid * 0.18 + majorGrid * 0.36 + crossDot * 0.58) * gridMask * uHero;

            vec3 col = tableSurface + lineCol * gridStrength;
            float alpha = clamp(surfaceMask * 0.88 + gridStrength, 0.0, 1.0);
            gl_FragColor = vec4(col, alpha);
          }
        `
      });
      const floorMesh = new THREE.Mesh(floorGeo, floorMat);
      floorMesh.rotation.x = -Math.PI / 2;
      floorMesh.position.y = floorY;
      floorMesh.renderOrder = 0;
      scene.add(floorMesh);

      // -----------------------------------------------------------------------
      // 3. PROCEDURAL FACETED HEXAGONAL QUARTZ CRYSTAL GEOMETRY
      //    True crystallographic 6-sided quartz pillar with natural alternating
      //    r/z asymmetric termination facets, tapered faceted root, and non-indexed
      //    flat-shaded normals so every facet catches light independently like a gem!
      // -----------------------------------------------------------------------
      function createFacetedQuartzGeometry() {
        const sides = 6;
        // Natural slight quartz hexagonal asymmetry (coplanar vertical shaft walls!)
        const radii = [0.46, 0.41, 0.48, 0.42, 0.47, 0.43];
        const angleJitter = [0.0, 0.055, -0.04, 0.045, -0.05, 0.03];
        // Alternating r/z natural quartz shoulder heights (gives asymmetric jewel crown facets!)
        const upperY = [0.48, 0.34, 0.46, 0.36, 0.50, 0.35];
        const lowerY = [-0.46, -0.52, -0.44, -0.50, -0.45, -0.51];
        // Slight upper crown facet chamfer ring for extra gem-cut sparkle
        const crownRScale = [0.52, 0.56, 0.50, 0.55, 0.51, 0.54];
        const crownY = [0.78, 0.71, 0.77, 0.72, 0.79, 0.71];

        const topApex = [0.015, 1.05, -0.01];
        const botApex = [-0.01, -0.88, 0.01];

        const upperRing = [];
        const lowerRing = [];
        const crownRing = [];

        for (let i = 0; i < sides; i++) {
          const theta = (i / sides) * Math.PI * 2 + angleJitter[i];
          const x = Math.cos(theta) * radii[i];
          const z = Math.sin(theta) * radii[i];
          upperRing.push([x, upperY[i], z]);
          lowerRing.push([x * 0.94, lowerY[i], z * 0.94]);
          crownRing.push([x * crownRScale[i], crownY[i], z * crownRScale[i]]);
        }

        const positions = [];
        const pushTri = (a, b, c) => {
          positions.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
        };

        for (let i = 0; i < sides; i++) {
          const j = (i + 1) % sides;
          const u0 = upperRing[i];
          const u1 = upperRing[j];
          const l0 = lowerRing[i];
          const l1 = lowerRing[j];
          const c0 = crownRing[i];
          const c1 = crownRing[j];

          // 1. Main hexagonal quartz shaft walls (outward CCW winding)
          pushTri(l0, l1, u1);
          pushTri(l0, u1, u0);

          // 2. Cut bevel shoulder facets between shaft & pointed crown
          pushTri(u0, u1, c1);
          pushTri(u0, c1, c0);

          // 3. Sharp pointed hexagonal quartz apex facets
          pushTri(c0, c1, topApex);

          // 4. Faceted tapered lower crystal termination
          pushTri(l1, l0, botApex);
        }

        let geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
        // Guarantee non-indexed flat-shaded faceted normals so every cut edge stays razor sharp!
        geo = geo.toNonIndexed();
        geo.computeVertexNormals();
        geo.center();
        geo.computeBoundingBox();
        return geo;
      }

      const crystalGeo = createFacetedQuartzGeometry();

      // Static studio stage group (holds beams, shadow, caustic) + nested slow-rotating crystal pivot
      const stageGroup = new THREE.Group();
      stageGroup.position.set(isHero ? 0.14 : 1.24, 0, 0.22);
      scene.add(stageGroup);

      const minBboxY = crystalGeo.boundingBox ? crystalGeo.boundingBox.min.y : -0.96;
      const crystalCenterY = floorY - minBboxY + 0.10; // floats delicately ~10cm above obsidian reflection

      // Slight architectural tilt so the crystal pillar looks sculptural while rotating smoothly on its own axis
      const crystalTiltGroup = new THREE.Group();
      crystalTiltGroup.position.set(0, crystalCenterY, 0);
      crystalTiltGroup.rotation.set(0.11, 0, -0.14);
      stageGroup.add(crystalTiltGroup);

      const crystalSpinGroup = new THREE.Group();
      const baseSpinY = 0.42;
      crystalSpinGroup.rotation.y = baseSpinY;
      crystalTiltGroup.add(crystalSpinGroup);

      // 3A. Grounded Contact Shadow directly beneath the crystal on the obsidian studio tabletop
      const shadowGeo = new THREE.PlaneGeometry(2.0, 2.0);
      const shadowMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        uniforms: {},
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          void main() {
            vec2 p = (vUv - 0.5) * 2.0;
            float d = length(p);
            float a = exp(-d * d * 3.8) * 0.72;
            gl_FragColor = vec4(0.01, 0.012, 0.025, a);
          }
        `
      });
      const shadowMesh = new THREE.Mesh(shadowGeo, shadowMat);
      shadowMesh.rotation.x = -Math.PI / 2;
      shadowMesh.position.set(0.0, floorY + 0.002, 0.0);
      stageGroup.add(shadowMesh);

      // 3B. OUTER CRYSTAL SHELL — physically based quartz-like glass.
      //     DoubleSide lets three.js render the back facets into the transmission
      //     buffer, so you see real refracted inner facets instead of a flat fill.
      const outerCrystalMat = new THREE.MeshPhysicalMaterial({
        color: new THREE.Color("#f5f3ff"),
        transmission: 1.0,
        ior: 1.58,
        thickness: 0.9,
        roughness: 0.025,
        metalness: 0.0,
        clearcoat: 0.6,
        clearcoatRoughness: 0.02,
        dispersion: 0.8,
        iridescence: 0.22,
        iridescenceIOR: 1.35,
        iridescenceThicknessRange: [180, 520],
        attenuationColor: new THREE.Color("#ddd6fe"),
        attenuationDistance: 5.0,
        specularIntensity: 1.0,
        specularColor: new THREE.Color("#ffffff"),
        envMapIntensity: isHero ? 3.2 : 1.5,
        side: THREE.DoubleSide,
        flatShading: true
      });
      const outerCrystalMesh = new THREE.Mesh(crystalGeo, outerCrystalMat);
      outerCrystalMesh.renderOrder = 2;
      crystalSpinGroup.add(outerCrystalMesh);

      // 3C. INTERNAL FACET REFLECTIONS — mirror-like back faces seen through the
      //     front, giving the bright/dark checker of light a real cut stone shows.
      const innerCoreMat = new THREE.MeshPhysicalMaterial({
        color: new THREE.Color("#c7d2fe"),
        metalness: 0.92,
        roughness: 0.05,
        transparent: true,
        opacity: isHero ? 0.42 : 0.2,
        envMapIntensity: isHero ? 2.6 : 1.3,
        side: THREE.BackSide,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        depthTest: false,
        flatShading: true
      });
      const innerCoreMesh = new THREE.Mesh(crystalGeo, innerCoreMat);
      innerCoreMesh.scale.setScalar(0.985);
      innerCoreMesh.renderOrder = 3;
      crystalSpinGroup.add(innerCoreMesh);

      // 3C-2. FACET GLINT SHELL — per-facet brightness variation, Fresnel rim,
      //     thin-film rainbow at grazing angles and a slowly travelling specular
      //     glint. Replaces the old wireframe look with light living on the faces.
      const facetGlintMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uTime: { value: 0 },
          uStrength: { value: isHero ? 1.0 : 0.45 }
        },
        vertexShader: `
          varying vec3 vViewPos;
          varying vec3 vObjPos;
          void main() {
            vObjPos = position;
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            vViewPos = mv.xyz;
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vViewPos;
          varying vec3 vObjPos;
          uniform float uTime;
          uniform float uStrength;
          void main() {
            vec3 n = normalize(cross(dFdx(vViewPos), dFdy(vViewPos)));
            vec3 v = normalize(-vViewPos);
            if (dot(n, v) < 0.0) n = -n;
            float ndv = clamp(dot(n, v), 0.0, 1.0);
            float fres = pow(1.0 - ndv, 3.0);

            // Stable per-facet random value (object-space flat normal) -> each cut face differs
            vec3 on = normalize(cross(dFdx(vObjPos), dFdy(vObjPos)));
            float h = fract(sin(dot(floor(on * 6.0 + 0.5), vec3(12.9898, 78.233, 45.164))) * 43758.5453);

            // Slowly travelling key glint
            vec3 L = normalize(vec3(sin(uTime * 0.33) * 0.7 - 0.35, 0.62, 0.72));
            float spec = pow(max(dot(n, normalize(L + v)), 0.0), 110.0);

            // Thin-film / dispersion rainbow only at grazing angles
            vec3 rainbow = 0.5 + 0.5 * cos(6.28318 * (fres * 1.3 + h * 0.7 + vec3(0.0, 0.33, 0.67)));

            vec3 col = rainbow * fres * 0.6
                     + vec3(1.0, 0.98, 1.0) * spec * 1.8
                     + vec3(0.55, 0.62, 1.0) * h * h * 0.07;
            gl_FragColor = vec4(col * uStrength, 1.0);
          }
        `
      });
      const facetGlintMesh = new THREE.Mesh(crystalGeo, facetGlintMat);
      facetGlintMesh.scale.setScalar(1.003);
      facetGlintMesh.renderOrder = 6;
      crystalSpinGroup.add(facetGlintMesh);

      // 3D. INTERNAL QUARTZ CLEAVAGE FRACTURES / CRYSTAL VEILS (Subtle micro-planes inside core!)
      //     Catches soft violet/cyan internal specular glints as the crystal turns slowly
      const fractureGroup = new THREE.Group();
      const fractureConfigs = [
        { size: [0.46, 0.72], pos: [0.02, 0.10, 0.0], rot: [0.35, 0.55, 0.42], cA: [0.22, 0.82, 1.0], cB: [0.58, 0.28, 0.98] },
        { size: [0.38, 0.62], pos: [-0.04, -0.14, 0.02], rot: [-0.48, -0.72, -0.28], cA: [0.56, 0.34, 1.0], cB: [0.10, 0.90, 0.92] },
        { size: [0.32, 0.48], pos: [0.03, 0.32, -0.02], rot: [0.62, 1.15, -0.35], cA: [0.92, 0.96, 1.0], cB: [0.38, 0.62, 1.0] }
      ];
      for (const fc of fractureConfigs) {
        const fGeo = new THREE.PlaneGeometry(fc.size[0], fc.size[1]);
        const fMat = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          depthTest: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          uniforms: {
            uColA: { value: new THREE.Vector3(...fc.cA) },
            uColB: { value: new THREE.Vector3(...fc.cB) },
            uIntensity: { value: isHero ? 0.10 : 0.05 }
          },
          vertexShader: `
            varying vec2 vUv;
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            void main() {
              vUv = uv;
              vec4 mv = modelViewMatrix * vec4(position, 1.0);
              vNormalView = normalize(normalMatrix * normal);
              vViewDir = normalize(-mv.xyz);
              gl_Position = projectionMatrix * mv;
            }
          `,
          fragmentShader: `
            varying vec2 vUv;
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            uniform vec3 uColA;
            uniform vec3 uColB;
            uniform float uIntensity;
            void main() {
              vec2 p = (vUv - 0.5) * 2.0;
              // Irregular crystalline fracture diamond mask
              float mask = smoothstep(1.0, 0.15, length(p * vec2(1.15, 0.95)));
              float glint = pow(1.0 - abs(dot(normalize(vNormalView), normalize(vViewDir))), 1.4);
              // Subtle diagonal cleavage striation line
              float vein = exp(-pow((p.x * 0.7 + p.y * 0.5) * 6.0, 2.0)) * 0.65;
              vec3 col = mix(uColA, uColB, vUv.y);
              float a = mask * (0.35 + 0.85 * glint + vein) * uIntensity;
              gl_FragColor = vec4(col * a, a);
            }
          `
        });
        const fMesh = new THREE.Mesh(fGeo, fMat);
        fMesh.position.set(...fc.pos);
        fMesh.rotation.set(...fc.rot);
        fMesh.renderOrder = 5;
        fractureGroup.add(fMesh);
      }
      crystalSpinGroup.add(fractureGroup);

      // 3E. Faint edge catch-light (real crystal edges only glint, they are not outlined)
      const edgesGeo = new THREE.EdgesGeometry(crystalGeo, 15);
      const edgesMat = new THREE.LineBasicMaterial({
        color: 0xdbeafe,
        transparent: true,
        opacity: isHero ? 0.12 : 0.06,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const edgesMesh = new THREE.LineSegments(edgesGeo, edgesMat);
      edgesMesh.scale.setScalar(1.002);
      edgesMesh.renderOrder = 7;
      crystalSpinGroup.add(edgesMesh);

      // Tight-radius Studio Rim PointLights (ignite crystal facet sparkles without illuminating the dark floor)
      const keySpot = new THREE.PointLight(0xffffff, isHero ? 3.2 : 1.4, 3.6, 2.2);
      keySpot.position.set(stageGroup.position.x - 1.05, crystalCenterY + 0.85, 1.35);
      scene.add(keySpot);

      const cyanRim = new THREE.PointLight(0x38bdf8, isHero ? 2.6 : 1.1, 3.5, 2.2);
      cyanRim.position.set(stageGroup.position.x + 0.95, crystalCenterY + 0.45, 1.05);
      scene.add(cyanRim);

      const violetRim = new THREE.PointLight(0x8b5cf6, isHero ? 3.2 : 1.4, 3.8, 2.2);
      violetRim.position.set(stageGroup.position.x + 0.85, crystalCenterY - 0.15, -1.05);
      scene.add(violetRim);

      // -----------------------------------------------------------------------
      // 4. OPTICAL LIGHT PATH THROUGH THE QUARTZ CRYSTAL
      //    White beam strikes lower-left crystal facet (100% BELOW all left pills!) ->
      //    entry glint -> upward refracted spectral glow -> sweeping ribbon behind Sign In!
      // -----------------------------------------------------------------------
      // Light packets: one pulse per cycle travels source -> entry (cycle 0),
      // crawls through the glass more slowly (light is slower in a dense medium),
      // reaches the exit at cycle PULSE_INSIDE and fans out into the spectrum.
      const PULSE_RATE = 0.55;   // cycles per second
      const PULSE_INSIDE = 0.35; // fraction of a cycle spent inside the crystal
      const entryLocal = new THREE.Vector3(-0.33, crystalCenterY - 0.46, 0.06);
      const exitLocal = new THREE.Vector3(0.35, crystalCenterY - 0.04, -0.02);

      // 4A. Crisp Pure-White Incident Light Beam (angled cleanly up from lower-left floor, ZERO pill overlap!)
      const incidentLen = 1.95;
      const incidentGeo = new THREE.PlaneGeometry(incidentLen, 0.12);
      incidentGeo.translate(-incidentLen * 0.5, 0, 0);
      const incidentMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uIntensity: { value: isHero ? 0.96 : 0.40 },
          uTime: { value: 0 },
          uRate: { value: PULSE_RATE }
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          uniform float uIntensity;
          uniform float uTime;
          uniform float uRate;
          void main() {
            float dy = vUv.y - 0.5;
            float core = exp(-pow(dy * 22.0, 2.0));
            float halo = exp(-pow(dy * 7.5, 2.0)) * 0.20;
            float fadeIn = smoothstep(0.0, 0.56, vUv.x);
            float endCut = 1.0 - smoothstep(0.985, 1.0, vUv.x);
            float taper = 0.38 + 0.70 * pow(vUv.x, 1.5);

            // Two packets on the beam, heads moving toward the crystal (uv.x = 1)
            float T = uTime * uRate;
            float ph = fract(T + (1.0 - vUv.x) * 2.0);
            float comet = exp(-ph * 9.0) * smoothstep(0.0, 0.015, ph);
            float pulseCore = exp(-pow(dy * 16.0, 2.0));
            float shimmer = 0.94 + 0.06 * sin(vUv.x * 90.0 - uTime * 14.0);

            float base = (core + halo) * 0.62 * shimmer;
            float pulse = (pulseCore * 1.5 + halo * 1.2) * comet * smoothstep(0.08, 0.5, vUv.x);
            float alpha = (base + pulse) * fadeIn * endCut * taper * uIntensity;
            vec3 col = mix(vec3(0.80, 0.92, 1.0), vec3(1.0, 1.0, 1.0), smoothstep(0.25, 0.90, vUv.x));
            gl_FragColor = vec4(col * alpha, alpha);
          }
        `
      });
      const incidentMesh = new THREE.Mesh(incidentGeo, incidentMat);
      incidentMesh.position.copy(entryLocal);
      incidentMesh.rotation.z = 0.78; // sweeps cleanly beneath "MCP Supported" in open lower-left dark space
      incidentMesh.renderOrder = 3;
      stageGroup.add(incidentMesh);

      // 4B. Precision Optical Crystal Entry Spark
      const sparkGeo = new THREE.PlaneGeometry(0.42, 0.42);
      const sparkMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        depthTest: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uIntensity: { value: isHero ? 0.92 : 0.40 },
          uTime: { value: 0 },
          uRate: { value: PULSE_RATE },
          uPhase: { value: 0.0 }
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          uniform float uIntensity;
          uniform float uTime;
          uniform float uRate;
          uniform float uPhase;
          void main() {
            vec2 p = (vUv - 0.5) * 2.0;
            float s = fract(uTime * uRate - uPhase);
            float flash = 0.42 + 1.25 * exp(-s * 10.0);
            p /= (0.8 + 0.35 * exp(-s * 6.0));
            float d = length(p);
            float core = exp(-d * d * 26.0);
            float halo = exp(-d * d * 5.8) * 0.22;
            // Subtle 4-point gem star glint at optical impact point
            float starH = exp(-abs(p.y) * 24.0) * exp(-abs(p.x) * 3.8) * 0.50;
            float starV = exp(-abs(p.x) * 24.0) * exp(-abs(p.y) * 4.5) * 0.35;
            float alpha = (core + halo + starH + starV) * (1.0 - smoothstep(0.75, 1.0, d)) * flash * uIntensity;
            vec3 col = mix(vec3(0.50, 0.92, 1.0), vec3(1.0, 1.0, 1.0), clamp(core + starH * 0.6, 0.0, 1.0));
            gl_FragColor = vec4(col * alpha, alpha);
          }
        `
      });
      const sparkMesh = new THREE.Mesh(sparkGeo, sparkMat);
      sparkMesh.position.set(entryLocal.x + 0.02, entryLocal.y, entryLocal.z + 0.12);
      sparkMesh.renderOrder = 8;
      stageGroup.add(sparkMesh);

      // 4B-2. Exit spark: flashes when the packet leaves the far facet
      const exitSparkMat = sparkMat.clone();
      exitSparkMat.uniforms.uIntensity.value = isHero ? 0.62 : 0.26;
      exitSparkMat.uniforms.uPhase.value = PULSE_INSIDE;
      const exitSparkMesh = new THREE.Mesh(sparkGeo, exitSparkMat);
      exitSparkMesh.position.set(exitLocal.x - 0.02, exitLocal.y, exitLocal.z + 0.12);
      exitSparkMesh.scale.setScalar(0.8);
      exitSparkMesh.renderOrder = 8;
      stageGroup.add(exitSparkMesh);

      // 4C. Internal Refracted Spectral Glow Visible INSIDE the Quartz Crystal!
      const internalVec = new THREE.Vector3().subVectors(exitLocal, entryLocal);
      const internalLen = internalVec.length();
      const internalGeo = new THREE.PlaneGeometry(internalLen + 0.06, 0.36, 20, 6);
      internalGeo.translate((internalLen + 0.06) * 0.5, 0, 0);
      const internalMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        depthTest: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uIntensity: { value: isHero ? 0.72 : 0.32 },
          uTime: { value: 0 },
          uRate: { value: PULSE_RATE },
          uInside: { value: PULSE_INSIDE }
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            vec3 pos = position;
            pos.y += sin(uv.x * 3.14159265) * 0.045;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          uniform float uIntensity;
          uniform float uTime;
          uniform float uRate;
          uniform float uInside;
          void main() {
            float halfW = mix(0.06, 0.38, pow(vUv.x, 0.80));
            float d = (vUv.y - 0.5) / max(0.001, halfW);
            float core = smoothstep(1.04, 0.30, abs(d)) * (0.76 + 0.24 * exp(-d * d * 1.4));
            float halo = exp(-d * d * 1.2) * 0.16;
            float ends = smoothstep(0.0, 0.06, vUv.x) * (1.0 - smoothstep(0.94, 1.0, vUv.x));

            float t = clamp((d + 1.0) * 0.5, 0.0, 1.0);
            vec3 cPink   = vec3(0.92, 0.20, 0.72);
            vec3 cViolet = vec3(0.54, 0.20, 0.98);
            vec3 cBlue   = vec3(0.16, 0.46, 1.00);
            vec3 cCyan   = vec3(0.02, 0.94, 0.92);

            vec3 spec = t < 0.30
              ? mix(cPink, cViolet, smoothstep(0.0, 0.30, t))
              : (t < 0.62
                ? mix(cViolet, cBlue, smoothstep(0.30, 0.62, t))
                : mix(cBlue, cCyan, smoothstep(0.62, 1.0, t)));

            vec3 col = mix(vec3(0.95, 0.99, 1.0), spec, smoothstep(0.03, 0.35, vUv.x));

            // Packet head at uv.x = s / uInside; trailing glow behind it
            float ph = fract(uTime * uRate - vUv.x * uInside);
            float comet = exp(-ph * 16.0) * smoothstep(0.0, 0.01, ph);
            float alpha = (core * 0.88 + halo) * ends * uIntensity * (0.55 + 1.3 * comet);
            gl_FragColor = vec4(col * alpha, alpha);
          }
        `
      });
      const internalMesh = new THREE.Mesh(internalGeo, internalMat);
      internalMesh.position.copy(entryLocal);
      internalMesh.rotation.z = Math.atan2(internalVec.y, internalVec.x);
      internalMesh.renderOrder = 6;
      stageGroup.add(internalMesh);

      // 4D. Silky Photorealistic Spectral Dispersion Ribbon Exiting Right Behind Frosted Sign In Card
      const spectrumGeo = new THREE.PlaneGeometry(5.3, 1.9, 64, 16);
      spectrumGeo.translate(2.65, 0, 0);
      const spectrumMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uIntensity: { value: isHero ? 0.94 : 0.38 },
          uTime: { value: 0 },
          uRate: { value: PULSE_RATE },
          uInside: { value: PULSE_INSIDE }
        },
        vertexShader: `
          varying vec2 vUv;
          uniform float uTime;
          void main() {
            vUv = uv;
            vec3 pos = position;
            float u = uv.x;
            pos.y += sin(u * 2.15) * 0.14 * u - pow(u, 1.55) * 0.60;
            pos.z += sin(u * 2.0 + uTime * 0.30) * 0.04 * u;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          uniform float uIntensity;
          uniform float uTime;
          uniform float uRate;
          uniform float uInside;

          vec3 spectraPalette(float t) {
            vec3 cMagenta = vec3(0.95, 0.18, 0.66);
            vec3 cViolet  = vec3(0.54, 0.20, 0.98);
            vec3 cBlue    = vec3(0.14, 0.46, 1.00);
            vec3 cCyan    = vec3(0.02, 0.92, 0.92);
            vec3 cMint    = vec3(0.14, 0.98, 0.76);
            vec3 cTopRim  = vec3(0.90, 0.36, 0.78);

            if (t < 0.20) return mix(cMagenta, cViolet, smoothstep(0.0, 0.20, t));
            if (t < 0.48) return mix(cViolet, cBlue, smoothstep(0.20, 0.48, t));
            if (t < 0.75) return mix(cBlue, cCyan, smoothstep(0.48, 0.75, t));
            if (t < 0.92) return mix(cCyan, cMint, smoothstep(0.75, 0.92, t));
            return mix(cMint, cTopRim, smoothstep(0.92, 1.0, t));
          }

          void main() {
            float halfBand = mix(0.072, 0.38, pow(vUv.x, 0.76));
            float d = (vUv.y - 0.5) / max(0.001, halfBand);
            float absD = abs(d);

            float crispCore = smoothstep(1.06, 0.66, absD) * (0.76 + 0.24 * exp(-d * d * 1.4));
            float airHalo = exp(-d * d * 0.85) * 0.18;

            float t = clamp((d + 1.0) * 0.5, 0.0, 1.0);
            float strata = 0.91 + 0.09 * sin(t * 28.0 - vUv.x * 4.0 + uTime * 0.40);

            float entry = smoothstep(0.0, 0.03, vUv.x);
            // Smooth studio dark falloff well before hitting the right viewport edge
            float falloff = exp(-vUv.x * 1.95) * (1.0 - smoothstep(0.46, 0.82, vUv.x));

            vec3 specCol = spectraPalette(t);
            float exitBright = exp(-vUv.x * 14.0) * exp(-d * d * 4.0) * 0.15;
            vec3 col = mix(specCol, vec3(0.78, 0.98, 1.0), exitBright);

            // Outgoing burst: leaves the exit at cycle uInside and races outward
            float ph = fract(uTime * uRate - uInside - vUv.x * 0.9);
            float burst = exp(-ph * 7.0) * smoothstep(0.0, 0.02, ph);
            float alpha = (crispCore * 0.86 * strata + airHalo) * entry * falloff * uIntensity * (0.72 + 0.75 * burst);
            gl_FragColor = vec4(col * alpha, alpha);
          }
        `
      });
      const spectrumMesh = new THREE.Mesh(spectrumGeo, spectrumMat);
      spectrumMesh.position.set(exitLocal.x - 0.02, exitLocal.y, exitLocal.z);
      spectrumMesh.rotation.y = -0.04;
      spectrumMesh.renderOrder = 3;
      stageGroup.add(spectrumMesh);

      // 4E. Subtle Colored Caustic Reflection on Dark Obsidian Tabletop
      const causticGeo = new THREE.PlaneGeometry(5.6, 2.1);
      causticGeo.translate(2.3, 0, 0);
      const causticMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uIntensity: { value: isHero ? 0.24 : 0.09 }
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          varying vec2 vUv;
          uniform float uIntensity;
          void main() {
            float halfBand = mix(0.14, 0.42, vUv.x);
            float distY = (vUv.y - 0.5) / max(0.001, halfBand);
            float cross = exp(-distY * distY * 2.6);
            float falloff = smoothstep(0.0, 0.14, vUv.x) * exp(-vUv.x * 2.3) * (1.0 - smoothstep(0.74, 1.0, vUv.x));
            float t = clamp((distY + 1.0) * 0.5, 0.0, 1.0);
            vec3 c1 = mix(vec3(0.86, 0.22, 0.68), vec3(0.46, 0.24, 0.96), smoothstep(0.0, 0.45, t));
            vec3 col = mix(c1, vec3(0.04, 0.86, 0.94), smoothstep(0.45, 1.0, t));
            float alpha = cross * falloff * uIntensity;
            gl_FragColor = vec4(col * alpha, alpha);
          }
        `
      });
      const causticMesh = new THREE.Mesh(causticGeo, causticMat);
      causticMesh.rotation.x = -Math.PI / 2;
      causticMesh.rotation.z = -0.08;
      causticMesh.position.set(0.06, floorY + 0.004, 0.10);
      stageGroup.add(causticMesh);

      // Post-processing: restrained studio UnrealBloomPass + OutputPass
      const composer = new EffectComposer(renderer);
      const renderPass = new RenderPass(scene, camera);
      const bloomPass = new UnrealBloomPass(
        new THREE.Vector2(width, height),
        0.35, // crisp subtle studio bloom on brightest crystal speculars only
        0.58,
        0.84
      );
      const outputPass = new OutputPass();
      composer.addPass(renderPass);
      composer.addPass(bloomPass);
      composer.addPass(outputPass);
      composer.setPixelRatio(dpr);
      composer.setSize(width, height);

      const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
      let reducedMotion = mq.matches;
      let isHidden = document.hidden;
      let rafId = null;

      let mouseTargetX = 0;
      let mouseTargetY = 0;
      let camX = 0;
      let camY = 0;

      function renderOnce(elapsedSec) {
        spectrumMat.uniforms.uTime.value = elapsedSec;
        facetGlintMat.uniforms.uTime.value = elapsedSec;
        incidentMat.uniforms.uTime.value = elapsedSec;
        sparkMat.uniforms.uTime.value = elapsedSec;
        exitSparkMat.uniforms.uTime.value = elapsedSec;
        internalMat.uniforms.uTime.value = elapsedSec;
        camera.position.set(
          baseCamPos.x + camX * 0.28,
          baseCamPos.y - camY * 0.14,
          baseCamPos.z
        );
        camera.lookAt(lookTarget);

        // Slow, serene rotation so high-contrast studio light strips glide across every cut crystal facet
        crystalSpinGroup.rotation.y = baseSpinY + elapsedSec * 0.14 + camX * 0.12;
        crystalTiltGroup.rotation.x = 0.11 + camY * 0.04;
        crystalTiltGroup.position.y = crystalCenterY + Math.sin(elapsedSec * 0.55) * 0.025;

        composer.render();
      }

      const startTime = performance.now();
      function animate(now) {
        if (disposed || isHidden || reducedMotion) {
          rafId = null;
          return;
        }
        camX += (mouseTargetX - camX) * 0.04;
        camY += (mouseTargetY - camY) * 0.04;
        renderOnce((now - startTime) * 0.001);
        rafId = requestAnimationFrame(animate);
      }

      function onResize() {
        if (disposed || !canvasEl) return;
        width = canvasEl.clientWidth || window.innerWidth;
        height = canvasEl.clientHeight || window.innerHeight;
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        camera.aspect = width / Math.max(1, height);
        camera.updateProjectionMatrix();
        renderer.setPixelRatio(dpr);
        renderer.setSize(width, height, false);
        composer.setPixelRatio(dpr);
        composer.setSize(width, height);
        bloomPass.resolution.set(width, height);
        if (reducedMotion) renderOnce(0);
      }

      function onMouseMove(e) {
        mouseTargetX = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
        mouseTargetY = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
      }

      function onVisibilityChange() {
        isHidden = document.hidden;
        if (!isHidden && !reducedMotion && !rafId && !disposed) {
          rafId = requestAnimationFrame(animate);
        }
      }

      function onMqChange(e) {
        reducedMotion = e.matches;
        if (reducedMotion) {
          if (rafId) {
            cancelAnimationFrame(rafId);
            rafId = null;
          }
          camX = 0;
          camY = 0;
          renderOnce(0);
        } else if (!isHidden && !rafId && !disposed) {
          rafId = requestAnimationFrame(animate);
        }
      }

      window.addEventListener("resize", onResize, { passive: true });
      window.addEventListener("mousemove", onMouseMove, { passive: true });
      document.addEventListener("visibilitychange", onVisibilityChange);
      mq.addEventListener?.("change", onMqChange);

      if (reducedMotion) {
        renderOnce(0);
      } else {
        rafId = requestAnimationFrame(animate);
      }

      cleanupScene = () => {
        if (rafId) cancelAnimationFrame(rafId);
        window.removeEventListener("resize", onResize);
        window.removeEventListener("mousemove", onMouseMove);
        document.removeEventListener("visibilitychange", onVisibilityChange);
        mq.removeEventListener?.("change", onMqChange);

        scene.traverse((obj) => {
          if (obj.geometry) obj.geometry.dispose();
          if (obj.material) {
            const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
            for (const mat of mats) {
              for (const val of Object.values(mat)) {
                if (val && typeof val === "object" && "isTexture" in val && val.isTexture) {
                  val.dispose();
                }
              }
              mat.dispose();
            }
          }
        });
        envRT.dispose();
        bloomPass.dispose?.();
        composer.dispose?.();
        renderer.dispose();
      };
    }

    initStudioCrystal().catch(() => {
      // Graceful fallback to static #05060b studio backdrop if WebGL is unavailable
    });

    return () => {
      disposed = true;
      cleanupScene?.();
      cleanupScene = null;
    };
  });

  onDestroy(() => {
    cleanupScene?.();
    cleanupScene = null;
  });
</script>

<div class="prism-3d-stage mode-{mode}" aria-hidden="true">
  <canvas bind:this={canvasEl} class="prism-3d-canvas"></canvas>
  {#if mode === "workspace"}
    <div class="prism-readability-veil"></div>
  {/if}
  <div class="prism-film-grain"></div>
</div>

<style>
  .prism-3d-stage {
    position: absolute;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background: #030409;
  }

  .prism-3d-canvas {
    display: block;
    width: 100%;
    height: 100%;
  }

  /* Subtle dark veil in Workspace mode to guarantee WCAG AA >= 4.5:1 text readability */
  .prism-readability-veil {
    position: absolute;
    inset: 0;
    background: radial-gradient(
      ellipse at 58% 46%,
      rgba(7, 8, 14, 0.26) 0%,
      rgba(5, 6, 11, 0.68) 72%,
      rgba(5, 6, 11, 0.86) 100%
    );
    pointer-events: none;
  }

  /* Subtle camera film grain overlay to prevent dark gradient banding */
  .prism-film-grain {
    position: absolute;
    inset: 0;
    opacity: 0.032;
    pointer-events: none;
    mix-blend-mode: overlay;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='1'/%3E%3C/svg%3E");
    background-size: 180px 180px;
  }
</style>
