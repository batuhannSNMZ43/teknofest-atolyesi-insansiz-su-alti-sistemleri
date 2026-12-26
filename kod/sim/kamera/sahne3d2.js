// TEKNOFEST Atölyesi: su altı sahnesi. Araç kamerasının gördüğü görüntüyü three.js ile çizer (simülasyon).
// Eksen: sim (x, y yatay; z derinlik aşağı) → three (x, -z, y). Aracın burnu +x, sağı +z.
// Her kare yalnızca kayıttaki duruma ve T anına bağlıdır; önceki kareden hiçbir şey taşınmaz (paralel üretim için şart).
(function () {
  const T = window.THREE, S = {};
  const V = (x, y, z) => new T.Vector3(x, y, z);
  const rng = seed => { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  const yum = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  const zaman = { value: 0 };

  // ---------------------------------------------------------------- gürültü (JS ve GLSL)
  const h2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
  function gur(x, y) {
    const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
    return (h2(i, j) * (1 - a) + h2(i + 1, j) * a) * (1 - b) + (h2(i, j + 1) * (1 - a) + h2(i + 1, j + 1) * a) * b;
  }
  const fbm = (x, y, n = 4) => { let t = 0, g = 0.5; for (let i = 0; i < n; i++) { t += g * gur(x, y); x = x * 2.03 + 17; y = y * 2.03 + 9; g *= 0.5; } return t; };
  const GLSL_GUR = `
    float h31(vec3 p){ p = fract(p*vec3(.1031,.1030,.0973)); p += dot(p,p.yzx+33.33); return fract((p.x+p.y)*p.z); }
    float gur3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
      return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
                 mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }`;

  // ---------------------------------------------------------------- su: kırmızı önce söner, uzak her şey suyun rengine karışır
  // Su rengi bakış yönüne göre değişir: yukarısı aydınlık, aşağısı koyu. Bütün hazır malzemeler bu kuralı kullanır.
  const SU_GLSL = `
    vec3 suRengi(vec3 yon, vec3 taban){
      float y = yon.y; vec3 c = taban * mix(0.42, 1.0, smoothstep(-0.75, 0.12, y));
      return c * (1.0 + 1.5 * smoothstep(0.02, 0.85, y)); }`;
  function suSisi() {
    T.ShaderChunk.fog_pars_vertex = "#ifdef USE_FOG\n varying vec3 vSu;\n#endif";
    T.ShaderChunk.fog_vertex = "#ifdef USE_FOG\n vSu = transpose(mat3(viewMatrix)) * mvPosition.xyz;\n#endif";
    T.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
      varying vec3 vSu; uniform vec3 fogColor; uniform float fogDensity; ${SU_GLSL}
      #endif`;
    T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
      float suU = length(vSu); vec3 suG = exp(-vec3(1.95, 0.86, 0.72) * fogDensity * suU);
      gl_FragColor.rgb = gl_FragColor.rgb * suG + suRengi(vSu / max(suU, 1e-4), fogColor) * (1.0 - suG);
      #endif`;
  }

  // ---------------------------------------------------------------- dokular
  function kumDokulari() {
    const N = 512, H = new Float32Array(N * N);
    // döşenebilir: iki kenar arasında karıştırılır
    const yuk = (x, y) => {
      const e = fbm(x * 5, y * 5, 3) * 2.2, dal = Math.sin((y * 13 + e + 0.7 * Math.sin(x * 9)) * Math.PI * 2);
      return 0.30 * (0.5 + 0.5 * dal) * (0.35 + 1.1 * fbm(x * 7 + 3, y * 7, 3)) + 0.42 * fbm(x * 46, y * 46, 4) + 0.10 * h2(x * 977, y * 613);
    };
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const x = i / N, y = j / N, a = yum(0.82, 1, x), b = yum(0.82, 1, y);
      H[j * N + i] = (yuk(x, y) * (1 - a) + yuk(x - 1, y) * a) * (1 - b) + (yuk(x, y - 1) * (1 - a) + yuk(x - 1, y - 1) * a) * b;
    }
    const tuv = f => {
      const c = document.createElement("canvas"); c.width = c.height = N; const g = c.getContext("2d"), im = g.createImageData(N, N);
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const k = (j * N + i) * 4, r = f(i, j); im.data[k] = r[0]; im.data[k + 1] = r[1]; im.data[k + 2] = r[2]; im.data[k + 3] = 255; }
      g.putImageData(im, 0, 0); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; return t;
    };
    const al = (i, j) => H[((j + N) % N) * N + (i + N) % N];
    const renk = tuv((i, j) => { const v = al(i, j), k = h2(i * 3.1, j * 7.7); const b = 0.70 + 0.30 * v + (k > 0.985 ? -0.25 : k < 0.012 ? 0.22 : 0);
      return [214 * b, 190 * b, 150 * b].map(q => Math.max(0, Math.min(255, q))); });
    renk.colorSpace = T.SRGBColorSpace;
    const normal = tuv((i, j) => { const dx = (al(i - 1, j) - al(i + 1, j)) * 4.2, dy = (al(i, j - 1) - al(i, j + 1)) * 4.2, l = Math.hypot(dx, dy, 1);
      return [(dx / l * 0.5 + 0.5) * 255, (-dy / l * 0.5 + 0.5) * 255, (1 / l * 0.5 + 0.5) * 255]; });
    return { renk, normal };
  }
  function yaziDoku(w, h, ciz) {
    const c = document.createElement("canvas"); c.width = w; c.height = h; ciz(c.getContext("2d"), w, h);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
  }

  // ---------------------------------------------------------------- araç
  const std = (color, roughness, metalness = 0, ek = {}) => new T.MeshStandardMaterial({ color, roughness, metalness, ...ek });
  function yuvarlakKutu(w, h, d, r, pah = 0.012) {   // x: w, y: h, z: d
    const s = new T.Shape(), a = w / 2 - pah, b = d / 2 - pah;
    s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0); s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2);
    s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI); s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5);
    const g = new T.ExtrudeGeometry(s, { depth: h - 2 * pah, bevelEnabled: true, bevelThickness: pah, bevelSize: pah, bevelSegments: 4, curveSegments: 10 });
    g.translate(0, 0, -(h - 2 * pah) / 2); g.rotateX(-Math.PI / 2); return g;
  }
  function yanPlaka() {
    const s = new T.Shape();
    s.moveTo(-0.36, -0.17); s.lineTo(0.30, -0.17); s.quadraticCurveTo(0.36, -0.17, 0.365, -0.11); s.lineTo(0.33, 0.09); s.quadraticCurveTo(0.32, 0.13, 0.27, 0.13);
    s.lineTo(-0.31, 0.13); s.quadraticCurveTo(-0.36, 0.13, -0.365, 0.08); s.lineTo(-0.385, -0.12); s.quadraticCurveTo(-0.385, -0.17, -0.36, -0.17);
    const del = (x, y, w, h, r) => { const p = new T.Path(); p.moveTo(x - w / 2 + r, y - h / 2); p.lineTo(x + w / 2 - r, y - h / 2); p.absarc(x + w / 2 - r, y - h / 2 + r, r, -Math.PI / 2, 0);
      p.lineTo(x + w / 2, y + h / 2 - r); p.absarc(x + w / 2 - r, y + h / 2 - r, r, 0, Math.PI / 2); p.lineTo(x - w / 2 + r, y + h / 2); p.absarc(x - w / 2 + r, y + h / 2 - r, r, Math.PI / 2, Math.PI);
      p.lineTo(x - w / 2, y - h / 2 + r); p.absarc(x - w / 2 + r, y - h / 2 + r, r, Math.PI, Math.PI * 1.5); s.holes.push(p); };
    del(0, -0.02, 0.24, 0.16, 0.04); del(-0.235, -0.03, 0.12, 0.13, 0.03); del(0.235, -0.03, 0.12, 0.13, 0.03);
    const g = new T.ExtrudeGeometry(s, { depth: 0.012, bevelEnabled: true, bevelThickness: 0.003, bevelSize: 0.003, bevelSegments: 2, curveSegments: 10 });
    g.translate(0, 0, -0.006); return g;
  }
  let KANAT = null;
  function pervaneGeo() {   // tek kanat: burulmuş ince yüzey
    if (KANAT) return KANAT;
    const g = new T.PlaneGeometry(1, 1, 10, 6), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const u = p.getX(i) + 0.5, v = p.getY(i), r = 0.014 + u * 0.040, en = 0.034 * Math.sin(Math.PI * (0.16 + 0.76 * u)), ac = 1.02 - 0.62 * u, w = v * en;
      p.setXYZ(i, r, w * Math.cos(ac) + 0.002 * Math.sin(u * 3), w * Math.sin(ac));
    }
    g.computeVertexNormals(); return KANAT = g;
  }
  function itici(M, renk) {   // ekseni +y; pervane ayrı grup
    const g = new T.Group();
    const prof = [[0.058, -0.030], [0.0605, -0.034], [0.066, -0.030], [0.0675, -0.004], [0.066, 0.022], [0.0615, 0.034], [0.0575, 0.032], [0.0565, 0.012], [0.0565, -0.012], [0.058, -0.030]].map(q => new T.Vector2(q[0], q[1]));
    g.add(new T.Mesh(new T.LatheGeometry(prof, 40), renk || M.siyah));
    const govde = new T.Mesh(new T.CylinderGeometry(0.017, 0.017, 0.036, 20), M.metal); govde.position.y = -0.022; g.add(govde);
    const kuy = new T.Mesh(new T.SphereGeometry(0.017, 18, 10, 0, Math.PI * 2, 0, Math.PI / 2), M.metal); kuy.scale.y = 1.5; kuy.rotation.x = Math.PI; kuy.position.y = -0.040; g.add(kuy);
    for (let i = 0; i < 3; i++) { const k = new T.Mesh(new T.BoxGeometry(0.044, 0.018, 0.005), M.siyah); const a = i * 2.094 + 0.5; k.position.set(Math.cos(a) * 0.038, -0.024, Math.sin(a) * 0.038); k.rotation.y = -a; g.add(k); }
    const per = new T.Group(); const gob = new T.Mesh(new T.SphereGeometry(0.0155, 18, 12), M.siyah); gob.scale.y = 1.35; per.add(gob);
    for (let i = 0; i < 3; i++) { const b = new T.Mesh(pervaneGeo(), M.kanat), kol = new T.Group(); b.rotation.x = Math.PI / 2; kol.add(b); kol.rotation.y = i * 2.094; per.add(kol); }
    per.position.y = 0.008; g.add(per);
    const disk = new T.Mesh(new T.RingGeometry(0.014, 0.0555, 40), M.disk.clone()); disk.rotation.x = -Math.PI / 2; disk.position.y = 0.009; g.add(disk);
    g.userData = { per, disk }; return g;
  }

  function aracYap(tip) {
    const a = new T.Group(), M = {
      sari: std(0xf2a50c, 0.42, 0, { envMapIntensity: 0.9 }), siyah: std(0x15181d, 0.48, 0.05), plaka: std(0x1d2229, 0.55, 0.0), metal: std(0xb9c2cc, 0.28, 0.95),
      mavi: std(0x2a66d9, 0.3, 0.85), kanat: std(0x2b3036, 0.4, 0.1, { side: T.DoubleSide }), kirmizi: std(0xd8232a, 0.35, 0.05),
      disk: new T.MeshBasicMaterial({ color: 0x9fb7c4, transparent: true, opacity: 0, side: T.DoubleSide, depthWrite: false }),
      cam: new T.MeshPhysicalMaterial({ color: 0xcfeaf5, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.10, envMapIntensity: 0.55, clearcoat: 0.6, clearcoatRoughness: 0.05, depthWrite: false }),
      pcb: std(0x0f6b45, 0.55, 0.1), pcb2: std(0x1c4fa8, 0.55, 0.1), cip: std(0x101214, 0.4, 0.2), kablo: std(0x0e1013, 0.6),
    };
    const ekle = (geo, mat, x, y, z, rx = 0, ry = 0, rz = 0, ust = a) => { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); ust.add(m); return m; };
    const YAT = Math.PI / 2;
    // yan plakalar, alt kızaklar, bağlantı çubukları
    const pg = yanPlaka(); for (const s of [-1, 1]) ekle(pg, M.plaka, 0, 0, s * 0.215);
    for (const s of [-1, 1]) { ekle(new T.CapsuleGeometry(0.011, 0.58, 6, 12), M.siyah, 0, -0.182, s * 0.215, 0, 0, YAT); }
    for (const [x, y] of [[-0.31, 0.09], [0.29, 0.09], [-0.3, -0.14], [0.27, -0.14]]) {
      ekle(new T.CylinderGeometry(0.007, 0.007, 0.43, 12), M.metal, x, y, 0, YAT);
      for (const s of [-1, 1]) ekle(new T.CylinderGeometry(0.012, 0.012, 0.007, 6), M.metal, x, y, s * 0.2245, YAT);
    }
    // yüzerlik köpüğü: iki parça, arada dikey iticiler
    const kop = yuvarlakKutu(0.66, 0.088, 0.165, 0.05, 0.016);
    for (const s of [-1, 1]) ekle(kop, M.sari, -0.01, 0.182, s * 0.142);
    const yazi = yaziDoku(1024, 200, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = "#14181d"; g.font = '800 108px "Segoe UI",sans-serif'; g.textBaseline = "middle"; g.fillText("ATÖLYE-1", 40, h / 2 + 4);
      for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(640 + i * 52, 160); g.lineTo(672 + i * 52, 40); g.lineTo(698 + i * 52, 40); g.lineTo(666 + i * 52, 160); g.fill(); } });
    const yaz = []; for (const s of [-1, 1]) { const y = ekle(new T.PlaneGeometry(0.42, 0.082), new T.MeshStandardMaterial({ map: yazi, transparent: true, roughness: 0.5, polygonOffset: true, polygonOffsetFactor: -2 }), -0.01, 0.182, s * 0.2255);
      yaz.push(y.material); if (s < 0) y.rotation.y = Math.PI; }
    // saydam elektronik tüpü: içinde kartlar görünür
    const tup = new T.Group(); tup.position.set(0.02, 0.035, 0); a.add(tup);
    const cam = ekle(new T.CylinderGeometry(0.082, 0.082, 0.42, 48, 1, true), M.cam, 0, 0, 0, 0, 0, YAT, tup); cam.renderOrder = 5;
    for (const x of [-0.21, 0.21]) { ekle(new T.CylinderGeometry(0.089, 0.089, 0.024, 48), x > 0 ? M.siyah : M.metal, x, 0, 0, 0, 0, YAT, tup); ekle(new T.TorusGeometry(0.086, 0.004, 10, 48), M.mavi, x - Math.sign(x) * 0.014, 0, 0, 0, YAT, 0, tup); }
    for (let i = 0; i < 8; i++) { const q = i * Math.PI / 4; ekle(new T.CylinderGeometry(0.005, 0.005, 0.008, 6), M.siyah, -0.224, Math.cos(q) * 0.076, Math.sin(q) * 0.076, 0, 0, YAT, tup); }
    const kart = {}; const kutu = (w, h, d) => new T.BoxGeometry(w, h, d);
    ekle(kutu(0.36, 0.004, 0.13), std(0x8c949d, 0.4, 0.7), 0, -0.022, 0, 0, 0, 0, tup);
    kart.jetson = ekle(kutu(0.13, 0.005, 0.10), M.pcb, 0.105, -0.008, 0, 0, 0, 0, tup);
    for (let i = 0; i < 9; i++) ekle(kutu(0.060, 0.026, 0.0024), std(0x9aa2aa, 0.35, 0.9), 0.105, 0.011, -0.026 + i * 0.0065, 0, 0, 0, tup);
    for (const s of [-1, 1]) ekle(kutu(0.02, 0.014, 0.022), M.metal, 0.158, 0.002, s * 0.032, 0, 0, 0, tup);
    kart.stm = ekle(kutu(0.11, 0.005, 0.075), M.pcb2, -0.045, -0.008, 0, 0, 0, 0, tup);
    ekle(kutu(0.022, 0.004, 0.022), M.cip, -0.045, -0.003, 0, 0, 0, 0, tup);
    for (const s of [-1, 1]) for (let i = 0; i < 10; i++) ekle(kutu(0.004, 0.012, 0.004), std(0xd9b24a, 0.3, 0.9), -0.09 + i * 0.010, 0.0, s * 0.031, 0, 0, 0, tup);
    kart.guc = ekle(kutu(0.05, 0.03, 0.08), M.siyah, -0.150, 0.004, 0, 0, 0, 0, tup);
    const led = (renk, x, z) => { const m = new T.MeshStandardMaterial({ color: 0x111111, emissive: renk, emissiveIntensity: 3 }); ekle(new T.SphereGeometry(0.0035, 10, 8), m, x, 0.0, z, 0, 0, 0, tup); return m; };
    const ledler = { jetson: led(0x35ff88, 0.055, 0.040), jetson2: led(0x35ff88, 0.055, 0.030), stm: led(0x3fa0ff, -0.012, 0.024), stm2: led(0xff5030, -0.012, -0.024) };
    // ön kubbe ve kamera
    const kubbe = ekle(new T.SphereGeometry(0.080, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), M.cam, 0.222, 0, 0, 0, 0, -YAT, tup); kubbe.renderOrder = 6;
    ekle(kutu(0.022, 0.045, 0.045), M.siyah, 0.235, 0.002, 0, 0, 0, 0, tup); ekle(new T.CylinderGeometry(0.015, 0.017, 0.024, 24), M.metal, 0.256, 0.002, 0, 0, 0, YAT, tup);
    ekle(new T.SphereGeometry(0.012, 20, 12), new T.MeshPhysicalMaterial({ color: 0x0a1530, roughness: 0.02, metalness: 0.4, clearcoat: 1, envMapIntensity: 3 }), 0.264, 0.002, 0, 0, 0, 0, tup);
    // batarya tüpü ve altimetre
    ekle(new T.CylinderGeometry(0.052, 0.052, 0.36, 36), M.siyah, 0, -0.105, 0, 0, 0, YAT);
    for (const x of [-0.185, 0.185]) ekle(new T.CylinderGeometry(0.056, 0.056, 0.02, 36), M.metal, x, -0.105, 0, 0, 0, YAT);
    ekle(new T.CylinderGeometry(0.026, 0.03, 0.05, 28), M.siyah, 0.13, -0.165, 0.10); ekle(new T.CylinderGeometry(0.024, 0.024, 0.004, 28), M.mavi, 0.13, -0.192, 0.10);
    // iticiler
    const it = [], yatay = tip === "acili" ? [[0.262, -0.292, -45], [0.262, 0.292, 45], [-0.288, -0.292, 45], [-0.288, 0.292, -45]] : [[-0.27, -0.292, 0], [-0.27, 0.292, 0]];
    for (const [x, z, aci] of yatay) {
      const g = itici(M), k = new T.Group(); g.rotation.z = -YAT; k.add(g); k.rotation.y = -aci * Math.PI / 180 * 1; k.position.set(x, -0.03, z); a.add(k); it.push(g.userData);
      ekle(new T.BoxGeometry(0.05, 0.02, 0.05), M.siyah, x, -0.03, z - Math.sign(z) * 0.052);
    }
    const dikey = []; for (const x of [-0.135, 0.135]) { const g = itici(M); g.position.set(x, 0.182, 0); a.add(g); dikey.push(g.userData); }
    // ışıklar
    const lens = new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff0cc, emissiveIntensity: 0, roughness: 0.2 });
    for (const s of [-1, 1]) { ekle(new T.CylinderGeometry(0.03, 0.024, 0.05, 28), M.metal, 0.345, -0.085, s * 0.145, 0, 0, -YAT); ekle(new T.CylinderGeometry(0.025, 0.025, 0.004, 28), lens, 0.372, -0.085, s * 0.145, 0, 0, YAT); ekle(new T.BoxGeometry(0.05, 0.012, 0.06), M.siyah, 0.315, -0.085, s * 0.185); }
    // acil durdurma: üstte kırmızı mıknatıs
    const acil = new T.Group(); acil.position.set(-0.262, 0.232, -0.135); a.add(acil);
    ekle(new T.CylinderGeometry(0.036, 0.036, 0.008, 32), std(0xf4d21c, 0.5), 0, 0, 0, 0, 0, 0, acil);
    const miknatis = new T.Group(); acil.add(miknatis);
    ekle(new T.CylinderGeometry(0.024, 0.027, 0.03, 32), M.kirmizi, 0, 0.018, 0, 0, 0, 0, miknatis); ekle(new T.TorusGeometry(0.014, 0.0035, 10, 24), M.metal, 0, 0.042, 0, 0, 0, 0, miknatis);
    // kablolar: tüpün arkasından iticilere
    const kab = (n, r) => ekle(new T.TubeGeometry(new T.CatmullRomCurve3(n.map(q => V(...q))), 30, r, 8), M.kablo, 0, 0, 0);
    for (const s of [-1, 1]) { kab([[-0.2, 0.05, s * 0.03], [-0.27, 0.06, s * 0.06], [-0.30, 0.04, s * 0.14], [-0.29, -0.01, s * 0.23]], 0.005); if (tip === "acili") kab([[-0.2, 0.02, s * 0.045], [-0.26, 0.0, s * 0.1], [-0.1, 0.075, s * 0.17], [0.14, 0.075, s * 0.18], [0.25, 0.0, s * 0.235]], 0.005); }
    kab([[-0.2, 0.035, 0], [-0.27, 0.03, 0], [-0.27, -0.09, 0], [-0.19, -0.105, 0]], 0.008);
    a.traverse(m => { if (m.isMesh && m.material !== M.cam && !m.material.transparent) { m.castShadow = true; m.receiveShadow = true; } });

    // ışık kaynağı ve ışık hüzmesi (sudaki parçacıklarda görünen koni; ışın boyunca adım adım toplanır)
    const isik = new T.SpotLight(0xffe9c4, 0, 16, 0.44, 0.75, 1.35); isik.position.set(0.40, -0.085, 0); isik.target.position.set(4, -1.62, 0);
    isik.castShadow = true; isik.shadow.mapSize.set(1024, 1024); isik.shadow.camera.near = 0.1; isik.shadow.camera.far = 14; isik.shadow.bias = -0.002; isik.shadow.normalBias = 0.02;
    a.add(isik); a.add(isik.target);
    const hm = new T.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: false, blending: T.AdditiveBlending, side: T.BackSide,
      uniforms: { guc: { value: 0 }, tepe: { value: V(0, 0, 0) }, yon: { value: V(1, 0, 0) }, dip: { value: -6 }, t: zaman, arac: { value: V(0, 0, 0) } },
      vertexShader: "varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }",
      fragmentShader: `uniform float guc,dip,t; uniform vec3 tepe,yon,arac; varying vec3 vW; ${GLSL_GUR}
        void main(){
          vec3 o = cameraPosition, d = vW - o; float son = length(d); d /= son;
          if (d.y < -1e-3) son = min(son, (dip - o.y) / d.y);
          // koniyi saran küreye giriş
          vec3 m = o - (tepe + yon*3.); float b = dot(m,d), q = b*b - dot(m,m) + 12.; if (q < 0.) discard;
          float bas = max(0., -b - sqrt(q)); son = min(son, -b + sqrt(q)); if (son <= bas) discard;
          const int N = 40; float ad = (son-bas)/float(N), top = 0., kay = h31(vec3(gl_FragCoord.xy, 1.));
          for (int i = 0; i < N; i++) {
            vec3 p = o + d*(bas + (float(i)+kay)*ad), r = p - tepe; float u = dot(r,yon); if (u < .02) continue;
            float yan = length(r - yon*u)/u, k = 1. - smoothstep(.20,.47,yan); if (k <= 0.) continue;
            float n = .55 + .9*gur3(p*2.6 + vec3(t*.10,-t*.05,t*.07)) * gur3(p*7. - vec3(t*.2,0.,t*.1));
            top += k*n*exp(-u*.52)/(1. + 1.6*u*u) * ad;
          }
          gl_FragColor = vec4(vec3(1.,.93,.70)*top*guc*.62, 1.);
        }` });
    const huzme = new T.Mesh(new T.SphereGeometry(3.7, 24, 16), hm); huzme.renderOrder = 8; huzme.frustumCulled = false;
    const kam = new T.PerspectiveCamera(62, 16 / 9, 0.04, 160); kam.position.set(0.335, 0.037, 0); kam.lookAt(5, -1.5, 0); a.add(kam);
    const YOL = {   // parçaların araç eksenindeki yerleri: etiketler ve veri yolları buradan çıkar
      jetson: [0.125, 0.045, 0], stm: [-0.025, 0.035, 0], guc: [-0.13, 0.045, 0], batarya: [0, -0.105, 0], kamera: [0.284, 0.037, 0], sonar: [0.13, -0.19, 0.10], acil: [-0.262, 0.26, -0.135], kablo: [-0.30, 0.10, 0.02], isik: [0.372, -0.085, 0.145],
      kacak: [-0.165, -0.035, 0], onsol: [yatay[0][0], -0.03, yatay[0][1]], onsag: [yatay[1][0], -0.03, yatay[1][1]], arkasol: yatay[2] ? [yatay[2][0], -0.03, yatay[2][1]] : [0, 0, 0], arkasag: yatay[3] ? [yatay[3][0], -0.03, yatay[3][1]] : [0, 0, 0] };
    const yollar = {}, yolEkle = (ad, renk, n) => { const eg = new T.CatmullRomCurve3(n.map(q => V(...(typeof q === "string" ? YOL[q] : q))), false, "centripetal");
      const m = new T.Mesh(new T.TubeGeometry(eg, 90, 0.0042, 10), new T.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: T.AdditiveBlending, uniforms: { t: zaman, g: { value: 0 }, renk: { value: new T.Color(renk) }, hiz: { value: 1 }, dur: { value: 9 } },
        vertexShader: "varying float u; void main(){ u = uv.x; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
        fragmentShader: "uniform float t,g,hiz,dur; uniform vec3 renk; varying float u; void main(){ float k = fract(u*2.6 - min(t,dur+9999.)*.95*hiz), a = .22 + 2.6*hiz*smoothstep(.72,.98,k)*smoothstep(1.,.985,k); gl_FragColor = vec4(renk*a*g,1.); }" }));
      m.renderOrder = 12; m.visible = false; a.add(m); yollar[ad] = m; };
    yolEkle("komut", 0x46e08a, ["jetson", [0.06, 0.075, 0.02], "stm"]); yolEkle("goruntu", 0x7fb4ff, ["kamera", [0.21, 0.06, 0.02], "jetson"]);
    ["onsol", "onsag", "arkasol", "arkasag"].slice(0, yatay.length).forEach(q => { const h = YOL[q], z = Math.sign(h[2]); yolEkle("motor_" + q, 0xffb23e, ["stm", [-0.21, 0.03, z * 0.03], [h[0] > 0 ? -0.10 : -0.26, 0.05, z * 0.13], [h[0] > 0 ? 0.12 : -0.28, 0.05, z * 0.19], q]); });
    yolEkle("guc", 0xff5a50, ["batarya", [-0.20, -0.10, 0], [-0.26, -0.03, 0], [-0.21, 0.02, 0], "guc"]); yolEkle("acil", 0xff3030, ["acil", [-0.255, 0.16, -0.12], [-0.25, 0.08, -0.04], "guc"]);
    yolEkle("kacak", 0x35c8ff, ["kacak", [-0.10, 0.0, 0.03], "stm"]); yolEkle("sonar", 0x35c8ff, ["sonar", [0.05, -0.15, 0.12], [-0.2, -0.05, 0.1], [-0.2, 0.03, 0.03], "stm"]); yolEkle("telemetri", 0xb48cff, ["jetson", [-0.05, 0.09, 0.02], [-0.21, 0.07, 0.01], "kablo", [-0.75, 0.22, 0.05]]);
    // su kaçağı: tüpün dibinde biriken su
    const suGeo = new T.CylinderGeometry(0.079, 0.079, 0.40, 40, 1, false), suM = new T.Mesh(suGeo, new T.MeshPhysicalMaterial({ color: 0x1d9fe0, transparent: true, opacity: 0.62, roughness: 0.05, emissive: 0x0a4a78, emissiveIntensity: 0.6, envMapIntensity: 1.5, clippingPlanes: [], depthWrite: false }));
    suM.rotation.z = YAT; suM.renderOrder = 4; suM.visible = false; tup.add(suM);
    a.userData = { yaz, YOL, yollar, suM, isik, huzme, lens, kam, it, dikey, ledler, kart, tup, miknatis, M, yataySayi: yatay.length };
    return a;
  }

  // ---------------------------------------------------------------- deniz tabanı, kaya, yosun, balık
  function kayaGeo(t) {
    const g = new T.IcosahedronGeometry(1, 14), p = g.attributes.position, n = g.attributes.normal, renk = [];
    const yer = v => { const q = fbm(v.x * 1.5 + t * 7 + v.z, v.y * 1.5 + v.z * 1.3 + t, 5), k = Math.abs(gur(v.x * 3 + t, v.z * 3 + v.y * 2) - 0.5), c = fbm(v.x * 7 + v.y * 5 + t, v.z * 7 - v.y * 4, 3);
      const r = 0.60 + 0.62 * q - 0.26 * k + 0.13 * c; return V(v.x * r, v.y * r * 0.72, v.z * r); };
    for (let i = 0; i < p.count; i++) {
      const v = V(p.getX(i), p.getY(i), p.getZ(i)).normalize(), a = V(-v.z, 0.001, v.x).normalize(), b = new T.Vector3().crossVectors(v, a), e = 0.022;
      const o = yer(v), q1 = yer(v.clone().addScaledVector(a, e).normalize()).sub(o), q2 = yer(v.clone().addScaledVector(b, e).normalize()).sub(o), no = q1.cross(q2).normalize(); if (no.dot(v) < 0) no.negate();
      p.setXYZ(i, o.x, o.y, o.z); n.setXYZ(i, no.x, no.y, no.z);
      const y = fbm(o.x * 6 + t, o.z * 6 + o.y * 5, 4), c = 0.45 + 0.95 * y, yo = yum(0.25, 0.8, no.y) * yum(0.38, 0.60, y);
      renk.push((0.27 * (1 - yo) + 0.13 * yo) * c, (0.25 * (1 - yo) + 0.25 * yo) * c, (0.23 * (1 - yo) + 0.09 * yo) * c);
    }
    g.setAttribute("color", new T.Float32BufferAttribute(renk, 3)); return g;
  }
  function sallan(mat, kod) {   // köşe hareketi: yosun ve balık. kod "transformed" değişkenini oynatır.
    mat.onBeforeCompile = s => { s.uniforms.uT = zaman; s.vertexShader = "uniform float uT;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n" + kod); };
    return mat;
  }
  function otGeo() {   // tek yaprak: aşağıdan yukarı daralan şerit
    const g = new T.PlaneGeometry(0.075, 1, 2, 12), p = g.attributes.position; g.translate(0, 0.5, 0);
    for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setX(i, p.getX(i) * (0.55 + 1.1 * Math.sin(Math.PI * Math.min(1, y * 0.9 + 0.08))) * (1 - 0.75 * y * y)); p.setZ(i, 0.03 * Math.sin(y * 9) * (Math.abs(p.getX(i)) > 0.01 ? 1 : 0)); }
    g.computeVertexNormals(); return g;
  }
  function balikGeo() {
    const g = new T.SphereGeometry(1, 28, 16), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), inc = x < 0 ? 1 - 0.80 * Math.pow(-x, 1.5) : 1 - 0.25 * x * x, dol = x < 0 ? Math.sqrt(1 / Math.max(0.25, 1 - x * x * 0.7)) : 1; p.setXYZ(i, x * 0.085, p.getY(i) * 0.021 * inc * dol, p.getZ(i) * 0.0095 * inc * dol); }
    g.computeVertexNormals();
    const yz = n => { const q = new T.Shape(); q.moveTo(n[0][0], n[0][1]); n.slice(1).forEach(k => q.lineTo(k[0], k[1])); q.closePath(); return new T.ShapeGeometry(q); };
    const par = [g, yz([[-0.074, 0.003], [-0.116, 0.027], [-0.100, 0], [-0.116, -0.027], [-0.074, -0.003]]), yz([[0.022, 0.018], [-0.006, 0.034], [-0.038, 0.013]]), yz([[-0.02, -0.014], [-0.04, -0.026], [-0.052, -0.008]])].map(q => q.toNonIndexed()), top = new T.BufferGeometry();
    for (const ad of ["position", "normal"]) top.setAttribute(ad, new T.Float32BufferAttribute(par.flatMap(q => [...q.attributes[ad].array]), 3));
    const y = top.attributes.position, r = []; for (let i = 0; i < y.count; i++) { const k = yum(-0.006, 0.012, y.getY(i)); r.push(0.62 - 0.50 * k, 0.70 - 0.50 * k, 0.72 - 0.47 * k); }
    top.setAttribute("color", new T.Float32BufferAttribute(r, 3)); return top;
  }

  // ---------------------------------------------------------------- kurulum
  S.kur = function (canvas, w, h, opt = {}) {
    suSisi();
    const r = new T.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
    r.setPixelRatio(1); r.setSize(w, h, false); r.outputColorSpace = T.LinearSRGBColorSpace; r.toneMapping = T.NoToneMapping; r.autoClear = false; r.localClippingEnabled = true;
    r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap;
    const sc = new T.Scene(), suT = new T.Color(opt.su || 0x0a4c66); sc.fog = new T.FogExp2(suT.clone(), opt.bulanik || 0.075);
    const dip = opt.dip || 8, dalga = opt.dalga === undefined ? 1 : opt.dalga, rr = rng(opt.tohum || 3);
    const tepe = (x, y) => (opt.tepeler || []).reduce((q, t) => q + t.yukseklik * Math.exp(-(((x - t.x) / t.en) ** 2) / 2 - (((y - t.y) / t.boy) ** 2) / 2), 0);
    const zemin = (x, z) => -dip + tepe(x, z) + dalga * (Math.sin(x * 0.35) * 0.18 + Math.cos(z * 0.27 + x * 0.1) * 0.22);

    // yansıma: metal ve camda suyun aydınlığı görünsün
    const pm = new T.PMREMGenerator(r), es = new T.Scene();
    es.add(new T.Mesh(new T.SphereGeometry(10, 32, 24), new T.ShaderMaterial({ side: T.BackSide, vertexShader: "varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: "varying vec3 p; void main(){ vec3 d = normalize(p); vec3 c = mix(vec3(.012,.045,.06), vec3(.05,.22,.30), smoothstep(-.5,.4,d.y)); c += vec3(.9,1.5,1.7)*smoothstep(.72,.95,d.y); gl_FragColor = vec4(c,1.); }" })));
    sc.environment = pm.fromScene(es, 0.02).texture;

    const gok = new T.HemisphereLight(0xb9dde6, 0x4a4f45, 0.75); sc.add(gok);
    // güneş: yukarıdan gelen ışık, suyun yüzeyindeki dalgaların ışık desenini (kostik) her şeyin üstüne düşürür
    const kosRT = new T.WebGLRenderTarget(1024, 1024, { type: T.HalfFloatType }); const GR = 17, GY = 34;
    const gunes = new T.SpotLight(0xf4f6ea, 1, 0, Math.atan(GR / GY), 0.35, 0); gunes.map = kosRT.texture; gunes.castShadow = true;
    gunes.shadow.mapSize.set(2048, 2048); gunes.shadow.camera.near = 8; gunes.shadow.camera.far = 60; gunes.shadow.bias = -0.0006; gunes.shadow.normalBias = 0.03; gunes.shadow.radius = 4;
    sc.add(gunes, gunes.target);
    const tamEkran = frag => { const m = new T.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: frag.u, vertexShader: "varying vec2 uv2; void main(){ uv2 = uv; gl_Position = vec4(position.xy,0.,1.); }", fragmentShader: "varying vec2 uv2;" + frag.f });
      const s = new T.Scene(), q = new T.Mesh(new T.PlaneGeometry(2, 2), m); q.frustumCulled = false; s.add(q); return { s, u: frag.u }; };
    const KOS = `float kos(vec2 p, float t){ mat2 m = mat2(1.6,1.2,-1.2,1.6); vec2 i = p; float c = 1.;
        for (int n = 0; n < 5; n++) { float q = t*(1. - 3.2/float(n+1)); i = p + vec2(cos(q - i.x) + sin(q + i.y), sin(q - i.y) + cos(q + i.x)); c += 1./length(vec2(p.x/(sin(i.x+q)/.006), p.y/(cos(i.y+q)/.006))); }
        c /= 5.; c = 1.17 - pow(c, 1.4); return pow(abs(c), 7.); }`;
    const kosP = tamEkran({ u: { t: zaman, orta: { value: new T.Vector2() }, ex: { value: new T.Vector2(1, 0) }, ey: { value: new T.Vector2(0, 1) } },
      f: `uniform float t; uniform vec2 orta, ex, ey; ${KOS}
        void main(){ vec2 w = orta + (uv2.x*2.-1.)*ex + (uv2.y*2.-1.)*ey; vec2 p = mod(w*1.15, 6.28318) - 250.;
          float a = kos(p, t*.55 + 23.); float yv = .55 + .45*sin(w.x*.31 + t*.2)*cos(w.y*.27 - t*.15);
          gl_FragColor = vec4(vec3(.42) + vec3(1.0,1.08,1.05)*min(a,2.2)*1.5*yv, 1.); }` });

    const kum = kumDokulari();
    const g = new T.PlaneGeometry(90, 90, 260, 260); g.rotateX(-Math.PI / 2); g.translate(15, 0, 12); const p = g.attributes.position, uv = g.attributes.uv, renk = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, zemin(x, z) + (fbm(x * 0.9, z * 0.9, 4) - 0.47) * 0.24); uv.setXY(i, x / 3.1, z / 3.1); const c = 0.62 + 0.75 * fbm(x * 0.22 + 5, z * 0.22, 4); renk.push(c, c * 0.985, c * 0.94); }
    g.setAttribute("color", new T.Float32BufferAttribute(renk, 3)); g.computeVertexNormals();
    const yer = new T.Mesh(g, new T.MeshStandardMaterial({ map: kum.renk, normalMap: kum.normal, normalScale: new T.Vector2(0.9, 0.9), roughness: 0.95, vertexColors: true, envMapIntensity: 0.35 })); yer.receiveShadow = true; sc.add(yer);

    const bos = opt.bosluk || [];   // [x, y, yarıçap]: kaya ve yosun konmayan yerler
    const yerBul = () => { for (let d = 0; d < 20; d++) { const x = -18 + rr() * 62, z = -20 + rr() * 58; if (!bos.some(([a, b, q]) => Math.hypot(x - a, z - b) < q)) return [x, z]; } return [-18, -20]; };
    const O = new T.Object3D(), kayaMat = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, envMapIntensity: 0.3 });
    for (let t = 0; t < 4; t++) {
      const n = 46, im = new T.InstancedMesh(kayaGeo(t + 1), kayaMat, n); im.castShadow = im.receiveShadow = true; im.frustumCulled = false;
      for (let i = 0; i < n; i++) { const [x, z] = yerBul(), b = rr() < 0.72 ? 0.07 + rr() * 0.16 : 0.28 + rr() * 0.5; O.position.set(x, zemin(x, z) + b * 0.12, z); O.rotation.set(rr() * 0.4, rr() * 6.3, rr() * 0.4); O.scale.set(b * (0.8 + rr() * 0.6), b * (0.7 + rr() * 0.5), b); O.updateMatrix(); im.setMatrixAt(i, O.matrix); }
      sc.add(im);
    }
    const salla = `{ vec4 q0 = instanceMatrix*vec4(0.,0.,0.,1.); float k = position.y*position.y; float f = q0.x*1.3 + q0.z*.9;
      transformed.x += k*(.22*sin(uT*.9 + f) + .07*sin(uT*2.1 + f*2. + position.y*3.)); transformed.z += k*.16*cos(uT*.7 + f*1.4); }`;
    const otMat = sallan(new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.7, side: T.DoubleSide, envMapIntensity: 0.4 }), salla), OT = 1500, ot = new T.InstancedMesh(otGeo(), otMat, OT); ot.frustumCulled = false; ot.receiveShadow = true;
    const rk = new T.Color(); let ob = [0, 0], boy = 1, ton = 0;
    for (let i = 0; i < OT; i++) { if (i % 15 === 0) { ob = yerBul(); boy = 0.25 + rr() * rr() * 1.1; ton = rr(); } const a = rr() * 6.3, q = rr() * (0.12 + boy * 0.22), x = ob[0] + Math.cos(a) * q, z = ob[1] + Math.sin(a) * q;
      O.position.set(x, zemin(x, z) - 0.03, z); O.rotation.set((rr() - 0.5) * 0.35, rr() * 6.3, (rr() - 0.5) * 0.35); O.scale.set(0.5 + boy * 0.7, boy * (0.6 + rr() * 0.6), 1); O.updateMatrix(); ot.setMatrixAt(i, O.matrix);
      rk.setHSL(0.20 + 0.13 * ton + rr() * 0.02, 0.55, 0.13 + rr() * 0.11); ot.setColorAt(i, rk); }
    sc.add(ot);

    // balık sürüsü: aracın uzağında döner
    const BN = opt.balik === false ? 0 : 46, bMat = sallan(new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.32, metalness: 0.35, side: T.DoubleSide, envMapIntensity: 0.9 }),
      `{ float f = float(gl_InstanceID)*1.7; transformed.z += .022*sin(uT*9. + f - position.x*32.)*smoothstep(.05,-.12,position.x); }`);
    const balik = new T.InstancedMesh(balikGeo(), bMat, Math.max(1, BN)); balik.frustumCulled = false; balik.count = BN; sc.add(balik);
    const bT = Array.from({ length: BN }, () => [rr() * 6.3, 2.6 + rr() * 2.0, (rr() - 0.5) * 1.1, 0.8 + rr() * 0.7]);

    // yüzey (alttan): dalgalı parlaklık, tam tepede açık gökyüzü penceresi
    const yuzey = new T.Mesh(new T.PlaneGeometry(160, 160), new T.ShaderMaterial({ side: T.DoubleSide, transparent: true, depthWrite: false, uniforms: { t: zaman, su: { value: suT }, yog: { value: 0.075 }, isikG: { value: 1 } },
      vertexShader: "varying vec3 w; void main(){ vec4 q = modelMatrix*vec4(position,1.); w = q.xyz; gl_Position = projectionMatrix*viewMatrix*q; }",
      fragmentShader: `uniform float t,yog,isikG; uniform vec3 su; varying vec3 w; ${GLSL_GUR} ${SU_GLSL}
        void main(){ vec3 d = w - cameraPosition; float u = length(d); d /= u;
          float a = gur3(vec3(w.xz*.9, t*.55)) + .5*gur3(vec3(w.xz*2.3 + 7., t*.9)), b = gur3(vec3(w.xz*.9 + 31., t*.55)) + .5*gur3(vec3(w.xz*2.3 + 47., t*.9));
          vec3 n = normalize(vec3((a-.75)*.55, 1., (b-.75)*.55)); float c = abs(dot(d,n)), pen = smoothstep(.52,.80,c);
          vec3 r = suRengi(vec3(d.x,-abs(d.y)*.3,d.z), su)*1.25; r = mix(r, vec3(.62,.93,1.)*1.55*isikG, pen); r += vec3(.8,1.,1.)*pow(max(0., 1. - abs(a-b)*5.), 6.)*.30*isikG*smoothstep(.2,.6,c);
          vec3 s = exp(-vec3(1.95,.86,.72)*yog*u*.8); gl_FragColor = vec4(r*s + suRengi(d, su)*(1.-s), 1.); }` }));
    yuzey.rotation.x = -Math.PI / 2; yuzey.renderOrder = -5; sc.add(yuzey);
    // arka plan küresi
    const arka = new T.Mesh(new T.SphereGeometry(70, 32, 24), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: { su: { value: suT } }, vertexShader: "varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: `uniform vec3 su; varying vec3 d; ${SU_GLSL} void main(){ gl_FragColor = vec4(suRengi(normalize(d), su), 1.); }` })); arka.renderOrder = -10; sc.add(arka);
    // ışık sütunları
    const huzmeler = new T.Group(), hzMat = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { t: zaman, g: { value: 1 } },
      vertexShader: "attribute float f; varying vec2 q; varying float ff; varying float uz; void main(){ q = uv; ff = f; vec4 m = modelViewMatrix*vec4(position,1.); uz = -m.z; gl_Position = projectionMatrix*m; }",
      fragmentShader: "uniform float t,g; varying vec2 q; varying float ff,uz; void main(){ float x = clamp(abs(q.x-.5)*2.,0.,1.); float a = pow(1.-x,2.2)*smoothstep(0.,.75,q.y)*(1.-.25*q.y); a *= .35+.65*pow(.5+.5*sin(t*.45+ff*9.),2.); a *= smoothstep(1.5,5.,uz)*exp(-uz*.05); gl_FragColor = vec4(vec3(.45,.86,1.)*max(a,0.)*.075*g,1.); }" });
    for (let i = 0; i < 34; i++) { const q = new T.PlaneGeometry(0.5 + rr() * 1.8, dip * 1.15); q.translate(0, -dip * 0.56, 0); q.setAttribute("f", new T.Float32BufferAttribute([0, 0, 0, 0].fill(rr()), 1)); const m = new T.Mesh(q, hzMat); m.userData = [rr() * 26 - 13, rr() * 26 - 13]; m.rotation.set(0, rr() * 3.1, 0.20 + rr() * 0.07); huzmeler.add(m); }
    sc.add(huzmeler);
    // askıdaki parçacıklar: aracın çevresindeki 14 m'lik kutuda sonsuz tekrar eder
    const pn = 5200, pa = [], pb = []; for (let i = 0; i < pn; i++) { pa.push(rr() * 14, rr() * 14, rr() * 14); pb.push(0.4 + rr() * rr() * 1.7); }
    const pg = new T.BufferGeometry(); pg.setAttribute("position", new T.Float32BufferAttribute(pa, 3)); pg.setAttribute("b", new T.Float32BufferAttribute(pb, 1));
    const toz = new T.Points(pg, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: zaman, olc: { value: h }, orta: { value: V(0, 0, 0) }, gun: { value: 1 }, tepe: { value: V(0, 0, 0) }, yon: { value: V(1, 0, 0) }, guc: { value: 0 }, dip: { value: -dip } },
      vertexShader: `attribute float b; uniform float t,olc,gun,guc,dip; uniform vec3 orta,tepe,yon; varying float a; varying vec3 rk;
        void main(){ vec3 p = position + vec3(t*.05, -t*.018*b, t*.03) + .12*vec3(sin(t*.4+position.y*3.), cos(t*.33+position.x*2.), sin(t*.37+position.z*3.)); p = mod(p - orta + 7., 14.) - 7. + orta;
          vec4 m = viewMatrix*vec4(p,1.); float u = -m.z; gl_Position = projectionMatrix*m; gl_PointSize = clamp(b*.0085*olc/max(u,.3), 1., 13.);
          vec3 r = p - tepe; float q = dot(r,yon), k = q > .05 ? (1.-smoothstep(.2,.46,length(r-yon*q)/q))/(1.+.7*q*q) : 0.;
          rk = vec3(.42,.80,.90)*.22*gun + vec3(1.,.88,.66)*k*guc*2.6; a = smoothstep(.25,1.1,u)*exp(-u*.17)*step(p.y,-.03)*step(dip,p.y); }`,
      fragmentShader: "varying float a; varying vec3 rk; void main(){ float d = length(gl_PointCoord-.5)*2.; gl_FragColor = vec4(rk*a*pow(max(0.,1.-d),1.4),1.); }" })); toz.frustumCulled = false; toz.renderOrder = 9; sc.add(toz);

    // görev alanı: kareler, obje, şamandıra, kablo
    const turuncu = std(0xff6a13, 0.45), ip = std(0xe8dcc0, 0.8);
    for (const [kx, ky] of (opt.kareler || [])) {
      const ks = [[-2, -2], [2, -2], [2, 2], [-2, 2]];
      for (const [dx, dy] of ks) { const s = new T.Mesh(new T.SphereGeometry(0.17, 28, 20), turuncu); s.position.set(kx + dx, 0.02, ky + dy); s.castShadow = true; sc.add(s);
        const z = zemin(kx + dx, ky + dy), c = new T.Mesh(new T.CylinderGeometry(0.008, 0.008, -z, 8), ip); c.position.set(kx + dx, z / 2, ky + dy); sc.add(c); const ag = new T.Mesh(new T.CylinderGeometry(0.11, 0.13, 0.12, 20), std(0x6d6f70, 0.9)); ag.position.set(kx + dx, z + 0.06, ky + dy); ag.castShadow = true; sc.add(ag); }
      ks.forEach(([a, b], i) => { const [c, d] = ks[(i + 1) % 4], e = new T.Mesh(new T.CylinderGeometry(0.018, 0.018, 4, 8), turuncu); e.position.set(kx + (a + c) / 2, -0.03, ky + (b + d) / 2); if (a !== c) e.rotation.z = Math.PI / 2; else e.rotation.x = Math.PI / 2; sc.add(e); });
    }
    let obje = null;
    if (opt.obje) {
      const t = yaziDoku(256, 256, (q, a) => { for (let i = 0; i < 8; i++) { q.fillStyle = i % 2 ? "#f1efe9" : "#cf2126"; q.fillRect(i * 32, 0, 32, a); } });
      obje = new T.Mesh(yuvarlakKutu(0.8, 0.07, 0.8, 0.05, 0.01), [std(0xffffff, 0.5, 0, { map: t }), std(0xcf2126, 0.5)]); const ug = obje.geometry.attributes.uv; for (let i = 0; i < ug.count; i++) ug.setXY(i, ug.getX(i) / 0.8 + 0.5, ug.getY(i) / 0.8 + 0.5);
      obje.position.set(opt.obje[0], zemin(...opt.obje) + 0.2, opt.obje[1]); obje.rotation.set(0.10, 0.35, -0.07); obje.castShadow = obje.receiveShadow = true; sc.add(obje);
    }
    // tespit dersinin yanıltıcısı: turuncu süngerle kaplı kaya
    const sunger = new T.Mesh(kayaGeo(7), new T.MeshStandardMaterial({ color: 0xe2521c, roughness: 0.9, envMapIntensity: 0.3 })); sunger.castShadow = sunger.receiveShadow = true; sunger.visible = false; sc.add(sunger);
    const sam = new T.Group(), sm = (geo, m, y) => { const q = new T.Mesh(geo, m); q.position.y = y; q.castShadow = true; sam.add(q); return q; };
    sm(new T.CylinderGeometry(0.24, 0.20, 0.2, 40), std(0xffb400, 0.4), 0); sm(new T.TorusGeometry(0.235, 0.03, 14, 48), std(0x1a1d22, 0.6), 0).rotation.x = Math.PI / 2; sm(new T.CylinderGeometry(0.10, 0.10, 0.12, 28), std(0xf0f0ec, 0.4), 0.15); sm(new T.CylinderGeometry(0.012, 0.012, 0.5, 10), std(0x20242a, 0.5), 0.42);
    const samL = new T.MeshStandardMaterial({ color: 0x220000, emissive: 0xff3020, emissiveIntensity: 2 }); sm(new T.SphereGeometry(0.03, 16, 12), samL, 0.69); sc.add(sam);
    const kablo = new T.Mesh(new T.BufferGeometry(), std(0xffc21a, 0.5)); kablo.castShadow = true; sc.add(kablo);

    const arac = aracYap(opt.itici); sc.add(arac, arac.userData.huzme);
    const kam = new T.PerspectiveCamera(42, w / h, 0.05, 160);
    // çizim hedefleri ve son işlem (parıltı, ton, kenar koyuluğu, ince gren)
    const hedef = (a, b, ms) => new T.WebGLRenderTarget(a, b, { type: T.HalfFloatType, samples: ms || 0 });
    const son = tamEkran({ u: { a: { value: null }, p1: { value: null }, p2: { value: null }, t: zaman, en: { value: w / h }, poz: { value: 1.25 }, kk: { value: 0 } },
      f: `uniform sampler2D a,p1,p2; uniform float t,en,poz,kk;
        vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
        void main(){ vec3 c = texture2D(a,uv2).rgb + texture2D(p1,uv2).rgb*.10 + texture2D(p2,uv2).rgb*.13; vec2 q = (uv2-.5)*vec2(min(en,1.6),1.);
          c *= poz*(1. - (.34+.35*kk)*smoothstep(.28,1.05,length(q))); c = aces(c); float l = dot(c,vec3(.3,.59,.11)); c = mix(vec3(l),c,1.08); c = pow(c,vec3(1./2.2));
          float n = fract(sin(dot(gl_FragCoord.xy + fract(t)*61., vec2(12.9898,78.233)))*43758.5453); c += (n-.5)*(.012+.03*kk); gl_FragColor = vec4(c,1.); }` });
    const esik = tamEkran({ u: { a: { value: null } }, f: "uniform sampler2D a; void main(){ vec3 c = min(texture2D(a,uv2).rgb, vec3(8.)); float l = max(c.r,max(c.g,c.b)); gl_FragColor = vec4(c*smoothstep(.75,1.8,l),1.); }" });
    const bula = tamEkran({ u: { a: { value: null }, d: { value: new T.Vector2() } }, f: "uniform sampler2D a; uniform vec2 d; void main(){ vec3 c = vec3(0.); float s = 0.; for (int i=-6;i<=6;i++){ float g = exp(-float(i*i)/14.); c += texture2D(a,uv2+d*float(i)).rgb*g; s += g; } gl_FragColor = vec4(c/s,1.); }" });
    Object.assign(S, { r, sc, kam, arac, sam, samL, kablo, w: 0, h: 0, dip, zemin, obje, objeYer: obje && [obje.position.clone(), obje.rotation.clone()], sunger, renkKaybi: opt.renkKaybi || null, samandiraYer: opt.samandira || null, suT, gok, gunes, kosRT, kosP, GR, GY, balik, bT, yuzey, huzmeler, hzMat, toz, hedef, son, esik, bula, tk: new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), O, HD: {},
      balikYer: opt.balikYer || null, yog: opt.bulanik || 0.075, isikKat: opt.gun === undefined ? 1 : opt.gun });
    S.boyut(w, h);
  };

  S.boyut = function (w, h) { if (S.w === w && S.h === h) return; S.r.setSize(w, h, false); S.w = w; S.h = h; };
  function hedefAl(ad, w, h) {
    const k = S.HD[ad]; if (k && k.w === w && k.h === h) return k;
    if (k) [k.ana, k.b1, k.b2, k.c1, k.c2].forEach(q => q.dispose());
    const a = Math.max(2, w >> 2), b = Math.max(2, h >> 2), c = Math.max(2, w >> 4), d = Math.max(2, h >> 4);
    return S.HD[ad] = { w, h, ana: S.hedef(w, h, 4), b1: S.hedef(a, b), b2: S.hedef(a, b), c1: S.hedef(c, d), c2: S.hedef(c, d) };
  }

  // Su gün ışığını yutar: araç kamerası derinde ancak aracın kendi ışığıyla görür. Dış görünüm anlatım içindir, daha aydınlıktır.
  function ortam(derinlik, goz, kis = 1) {
    const k = goz ? Math.exp(-0.62 * Math.max(0, derinlik)) : 1, g = S.isikKat * kis;
    S.gok.intensity = 0.62 * g * k; S.gunes.intensity = 1.9 * g * k; S.sc.environment && (S.arac.userData.M.metal.envMapIntensity = 1);
    if (S.renkKaybi) {   // her rengin sönme katsayısı (1/m): gün ışığı derine indikçe kırmızısını yitirir
      const [a, b, c] = S.renkKaybi.map(q => Math.exp(-q * Math.max(0, derinlik))); S.gokR = S.gokR || S.gok.color.clone(); S.gunR = S.gunR || S.gunes.color.clone(); const f = new T.Color(a, b, c);
      S.gok.color.copy(S.gokR).multiply(f); S.gunes.color.copy(S.gunR).multiply(f); if (goz) { S.gok.intensity = 0.95 * g; S.gunes.intensity = 1.9 * g; } }
    S.sc.fog.color.copy(S.suT).multiplyScalar((goz ? 0.9 * (S.renkKaybi ? Math.exp(-0.16 * Math.max(0, derinlik)) : k) : 1) * g); S.sc.fog.density = S.yog * (goz ? 1.15 : 1);
    S.yuzey.material.uniforms.su.value = S.sc.fog.color; S.yuzey.material.uniforms.isikG.value = g * k; S.sc.children.forEach(q => { if (q.renderOrder === -10) q.material.uniforms.su.value = S.sc.fog.color; });
    S.hzMat.uniforms.g.value = g * k; S.toz.material.uniforms.gun.value = g * k;
  }

  function cek(ad, kam, x, y, w, h, kk, poz) {   // sahneyi çiz, parıltıyı ekle, tuvalde (x, y sol-üst) yerine koy
    const { r } = S, H = hedefAl(ad, w, h), tam = (p, u, rt) => { Object.keys(u).forEach(k => (p.u[k].value = u[k])); r.setRenderTarget(rt); r.render(p.s, S.tk); };
    kam.aspect = w / h; kam.updateProjectionMatrix(); S.toz.material.uniforms.olc.value = h;
    r.setScissorTest(false); r.setRenderTarget(H.ana); r.clear(); r.render(S.sc, kam);
    tam(S.esik, { a: H.ana.texture }, H.b1); tam(S.bula, { a: H.b1.texture, d: new T.Vector2(1 / H.b1.width, 0) }, H.b2); tam(S.bula, { a: H.b2.texture, d: new T.Vector2(0, 1 / H.b1.height) }, H.b1);
    tam(S.bula, { a: H.b1.texture, d: new T.Vector2(1 / H.c1.width, 0) }, H.c1); tam(S.bula, { a: H.c1.texture, d: new T.Vector2(0, 1 / H.c1.height) }, H.c2);
    r.setRenderTarget(null); const yy = S.h - y - h; r.setViewport(x, yy, w, h); r.setScissor(x, yy, w, h); r.setScissorTest(true);
    tam(S.son, { a: H.ana.texture, p1: H.b1.texture, p2: H.c2.texture, en: w / h, kk: kk ? 1 : 0, poz: poz || 1.25 }, null); r.setScissorTest(false); r.setViewport(0, 0, S.w, S.h);
  }

  const KAMERA = {   // araç eksenlerinde: [ileri, sağ, yukarı] kamera yeri ve bakılan nokta, görüş açısı, yavaş süzülme
    takip: { k: [-1.75, 1.65, 0.62], b: [0.95, 0.10, -0.40], a: 46 }, yan: { k: [0.1, 2.5, 0.25], b: [0.55, 0, -0.2], a: 42 }, on: { k: [2.1, 1.25, -0.05], b: [0.1, 0, -0.02], a: 38 },
    yakin: { k: [0.95, 1.05, 0.42], b: [0.02, 0, 0.0], a: 36 }, arka: { k: [-1.7, 0.75, 0.55], b: [0.6, 0, -0.25], a: 46 }, ust: { k: [-0.35, 0.0, 5.6], b: [0.25, 0, 0], a: 44 }, genis: { k: [-3.4, -3.9, 1.5], b: [1.2, 0.3, -0.6], a: 46 },
  };
  const D2 = Math.PI / 180;

  // d: {x, y, z, yaw, pitch, roll}; isik 0..1; inset: {x, y, w, h}; kk: {hedef: canvas}; ek: {motor: [...], dikey, led, kam: özel}
  S.ciz = function (d, isik, kamMod, inset, kk, t = 0, ek = {}) {
    const { arac, kam, r } = S, u = arac.userData; zaman.value = t;
    // suda duran araç hiç kıpırdamaz görünmesin: kayıttaki yeri değiştirmeyen küçük salınım
    // kayıttaki 0 m aracın ortasıdır; sudan 1 kg hafif araç yüzeyde neredeyse tümüyle batık durur, yalnız üstü su hizasına gelir
    const sal = ek.sabit ? 0 : 1, px = d.x, py = -Math.max(d.z, 0.245) + sal * 0.012 * Math.sin(t * 0.9), pz = d.y;
    arac.position.set(px, py, pz); arac.rotation.set(D2 * ((d.roll || 0) + sal * 0.8 * Math.sin(t * 0.7 + 1)), -D2 * (d.yaw || 0), D2 * (-(d.pitch || 0) + sal * 0.7 * Math.sin(t * 0.83)), "YXZ"); arac.updateMatrixWorld(true);
    if (S.obje) { const q = ek.obje; if (q) { S.obje.position.set(q[0], q[2] === null ? S.zemin(q[0], q[1]) + 0.2 : -q[2], q[1]); S.obje.rotation.set(0, -D2 * (q[3] || 0), q[4] ? D2 * q[4] : 0, "YXZ"); } else { S.obje.position.copy(S.objeYer[0]); S.obje.rotation.copy(S.objeYer[1]); } S.obje.updateMatrixWorld(true); }
    S.sunger.visible = !!ek.sunger; if (ek.sunger) { const [a, b, c] = ek.sunger; S.sunger.position.set(a, S.zemin(a, b) + c * 0.12, b); S.sunger.rotation.set(0.1, a + b, 0.05); S.sunger.scale.set(c * 1.1, c * 0.8, c); }
    // pervaneler
    const mot = ek.motor || [], dik = ek.dikey === undefined ? 0.25 : ek.dikey;
    const dondur = (q, v, i) => { q.per.rotation.y = v * t * 46 + i; const hz = Math.min(1, Math.abs(v) * 2.2); q.disk.material.opacity = 0.07 * hz; };
    u.it.forEach((q, i) => dondur(q, mot[i] || 0, i)); u.dikey.forEach((q, i) => dondur(q, dik, i));
    // izler (yolun geçtiği yer) ve hayalet (aracın kendini sandığı yer)
    if (S.izGrup) { S.izGrup.children.slice().forEach(m => { m.geometry.dispose(); S.izGrup.remove(m); }); } else { S.izGrup = new T.Group(); S.sc.add(S.izGrup); S.izMat = {}; }
    for (const z of ek.izler || []) { if (z.pts.length < 2) continue; const m = S.izMat[z.renk] || (S.izMat[z.renk] = new T.MeshBasicMaterial({ color: new T.Color(z.renk).multiplyScalar(1.5), transparent: true, opacity: 0.85 })), P = z.pts.map(p => V(p[0], -Math.max(p[2], 0.245) - 0.16, p[1]));
      S.izGrup.add(new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(P), Math.min(1400, P.length * 3), z.kalin || 0.015, 6), m)); }
    if (ek.hayalet && !S.hayalet) { const g = new T.Group(), hm = new T.MeshBasicMaterial({ color: new T.Color(0xffa62b).multiplyScalar(0.9), transparent: true, opacity: 0.34, depthWrite: false, blending: T.AdditiveBlending }), ters = arac.matrixWorld.clone().invert();
      [u.M.sari, u.M.plaka].forEach(mm => arac.traverse(q => { if (q.isMesh && (q.material === mm || (Array.isArray(q.material) && q.material.includes(mm)))) { const c = new T.Mesh(q.geometry, hm); c.matrixAutoUpdate = false; c.matrix.copy(ters).multiply(q.matrixWorld); g.add(c); } }));
      S.hayalet = g; S.sc.add(g); }
    if (S.hayalet) { const h = ek.hayalet; S.hayalet.visible = !!h && Math.hypot(h.x - d.x, h.y - d.y, h.z - d.z) > 0.15; if (h) { S.hayalet.position.set(h.x, -Math.max(h.z, 0.245) + sal * 0.012 * Math.sin(t * 0.9 + 1), h.y); S.hayalet.rotation.set(0, -D2 * (h.yaw || 0), 0); } }
    // itici okları: her yatay iticinin itiş yönü ve gücü
    if (!S.okGrup) { S.okGrup = new T.Group(); S.sc.add(S.okGrup); S.oklar = ["onsol", "onsag", "arkasol", "arkasag"].map((ad, i) => { const g = new T.Group(), m = new T.MeshBasicMaterial({ color: 0x5aa9ff }), a = new T.Mesh(new T.CylinderGeometry(0.022, 0.022, 1, 14), m), b = new T.Mesh(new T.ConeGeometry(0.062, 0.15, 20), m); g.add(a, b); g.userData = { ad, a, b, m, yan: [1, -1, -1, 1][i] }; S.okGrup.add(g); return g; }); }
    S.okGrup.visible = !!ek.oklar; if (ek.oklar) S.oklar.forEach((g, i) => { const v = mot[i] || 0, L = 0.62 * Math.abs(v); g.visible = L > 0.02; const { ad, a, b, m, yan: ya } = g.userData, y3 = V(Math.SQRT1_2 * Math.sign(v), 0, Math.SQRT1_2 * ya * Math.sign(v)).transformDirection(arac.matrixWorld);
      g.position.copy(V(...u.YOL[ad]).applyMatrix4(arac.matrixWorld)).y += 0.32; g.quaternion.setFromUnitVectors(V(0, 1, 0), y3); a.scale.y = L; a.position.y = L / 2; b.position.y = L + 0.07; m.color.set(v > 0 ? 0x6ab4ff : 0xff9a3c).multiplyScalar(1.5); });
    const led = ek.led || {}, yan = 0.5 + 0.5 * Math.sign(Math.sin(t * 7)); u.ledler.jetson.emissiveIntensity = led.jetson === false ? 0 : 5; u.ledler.jetson2.emissiveIntensity = led.jetson === false ? 0 : 6 * yan; u.ledler.stm.emissiveIntensity = 5; u.ledler.stm2.emissiveIntensity = led.alarm ? 14 * yan : 0;
    u.miknatis.position.y = ek.miknatis || 0;
    // ışık
    const tp = V(0.375, -0.085, 0).applyMatrix4(arac.matrixWorld), yo = V(4, -1.62, 0).applyMatrix4(arac.matrixWorld).sub(tp).normalize();
    u.isik.intensity = 34 * isik; u.lens.emissiveIntensity = 9 * isik; const hu = u.huzme.material.uniforms; hu.guc.value = isik; hu.tepe.value.copy(tp); hu.yon.value.copy(yo); hu.dip.value = S.zemin(px + yo.x * 3, pz + yo.z * 3); u.huzme.position.copy(tp).addScaledVector(yo, 3);
    const tu = S.toz.material.uniforms; tu.orta.value.set(px, py, pz); tu.tepe.value.copy(tp); tu.yon.value.copy(yo); tu.guc.value = isik;
    // güneş aracı izler; kostik deseni dünyaya sabit kalır
    S.gunes.position.set(px + 1.5 - 7, S.GY, pz - 5); S.gunes.target.position.set(px + 1.5, 0, pz); S.gunes.target.updateMatrixWorld(); S.gunes.updateMatrixWorld();
    const yv = S.gunes.target.position.clone().sub(S.gunes.position), uz = yv.length(); yv.normalize(); const sx = new T.Vector3().crossVectors(yv, V(0, 1, 0)).normalize(), sy = new T.Vector3().crossVectors(sx, yv), R = Math.tan(S.gunes.angle) * uz;
    const ku = S.kosP.u; ku.orta.value.set(px + 1.5, pz); ku.ex.value.set(sx.x * R, sx.z * R); ku.ey.value.set(sy.x * R, sy.z * R); r.setRenderTarget(S.kosRT); r.render(S.kosP.s, S.tk); r.setRenderTarget(null);
    S.huzmeler.children.forEach(m => { const [a, b] = m.userData, q = (v, o) => o + ((v - o + 13) % 26 + 26) % 26 - 13; m.position.set(q(a, px), 0, q(b, pz)); });
    // balıklar
    const by = S.balikYer || [px + 7.5, pz - 1.5, py + 0.1];
    S.bT.forEach(([f, rad, yk, hz], i) => { const a = f * 0.35 + t * 0.11 * (0.9 + 0.1 * hz) + Math.sin(t * 0.3 + f) * 0.05, q = rad * (1 + 0.12 * Math.sin(t * 0.5 + f * 3)); S.O.position.set(by[0] + Math.cos(a) * q, by[2] + yk * 0.8 + 0.1 * Math.sin(t * 0.8 + f), by[1] + Math.sin(a) * q); S.O.rotation.set(0, -a - Math.PI / 2, 0); S.O.scale.setScalar(hz); S.O.updateMatrix(); S.balik.setMatrixAt(i, S.O.matrix); }); S.balik.instanceMatrix.needsUpdate = true;
    // şamandıra ve kablo
    const sy0 = ek.sam ? [d.x + ek.sam[0], d.y + ek.sam[1]] : S.samandiraYer || [d.x - 3.0, d.y + 1.6]; S.sam.position.set(sy0[0], 0.04 + 0.03 * Math.sin(t * 1.3), sy0[1]); S.sam.rotation.set(0.05 * Math.sin(t * 1.1), 0, 0.05 * Math.cos(t * 0.9)); S.samL.emissiveIntensity = Math.sin(t * 4) > 0.6 ? 12 : 0.6;
    const bagl = V(-0.30, 0.10, 0.02).applyMatrix4(arac.matrixWorld), geri = V(-0.75, 0.22, 0.05).applyMatrix4(arac.matrixWorld), ust = V(sy0[0], -0.05, sy0[1]), orta = geri.clone().lerp(ust, 0.55); orta.y -= 0.35 + d.z * 0.07; orta.x += 0.12 * Math.sin(t * 0.5);
    S.kablo.geometry.dispose(); S.kablo.geometry = new T.TubeGeometry(new T.CatmullRomCurve3([bagl, geri, orta, ust]), 70, ek.sam ? 0.012 : 0.0085, 8); S.kablo.visible = !ek.kablosuz;

    // röntgen (0..1): köpük ve yan plakalar saydamlaşır
    const x = ek.rontgen || 0; for (const m of [u.M.sari, u.M.plaka]) { if (m.transparent !== x > 0.01) { m.transparent = x > 0.01; m.needsUpdate = true; } m.opacity = 1 - 0.90 * x; m.depthWrite = x < 0.5; }
    u.yaz.forEach(m => (m.opacity = 1 - 0.93 * x)); const ak = ek.akis || {};
    for (const q in u.yollar) { const m = u.yollar[q], g = ak[q]; m.visible = g !== undefined; if (g !== undefined) { m.material.uniforms.g.value = typeof g === "number" ? g : g.g; m.material.uniforms.hiz.value = typeof g === "number" ? 1 : g.hiz; } }
    u.suM.visible = !!ek.su; if (ek.su) { const y = -0.079 + 0.158 * ek.su, n = V(0, -1, 0), q = arac.position.y + 0.035 + y; u.suM.material.clippingPlanes = [new T.Plane(n, q)]; }
    // kamera
    const c = ek.kam || KAMERA[kamMod] || KAMERA.takip, yw = D2 * (d.yaw || 0), fx = Math.cos(yw), fz = Math.sin(yw), suz = ek.sabit ? 0 : 1;
    const yerel = ([i, s, y]) => V(px + i * fx - s * fz, py + y, pz + i * fz + s * fx);
    const don = c.don || 0, ks = (c.k || [-2, 1, 1]).slice(); if (don) { const [i, s] = ks, a = don * t; ks[0] = i * Math.cos(a) - s * Math.sin(a); ks[1] = i * Math.sin(a) + s * Math.cos(a); }
    kam.up.set(0, 1, 0); if (kamMod === "ust" && !ek.kam) kam.up.set(fx, 0, fz);
    kam.position.copy(yerel([ks[0] + suz * 0.06 * Math.sin(t * 0.23), ks[1] + suz * 0.06 * Math.cos(t * 0.19), ks[2] + suz * 0.04 * Math.sin(t * 0.31)])); kam.fov = c.a;
    const yerY = S.zemin(kam.position.x, kam.position.z) + 0.35; if (kam.position.y < yerY) kam.position.y = yerY; if (kamMod !== "ust" && kam.position.y > -0.25) kam.position.y = -0.25;
    if (kamMod === "ust" && !ek.kam) { const h0 = c.k[2], h = Math.min(h0, -0.35 - py); kam.position.y = py + h; kam.fov = 2 / D2 * Math.atan(Math.tan(c.a * D2 / 2) * h0 / h); }   // üstten bakış suyun içinde kalır
    kam.lookAt(yerel(c.b || [0, 0, 0])); const icten = kamMod === "arac";
    if (c.w) { kam.position.set(c.w[0], -c.w[2], c.w[1]); kam.up.set(0, 1, 0); kam.lookAt(V(c.wb[0], -c.wb[2], c.wb[1])); }   // dünyaya sabit kamera: [x, y, derinlik]
    const goz = (ad, x, y, w, h) => { S.izGrup.visible = false; S.okGrup.visible = false; const hg = S.hayalet && S.hayalet.visible; if (hg) S.hayalet.visible = false; ortam(d.z, true); u.huzme.visible = false; u.tup.visible = false; cek(ad, u.kam, x, y, w, h, true, 1.35); u.huzme.visible = true; u.tup.visible = true; S.izGrup.visible = true; S.okGrup.visible = !!ek.oklar; if (hg) S.hayalet.visible = true; };
    if (icten) goz("goz", 0, 0, S.w, S.h); else { ortam(d.z, false, 1 - 0.66 * (ek.rontgen || 0)); cek("ana", kam, 0, 0, S.w, S.h, false); }
    const pen = icten ? null : inset; if (pen) goz("pen", pen.x, pen.y, pen.w, pen.h);
    if (kk && kk.hedef) { const q = pen || { x: 0, y: 0, w: S.w, h: S.h }; kk.hedef.getContext("2d").drawImage(r.domElement, q.x, q.y, q.w, q.h, 0, 0, kk.hedef.width, kk.hedef.height); }
  };
  // parçanın son çizilen karedeki ekran yeri (piksel); etiketler buna bağlanır
  S.nokta = function (ad) { const v = (Array.isArray(ad) ? V(ad[0], -ad[2], ad[1]) : V(...S.arac.userData.YOL[ad]).applyMatrix4(S.arac.matrixWorld)).project(S.kam); return [(v.x + 1) / 2 * S.w, (1 - v.y) / 2 * S.h, v.z < 1]; };
  // objenin araç kamerasındaki çerçevesi [x, y, en, boy] (0..1); görünmüyorsa null. Eğitim etiketleri buradan gelir.
  S.objeKutu = function () {
    const k = S.arac.userData.kam; k.aspect = 16 / 9; k.updateProjectionMatrix(); k.updateMatrixWorld(true); const X = [], Y = []; let n = 0;
    for (let i = 0; i <= 16; i++) for (let j = 0; j <= 16; j++) for (const c of [-0.035, 0.035]) { const v = V(i * 0.05 - 0.4, c, j * 0.05 - 0.4).applyMatrix4(S.obje.matrixWorld); n++; if (v.clone().applyMatrix4(k.matrixWorldInverse).z > -0.05) continue; v.project(k); if (Math.abs(v.x) <= 1 && Math.abs(v.y) <= 1) { X.push((v.x + 1) / 2); Y.push((1 - v.y) / 2); } }
    if (X.length < 0.15 * n) return null;   // çok azı görünüyorsa etiketleme
    const x = Math.min(...X), y = Math.min(...Y); return [x, y, Math.max(...X) - x, Math.max(...Y) - y];
  };
  S.KAMERA = KAMERA;
  window.SAHNE3D2 = S;
})();
