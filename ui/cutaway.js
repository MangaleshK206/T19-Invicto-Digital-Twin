const sessions = new WeakMap();
let renderer;
const positions = {
  battery: "0m 0.086m -0.101m",
  motor: "-0.062m 0.087m 0.188m",
  inverter: "-0.061m 0.144m 0.097m",
  engine: "0.050m 0.110m 0.178m",
  shaft: "0.005m 0.075m 0.178m",
};
const cameraViews = {
  home: "-53deg 57deg 89%",
  top: "-88deg 8deg 88%",
  focus: "-62deg 57deg 57%",
  shaft: "10deg 39deg 48%",
};
const idleCable = [.12, .18, .23, 1];
const flowColors = {
  generator: [1, .48, .055],
  battery: [.07, 1, .59],
  motor: [.095, .60, 1],
  reverse: [.74, .28, 1],
};

// Where the 3D renderer and car model can be fetched from, tried in order.
// 1) Streamlit static serving (needs .streamlit/config.toml + static/ at the repo root)
// 2) The same files straight from the GitHub repo (works even if static serving is off)
const REPO_RAW = "https://raw.githubusercontent.com/MangaleshK206/T19-Invicto-Digital-Twin/main/static/";
const VIEWER_URLS = [
  new URL("app/static/model-viewer-4.1.0.js", document.baseURI).href,
  REPO_RAW + "model-viewer-4.1.0.js",
  "https://cdn.jsdelivr.net/npm/@google/model-viewer@4.1.0/dist/model-viewer.min.js",
];
const MODEL_URLS = [
  new URL("app/static/qashqai-xray.glb", document.baseURI).href,
  REPO_RAW + "qashqai-xray.glb",
];

async function reachable(url) {
  try {
    const response = await fetch(url, {method: "HEAD"});
    return response.ok && !(response.headers.get("content-type") || "").includes("text/html");
  } catch { return false; }
}

async function firstReachable(urls) {
  for (const url of urls) if (await reachable(url)) return url;
  throw new Error("none of the 3D file locations answered: " + urls.join(" | "));
}

async function loadRenderer() {
  if (customElements.get("model-viewer")) return;
  renderer ??= (async () => {
    let lastError;
    for (const url of VIEWER_URLS) {
      try {
        const response = await fetch(url);
        const type = response.headers.get("content-type") || "";
        if (!response.ok || type.includes("text/html")) throw new Error("HTTP " + response.status + " at " + url);
        const blobUrl = URL.createObjectURL(new Blob([await response.text()], {type: "text/javascript"}));
        try { await import(blobUrl); } finally { URL.revokeObjectURL(blobUrl); }
        return;
      } catch (error) { lastError = error; console.warn("3D renderer source failed:", error); }
    }
    throw lastError ?? new Error("Renderer unavailable");
  })().catch(error => {renderer = undefined; throw error;});
  return renderer;
}

function mount(root) {
  const view = root.querySelector("model-viewer");
  const viewport = root.querySelector(".viewport");
  const status = root.querySelector(".message");
  const title = root.querySelector(".inspection h3");
  const description = root.querySelector(".description");
  const values = root.querySelector(".inspection dl");
  const buttons = Array.from(root.querySelectorAll("[data-part]"));
  const xray = root.querySelector("[data-xray]");
  const orbit = root.querySelector("[data-orbit]");
  let selected = "battery";
  let data;
  const pulses = {};
  const cables = {};
  const body = [];
  const powertrain = [];
  const engineBar = root.querySelector(".engine-bar");
  const engineState = root.querySelector(".engine-state");
  const engineSince = root.querySelector(".engine-since");
  const shaftButton = root.querySelector('[data-camera="shaft"]');
  let shaftStripe;
  let lastStripeState;
  let cutaway = true;
  let ready = false;
  let alive = true;
  let animating = false;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let orbitEnabled = !reducedMotion.matches;
  let wheelRate = -1;
  let shaftRate = -1;

  function setOrbit(enabled) {
    orbitEnabled = enabled;
    orbit.setAttribute("aria-pressed", String(enabled));
    view.autoRotate = enabled;
  }
  orbit.onclick = () => setOrbit(!orbitEnabled);
  const pathLabels = {
    generator: ["Engine supply → DC bus", "Engine supply → DC bus"],
    battery: ["Battery → DC bus", "DC bus → battery"],
    motor: ["Inverter → motor", "Motor → inverter"],
  };

  function updateFlows() {
    if (!data?.power) return;
    const engineOn = data.engine.on;
    engineBar.dataset.state = engineOn ? "on" : "off";
    const label = engineOn ? "ON" : "OFF";
    if (engineState.textContent !== label) engineState.textContent = label;
    if (engineSince.textContent !== data.engine.since) engineSince.textContent = data.engine.since;
    const {generator, battery, motor} = data.power;
    for (const [key, signedPower] of Object.entries(data.power)) {
      const path = root.querySelector('[data-flow="' + key + '"]');
      const active = Math.abs(signedPower) >= 0.025;
      path.dataset.state = !active ? "idle" : signedPower < 0 ? "reverse" : "forward";
      const label = active ? pathLabels[key][Number(signedPower < 0)] :
        {generator:"Engine supply",battery:"Battery branch",motor:"Motor branch"}[key];
      if (path.firstElementChild.textContent !== label) path.firstElementChild.textContent = label;
      const power = active ? Math.abs(signedPower).toFixed(2) + " kW" : "Idle";
      if (path.lastElementChild.textContent !== power) path.lastElementChild.textContent = power;
    }
    if (!ready) return;
    const stripeState = cutaway ? (engineOn ? "on" : "off") : "hidden";
    if (shaftStripe && stripeState !== lastStripeState) {
      shaftStripe.setEmissiveFactor(cutaway ? (engineOn ? [1,.72,.25] : [.18,.11,.04]) : [0,0,0]);
      lastStripeState = stripeState;
    }
    for (const [id, cable] of Object.entries(cables)) {
      const power = data.power[id];
      const direction = cutaway && Math.abs(power) >= 0.025 ? Math.sign(power) : 0;
      if (direction === cable.direction) continue;
      cable.direction = direction;
      const color = flowColors[direction < 0 ? "reverse" : id];
      cable.material.pbrMetallicRoughness.setBaseColorFactor(
        !cutaway ? [...idleCable.slice(0, 3), 0] : direction ? [...color.map(v => v * .58), 1] : idleCable
      );
      cable.material.setEmissiveFactor(direction ? color.map(v => v * .44) : [0,0,0]);
    }
    const activePower = {
      generator, battery_out: battery, battery_in: -battery, motor_out: motor, motor_in: -motor,
    };
    for (const [name, {material, color, lastAlpha}] of Object.entries(pulses)) {
      const power = activePower[name];
      const alpha = cutaway && power >= 0.025 ? Math.min(1, .92 + .04 * Math.log10(1 + power)) : 0;
      if (alpha !== lastAlpha) {
        material.pbrMetallicRoughness.setBaseColorFactor([...color.slice(0, 3), alpha]);
        pulses[name].lastAlpha = alpha;
      }
    }
    const play = Boolean(data.playing && !reducedMotion.matches);
    if (play !== animating) {
      animating = play;
      if (play) view.play();
      else view.pause();
    }
    const rolling = play ? data.wheel_rps : 0;
    if (rolling !== wheelRate && view.availableAnimations.includes("T36 wheel roll")) {
      wheelRate = rolling;
      view.appendAnimation("T36 wheel roll", {timeScale: rolling});
      if (!play) view.pause();
    }
    const turning = play && cutaway && engineOn ? .9 : 0;
    if (turning !== shaftRate && view.availableAnimations.includes("T36 mechanical coupling")) {
      shaftRate = turning;
      view.appendAnimation("T36 mechanical coupling", {timeScale: turning});
      if (!play) view.pause();
    }
  }

  function showData() {
    const part = data?.parts?.[selected];
    if (!part) return;
    title.textContent = part.label;
    description.textContent = part.description;
    buttons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.part === selected)));
    if (values.childElementCount !== part.values.length) {
      values.replaceChildren(...part.values.map(() => {
        const entry = document.createElement("div");
        entry.append(document.createElement("dt"), document.createElement("dd"));
        return entry;
      }));
    }
    part.values.forEach(([name, measurement], index) => {
      const [label, reading] = values.children[index].children;
      if (label.textContent !== name) label.textContent = name;
      if (reading.textContent !== measurement) reading.textContent = measurement;
    });
  }

  function updateShell() {
    const shaftFocused = root.classList.contains("shaft-focused");
    for (const {material, color, alpha} of body) {
      const opacity = /glass/i.test(material.name) ? .13 : /carpaint/i.test(material.name) ? .24 : .19;
      material.setAlphaMode(cutaway ? "BLEND" : alpha);
      material.pbrMetallicRoughness.setBaseColorFactor(
        cutaway ? [...color.slice(0, 3), Math.min(color[3], opacity * (shaftFocused ? .40 : 1))] : color
      );
    }
  }

  function setCutaway(active) {
    cutaway = active;
    updateShell();
    for (const {material, color, alpha} of powertrain) {
      material.setAlphaMode(active ? alpha : "BLEND");
      material.pbrMetallicRoughness.setBaseColorFactor(active ? color : [...color.slice(0, 3), 0]);
    }
    for (const cable of Object.values(cables)) {
      cable.material.setAlphaMode(active ? "OPAQUE" : "BLEND");
      cable.direction = null;
    }
    root.classList.toggle("exterior", !active);
    xray.textContent = active ? "Show solid body" : "Show translucent body";
    root.querySelector('[data-camera="focus"]').disabled = !active;
    status.textContent = active
      ? "Engine ON follows modeled generator output. Shaft speed is illustrative."
      : "Solid body view. The wheels continue to follow the drive cycle.";
    updateFlows();
  }
  for (const button of buttons) {
    button.onclick = () => { selected = button.dataset.part; showData(); };
  }
  for (const button of root.querySelectorAll("[data-camera]")) {
    button.onclick = () => {
      if (!ready) return;
      const pose = button.dataset.camera;
      root.classList.toggle("shaft-focused", pose === "shaft");
      if (pose === "shaft" && !cutaway) setCutaway(true);
      else updateShell();
      setOrbit(false);
      view.resetTurntableRotation();
      view.cameraTarget = pose === "shaft" ? positions.shaft :
        pose === "focus" ? positions[selected] : "auto auto auto";
      view.cameraOrbit = cameraViews[pose];
    };
  }
  xray.onclick = () => { if (ready) setCutaway(!cutaway); };
  view.addEventListener("load", () => {
    for (const [name, position] of Object.entries(positions)) {
      view.updateHotspot({name: "hotspot-" + name, position});
    }
    for (const material of view.model.materials) {
      if (!material.isLoaded || material.name.startsWith("T36_wheel_")) continue;
      const color = Array.from(material.pbrMetallicRoughness.baseColorFactor);
      const original = {material, color, alpha: material.getAlphaMode()};
      if (material.name.startsWith("T36_flow_")) {
        pulses[material.name.slice(9)] = {material, color, lastAlpha: 0};
      } else if (material.name.startsWith("T36_path_")) {
        cables[material.name.slice(9)] = {material, direction: null};
      } else if (material.name.startsWith("T36_part_") || material.name.startsWith("T36_engine_")) {
        powertrain.push(original);
        if (material.name === "T36_engine_stripe") shaftStripe = material;
      } else {
        body.push(original);
      }
    }
    view.animationName = "T36 energy arrows";
    ready = true;
    shaftButton.disabled = false;
    root.querySelector(".camera-actions").hidden = false;
    setCutaway(true);
  });
  view.addEventListener("error", () => {
    viewport.hidden = true;
    status.textContent = "This device could not render the 3D view. The part buttons still show live readings.";
  });
  status.textContent = "Loading the Qashqai powertrain…";
  loadRenderer().then(async () => {
    if (!alive) return;
    view.cameraOrbit = cameraViews.home;
    view.autoRotateDelay = 900;
    view.rotationPerSecond = "7deg";
    setOrbit(orbitEnabled);
    view.src = await firstReachable(MODEL_URLS);
    viewport.hidden = false;
  }).catch(error => {
    console.error("3D view failed:", error);
    if (alive) status.textContent = "The 3D renderer did not load (" + (error && error.message ? error.message : "unknown error") + "). The live component data is still available.";
  });
  return {
    update(next) {
      data = next;
      showData();
      updateFlows();
    },
    dispose() { alive = false; },
  };
}

export default function ({ parentElement, data }) {
  const root = parentElement.querySelector(".lab");
  if (!root) return;
  let session = sessions.get(root);
  if (!session) {
    session = mount(root);
    sessions.set(root, session);
  }
  session.update(data);
  return () => {session.dispose(); sessions.delete(root);};
}
