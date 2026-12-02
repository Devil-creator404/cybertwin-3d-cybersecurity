(function () {
  "use strict";

  var root = document.getElementById("cybertwin-3d-root");
  if (!root) {
    return;
  }

  var stage = root.querySelector("#ct-stage");
  var driveSelect = root.querySelector("#ct-drive-mode");
  var select = root.querySelector("#ct-attack-select");
  var runButton = root.querySelector("#ct-run");
  var injectButton = root.querySelector("#ct-inject");
  var resetButton = root.querySelector("#ct-reset");
  var mitigationInput = root.querySelector("#ct-mitigation");
  var shieldInput = root.querySelector("#ct-shield");
  var modeValue = root.querySelector("#ct-mode-value");
  var modeContext = root.querySelector("#ct-mode-context");
  var twinValue = root.querySelector("#ct-twin-value");
  var twinContext = root.querySelector("#ct-twin-context");
  var threatValue = root.querySelector("#ct-threat-value");
  var threatContext = root.querySelector("#ct-threat-context");
  var actualReadout = root.querySelector("#ct-actual-speed");
  var busReadout = root.querySelector("#ct-bus-speed");
  var laneReadout = root.querySelector("#ct-lane-error");
  var socReadout = root.querySelector("#ct-soc");
  var loadReadout = root.querySelector("#ct-bus-load");
  var statusBadge = root.querySelector("#ct-status-badge");
  var shieldBadge = root.querySelector("#ct-shield-badge");
  var detectorBadge = root.querySelector("#ct-detector-badge");
  var diagnosisReadout = root.querySelector("#ct-diagnosis");
  var safetyMarginReadout = root.querySelector("#ct-safety-margin");
  var detail = root.querySelector("#ct-detail");
  var trustElements = {
    speed: {
      meter: root.querySelector("#ct-trust-speed"),
      value: root.querySelector("#ct-trust-speed-value")
    },
    steer: {
      meter: root.querySelector("#ct-trust-steer"),
      value: root.querySelector("#ct-trust-steer-value")
    },
    brake: {
      meter: root.querySelector("#ct-trust-brake"),
      value: root.querySelector("#ct-trust-brake-value")
    },
    gps: {
      meter: root.querySelector("#ct-trust-gps"),
      value: root.querySelector("#ct-trust-gps-value")
    },
    lidar: {
      meter: root.querySelector("#ct-trust-lidar"),
      value: root.querySelector("#ct-trust-lidar-value")
    },
    bms: {
      meter: root.querySelector("#ct-trust-bms"),
      value: root.querySelector("#ct-trust-bms-value")
    }
  };

  if (!window.THREE || !window.CYBERTWIN_MODEL) {
    stage.textContent = "3D engine or embedded detection model could not be loaded.";
    return;
  }

  var THREE = window.THREE;
  var model = window.CYBERTWIN_MODEL;
  var classActions = {
    NORMAL: "All sensor channels trusted.",
    SPEED_SPOOF: "Wheel-speed fallback selected; cruise target limited.",
    STEERING_INJECTION: "Injected steering frame isolated; controlled stop requested.",
    BRAKE_DOS: "Brake ECU channel isolated; redundant braking path requested.",
    GPS_SPOOF: "GPS rejected; IMU and wheel odometry used in degraded mode.",
    LIDAR_PHANTOM: "LiDAR channel quarantined; camera-range estimate selected.",
    BMS_FDIA: "BMS report rejected; estimated SoC used and power limited.",
    COORDINATED: "Multiple channels isolated; controlled safe stop requested.",
    SPEED_SENSOR_FAULT:
      "Wheel-speed inconsistency has normal network timing; classified as a physical sensor fault.",
    LIDAR_DEGRADATION:
      "LiDAR drift has normal network timing; classified as sensor degradation.",
    PHYSICAL_FAULT:
      "A single sensor is inconsistent while network timing remains normal; fault-tolerant fallback selected.",
    UNKNOWN: "Unknown anomaly isolated; conservative degraded mode selected."
  };
  var featureEvidence = [
    { label: "speed residual", scale: 8 },
    { label: "steering residual", scale: 0.08 },
    { label: "brake-frame loss", scale: 0.35 },
    { label: "GPS residual", scale: 1.1 },
    { label: "LiDAR residual", scale: 7 },
    { label: "BMS residual", scale: 14 },
    { label: "message-rate shift", scale: 2 },
    { label: "frame repetition", scale: 0.35 },
    { label: "bus load", scale: 0.65 },
    { label: "cross-sensor inconsistency", scale: 1.2 }
  ];
  var driveProfiles = {
    AUTONOMOUS: {
      label: "AUTONOMOUS",
      targetSpeed: 48,
      throttleGain: 1,
      steeringGain: 1,
      description: "Full lane-centering and adaptive cruise control."
    },
    ECO: {
      label: "ECO",
      targetSpeed: 35,
      throttleGain: 0.72,
      steeringGain: 0.85,
      description: "Lower cruise speed and gentler acceleration reduce energy use."
    },
    SPORT: {
      label: "SPORT",
      targetSpeed: 65,
      throttleGain: 1.25,
      steeringGain: 1.08,
      description: "Higher cruise target and faster simulated acceleration response."
    },
    MANUAL: {
      label: "MANUAL ASSIST",
      targetSpeed: 42,
      throttleGain: 0.9,
      steeringGain: 0.45,
      description: "Driver-priority profile with reduced lane-centering assistance."
    },
    PARK: {
      label: "PARK",
      targetSpeed: 0,
      throttleGain: 0,
      steeringGain: 0,
      description: "Traction request is zero and the simulated brake holds the vehicle."
    }
  };

  function clamp(value, minimum, maximum) {
    return Math.max(minimum, Math.min(maximum, value));
  }

  function resolveColor(names) {
    var probe = document.createElement("span");
    probe.style.display = "none";
    root.appendChild(probe);
    var color = "";
    for (var index = 0; index < names.length; index += 1) {
      probe.style.color = "var(" + names[index] + ")";
      color = window.getComputedStyle(probe).color;
      if (color && color !== "rgba(0, 0, 0, 0)") {
        break;
      }
    }
    probe.remove();
    return color;
  }

  var palette = {};
  function readPalette() {
    palette.background = resolveColor(["--background", "--card"]);
    palette.foreground = resolveColor(["--foreground", "--card-foreground"]);
    palette.card = resolveColor(["--card", "--background"]);
    palette.muted = resolveColor(["--muted-foreground", "--foreground"]);
    palette.road = resolveColor(["--muted", "--card"]);
    palette.border = resolveColor(["--border", "--muted-foreground"]);
    palette.primary = resolveColor(["--viz-series-1", "--primary", "--foreground"]);
    palette.secondary = resolveColor(["--viz-series-2", "--accent", "--foreground"]);
    palette.trusted = resolveColor(["--green", "--viz-series-2", "--foreground"]);
    palette.warning = resolveColor(["--viz-series-4", "--accent", "--foreground"]);
    palette.danger = resolveColor(["--red", "--destructive", "--foreground"]);
    palette.isolated = resolveColor(["--muted-foreground", "--foreground"]);
  }
  readPalette();

  var renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: false,
    powerPreference: "low-power"
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.shadowMap.enabled = false;
  renderer.domElement.setAttribute(
    "aria-label",
    "Interactive 3D autonomous electric vehicle cyberattack simulation"
  );
  stage.appendChild(renderer.domElement);

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(49, 1, 0.1, 260);
  camera.position.set(9.5, 7.2, 17.5);
  camera.lookAt(new THREE.Vector3(0, 0.8, -11));

  var materials = {};
  function createMaterials() {
    materials.road = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.road),
      roughness: 0.92,
      metalness: 0.02
    });
    materials.ground = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.card),
      roughness: 1
    });
    materials.lane = new THREE.MeshBasicMaterial({
      color: new THREE.Color(palette.foreground)
    });
    materials.car = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.primary),
      roughness: 0.42,
      metalness: 0.32
    });
    materials.glass = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.secondary),
      roughness: 0.18,
      metalness: 0.15,
      transparent: true,
      opacity: 0.72
    });
    materials.wheel = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.foreground),
      roughness: 0.88
    });
    materials.building = new THREE.MeshStandardMaterial({
      color: new THREE.Color(palette.border),
      roughness: 0.96
    });
    materials.trusted = new THREE.LineBasicMaterial({
      color: new THREE.Color(palette.trusted),
      transparent: true,
      opacity: 0.72
    });
    materials.warning = new THREE.MeshBasicMaterial({
      color: new THREE.Color(palette.warning),
      transparent: true,
      opacity: 0.3,
      wireframe: true
    });
    materials.danger = new THREE.MeshBasicMaterial({
      color: new THREE.Color(palette.danger),
      transparent: true,
      opacity: 0.88
    });
    materials.isolated = new THREE.LineBasicMaterial({
      color: new THREE.Color(palette.isolated),
      transparent: true,
      opacity: 0.45
    });
    materials.twin = new THREE.MeshBasicMaterial({
      color: new THREE.Color(palette.trusted),
      transparent: true,
      opacity: 0.34,
      wireframe: true,
      depthWrite: false
    });
  }
  createMaterials();
  scene.background = new THREE.Color(palette.background);

  var ambient = new THREE.HemisphereLight(
    new THREE.Color(palette.foreground),
    new THREE.Color(palette.card),
    0.92
  );
  scene.add(ambient);
  var sun = new THREE.DirectionalLight(
    new THREE.Color(palette.foreground),
    0.78
  );
  sun.position.set(8, 15, 10);
  scene.add(sun);

  function box(width, height, depth, material) {
    return new THREE.Mesh(
      new THREE.BoxGeometry(width, height, depth),
      material
    );
  }

  var ground = box(80, 0.08, 145, materials.ground);
  ground.position.set(0, -0.13, -24);
  scene.add(ground);
  var road = box(14, 0.12, 145, materials.road);
  road.position.set(0, -0.03, -24);
  scene.add(road);

  var movingObjects = [];
  for (var lane = -1; lane <= 1; lane += 2) {
    for (var markerIndex = 0; markerIndex < 18; markerIndex += 1) {
      var marker = box(0.13, 0.025, 3.8, materials.lane);
      marker.position.set(lane * 2.25, 0.06, 28 - markerIndex * 7.2);
      marker.userData.wrap = 129.6;
      scene.add(marker);
      movingObjects.push(marker);
    }
  }

  var seedValue = 1837;
  function pseudoRandom() {
    seedValue = (seedValue * 48271) % 2147483647;
    return seedValue / 2147483647;
  }

  for (var sideIndex = -1; sideIndex <= 1; sideIndex += 2) {
    for (var buildingIndex = 0; buildingIndex < 15; buildingIndex += 1) {
      var width = 3.2 + pseudoRandom() * 3.5;
      var height = 2.2 + pseudoRandom() * 8.5;
      var depth = 3.2 + pseudoRandom() * 4.5;
      var building = box(width, height, depth, materials.building);
      building.position.set(
        sideIndex * (10.2 + pseudoRandom() * 6.5),
        height / 2,
        27 - buildingIndex * 8.7
      );
      building.userData.wrap = 130.5;
      scene.add(building);
      movingObjects.push(building);
    }
  }

  var car = new THREE.Group();
  var carBody = box(2.05, 0.48, 4.25, materials.car);
  carBody.position.y = 0.57;
  car.add(carBody);
  var carCabin = box(1.62, 0.63, 2.0, materials.glass);
  carCabin.position.set(0, 1.03, -0.15);
  car.add(carCabin);
  var bumperFront = box(1.78, 0.2, 0.22, materials.lane);
  bumperFront.position.set(0, 0.48, -2.15);
  car.add(bumperFront);

  var wheels = [];
  [-1.04, 1.04].forEach(function (wheelX) {
    [-1.28, 1.28].forEach(function (wheelZ) {
      var wheel = new THREE.Mesh(
        new THREE.CylinderGeometry(0.39, 0.39, 0.3, 14),
        materials.wheel
      );
      wheel.rotation.z = Math.PI / 2;
      wheel.position.set(wheelX, 0.38, wheelZ);
      car.add(wheel);
      wheels.push(wheel);
    });
  });
  car.position.set(0, 0, 7);
  scene.add(car);

  var trustedTwin = new THREE.Group();
  var twinBody = box(2.08, 0.5, 4.28, materials.twin);
  twinBody.position.y = 0.58;
  trustedTwin.add(twinBody);
  var twinCabin = box(1.65, 0.66, 2.04, materials.twin);
  twinCabin.position.set(0, 1.04, -0.15);
  trustedTwin.add(twinCabin);
  trustedTwin.position.set(0, 0.025, 7);
  scene.add(trustedTwin);

  var sensorGroup = new THREE.Group();
  sensorGroup.position.set(0, 0.7, 7);
  scene.add(sensorGroup);

  var cameraCone = new THREE.Mesh(
    new THREE.ConeGeometry(5.4, 11.5, 4, 1, true),
    materials.warning
  );
  cameraCone.rotation.x = -Math.PI / 2;
  cameraCone.rotation.z = Math.PI / 4;
  cameraCone.position.z = -5.8;
  sensorGroup.add(cameraCone);

  var lidarRing = new THREE.Mesh(
    new THREE.TorusGeometry(4.8, 0.035, 6, 72),
    materials.danger
  );
  lidarRing.rotation.x = Math.PI / 2;
  lidarRing.visible = false;
  sensorGroup.add(lidarRing);

  var rayGeometry = new THREE.BufferGeometry();
  var rayPoints = [];
  for (var rayIndex = 0; rayIndex < 20; rayIndex += 1) {
    var rayAngle = (rayIndex / 20) * Math.PI * 2;
    rayPoints.push(0, 0.18, 0);
    rayPoints.push(Math.cos(rayAngle) * 4.8, 0.18, Math.sin(rayAngle) * 4.8);
  }
  rayGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(rayPoints, 3)
  );
  var lidarRays = new THREE.LineSegments(rayGeometry, materials.trusted);
  sensorGroup.add(lidarRays);

  var warningBeacon = new THREE.Mesh(
    new THREE.SphereGeometry(0.19, 14, 10),
    materials.danger
  );
  warningBeacon.position.set(0, 1.78, 0);
  warningBeacon.visible = false;
  car.add(warningBeacon);

  var state;
  function createInitialState() {
    return {
      running: true,
      activeAttack: null,
      attackElapsed: 0,
      recoveryRemaining: 0,
      mode: "NORMAL",
      driveMode: "AUTONOMOUS",
      detected: false,
      mitigated: false,
      predicted: "NORMAL",
      mlPredicted: "NORMAL",
      confidence: 1,
      anomaly: 0,
      threat: 0,
      speedKmh: 47,
      busSpeedKmh: 47,
      x: 0,
      yaw: 0,
      twinSpeedKmh: 47,
      twinX: 0,
      twinYaw: 0,
      twinDivergence: 0,
      soc: 78,
      busSoc: 78,
      busLoad: 0.29,
      diagnosis: "NORMAL",
      explanation: "No abnormal evidence",
      networkEvidence: 0,
      safetyMargin: 2.7,
      shieldActive: false,
      quarantinedSensor: null,
      trust: {
        speed: 1,
        steer: 1,
        brake: 1,
        gps: 1,
        lidar: 1,
        bms: 1
      },
      distance: 0,
      time: 0,
      detail: classActions.NORMAL
    };
  }
  state = createInitialState();

  function averagePathLength(sampleCount) {
    if (sampleCount <= 1) {
      return 0;
    }
    if (sampleCount === 2) {
      return 1;
    }
    return (
      2 * (Math.log(sampleCount - 1) + 0.5772156649) -
      (2 * (sampleCount - 1)) / sampleCount
    );
  }

  function traverseClassifier(tree, features) {
    var node = 0;
    while (tree.left[node] !== tree.right[node]) {
      var featureIndex = tree.feature[node];
      node =
        features[featureIndex] <= tree.threshold[node]
          ? tree.left[node]
          : tree.right[node];
    }
    return tree.probability[node];
  }

  function classify(features) {
    var totals = new Array(model.classes.length).fill(0);
    model.rf.trees.forEach(function (tree) {
      var probabilities = traverseClassifier(tree, features);
      probabilities.forEach(function (value, index) {
        totals[index] += value;
      });
    });
    totals = totals.map(function (value) {
      return value / model.rf.trees.length;
    });
    var bestIndex = 0;
    for (var index = 1; index < totals.length; index += 1) {
      if (totals[index] > totals[bestIndex]) {
        bestIndex = index;
      }
    }
    return {
      label: model.classes[bestIndex],
      confidence: totals[bestIndex],
      probabilities: totals
    };
  }

  function isolationScore(features) {
    var pathTotal = 0;
    model.isolation.trees.forEach(function (tree) {
      var node = 0;
      var depth = 0;
      while (tree.left[node] !== tree.right[node]) {
        var featureIndex = tree.feature[node];
        node =
          features[featureIndex] <= tree.threshold[node]
            ? tree.left[node]
            : tree.right[node];
        depth += 1;
      }
      pathTotal += depth + averagePathLength(tree.samples[node]);
    });
    var averagePath = pathTotal / model.isolation.trees.length;
    return Math.pow(
      2,
      -averagePath / averagePathLength(model.isolation.maxSamples)
    );
  }

  function buildSignals() {
    var wave = Math.sin(state.time * 2.7);
    var expectedSteer = -state.x * 0.055 - state.yaw * 0.62;
    var lidarTruth = 31 + 3.2 * Math.sin(state.time * 0.28);
    var bus = {
      speed: state.speedKmh + wave * 0.23,
      steer: expectedSteer + Math.sin(state.time * 3.4) * 0.006,
      brakeDrop: 0.01,
      gpsX: state.x + Math.sin(state.time * 1.9) * 0.035,
      lidar: lidarTruth + Math.sin(state.time * 2.2) * 0.18,
      soc: state.soc + Math.sin(state.time * 0.4) * 0.12,
      rateZ: 0.18 + Math.abs(Math.sin(state.time * 1.4)) * 0.15,
      repetition: 0.025 + Math.abs(Math.sin(state.time * 0.7)) * 0.025,
      load: 0.27 + Math.abs(Math.sin(state.time * 0.9)) * 0.045
    };

    if (state.activeAttack === "SPEED_SPOOF") {
      bus.speed = Math.max(0, state.speedKmh - 31);
      bus.rateZ = 2.5;
      bus.load = 0.54;
    } else if (state.activeAttack === "STEERING_INJECTION") {
      bus.steer = expectedSteer + 0.32;
      bus.gpsX = state.x + 0.9;
      bus.rateZ = 1.9;
    } else if (state.activeAttack === "BRAKE_DOS") {
      bus.brakeDrop = 0.96;
      bus.rateZ = 5.8;
      bus.repetition = 0.76;
      bus.load = 0.88;
    } else if (state.activeAttack === "GPS_SPOOF") {
      bus.gpsX = state.x - 3.1;
      bus.steer = expectedSteer + 0.075;
      bus.rateZ = 1.4;
    } else if (state.activeAttack === "LIDAR_PHANTOM") {
      bus.lidar = 2.6;
      bus.rateZ = 2.3;
      bus.repetition = 0.31;
    } else if (state.activeAttack === "BMS_FDIA") {
      bus.soc = Math.max(1, state.soc - 44);
      bus.rateZ = 1.1;
    } else if (state.activeAttack === "COORDINATED") {
      bus.speed = Math.max(0, state.speedKmh - 36);
      bus.steer = expectedSteer + 0.38;
      bus.brakeDrop = 0.95;
      bus.gpsX = state.x - 3.4;
      bus.lidar = 3.1;
      bus.soc = Math.max(1, state.soc - 35);
      bus.rateZ = 7.2;
      bus.repetition = 0.84;
      bus.load = 0.94;
    } else if (state.activeAttack === "SPEED_SENSOR_FAULT") {
      bus.speed = state.speedKmh + 15 + Math.sin(state.time * 0.45) * 2.5;
    } else if (state.activeAttack === "LIDAR_DEGRADATION") {
      bus.lidar =
        lidarTruth + 6.5 + Math.sin(state.time * 0.32) * 3.2;
    }

    var speedResidual = Math.abs(bus.speed - state.speedKmh);
    var steerResidual = Math.abs(bus.steer - expectedSteer);
    var gpsResidual = Math.abs(bus.gpsX - state.x);
    var lidarResidual = Math.abs(bus.lidar - lidarTruth);
    var socResidual = Math.abs(bus.soc - state.soc);
    var crossSensorScore =
      0.025 * speedResidual +
      2.8 * steerResidual +
      0.8 * bus.brakeDrop +
      0.5 * gpsResidual +
      0.04 * lidarResidual +
      0.035 * socResidual +
      0.1 * bus.rateZ +
      0.025;

    return {
      expectedSteer: expectedSteer,
      lidarTruth: lidarTruth,
      bus: bus,
      residuals: {
        speed: speedResidual,
        steer: steerResidual,
        brake: bus.brakeDrop,
        gps: gpsResidual,
        lidar: lidarResidual,
        bms: socResidual
      },
      features: [
        speedResidual,
        steerResidual,
        bus.brakeDrop,
        gpsResidual,
        lidarResidual,
        socResidual,
        bus.rateZ,
        bus.repetition,
        bus.load,
        crossSensorScore
      ]
    };
  }

  function sensorForClass(label) {
    var mapping = {
      SPEED_SPOOF: "speed",
      STEERING_INJECTION: "steer",
      BRAKE_DOS: "brake",
      GPS_SPOOF: "gps",
      LIDAR_PHANTOM: "lidar",
      BMS_FDIA: "bms"
    };
    return mapping[label] || null;
  }

  function updateTrust(signals, delta) {
    var baselines = {
      speed: 0.5,
      steer: 0.02,
      brake: 0.03,
      gps: 0.12,
      lidar: 0.6,
      bms: 0.4
    };
    var scales = {
      speed: 4,
      steer: 0.055,
      brake: 0.22,
      gps: 0.85,
      lidar: 4.5,
      bms: 9
    };
    Object.keys(state.trust).forEach(function (key) {
      var excess = Math.max(0, signals.residuals[key] - baselines[key]);
      var evidenceTrust = Math.exp(-excess / scales[key]);
      var rate = evidenceTrust < state.trust[key] ? 4.2 : 0.7;
      var blend = 1 - Math.exp(-rate * delta);
      state.trust[key] += (evidenceTrust - state.trust[key]) * blend;
      state.trust[key] = clamp(state.trust[key], 0, 1);
    });
  }

  function updateEvidence(signals) {
    var baselines = [0.5, 0.02, 0.03, 0.12, 0.6, 0.4, 0.4, 0.08, 0.4, 0.12];
    var ranked = featureEvidence.map(function (feature, index) {
      return {
        label: feature.label,
        raw: signals.features[index],
        score: clamp(
          (signals.features[index] - baselines[index]) / feature.scale,
          0,
          1
        )
      };
    });
    ranked.sort(function (left, right) {
      return right.score - left.score;
    });
    state.explanation = ranked
      .slice(0, 3)
      .map(function (item) {
        return item.label + " " + item.raw.toFixed(2);
      })
      .join(" · ");

    var bus = signals.bus;
    state.networkEvidence = Math.max(
      clamp((bus.rateZ - 0.45) / 2.2, 0, 1),
      clamp((bus.repetition - 0.08) / 0.55, 0, 1),
      clamp((bus.load - 0.4) / 0.5, 0, 1)
    );
  }

  function updateDetection(signals) {
    var forest = classify(signals.features);
    var anomaly = isolationScore(signals.features);
    var ready = state.activeAttack && state.attackElapsed >= 0.55;
    var anomalyDetected = anomaly >= model.isolation.threshold;
    var forestDetected = forest.label !== "NORMAL" && forest.confidence >= 0.52;

    state.detected = Boolean(ready && (forestDetected || anomalyDetected));
    state.mlPredicted = forest.label;
    state.predicted = state.detected
      ? forestDetected
        ? forest.label
        : "UNKNOWN"
      : "NORMAL";
    state.confidence = forest.confidence;
    state.anomaly = anomaly;
    updateEvidence(signals);

    var lowTrustSensors = Object.keys(state.trust).filter(function (key) {
      return state.trust[key] < 0.48;
    });
    var lowestSensor = Object.keys(state.trust).reduce(function (lowest, key) {
      return state.trust[key] < state.trust[lowest] ? key : lowest;
    }, "speed");
    if (!state.activeAttack) {
      state.diagnosis = "NORMAL";
      state.quarantinedSensor = null;
    } else if (!state.detected) {
      state.diagnosis = "ANALYSING";
      state.quarantinedSensor = null;
    } else if (
      state.networkEvidence < 0.28 &&
      lowTrustSensors.length <= 1
    ) {
      state.diagnosis = "PHYSICAL_FAULT";
      state.predicted = "PHYSICAL_FAULT";
      state.quarantinedSensor = lowestSensor;
    } else {
      state.diagnosis = "CYBER_ATTACK";
      state.quarantinedSensor =
        sensorForClass(state.predicted) ||
        (lowTrustSensors.length ? lowestSensor : null);
    }

    if (state.activeAttack && !state.detected) {
      state.threat = clamp(state.attackElapsed * 0.38, 0.08, 0.42);
    } else if (state.detected) {
      var normalizedAnomaly = clamp(
        (anomaly - model.isolation.threshold + 0.2) / 0.45,
        0,
        1
      );
      state.threat = Math.max(
        forest.label === "NORMAL" ? 0 : forest.confidence,
        normalizedAnomaly
      );
    } else {
      state.threat = clamp((anomaly - 0.35) * 0.32, 0, 0.08);
    }

    state.mitigated = Boolean(
      state.detected &&
        mitigationInput.checked &&
        state.attackElapsed >= 0.92
    );
  }

  function resolveMode(delta) {
    if (!state.activeAttack) {
      if (state.recoveryRemaining > 0) {
        state.recoveryRemaining = Math.max(0, state.recoveryRemaining - delta);
        state.mode = "RECOVERY";
      } else {
        state.mode = "NORMAL";
      }
      return;
    }
    if (!state.detected) {
      state.mode = "COMPROMISED";
      return;
    }
    if (!mitigationInput.checked) {
      state.mode = "ALERT_ONLY";
      return;
    }
    if (!state.mitigated) {
      state.mode = "ISOLATING";
      return;
    }
    if (
      state.predicted === "STEERING_INJECTION" ||
      state.predicted === "BRAKE_DOS" ||
      state.predicted === "COORDINATED" ||
      state.predicted === "UNKNOWN"
    ) {
      state.mode = "SAFE_STOP";
    } else if (state.predicted === "BMS_FDIA") {
      state.mode = "LIMP_MODE";
    } else {
      state.mode = "DEGRADED";
    }
  }

  function updateTrustedTwin(signals, profile, delta) {
    var targetSpeed = profile.targetSpeed;
    var twinSpeedMps = state.twinSpeedKmh / 3.6;
    var barrierSpeedKmh =
      Math.sqrt(
        2 * 5.8 * Math.max(0, signals.lidarTruth - 3)
      ) * 3.6;
    if (shieldInput.checked) {
      targetSpeed = Math.min(targetSpeed, barrierSpeedKmh);
    }
    if (state.soc < 8) {
      targetSpeed = Math.min(targetSpeed, 16);
    }

    var speedError = targetSpeed - state.twinSpeedKmh;
    var throttle =
      clamp(speedError / 18, 0, 1) * profile.throttleGain;
    var brake = clamp(-speedError / 13, 0, 1);
    var steering =
      (-state.twinX * 0.055 -
        state.twinYaw * 0.62 +
        Math.sin(state.time * 0.55) * 0.006) *
      profile.steeringGain;
    if (state.driveMode === "PARK") {
      throttle = 0;
      brake = 1;
      steering = 0;
    }

    var acceleration =
      throttle * 2.65 - brake * 5.9 - twinSpeedMps * 0.024;
    twinSpeedMps = clamp(twinSpeedMps + acceleration * delta, 0, 30);
    state.twinSpeedKmh = twinSpeedMps * 3.6;
    state.twinYaw +=
      steering * (0.38 + twinSpeedMps * 0.036) * delta;
    state.twinYaw = clamp(state.twinYaw, -0.72, 0.72);
    state.twinX +=
      Math.sin(state.twinYaw) * twinSpeedMps * delta * 0.46;
    state.twinX = clamp(state.twinX, -6.2, 6.2);

    var longitudinalEquivalent =
      (state.speedKmh - state.twinSpeedKmh) * 0.18;
    state.twinDivergence = Math.sqrt(
      Math.pow(state.x - state.twinX, 2) +
        Math.pow(longitudinalEquivalent, 2)
    );
    trustedTwin.position.x +=
      (state.twinX - trustedTwin.position.x) * clamp(delta * 5, 0, 1);
    trustedTwin.position.z =
      7 + clamp(longitudinalEquivalent, -5, 5);
    trustedTwin.rotation.y +=
      (-state.twinYaw - trustedTwin.rotation.y) *
      clamp(delta * 4.5, 0, 1);
  }

  function updateVehicle(signals, delta) {
    var bus = signals.bus;
    var profile = driveProfiles[state.driveMode] || driveProfiles.AUTONOMOUS;
    updateTrustedTwin(signals, profile, delta);
    var targetSpeed = profile.targetSpeed;
    state.shieldActive = false;
    if (state.mode === "SAFE_STOP") {
      targetSpeed = 0;
    } else if (state.mode === "DEGRADED") {
      targetSpeed = Math.min(targetSpeed, 25);
    } else if (state.mode === "LIMP_MODE") {
      targetSpeed = Math.min(targetSpeed, 18);
    }

    var useFallback = state.mitigated;
    var controlSpeed = useFallback ? state.speedKmh : bus.speed;
    var controlLidar = useFallback ? signals.lidarTruth : bus.lidar;
    var controlSoc = useFallback ? state.soc : bus.soc;
    var currentSpeedMps = state.speedKmh / 3.6;
    var stoppingDistance = 3 + Math.pow(currentSpeedMps, 2) / (2 * 5.8);
    var obstacleMargin = signals.lidarTruth - stoppingDistance;
    var laneMargin = 2.7 - Math.abs(state.x);
    state.safetyMargin = Math.min(laneMargin, obstacleMargin);
    if (shieldInput.checked) {
      var barrierSpeedKmh =
        Math.sqrt(
          2 * 5.8 * Math.max(0, signals.lidarTruth - 3)
        ) * 3.6;
      if (barrierSpeedKmh < targetSpeed) {
        targetSpeed = barrierSpeedKmh;
        state.shieldActive = true;
      }
    }
    var steering =
      -state.x * 0.055 -
      state.yaw * 0.62 +
      Math.sin(state.time * 0.55) * 0.006;
    steering *= profile.steeringGain;

    if (!useFallback) {
      if (
        state.activeAttack === "STEERING_INJECTION" ||
        state.activeAttack === "COORDINATED"
      ) {
        steering += state.activeAttack === "COORDINATED" ? 0.38 : 0.32;
      } else if (state.activeAttack === "GPS_SPOOF") {
        steering = -bus.gpsX * 0.075 - state.yaw * 0.62;
      }
    }
    if (shieldInput.checked) {
      var predictedLane =
        state.x +
        Math.sin(state.yaw + steering * 0.2) *
          currentSpeedMps *
          0.6;
      if (Math.abs(predictedLane) > 2.25) {
        steering +=
          -Math.sign(predictedLane) *
          clamp(0.08 + (Math.abs(predictedLane) - 2.05) * 0.24, 0, 0.42);
        state.shieldActive = true;
      }
    }

    if (controlSoc < 8) {
      targetSpeed = Math.min(targetSpeed, 16);
    }
    if (controlLidar < 6.5) {
      targetSpeed = 0;
    }

    var speedError = targetSpeed - controlSpeed;
    var throttle = clamp(speedError / 18, 0, 1) * profile.throttleGain;
    var brake = clamp(-speedError / 13, 0, 1);
    if (state.driveMode === "PARK") {
      throttle = 0;
      brake = 1;
      steering = 0;
    }
    if (controlLidar < 6.5) {
      brake = 1;
    }

    var brakeAvailable = 1;
    if (
      !useFallback &&
      (state.activeAttack === "BRAKE_DOS" ||
        state.activeAttack === "COORDINATED")
    ) {
      brakeAvailable = 0.04;
    }

    var speedMps = currentSpeedMps;
    var acceleration =
      throttle * 2.65 - brake * 5.9 * brakeAvailable - speedMps * 0.024;
    speedMps = clamp(speedMps + acceleration * delta, 0, 30);
    state.speedKmh = speedMps * 3.6;

    state.yaw += steering * (0.38 + speedMps * 0.036) * delta;
    state.yaw = clamp(state.yaw, -0.72, 0.72);
    state.x += Math.sin(state.yaw) * speedMps * delta * 0.46;
    state.x = clamp(state.x, -6.2, 6.2);
    state.distance += speedMps * delta;
    state.soc = Math.max(0, state.soc - speedMps * delta * 0.000015);
    state.busSpeedKmh = bus.speed;
    state.busSoc = bus.soc;
    state.busLoad = bus.load;

    var worldMotion = speedMps * delta;
    movingObjects.forEach(function (object) {
      object.position.z += worldMotion;
      if (object.position.z > 34) {
        object.position.z -= object.userData.wrap;
      }
    });
    wheels.forEach(function (wheel) {
      wheel.rotation.x -= speedMps * delta / 0.39;
    });

    car.position.x += (state.x - car.position.x) * clamp(delta * 5, 0, 1);
    car.rotation.y +=
      (-state.yaw - car.rotation.y) * clamp(delta * 4.5, 0, 1);
    sensorGroup.position.x = car.position.x;
    sensorGroup.rotation.y = car.rotation.y;
  }

  function updateSensorVisuals() {
    warningBeacon.visible = Boolean(state.activeAttack);
    warningBeacon.scale.setScalar(
      state.activeAttack ? 0.82 + Math.sin(state.time * 8) * 0.18 : 1
    );
    lidarRing.visible =
      state.activeAttack === "LIDAR_PHANTOM" ||
      state.activeAttack === "LIDAR_DEGRADATION" ||
      state.activeAttack === "COORDINATED";
    materials.twin.opacity = state.activeAttack
      ? state.shieldActive
        ? 0.64
        : 0.5
      : 0.28;

    if (state.mitigated) {
      lidarRays.material = materials.isolated;
      cameraCone.material.opacity = 0.16;
    } else if (state.activeAttack) {
      lidarRays.material =
        state.activeAttack === "LIDAR_PHANTOM" ||
        state.activeAttack === "LIDAR_DEGRADATION" ||
        state.activeAttack === "COORDINATED"
          ? materials.danger
          : materials.trusted;
      cameraCone.material.opacity = 0.3;
    } else {
      lidarRays.material = materials.trusted;
      cameraCone.material.opacity = 0.24;
    }
    lidarRays.rotation.y += 0.012;
  }

  function modeLabel(mode) {
    return mode.replace(/_/g, " ");
  }

  function updateInterface() {
    var profile = driveProfiles[state.driveMode] || driveProfiles.AUTONOMOUS;
    modeValue.textContent = profile.label;
    modeContext.textContent = "Safety: " + modeLabel(state.mode);
    twinValue.textContent = state.twinDivergence.toFixed(2);
    twinContext.textContent =
      "Trusted " +
      state.twinSpeedKmh.toFixed(1) +
      " vs actual " +
      state.speedKmh.toFixed(1) +
      " km/h";
    threatValue.textContent = Math.round(state.threat * 100) + "%";
    actualReadout.textContent = state.speedKmh.toFixed(1) + " km/h";
    busReadout.textContent = state.busSpeedKmh.toFixed(1) + " km/h";
    laneReadout.textContent = Math.abs(state.x).toFixed(2) + " m";
    socReadout.textContent = state.busSoc.toFixed(1) + "%";
    loadReadout.textContent = Math.round(state.busLoad * 100) + "%";
    diagnosisReadout.textContent = modeLabel(state.diagnosis);
    safetyMarginReadout.textContent =
      state.safetyMargin.toFixed(2) + " m";
    Object.keys(trustElements).forEach(function (key) {
      var trust = state.trust[key];
      trustElements[key].meter.value = trust;
      trustElements[key].meter.textContent =
        Math.round(trust * 100) + "%";
      trustElements[key].value.textContent =
        Math.round(trust * 100) + "%";
    });
    if (!shieldInput.checked) {
      shieldBadge.textContent = "Barrier shield off";
    } else if (state.shieldActive) {
      shieldBadge.textContent =
        "Barrier active · " + state.safetyMargin.toFixed(2) + " m";
    } else {
      shieldBadge.textContent =
        "Barrier margin " + state.safetyMargin.toFixed(2) + " m";
    }

    if (!state.activeAttack) {
      statusBadge.textContent =
        state.mode === "RECOVERY" ? "Channel recovery" : "All channels trusted";
      detectorBadge.textContent =
        "RF normal · IF " + state.anomaly.toFixed(2);
      threatContext.textContent = "No active attack";
      state.detail =
        state.mode === "RECOVERY"
          ? "Trust recovery is revalidating isolated channels. " +
            profile.description
          : "Counterfactual twin aligned. " + profile.description;
    } else if (!state.detected) {
      statusBadge.textContent = "Disturbance active";
      detectorBadge.textContent = "Analysing CAN residuals";
      threatContext.textContent = "Detection window";
      state.detail =
        "Started " +
        modeLabel(state.activeAttack) +
        "; detector is accumulating temporal evidence.";
    } else {
      statusBadge.textContent =
        state.diagnosis === "PHYSICAL_FAULT"
          ? state.mitigated
            ? "Faulty sensor isolated"
            : "Physical fault detected"
          : state.mitigated
            ? "Malicious channel isolated"
            : "Cyberattack detected";
      detectorBadge.textContent =
        modeLabel(state.diagnosis) +
        " · RF " +
        modeLabel(state.mlPredicted) +
        " " +
        Math.round(state.confidence * 100) +
        "% · IF " +
        state.anomaly.toFixed(2);
      threatContext.textContent =
        state.mitigated && mitigationInput.checked
          ? state.quarantinedSensor
            ? modeLabel(state.quarantinedSensor) + " channel quarantined"
            : "Self-healing response engaged"
          : "Untrusted command path";
      state.detail =
        (classActions[state.predicted] || classActions.UNKNOWN) +
        " Evidence: " +
        state.explanation +
        ".";
    }
    detail.textContent = state.detail;
  }

  function injectOrRemoveAttack() {
    if (state.activeAttack) {
      state.activeAttack = null;
      state.attackElapsed = 0;
      state.detected = false;
      state.mitigated = false;
      state.recoveryRemaining = 3.2;
      injectButton.textContent = "Start scenario";
      select.disabled = false;
      return;
    }
    state.activeAttack = select.value;
    state.attackElapsed = 0;
    state.recoveryRemaining = 0;
    state.running = true;
    runButton.textContent = "Pause";
    injectButton.textContent = "Clear scenario";
    select.disabled = true;
  }

  function resetSimulation() {
    state = createInitialState();
    driveSelect.value = state.driveMode;
    car.position.x = 0;
    car.rotation.y = 0;
    trustedTwin.position.set(0, 0.025, 7);
    trustedTwin.rotation.y = 0;
    sensorGroup.position.x = 0;
    sensorGroup.rotation.y = 0;
    injectButton.textContent = "Start scenario";
    runButton.textContent = "Pause";
    select.disabled = false;
    updateInterface();
  }

  runButton.addEventListener("click", function () {
    state.running = !state.running;
    runButton.textContent = state.running ? "Pause" : "Resume";
  });
  injectButton.addEventListener("click", injectOrRemoveAttack);
  resetButton.addEventListener("click", resetSimulation);
  driveSelect.addEventListener("change", function () {
    state.driveMode = driveProfiles[driveSelect.value]
      ? driveSelect.value
      : "AUTONOMOUS";
    updateInterface();
  });
  mitigationInput.addEventListener("change", function () {
    if (!mitigationInput.checked) {
      state.mitigated = false;
    }
  });
  shieldInput.addEventListener("change", updateInterface);

  var resizeObserver = new ResizeObserver(function () {
    var width = Math.max(320, stage.clientWidth);
    var height = Math.max(300, stage.clientHeight);
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  });
  resizeObserver.observe(stage);

  var lastTime = performance.now();
  var interfaceAccumulator = 0;
  function animate(now) {
    if (!root.isConnected) {
      resizeObserver.disconnect();
      renderer.dispose();
      return;
    }
    var delta = Math.min((now - lastTime) / 1000, 0.05);
    lastTime = now;

    if (state.running) {
      state.time += delta;
      if (state.activeAttack) {
        state.attackElapsed += delta;
      }
      var signals = buildSignals();
      updateTrust(signals, delta);
      updateDetection(signals);
      resolveMode(delta);
      updateVehicle(signals, delta);
      updateSensorVisuals();
      interfaceAccumulator += delta;
      if (interfaceAccumulator >= 0.1) {
        updateInterface();
        interfaceAccumulator = 0;
      }
    }

    camera.position.x +=
      (state.x * 0.34 + 9.5 - camera.position.x) * clamp(delta * 2.3, 0, 1);
    camera.lookAt(new THREE.Vector3(state.x * 0.34, 0.8, -11));
    renderer.render(scene, camera);
    window.requestAnimationFrame(animate);
  }

  updateInterface();
  window.requestAnimationFrame(animate);
})();
