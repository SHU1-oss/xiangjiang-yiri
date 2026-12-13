(function () {
  const chapters = [
    { no: "一", title: "晨雾·江面", start: 0, mood: "静", text: "水声、远处锣声、筝泛音与竹笛短句。" },
    { no: "二", title: "江面·主题", start: 32.0, mood: "舒展", text: "竹笛完整主题，筝琶音与弦乐气层进入。" },
    { no: "三", title: "稻浪·劳作", start: 65.3, mood: "流动", text: "板鼓、木鱼与沙锤，筝转为十六分音符。" },
    { no: "四", title: "远山·号角", start: 95.3, mood: "高涨", text: "大鼓与锣进入，主题移高七度，全奏。" },
    { no: "五", title: "归舟·回声", start: 132.3, mood: "回落", text: "主题回到原调，织体抽薄，低音长音。" },
    { no: "六", title: "灯影·余音", start: 168.3, mood: "消散", text: "水声回归，筝泛音与竹笛长音收束。" }
  ];

  const audio = document.getElementById("audio");
  const playBtn = document.getElementById("playBtn");
  const heroPlay = document.getElementById("heroPlay");
  const seek = document.getElementById("seek");
  const curTime = document.getElementById("curTime");
  const durTime = document.getElementById("durTime");
  const trackSub = document.getElementById("trackSub");
  const viz = document.getElementById("viz");
  const chips = document.getElementById("chapters");
  const cards = document.getElementById("chapterCards");
  const nav = document.getElementById("nav");
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.querySelector(".nav-links");

  const fmt = (s) => {
    if (!isFinite(s)) return "00:00";
    const m = Math.floor(s / 60);
    const x = Math.floor(s % 60);
    return String(m).padStart(2, "0") + ":" + String(x).padStart(2, "0");
  };

  // 跳转播放：等元数据就绪后定位，避免服务器不支持 Range 时跳转失效
  function jump(t) {
    const target = Math.max(0, t);
    const apply = () => {
      const end = isFinite(audio.duration) && audio.duration > 0
        ? Math.max(0, audio.duration - 0.2) : target;
      try { audio.currentTime = Math.min(target, end); } catch (e) { /* 忽略 */ }
      const p = audio.play();
      if (p && p.catch) p.catch(() => {});
    };
    if (audio.readyState >= 1) apply();
    else audio.addEventListener("loadedmetadata", apply, { once: true });
  }

  // 章节按钮
  chapters.forEach((c, i) => {
    const b = document.createElement("button");
    b.className = "chip";
    b.textContent = c.title;
    b.addEventListener("click", () => jump(c.start + 0.01));
    chips.appendChild(b);

    const card = document.createElement("article");
    card.className = "chapter-card reveal";
    card.innerHTML = '<div class="no">段落 ' + c.no + ' · ' + c.mood + '</div>' +
      '<h3>' + c.title + '</h3>' +
      '<div class="t">' + fmt(c.start) + '</div>' +
      '<p>' + c.text + '</p>';
    card.addEventListener("click", () => {
      jump(c.start + 0.01);
      document.getElementById("listen").scrollIntoView({ behavior: "smooth" });
    });
    cards.appendChild(card);
  });

  // 播放控制
  const play = () => { audio.play(); };
  const pause = () => { audio.pause(); };
  const toggle = () => { audio.paused ? play() : pause(); };
  playBtn.addEventListener("click", toggle);
  heroPlay.addEventListener("click", () => {
    document.getElementById("listen").scrollIntoView({ behavior: "smooth" });
    setTimeout(play, 420);
  });

  const setIcon = () => { playBtn.textContent = audio.paused ? "▶" : "❚❚"; };
  audio.addEventListener("play", setIcon);
  audio.addEventListener("pause", setIcon);
  audio.addEventListener("loadedmetadata", () => { durTime.textContent = fmt(audio.duration); });

  audio.addEventListener("timeupdate", () => {
    if (!audio.duration) return;
    seek.value = String(Math.round(audio.currentTime / audio.duration * 1000));
    curTime.textContent = fmt(audio.currentTime);
    const idx = chapters.reduce((acc, c, i) => (audio.currentTime >= c.start ? i : acc), 0);
    [...chips.children].forEach((el, i) => el.classList.toggle("active", i === idx));
    trackSub.textContent = chapters[idx].title + " · " + chapters[idx].mood;
  });
  seek.addEventListener("input", () => {
    if (!audio.duration) return;
    audio.currentTime = seek.value / 1000 * audio.duration;
  });

  // 可视化
  let analyser = null, data = null, ctx = null, raf = 0;
  function resizeCanvas() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = viz.clientWidth, h = viz.clientHeight;
    viz.width = Math.floor(w * dpr);
    viz.height = Math.floor(h * dpr);
    viz.getContext("2d").setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resizeCanvas();
  window.addEventListener("resize", () => { resizeCanvas(); if (audio.paused) draw(); });

  function ensureAnalyser() {
    if (analyser) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    const src = ctx.createMediaElementSource(audio);
    analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    analyser.smoothingTimeConstant = 0.82;
    src.connect(analyser);
    analyser.connect(ctx.destination);
    data = new Uint8Array(analyser.frequencyBinCount);
  }

  function draw() {
    const c = viz.getContext("2d");
    const w = viz.clientWidth, h = viz.clientHeight;
    c.clearRect(0, 0, w, h);
    c.strokeStyle = "rgba(43,86,104,.10)";
    c.lineWidth = 1;
    for (let i = 1; i < 4; i++) {
      c.beginPath(); c.moveTo(0, h / 4 * i); c.lineTo(w, h / 4 * i); c.stroke();
    }
    if (!analyser) {
      // 未播放时绘制一条静态的“声波预告”，避免出现空白区
      const n = 72, bw = w / n;
      for (let i = 0; i < n; i++) {
        const t = i / n;
        const env = Math.sin(Math.PI * t) * 0.6 + 0.4;
        const v = (0.32 + 0.26 * Math.sin(i * 0.55) + 0.18 * Math.sin(i * 1.9 + 1.2)) * env;
        const bh = Math.max(3, Math.abs(v) * h * 0.62);
        const x = i * bw;
        c.fillStyle = "rgba(43,86,104,.20)";
        c.fillRect(x + bw * 0.18, h - bh, bw * 0.64, bh);
      }
      raf = 0;
      return;
    }
    analyser.getByteFrequencyData(data);
    const n = 72;
    const step = Math.floor(data.length / n) || 1;
    const bw = w / n;
    for (let i = 0; i < n; i++) {
      let v = 0;
      for (let k = 0; k < step; k++) v = Math.max(v, data[i * step + k] || 0);
      const bh = Math.max(2, (v / 255) * (h * 0.82));
      const x = i * bw;
      const t = i / n;
      const r = Math.round(60 + 110 * t), g = Math.round(110 + 50 * Math.sin(t * 3)), b = Math.round(120 - 40 * t);
      c.fillStyle = "rgba(" + r + "," + g + "," + b + ",.55)";
      c.fillRect(x + bw * 0.18, h - bh, bw * 0.64, bh);
      c.fillStyle = "rgba(43,86,104,.18)";
      c.fillRect(x + bw * 0.18, h, bw * 0.64, -bh * 0.28);
    }
    c.strokeStyle = "rgba(27,31,30,.22)";
    c.beginPath(); c.moveTo(0, h - 1); c.lineTo(w, h - 1); c.stroke();
    raf = requestAnimationFrame(draw);
  }
  draw();

  audio.addEventListener("play", () => {
    ensureAnalyser();
    if (ctx && ctx.state === "suspended") ctx.resume();
    if (!raf) draw();
  });

  // 导航与滚动
  window.addEventListener("scroll", () => {
    nav.classList.toggle("scrolled", window.scrollY > 30);
  }, { passive: true });
  navToggle.addEventListener("click", () => navLinks.classList.toggle("open"));
  navLinks.querySelectorAll("a").forEach(a => a.addEventListener("click", () => navLinks.classList.remove("open")));

  // 入场动画
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.remove("pre"); e.target.classList.add("in"); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll(".section, .chapter-card, .design-grid article, .dl, .gallery figure").forEach(el => {
    el.classList.add("reveal", "pre"); io.observe(el);
  });

  // 空格键播放
  document.addEventListener("keydown", (e) => {
    if (e.code === "Space" && e.target.tagName !== "INPUT" && e.target.tagName !== "BUTTON") {
      e.preventDefault(); toggle();
    }
  });
})();
