#!/usr/bin/env python3

from datetime import datetime
from flask import Flask, jsonify, request
import os
import threading
import time

DEVICE = "/dev/ataquex86"
DEMO_MODE = os.getenv("ATAQUEX86_DEMO", "0") == "1"
PORT = int(os.getenv("PORT", "5000"))
MAX_SAMPLES = 60
SAMPLE_INTERVAL_SECONDS = 1

CHANNELS = {
    1: {"id": 1, "name": "Canal 1", "gpio": "GPIO17"},
    2: {"id": 2, "name": "Canal 2", "gpio": "GPIO27"},
}

app = Flask(__name__)

state_lock = threading.Lock()
samples = []
events = []
active_channel = 1
last_value = None
last_sample_timestamp = None
device_online = False
last_error = None if DEMO_MODE else "Esperando primera lectura del dispositivo"
demo_timestamp = 0


def now_label():
    return datetime.now().strftime("%H:%M:%S")


def add_event(level, message):
    with state_lock:
        events.insert(
            0,
            {
                "time": now_label(),
                "level": level,
                "message": message,
            },
        )

        if len(events) > 80:
            del events[80:]


def read_sample():
    global demo_timestamp

    if DEMO_MODE:
        demo_timestamp += 1

        if active_channel == 1:
            value = 1 if demo_timestamp % 9 in (0, 1, 5) else 0
        else:
            value = 1 if demo_timestamp % 14 in (2, 3, 4, 10) else 0

        return demo_timestamp, value

    with open(DEVICE, "r", encoding="utf-8") as dev:
        raw_data = dev.read().strip()

    timestamp, value = raw_data.split(",")

    return int(timestamp), int(value)


def select_channel(channel_id):
    if DEMO_MODE:
        return

    with open(DEVICE, "w", encoding="utf-8") as dev:
        dev.write(str(channel_id))


def reset_samples(message=None):
    global last_value, last_sample_timestamp

    with state_lock:
        samples.clear()
        last_value = None
        last_sample_timestamp = None

    if message:
        add_event("WARN", message)


def acquisition_loop():
    global device_online, last_error, last_value, last_sample_timestamp

    previous_error = None

    while True:
        try:
            timestamp, value = read_sample()

            with state_lock:
                channel = CHANNELS[active_channel]
                samples.append(
                    {
                        "timestamp": timestamp,
                        "value": value,
                        "channel": active_channel,
                    }
                )

                if len(samples) > MAX_SAMPLES:
                    samples.pop(0)

                last_value = value
                last_sample_timestamp = timestamp
                device_online = True
                last_error = None

            previous_error = None
            add_event(
                "INFO",
                f"Muestra t={timestamp}s valor={value} ({channel['name']} - {channel['gpio']})",
            )

        except Exception as exc:
            error_message = str(exc)

            with state_lock:
                device_online = False
                last_error = error_message

            if error_message != previous_error:
                add_event("ERR", f"No se pudo leer {DEVICE}: {error_message}")
                previous_error = error_message

        time.sleep(SAMPLE_INTERVAL_SECONDS)


def snapshot_state():
    with state_lock:
        channel = CHANNELS[active_channel]
        return {
            "device": DEVICE,
            "deviceOnline": device_online,
            "lastError": last_error,
            "sampleRate": SAMPLE_INTERVAL_SECONDS,
            "maxSamples": MAX_SAMPLES,
            "activeChannel": channel,
            "channels": list(CHANNELS.values()),
            "samples": list(samples),
            "lastValue": last_value,
            "lastSampleTimestamp": last_sample_timestamp,
            "bufferSize": len(samples),
            "events": list(events),
            "systemTime": now_label(),
            "platform": "Raspberry Pi 3",
            "demoMode": DEMO_MODE,
            "version": "1.0.0",
        }


@app.route("/")
def index():
    return """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ataquex86 Signal Lab</title>
  <style>
    :root {
      --bg: #101719;
      --panel: #121a1c;
      --panel-2: #172023;
      --line: #2a3638;
      --line-strong: #5d696b;
      --text: #d9d4c8;
      --muted: #96958d;
      --green: #93c47d;
      --green-soft: rgba(147, 196, 125, 0.12);
      --orange: #dca24b;
      --red: #d96b6b;
      --grid: rgba(217, 212, 200, 0.08);
      --axis: rgba(217, 212, 200, 0.34);
      --canvas-text: #b8b3a8;
      --signal: #93c47d;
      --shadow: none;
      --mono: ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", monospace;
      --sans: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    body[data-theme="light"] {
      --bg: #faf9f3;
      --panel: #fffef9;
      --panel-2: #eef5ef;
      --line: #e3ded0;
      --line-strong: #a8a191;
      --text: #242722;
      --muted: #6d7067;
      --green: #3b7d57;
      --green-soft: #e5f0e8;
      --orange: #a6662a;
      --red: #b84e4e;
      --grid: rgba(36, 39, 34, 0.1);
      --axis: rgba(36, 39, 34, 0.28);
      --canvas-text: #6d7067;
      --signal: #2f6f4e;
      --shadow: 0 1px 2px rgba(36, 39, 34, 0.06);
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      min-height: 100dvh;
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      font-size: 13px;
      letter-spacing: 0;
      overflow: hidden;
    }

    button {
      font: inherit;
    }

    .shell {
      height: 100dvh;
      display: grid;
      grid-template-rows: 52px minmax(0, 1fr) 30px;
      gap: 0;
      padding: 0;
      background: var(--bg);
      overflow: hidden;
    }

    .topbar,
    .footer {
      background: var(--panel);
      border: 0;
      box-shadow: var(--shadow);
    }

    .topbar,
    .footer {
      min-height: 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 0 16px;
      border-bottom: 1px solid var(--line);
      border-radius: 0;
    }

    .brand {
      display: flex;
      align-items: center;
      min-width: 0;
    }

    .title {
      font-size: clamp(1rem, 1.3vw, 1.35rem);
      font-weight: 800;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .brand-name,
    .meta strong,
    .accent {
      color: var(--green);
    }

    .brand-subtitle {
      color: var(--text);
      font-size: clamp(0.68rem, 0.9vw, 0.78rem);
      font-weight: 500;
      letter-spacing: 0.08em;
      margin-left: 8px;
      text-transform: uppercase;
    }

    .meta {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 0;
      color: var(--muted);
      flex-wrap: wrap;
      font-size: 0.82rem;
    }

    .meta-item {
      min-width: 112px;
      display: grid;
      gap: 3px;
      padding: 0 14px;
      border-left: 1px solid var(--line);
    }

    .meta-label {
      color: var(--muted);
      font-family: var(--mono);
      font-size: 0.62rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .meta-value {
      color: var(--text);
      font-family: var(--mono);
      font-size: 0.72rem;
    }

    .theme-button {
      width: 28px;
      height: 28px;
      display: inline-grid;
      place-items: center;
      padding: 0;
      color: var(--text);
      background: transparent;
      border: 0;
      border-radius: 0;
      cursor: pointer;
      flex: 0 0 auto;
    }

    .theme-button:hover {
      border-color: var(--line-strong);
    }

    .theme-button:focus-visible {
      outline: 1px solid var(--green);
      outline-offset: 4px;
    }

    .theme-button svg {
      width: 18px;
      height: 18px;
      stroke: currentColor;
      stroke-width: 2;
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    .meta,
    .small-stat,
    .event,
    .value-box,
    .channel-number,
    .channel-gpio,
    #device,
    #systemTime {
      font-family: var(--mono);
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--red);
      display: inline-block;
      margin-right: 6px;
    }

    .dot.online {
      background: var(--green);
    }

    .workspace {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 268px;
      gap: 0;
      min-height: 0;
      overflow: hidden;
      padding: 0;
      background: var(--bg);
    }

    .panel {
      background: transparent;
      box-shadow: none;
      border-radius: 0;
      min-width: 0;
      overflow: hidden;
    }

    .sidebar {
      display: grid;
      gap: 12px;
      align-content: start;
      padding: 12px 16px 10px 14px;
      border-left: 1px solid var(--line);
      overflow: auto;
      order: 2;
    }

    .sidebar section {
      padding-bottom: 12px;
      border-bottom: 1px solid var(--line);
    }

    .sidebar section:last-of-type {
      border-bottom: 0;
    }

    .label {
      color: var(--muted);
      font-size: 0.68rem;
      font-weight: 800;
      text-transform: uppercase;
      margin-bottom: 8px;
      letter-spacing: 0.08em;
    }

    .channel-list {
      display: grid;
      gap: 2px;
    }

    .channel-button {
      width: 100%;
      min-height: 36px;
      display: grid;
      grid-template-columns: 34px 1fr;
      align-items: center;
      gap: 6px;
      color: var(--text);
      background: transparent;
      border: 0;
      border-left: 3px solid transparent;
      border-radius: 0;
      cursor: pointer;
      text-align: left;
      padding: 6px 8px;
      transition: border-color 120ms ease, background 120ms ease;
    }

    .channel-button:hover {
      background: var(--panel-2);
    }

    .channel-button.active {
      border-left-color: var(--green);
      background: var(--green-soft);
      color: var(--text);
    }

    .channel-number {
      font-size: 1rem;
      font-weight: 800;
      text-align: center;
    }

    .channel-name {
      font-weight: 800;
      font-size: 0.8rem;
    }

    .channel-gpio {
      color: var(--muted);
      margin-top: 2px;
      font-size: 0.74rem;
    }

    .active .channel-gpio {
      color: var(--green);
    }

    .value-box {
      height: 40px;
      display: flex;
      align-items: center;
      background: transparent;
      border: 0;
      color: var(--green);
      font-size: 1.9rem;
      font-weight: 800;
    }

    .small-stat {
      display: grid;
      gap: 6px;
      color: var(--muted);
      line-height: 1.35;
      font-size: 0.76rem;
    }

    .small-stat strong {
      color: var(--green);
    }

    .bar {
      height: 9px;
      border-radius: 0;
      overflow: hidden;
      background: color-mix(in srgb, var(--line) 55%, transparent);
    }

    .bar span {
      display: block;
      height: 100%;
      width: 0%;
      background:
        repeating-linear-gradient(
          90deg,
          var(--green) 0 7px,
          transparent 7px 9px
        );
    }

    .reset-button {
      width: 100%;
      min-height: 36px;
      color: var(--text);
      background: transparent;
      border: 1px solid var(--line-strong);
      border-radius: 3px;
      cursor: pointer;
      font-weight: 800;
      font-size: 0.78rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .reset-button:hover {
      background: var(--green);
      border-color: var(--green);
      color: var(--bg);
    }

    .hint {
      color: var(--orange);
      line-height: 1.4;
      border-top: 1px solid var(--line);
      padding-top: 8px;
      font-size: 0.72rem;
    }

    .main {
      display: grid;
      grid-template-rows: minmax(0, 1fr) 190px;
      gap: 0;
      min-height: 0;
      overflow: hidden;
      order: 1;
      padding: 0;
    }

    .chart-panel {
      position: relative;
      padding: 12px 16px 10px 16px;
      display: grid;
      grid-template-rows: auto 1fr;
      min-height: 0;
    }

    .chart-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      margin-bottom: 6px;
    }

    .chart-title {
      font-size: clamp(0.78rem, 1vw, 0.9rem);
      font-weight: 800;
      font-family: var(--mono);
    }

    .live-pill {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 4px 8px;
      color: var(--text);
      background: var(--green-soft);
      font-family: var(--mono);
      font-size: 0.72rem;
    }

    .canvas-wrap {
      min-height: 0;
      position: relative;
    }

    canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .events-panel {
      padding: 10px 16px 0 16px;
      display: grid;
      grid-template-rows: auto 1fr;
      min-height: 0;
      border-top: 1px solid var(--line);
    }

    .events-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 6px;
    }

    .event-header {
      display: grid;
      grid-template-columns: 76px 62px 1fr;
      gap: 8px;
      padding: 0 0 6px;
      border-bottom: 1px solid var(--line);
      color: var(--muted);
      font-family: var(--mono);
      font-size: 0.64rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }

    .ghost-button {
      color: var(--muted);
      background: transparent;
      border: 1px solid var(--line);
      border-radius: 3px;
      padding: 4px 8px;
      cursor: pointer;
      font-size: 0.74rem;
    }

    .ghost-button:hover {
      color: var(--text);
      border-color: var(--line-strong);
    }

    .event-list {
      overflow: auto;
      display: grid;
      align-content: start;
      gap: 3px;
      padding-right: 6px;
      padding-top: 6px;
    }

    .event {
      display: grid;
      grid-template-columns: 76px 62px 1fr;
      gap: 8px;
      color: var(--muted);
      white-space: nowrap;
      font-size: 0.72rem;
    }

    .event .INFO {
      color: var(--green);
    }

    .event .WARN {
      color: var(--orange);
    }

    .event .ERR {
      color: var(--red);
    }

    .footer {
      color: var(--muted);
      flex-wrap: wrap;
      font-size: 0.72rem;
      border-top: 1px solid var(--line);
      border-radius: 0;
    }

    .footer span {
      white-space: nowrap;
      padding-right: 22px;
      margin-right: 22px;
      border-right: 1px solid var(--line);
    }

    .footer span:last-child {
      border-right: 0;
      margin-right: 0;
      padding-right: 0;
    }

    .error-line {
      color: var(--red);
      overflow-wrap: anywhere;
    }

    @media (max-width: 900px) {
      body {
        overflow: auto;
      }

      .shell {
        height: auto;
        min-height: 100dvh;
        overflow: visible;
      }

      .workspace {
        grid-template-columns: 1fr;
        overflow: visible;
      }

      .main {
        grid-template-rows: 360px 220px;
        order: 1;
      }

      .sidebar {
        order: 2;
        overflow: visible;
        border-left: 0;
        border-top: 1px solid var(--line);
      }

      .topbar {
        align-items: flex-start;
        flex-direction: column;
      }

      .meta {
        justify-content: flex-start;
      }
    }

    @media (max-width: 560px) {
      .shell {
        padding: 0;
        grid-template-rows: auto auto auto;
      }

      .main,
      .sidebar,
      .chart-panel,
      .events-panel {
        padding: 12px;
      }

      .channel-button {
        grid-template-columns: 52px 1fr;
      }

      .event {
        grid-template-columns: 68px 48px 1fr;
        font-size: 0.8rem;
      }
    }
  </style>
</head>
<body data-theme="dark">
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="title"><span class="brand-name">ataquex86</span><span class="brand-subtitle">Signal Lab</span></div>
      </div>
      <div class="meta">
        <div class="meta-item">
          <span class="meta-label">Dispositivo</span>
          <span class="meta-value" id="device">/dev/ataquex86</span>
        </div>
        <div class="meta-item">
          <span class="meta-label">Adquisicion</span>
          <span class="meta-value"><span id="statusDot" class="dot"></span><strong id="statusText">INACTIVA</strong></span>
        </div>
        <div class="meta-item">
          <span class="meta-label">Muestreo</span>
          <span class="meta-value"><strong>1</strong> muestra/s (1 Hz)</span>
        </div>
        <div class="meta-item">
          <span class="meta-label">Plataforma</span>
          <span class="meta-value" id="platform">Raspberry Pi 3</span>
        </div>
        <button id="themeButton" class="theme-button" type="button" aria-label="Cambiar a modo oscuro"></button>
      </div>
    </header>

    <main class="workspace">
      <aside class="panel sidebar">
        <section>
          <div class="label">Canales</div>
          <div id="channelList" class="channel-list"></div>
        </section>

        <section>
          <div class="label">Valor actual</div>
          <div id="lastValue" class="value-box">-</div>
        </section>

        <section class="small-stat">
          <div class="label">Canal activo</div>
          <div><strong id="activeLabel">Canal 1 - GPIO17</strong></div>
          <div>Ultima muestra: <span id="lastTimestamp">sin datos</span></div>
          <div>Buffer: <span id="bufferText">0 / 60 muestras</span></div>
          <div class="bar"><span id="bufferBar"></span></div>
          <div id="errorLine" class="error-line"></div>
        </section>

        <button id="resetButton" class="reset-button">Reset grafico</button>

        <div class="hint">
          Al cambiar de canal, la captura se reinicia y el grafico vuelve a cero.
        </div>
      </aside>

      <section class="main">
        <section class="panel chart-panel">
          <div class="chart-head">
            <div class="chart-title">Canal visible: <span id="chartChannel" class="accent">Canal 1 - GPIO17</span></div>
            <div class="live-pill"><span id="liveDot" class="dot"></span><span id="liveText">Sin lectura</span></div>
          </div>
          <div class="canvas-wrap">
            <canvas id="signalCanvas"></canvas>
          </div>
        </section>

        <section class="panel events-panel">
          <div class="events-head">
            <div class="label">Eventos</div>
            <button id="clearEventsButton" class="ghost-button">Limpiar</button>
          </div>
          <div class="event-header">
            <span>Hora</span>
            <span>Nivel</span>
            <span>Mensaje</span>
          </div>
          <div id="events" class="event-list"></div>
        </section>
      </section>
    </main>

    <footer class="footer">
      <span>Hora del sistema: <strong id="systemTime" class="accent">--:--:--</strong></span>
      <span>Frecuencia: <strong class="accent">1 Hz</strong></span>
      <span>Ventana: <strong id="windowSize" class="accent">60 muestras</strong></span>
      <span>ataquex86 Signal Lab v<span id="version">1.0.0</span></span>
    </footer>
  </div>

  <script>
    const canvas = document.getElementById("signalCanvas");
    const ctx = canvas.getContext("2d");
    const themeButton = document.getElementById("themeButton");

    let appState = {
      samples: [],
      channels: [],
      activeChannel: { id: 1, name: "Canal 1", gpio: "GPIO17" },
      maxSamples: 60,
      deviceOnline: false,
      lastValue: null
    };

    function cssVar(name) {
      return getComputedStyle(document.body).getPropertyValue(name).trim();
    }

    function setTheme(theme) {
      const isDark = theme !== "light";
      document.body.dataset.theme = isDark ? "dark" : "light";
      themeButton.setAttribute(
        "aria-label",
        isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"
      );
      themeButton.innerHTML = isDark
        ? `<svg viewBox="0 0 24 24" aria-hidden="true">
             <circle cx="12" cy="12" r="4"></circle>
             <path d="M12 2v2"></path>
             <path d="M12 20v2"></path>
             <path d="m4.93 4.93 1.41 1.41"></path>
             <path d="m17.66 17.66 1.41 1.41"></path>
             <path d="M2 12h2"></path>
             <path d="M20 12h2"></path>
             <path d="m6.34 17.66-1.41 1.41"></path>
             <path d="m19.07 4.93-1.41 1.41"></path>
           </svg>`
        : `<svg viewBox="0 0 24 24" aria-hidden="true">
             <path d="M20 14.7A8 8 0 0 1 9.3 4 7 7 0 1 0 20 14.7z"></path>
           </svg>`;
      drawChart();
    }

    function toggleTheme() {
      const nextTheme = document.body.dataset.theme === "dark" ? "light" : "dark";
      setTheme(nextTheme);
    }

    function resizeCanvas() {
      const ratio = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * ratio));
      canvas.height = Math.max(1, Math.floor(rect.height * ratio));
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      drawChart();
    }

    function setText(id, text) {
      document.getElementById(id).textContent = text;
    }

    function renderChannels() {
      const list = document.getElementById("channelList");
      list.innerHTML = "";

      appState.channels.forEach((channel) => {
        const button = document.createElement("button");
        button.className = "channel-button" + (channel.id === appState.activeChannel.id ? " active" : "");
        button.innerHTML = `
          <div class="channel-number">${channel.id}</div>
          <div>
            <div class="channel-name">${channel.name}</div>
            <div class="channel-gpio">${channel.gpio}</div>
          </div>
        `;
        button.addEventListener("click", () => changeChannel(channel.id));
        list.appendChild(button);
      });
    }

    function renderEvents() {
      const box = document.getElementById("events");
      box.innerHTML = "";

      appState.events.forEach((event) => {
        const row = document.createElement("div");
        row.className = "event";
        row.innerHTML = `
          <span>${event.time}</span>
          <span class="${event.level}">${event.level}</span>
          <span>${event.message}</span>
        `;
        box.appendChild(row);
      });
    }

    function updateHeader() {
      setText("device", appState.demoMode ? `${appState.device} (demo)` : appState.device);
      setText("statusText", appState.deviceOnline ? "ACTIVA" : "ERROR");
      setText("liveText", appState.demoMode ? "Demo" : (appState.deviceOnline ? "En vivo" : "Sin dispositivo"));
      setText("platform", appState.platform);
      setText("systemTime", appState.systemTime);
      setText("version", appState.version);
      setText("windowSize", `${appState.maxSamples} muestras`);

      document.getElementById("statusDot").classList.toggle("online", appState.deviceOnline);
      document.getElementById("liveDot").classList.toggle("online", appState.deviceOnline);
    }

    function updateSidebar() {
      const channelText = `${appState.activeChannel.name} - ${appState.activeChannel.gpio}`;
      const bufferPercent = Math.min(100, (appState.bufferSize / appState.maxSamples) * 100);

      setText("lastValue", appState.lastValue === null ? "-" : appState.lastValue);
      setText("activeLabel", channelText);
      setText("chartChannel", channelText);
      setText("lastTimestamp", appState.lastSampleTimestamp === null ? "sin datos" : `t = ${appState.lastSampleTimestamp} s`);
      setText("bufferText", `${appState.bufferSize} / ${appState.maxSamples} muestras`);
      setText("errorLine", appState.lastError ? appState.lastError : "");

      document.getElementById("bufferBar").style.width = `${bufferPercent}%`;
    }

    function drawGrid(plot, latestTimestamp) {
      ctx.strokeStyle = cssVar("--grid");
      ctx.lineWidth = 1;
      ctx.setLineDash([5, 6]);

      for (let i = 0; i <= 6; i += 1) {
        const x = plot.left + (plot.width * i) / 6;
        ctx.beginPath();
        ctx.moveTo(x, plot.top);
        ctx.lineTo(x, plot.bottom);
        ctx.stroke();
      }

      [0, 0.5, 1].forEach((value) => {
        const y = yForValue(value, plot);
        ctx.beginPath();
        ctx.moveTo(plot.left, y);
        ctx.lineTo(plot.right, y);
        ctx.stroke();
      });

      ctx.setLineDash([]);
      ctx.strokeStyle = cssVar("--axis");
      ctx.beginPath();
      ctx.moveTo(plot.left, plot.top);
      ctx.lineTo(plot.left, plot.bottom);
      ctx.lineTo(plot.right, plot.bottom);
      ctx.stroke();

      ctx.fillStyle = cssVar("--canvas-text");
      ctx.font = "11px ui-monospace, Consolas, monospace";
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillText("1", plot.left - 10, yForValue(1, plot));
      ctx.fillText("0", plot.left - 10, yForValue(0, plot));

      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      for (let i = 0; i <= 6; i += 1) {
        const secondsBack = appState.maxSamples - (appState.maxSamples * i) / 6;
        const label = i === 6 ? "0" : `-${Math.round(secondsBack)}`;
        const x = plot.left + (plot.width * i) / 6;
        ctx.fillText(label, x, plot.bottom + 11);
      }

      ctx.save();
      ctx.translate(18, plot.top + plot.height / 2);
      ctx.rotate(-Math.PI / 2);
      ctx.fillText("Estado logico", 0, 0);
      ctx.restore();

      ctx.fillText("Tiempo [s]", plot.left + plot.width / 2, plot.bottom + 32);
    }

    function xForTimestamp(timestamp, latestTimestamp, plot) {
      const age = latestTimestamp - timestamp;
      const normalized = 1 - age / Math.max(1, appState.maxSamples - 1);
      return plot.left + Math.max(0, Math.min(1, normalized)) * plot.width;
    }

    function yForValue(value, plot) {
      const clamped = Math.max(0, Math.min(1, value));
      return plot.bottom - clamped * plot.height;
    }

    function drawSignal(plot, latestTimestamp) {
      const samples = appState.samples;

      if (!samples.length) {
        ctx.fillStyle = cssVar("--canvas-text");
        ctx.font = "12px ui-monospace, Consolas, monospace";
        ctx.textAlign = "center";
        ctx.fillText("Sin muestras disponibles", plot.left + plot.width / 2, plot.top + plot.height / 2);
        return;
      }

      ctx.strokeStyle = cssVar("--signal");
      ctx.lineWidth = 1.5;
      ctx.beginPath();

      samples.forEach((sample, index) => {
        const x = xForTimestamp(sample.timestamp, latestTimestamp, plot);
        const y = yForValue(sample.value, plot);

        if (index === 0) {
          ctx.moveTo(x, y);
          return;
        }

        const previous = samples[index - 1];
        const previousX = xForTimestamp(previous.timestamp, latestTimestamp, plot);
        const previousY = yForValue(previous.value, plot);

        ctx.lineTo(x, previousY);
        ctx.lineTo(x, y);
      });

      ctx.stroke();

      const last = samples[samples.length - 1];
      const lastX = xForTimestamp(last.timestamp, latestTimestamp, plot);
      const lastY = yForValue(last.value, plot);

      ctx.fillStyle = cssVar("--signal");
      ctx.beginPath();
      ctx.arc(lastX, lastY, 3, 0, Math.PI * 2);
      ctx.fill();
    }

    function drawChart() {
      const rect = canvas.getBoundingClientRect();
      const width = rect.width;
      const height = rect.height;

      ctx.clearRect(0, 0, width, height);

      const plot = {
        left: 44,
        top: 10,
        right: width - 10,
        bottom: height - 44
      };
      plot.width = plot.right - plot.left;
      plot.height = plot.bottom - plot.top;

      if (plot.width < 80 || plot.height < 80) {
        return;
      }

      const latestTimestamp = appState.samples.length
        ? appState.samples[appState.samples.length - 1].timestamp
        : 0;

      drawGrid(plot, latestTimestamp);
      drawSignal(plot, latestTimestamp);
    }

    async function refreshState() {
      try {
        const response = await fetch("/api/state");
        appState = await response.json();
        renderChannels();
        renderEvents();
        updateHeader();
        updateSidebar();
        drawChart();
      } catch (error) {
        console.error(error);
      }
    }

    async function changeChannel(channelId) {
      await fetch("/api/channel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ channel: channelId })
      });
      await refreshState();
    }

    async function resetChart() {
      await fetch("/api/reset", { method: "POST" });
      await refreshState();
    }

    async function clearEvents() {
      await fetch("/api/events/clear", { method: "POST" });
      await refreshState();
    }

    document.getElementById("resetButton").addEventListener("click", resetChart);
    document.getElementById("clearEventsButton").addEventListener("click", clearEvents);
    themeButton.addEventListener("click", toggleTheme);
    window.addEventListener("resize", resizeCanvas);

    localStorage.removeItem("ataquex86-theme");
    localStorage.removeItem("ataquex86-theme-v2");
    localStorage.removeItem("ataquex86-theme-v3");
    setTheme("dark");
    refreshState().then(resizeCanvas);
    setInterval(refreshState, 1000);
  </script>
</body>
</html>
    """


@app.route("/api/state")
def api_state():
    return jsonify(snapshot_state())


@app.route("/api/channel", methods=["POST"])
def api_channel():
    global active_channel

    payload = request.get_json(silent=True) or {}

    try:
        channel_id = int(payload.get("channel", 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Canal invalido"}), 400

    if channel_id not in CHANNELS:
        return jsonify({"ok": False, "error": "Canal invalido"}), 400

    try:
        select_channel(channel_id)
    except Exception as exc:
        add_event("ERR", f"No se pudo cambiar a canal {channel_id}: {exc}")
        return jsonify({"ok": False, "error": str(exc)}), 503

    with state_lock:
        active_channel = channel_id

    channel = CHANNELS[channel_id]
    reset_samples(f"Canal cambiado a {channel['name']} - {channel['gpio']} (captura reiniciada)")

    return jsonify({"ok": True, "state": snapshot_state()})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    reset_samples("Grafico reiniciado manualmente")
    return jsonify({"ok": True, "state": snapshot_state()})


@app.route("/api/events/clear", methods=["POST"])
def api_events_clear():
    with state_lock:
        events.clear()

    return jsonify({"ok": True})


if __name__ == "__main__":
    add_event("INFO", f"Aplicacion iniciada. Dispositivo esperado: {DEVICE}")

    acquisition_thread = threading.Thread(
        target=acquisition_loop,
        daemon=True,
    )
    acquisition_thread.start()

    app.run(
        host="0.0.0.0",
        port=PORT,
    )
