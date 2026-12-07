from pathlib import Path
import json


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAP_DIR = PROJECT_ROOT / "02_Stazene_podklady"
TUN_DIR = next(p for p in MAP_DIR.iterdir() if p.is_dir() and p.name.endswith("_7z"))

OK_FILE = MAP_DIR / "OKSkodn___S.4326"
TUN_FILE = TUN_DIR / "Felda50MPI" / "50.TUN"
OUT_DIR = PROJECT_ROOT / "05_Vizualizace_3D"
OUT_FILE = OUT_DIR / "felicia_mapa_3d.html"

MAP_OFFSET = 0x11EAC
RPM_AXIS_OFFSET = 0x1099A
LOAD_AXIS_OFFSET = 0x107A1
ROWS = 16
COLS = 16


def u16le(data, offset):
    return data[offset] | (data[offset + 1] << 8)


def axis8(data, offset):
    count = data[offset]
    return list(data[offset + 1 : offset + 1 + count])


def axis16(data, offset):
    count = u16le(data, offset)
    return [u16le(data, offset + 2 + index * 2) for index in range(count)]


def read_map(path):
    data = path.read_bytes()
    values = []
    for row in range(ROWS):
        row_values = []
        for col in range(COLS):
            offset = MAP_OFFSET + ((row * COLS + col) * 2)
            row_values.append(u16le(data, offset))
        values.append(row_values)
    return values


def pct_diff(original, tuned):
    diff = []
    for row in range(ROWS):
        out_row = []
        for col in range(COLS):
            base = original[row][col]
            out_row.append(0 if base == 0 else ((tuned[row][col] - base) / base) * 100)
        diff.append(out_row)
    return diff


def changed_mask(original, tuned):
    return [[original[r][c] != tuned[r][c] for c in range(COLS)] for r in range(ROWS)]


def write_html(original, tuned, rpm_axis, load_axis):
    diff = pct_diff(original, tuned)
    mask = changed_mask(original, tuned)

    payload = {
        "offset": MAP_OFFSET,
        "rows": ROWS,
        "cols": COLS,
        "rpmAxis": rpm_axis,
        "loadAxis": load_axis,
        "original": original,
        "tuned": tuned,
        "diff": diff,
        "changed": mask,
    }

    html = """<!doctype html>
<html lang="cs">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Felicia Simos2P mapa 3D</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #151515;
      --panel: rgba(24, 24, 24, 0.82);
      --panel-strong: rgba(34, 34, 34, 0.92);
      --text: #f2eee8;
      --muted: #b9b1a6;
      --line: rgba(255, 255, 255, 0.16);
      --accent: #f4b24a;
      --accent-2: #5dd0a6;
      --danger: #ff6b5f;
    }

    * { box-sizing: border-box; }

    html, body {
      width: 100%;
      height: 100%;
      margin: 0;
      overflow: hidden;
      background: var(--bg);
      color: var(--text);
      font-family: Segoe UI, Arial, sans-serif;
      letter-spacing: 0;
    }

    #scene {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      display: block;
    }

    .topbar {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      min-height: 58px;
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 10px 16px;
      background: linear-gradient(180deg, rgba(18, 18, 18, 0.94), rgba(18, 18, 18, 0.66));
      border-bottom: 1px solid var(--line);
      z-index: 10;
    }

    .title {
      min-width: 220px;
      font-weight: 700;
      font-size: 17px;
      white-space: nowrap;
    }

    .modebar {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 4px;
      border: 1px solid var(--line);
      background: rgba(0, 0, 0, 0.24);
      border-radius: 8px;
    }

    button {
      min-height: 32px;
      padding: 0 12px;
      border: 1px solid transparent;
      border-radius: 6px;
      background: transparent;
      color: var(--muted);
      font: inherit;
      cursor: pointer;
    }

    button:hover {
      color: var(--text);
      border-color: rgba(255, 255, 255, 0.18);
    }

    button.active {
      color: #16120a;
      background: var(--accent);
      border-color: var(--accent);
      font-weight: 700;
    }

    .meta {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      color: var(--muted);
      font-size: 13px;
      white-space: nowrap;
    }

    .pill {
      border: 1px solid var(--line);
      background: rgba(0, 0, 0, 0.22);
      border-radius: 999px;
      padding: 5px 9px;
    }

    .side {
      position: fixed;
      right: 16px;
      top: 74px;
      width: min(320px, calc(100vw - 32px));
      padding: 14px;
      border: 1px solid var(--line);
      background: var(--panel);
      backdrop-filter: blur(10px);
      border-radius: 8px;
      z-index: 9;
    }

    .side h2 {
      margin: 0 0 12px;
      font-size: 15px;
      line-height: 1.2;
    }

    .stats {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }

    .stat {
      min-height: 58px;
      padding: 9px;
      border: 1px solid var(--line);
      background: rgba(0, 0, 0, 0.20);
      border-radius: 6px;
    }

    .label {
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 4px;
    }

    .value {
      font-size: 18px;
      font-weight: 700;
    }

    .table {
      margin-top: 12px;
      max-height: min(36vh, 300px);
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: rgba(0, 0, 0, 0.18);
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      font-variant-numeric: tabular-nums;
    }

    th, td {
      padding: 5px 6px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      text-align: right;
    }

    th:first-child, td:first-child { text-align: left; color: var(--muted); }
    td.changed { color: var(--accent); font-weight: 700; }
    td.diffpos { color: var(--danger); font-weight: 700; }

    .footer {
      position: fixed;
      left: 16px;
      bottom: 14px;
      display: flex;
      gap: 8px;
      color: var(--muted);
      font-size: 12px;
      z-index: 8;
    }

    @media (max-width: 800px) {
      .topbar {
        align-items: flex-start;
        flex-direction: column;
        gap: 8px;
      }
      .title { min-width: 0; }
      .meta { flex-wrap: wrap; white-space: normal; }
      .side {
        left: 12px;
        right: 12px;
        top: auto;
        bottom: 48px;
        width: auto;
        max-height: 42vh;
        overflow: auto;
      }
      .footer { display: none; }
    }
  </style>
</head>
<body>
  <canvas id="scene"></canvas>

  <div class="topbar">
    <div class="title">Felicia Simos2P mapa 3D</div>
    <div class="modebar" role="tablist" aria-label="Rezim zobrazeni">
      <button class="active" data-mode="original">Original</button>
      <button data-mode="tuned">50.TUN</button>
      <button data-mode="diff">Rozdil %</button>
    </div>
    <button id="autorotate" type="button">Auto rotate</button>
    <div class="meta">
      <span class="pill">Offset 0x011EAC</span>
      <span class="pill">16 bit LoHi</span>
      <span class="pill">16 x 16</span>
    </div>
  </div>

  <aside class="side">
    <h2 id="panelTitle">Original</h2>
    <div class="stats">
      <div class="stat">
        <div class="label">Minimum</div>
        <div class="value" id="minValue">0</div>
      </div>
      <div class="stat">
        <div class="label">Maximum</div>
        <div class="value" id="maxValue">0</div>
      </div>
      <div class="stat">
        <div class="label">Zmenene bunky</div>
        <div class="value" id="changedValue">0</div>
      </div>
      <div class="stat">
        <div class="label">Nejvetsi rozdil</div>
        <div class="value" id="peakValue">0</div>
      </div>
    </div>
    <div class="table">
      <table id="valueTable"></table>
    </div>
  </aside>

  <div class="footer">
    <span>OK4326 vs 50.TUN</span>
    <span>Potvrzena mapa 0x011EAC-0x0120AB, osy RPM x zatizeni</span>
  </div>

  <script src="./three_assets/three.min.js"></script>
  <script src="./three_assets/OrbitControls.js"></script>
  <script>
    const DATA = __DATA__;
    const canvas = document.getElementById("scene");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x151515, 1);

    const scene = new THREE.Scene();
    scene.fog = new THREE.Fog(0x151515, 35, 90);

    const camera = new THREE.PerspectiveCamera(48, 1, 0.1, 200);
    camera.position.set(18, 22, 28);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.set(0, 0, 0);
    controls.maxDistance = 75;
    controls.minDistance = 14;

    const ambient = new THREE.AmbientLight(0xffffff, 0.72);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff0d0, 0.88);
    keyLight.position.set(12, 16, 10);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xa8e8ff, 0.35);
    fillLight.position.set(-12, 8, -10);
    scene.add(fillLight);

    const grid = new THREE.GridHelper(20, 16, 0x7a756d, 0x343230);
    grid.position.y = -0.08;
    scene.add(grid);

    const axisMaterial = new THREE.LineBasicMaterial({ color: 0xf4b24a, transparent: true, opacity: 0.75 });
    const axisGeometry = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(-10, 0, -10),
      new THREE.Vector3(10, 0, -10),
      new THREE.Vector3(-10, 0, -10),
      new THREE.Vector3(-10, 0, 10),
    ]);
    scene.add(new THREE.LineSegments(axisGeometry, axisMaterial));

    let mesh;
    let wire;
    let mode = "original";
    let autoRotate = false;

    const allMapValues = DATA.original.flat().concat(DATA.tuned.flat());
    const minMap = Math.min(...allMapValues);
    const maxMap = Math.max(...allMapValues);
    const diffValues = DATA.diff.flat();
    const minDiff = Math.min(...diffValues);
    const maxDiff = Math.max(...diffValues);

    function modeValues(currentMode) {
      if (currentMode === "tuned") return DATA.tuned;
      if (currentMode === "diff") return DATA.diff;
      return DATA.original;
    }

    function normalizedHeight(value, currentMode) {
      if (currentMode === "diff") {
        const range = Math.max(Math.abs(minDiff), Math.abs(maxDiff), 1);
        return value / range * 8;
      }
      return ((value - minMap) / Math.max(maxMap - minMap, 1)) * 10;
    }

    function colorFor(value, row, col, currentMode) {
      const color = new THREE.Color();
      if (currentMode === "diff") {
        const t = Math.min(Math.max(value / Math.max(maxDiff, 1), 0), 1);
        color.setHSL(0.04, 0.88, 0.34 + t * 0.32);
        return color;
      }
      const t = Math.min(Math.max((value - minMap) / Math.max(maxMap - minMap, 1), 0), 1);
      const hue = 0.47 - t * 0.35;
      color.setHSL(hue, 0.78, 0.34 + t * 0.18);
      if (DATA.changed[row][col] && currentMode === "tuned") {
        color.offsetHSL(-0.04, 0.10, 0.13);
      }
      return color;
    }

    function buildSurface(currentMode) {
      const values = modeValues(currentMode);
      const positions = [];
      const colors = [];
      const indices = [];
      const cell = 20 / (DATA.cols - 1);

      for (let row = 0; row < DATA.rows; row++) {
        for (let col = 0; col < DATA.cols; col++) {
          const x = -10 + col * cell;
          const z = -10 + row * cell;
          const y = normalizedHeight(values[row][col], currentMode);
          positions.push(x, y, z);
          const c = colorFor(values[row][col], row, col, currentMode);
          colors.push(c.r, c.g, c.b);
        }
      }

      for (let row = 0; row < DATA.rows - 1; row++) {
        for (let col = 0; col < DATA.cols - 1; col++) {
          const a = row * DATA.cols + col;
          const b = a + 1;
          const c = a + DATA.cols;
          const d = c + 1;
          indices.push(a, c, b, b, c, d);
        }
      }

      const geometry = new THREE.BufferGeometry();
      geometry.setIndex(indices);
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
      geometry.computeVertexNormals();
      return geometry;
    }

    function refreshSurface() {
      if (mesh) {
        scene.remove(mesh);
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
      if (wire) {
        scene.remove(wire);
        wire.geometry.dispose();
        wire.material.dispose();
      }

      const geometry = buildSurface(mode);
      mesh = new THREE.Mesh(
        geometry,
        new THREE.MeshStandardMaterial({
          vertexColors: true,
          roughness: 0.58,
          metalness: 0.04,
          side: THREE.DoubleSide,
        })
      );
      scene.add(mesh);

      wire = new THREE.LineSegments(
        new THREE.WireframeGeometry(geometry),
        new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 })
      );
      scene.add(wire);

      updatePanel();
    }

    function fmt(value, currentMode) {
      if (currentMode === "diff") return `${value.toFixed(1)}%`;
      return Math.round(value).toString();
    }

    function updatePanel() {
      const values = modeValues(mode);
      const flat = values.flat();
      const changedCells = DATA.changed.flat().filter(Boolean).length;
      const peakDiff = Math.max(...DATA.diff.flat());
      document.getElementById("panelTitle").textContent =
        mode === "original" ? "Original OK4326" : mode === "tuned" ? "50.TUN" : "Rozdil proti originalu";
      document.getElementById("minValue").textContent = fmt(Math.min(...flat), mode);
      document.getElementById("maxValue").textContent = fmt(Math.max(...flat), mode);
      document.getElementById("changedValue").textContent = changedCells;
      document.getElementById("peakValue").textContent = `${peakDiff.toFixed(1)}%`;

      const table = document.getElementById("valueTable");
      const head = `<tr><th>RPM</th>${DATA.loadAxis.map((value) => `<th>${value}</th>`).join("")}</tr>`;
      const rows = values.map((rowValues, row) => {
        const cells = rowValues.map((value, col) => {
          const classes = [];
          if (DATA.changed[row][col] && mode !== "diff") classes.push("changed");
          if (mode === "diff" && value > 0) classes.push("diffpos");
          return `<td class="${classes.join(" ")}">${fmt(value, mode)}</td>`;
        }).join("");
        return `<tr><td>${DATA.rpmAxis[row]}</td>${cells}</tr>`;
      }).join("");
      table.innerHTML = head + rows;
    }

    document.querySelectorAll("[data-mode]").forEach((button) => {
      button.addEventListener("click", () => {
        mode = button.dataset.mode;
        document.querySelectorAll("[data-mode]").forEach((b) => b.classList.toggle("active", b === button));
        refreshSurface();
      });
    });

    document.getElementById("autorotate").addEventListener("click", (event) => {
      autoRotate = !autoRotate;
      event.currentTarget.classList.toggle("active", autoRotate);
    });

    function resize() {
      const width = window.innerWidth;
      const height = window.innerHeight;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    }

    window.addEventListener("resize", resize);
    resize();
    refreshSurface();

    function animate() {
      requestAnimationFrame(animate);
      if (autoRotate) {
        mesh.rotation.y += 0.004;
        wire.rotation.y = mesh.rotation.y;
      }
      controls.update();
      renderer.render(scene, camera);
    }

    animate();
  </script>
</body>
</html>
"""

    OUT_FILE.write_text(html.replace("__DATA__", json.dumps(payload)), encoding="utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source = OK_FILE.read_bytes()
    original = read_map(OK_FILE)
    tuned = read_map(TUN_FILE)
    rpm_axis = axis16(source, RPM_AXIS_OFFSET)
    load_axis = axis8(source, LOAD_AXIS_OFFSET)
    write_html(original, tuned, rpm_axis, load_axis)
    print(OUT_FILE)


if __name__ == "__main__":
    main()
