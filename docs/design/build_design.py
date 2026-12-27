"""Build the Figma-importable SVG start screens for the AI Market Simulator.

Run from the repo root:
    python docs/design/build_design.py

The hero illustration is embedded as a base64 image so each SVG is a single
upload-ready file for Figma (drag the SVG onto a Figma canvas).
"""
from __future__ import annotations

import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent
HERO = HERE / "hero-illustration.png"
OUT = HERE

FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace"

BG = "#070d19"
PANEL = "#0f1a2e"
PANEL_BORDER = "#22304a"
TEXT = "#f8fafc"
MUTED = "#a6b4cc"
FAINT = "#6f80a0"
CYAN = "#38bdf8"
VIOLET = "#a78bfa"
AMBER = "#fbbf24"
EMERALD = "#34d399"
GREEN = "#22c55e"


def data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def defs() -> str:
    return f"""
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#070d19"/>
      <stop offset="0.55" stop-color="#0a1426"/>
      <stop offset="1" stop-color="#070d19"/>
    </linearGradient>
    <radialGradient id="glowCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.20"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowViolet" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{VIOLET}" stop-opacity="0.18"/>
      <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="heroFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#070d19" stop-opacity="0"/>
      <stop offset="1" stop-color="#070d19" stop-opacity="0.55"/>
    </linearGradient>
    <clipPath id="heroClipDesktop">
      <rect x="850" y="150" width="690" height="432" rx="24"/>
    </clipPath>
    <clipPath id="heroClipMobile">
      <rect x="24" y="104" width="342" height="176" rx="18"/>
    </clipPath>
    <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="14" stdDeviation="24" flood-color="#000000" flood-opacity="0.45"/>
    </filter>
  </defs>"""


def agent_card(x: int, y: int, w: int, h: int, name: str, color: str, role: str,
               tag: str, line1: str, line2: str) -> str:
    return f"""
    <g id="agent-{name.lower().replace(' ', '-')}">
      <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{PANEL}" stroke="{PANEL_BORDER}"/>
      <circle cx="{x + 28}" cy="{y + 36}" r="7" fill="{color}"/>
      <text x="{x + 46}" y="{y + 42}" font-family="{FONT}" font-size="21" font-weight="700" fill="{TEXT}">{name}</text>
      <text x="{x + 26}" y="{y + 72}" font-family="{MONO}" font-size="12" letter-spacing="1.4" fill="{FAINT}">{tag}</text>
      <text x="{x + 26}" y="{y + 106}" font-family="{FONT}" font-size="15" fill="{MUTED}">{line1}</text>
      <text x="{x + 26}" y="{y + 128}" font-family="{FONT}" font-size="15" fill="{MUTED}">{line2}</text>
      <rect x="{x + 26}" y="{y + h - 46}" width="92" height="26" rx="13" fill="#13233d" stroke="{PANEL_BORDER}"/>
      <text x="{x + 72}" y="{y + h - 28}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{color}">{role}</text>
    </g>"""


def desktop_svg(hero_uri: str) -> str:
    cards = [
        (68, "Price AI", CYAN, "Trend + momentum", "0.30 entry · 25% target", "SMA5/SMA20 trend and 10-bar momentum.", "Exits when the trend turns."),
        (439, "News AI", VIOLET, "Headline sentiment", "0.25 entry · 25% target", "Reads simulated headlines, uses price", "as a confirmation filter."),
        (810, "Combined AI", AMBER, "Price + news blend", "0.30 entry · 20% target", "90% price trend with a 10% news tilt.", "Holds up to five names."),
        (1181, "Neural AI", EMERALD, "Trained MLP ranker", "0.30 entry · 20% target", "Ranks 120 stocks by 26 point-in-time", "features and trades the top percentiles."),
    ]
    card_svg = "".join(
        agent_card(x, 724, 351, 196, name, color, role, tag, l1, l2)
        for x, name, color, tag, role, l1, l2 in cards
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000" viewBox="0 0 1600 1000" role="img" aria-label="AI Market Simulator start screen">
  <title>AI Market Simulator — Start screen (desktop)</title>{defs()}
  <g id="background">
    <rect width="1600" height="1000" fill="url(#bgGrad)"/>
    <ellipse cx="1240" cy="330" rx="520" ry="420" fill="url(#glowCyan)"/>
    <ellipse cx="120" cy="860" rx="420" ry="300" fill="url(#glowViolet)"/>
    <g stroke="#1b2a44" stroke-width="1" opacity="0.55">
      <path d="M0 744 H1600 M0 912 H1600"/>
      <path d="M68 0 V1000 M468 0 V1000 M868 0 V1000 M1268 0 V1000 M1532 0 V1000" opacity="0.35"/>
    </g>
  </g>

  <g id="top-nav">
    <rect x="68" y="34" width="40" height="40" rx="11" fill="#f8fafc"/>
    <rect x="77" y="50" width="5" height="14" rx="2" fill="{BG}"/>
    <rect x="85" y="44" width="5" height="20" rx="2" fill="{BG}"/>
    <rect x="93" y="54" width="5" height="10" rx="2" fill="{BG}"/>
    <text x="122" y="61" font-family="{FONT}" font-size="21" font-weight="700" fill="{TEXT}">AI Market Simulator</text>
    <rect x="1216" y="36" width="150" height="36" rx="18" fill="#0f1a2e" stroke="{PANEL_BORDER}"/>
    <circle cx="1238" cy="54" r="5" fill="{GREEN}"/>
    <text x="1252" y="59" font-family="{MONO}" font-size="12" fill="{MUTED}">paper trading</text>
    <rect x="1382" y="36" width="150" height="36" rx="18" fill="#0f1a2e" stroke="{PANEL_BORDER}"/>
    <text x="1457" y="59" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{MUTED}">$0 real money</text>
  </g>

  <g id="hero-copy">
    <text x="68" y="206" font-family="{MONO}" font-size="14" letter-spacing="2.2" fill="{CYAN}">SCIENCE FAIR · AI PAPER-TRADING ARENA</text>
    <text x="68" y="286" font-family="{FONT}" font-size="64" font-weight="800" letter-spacing="-1.5" fill="{TEXT}">Four AI traders.</text>
    <text x="68" y="356" font-family="{FONT}" font-size="64" font-weight="800" letter-spacing="-1.5" fill="{TEXT}">One market. Same rules.</text>
    <text x="68" y="412" font-family="{FONT}" font-size="19" fill="{MUTED}">Price, news, hybrid and neural agents trade $10,000 each on</text>
    <text x="68" y="440" font-family="{FONT}" font-size="19" fill="{MUTED}">identical data, fills and fees. Every forecast is graded later.</text>

    <g id="cta-start">
      <rect x="68" y="486" width="196" height="54" rx="14" fill="#f8fafc"/>
      <text x="166" y="520" text-anchor="middle" font-family="{FONT}" font-size="17" font-weight="700" fill="{BG}">Start replay</text>
    </g>
    <g id="cta-live">
      <rect x="278" y="486" width="168" height="54" rx="14" fill="#0f1a2e" stroke="{PANEL_BORDER}"/>
      <circle cx="306" cy="513" r="5" fill="{GREEN}"/>
      <text x="370" y="520" text-anchor="middle" font-family="{FONT}" font-size="17" font-weight="700" fill="{TEXT}">Go live</text>
    </g>
    <text x="68" y="572" font-family="{MONO}" font-size="12" fill="{FAINT}">Replay · Live · 1W to 5Y windows · 1× to 30× speed</text>

    <g id="stats-row">
      <text x="68" y="652" font-family="{FONT}" font-size="30" font-weight="700" fill="{TEXT}">120</text>
      <text x="68" y="676" font-family="{MONO}" font-size="11" letter-spacing="1.2" fill="{FAINT}">STOCKS</text>
      <text x="194" y="652" font-family="{FONT}" font-size="30" font-weight="700" fill="{TEXT}">8</text>
      <text x="194" y="676" font-family="{MONO}" font-size="11" letter-spacing="1.2" fill="{FAINT}">ETF BENCHMARKS</text>
      <text x="386" y="652" font-family="{FONT}" font-size="30" font-weight="700" fill="{TEXT}">6</text>
      <text x="386" y="676" font-family="{MONO}" font-size="11" letter-spacing="1.2" fill="{FAINT}">MODELS TESTED</text>
      <text x="560" y="652" font-family="{FONT}" font-size="30" font-weight="700" fill="{TEXT}">5y</text>
      <text x="560" y="676" font-family="{MONO}" font-size="11" letter-spacing="1.2" fill="{FAINT}">WALK-FORWARD</text>
    </g>
  </g>

  <g id="hero-visual">
    <rect x="850" y="150" width="690" height="432" rx="24" fill="{PANEL}" stroke="{PANEL_BORDER}"/>
    <image href="{hero_uri}" x="850" y="150" width="690" height="432" preserveAspectRatio="xMidYMid slice" clip-path="url(#heroClipDesktop)"/>
    <rect x="850" y="150" width="690" height="432" rx="24" fill="url(#heroFade)"/>
    <rect x="874" y="174" width="172" height="34" rx="17" fill="#07101e" fill-opacity="0.82" stroke="{PANEL_BORDER}"/>
    <circle cx="894" cy="191" r="5" fill="{GREEN}"/>
    <text x="908" y="196" font-family="{MONO}" font-size="12" fill="{TEXT}">LIVE · market open</text>
    <g id="result-card">
      <rect x="874" y="468" width="360" height="90" rx="16" fill="#07101e" fill-opacity="0.90" stroke="{PANEL_BORDER}"/>
      <text x="896" y="498" font-family="{MONO}" font-size="11" letter-spacing="1.4" fill="{FAINT}">WALK-FORWARD · 2021–2026 · AFTER COSTS</text>
      <text x="896" y="530" font-family="{FONT}" font-size="22" font-weight="700" fill="{TEXT}">Combined AI</text>
      <text x="1214" y="532" text-anchor="end" font-family="{MONO}" font-size="24" font-weight="700" fill="{GREEN}">+133.46%</text>
    </g>
  </g>

  <g id="agent-cards">
    {card_svg}
  </g>

  <g id="footer">
    <text x="68" y="962" font-family="{FONT}" font-size="13" fill="{FAINT}">No broker connection. Headlines are simulated. Not investment advice.</text>
    <text x="1532" y="962" text-anchor="end" font-family="{MONO}" font-size="12" fill="{FAINT}">AI MARKET SIMULATOR</text>
  </g>
</svg>
"""


def mini_card(x: int, y: int, w: int, name: str, color: str, line1: str, line2: str) -> str:
    return f"""
    <g id="agent-{name.lower().replace(' ', '-')}-mobile">
      <rect x="{x}" y="{y}" width="{w}" height="86" rx="14" fill="{PANEL}" stroke="{PANEL_BORDER}"/>
      <circle cx="{x + 18}" cy="{y + 24}" r="5" fill="{color}"/>
      <text x="{x + 30}" y="{y + 29}" font-family="{FONT}" font-size="15" font-weight="700" fill="{TEXT}">{name}</text>
      <text x="{x + 16}" y="{y + 52}" font-family="{FONT}" font-size="11" fill="{MUTED}">{line1}</text>
      <text x="{x + 16}" y="{y + 69}" font-family="{MONO}" font-size="10" fill="{color}">{line2}</text>
    </g>"""


def mobile_svg(hero_uri: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844" role="img" aria-label="AI Market Simulator start screen mobile">
  <title>AI Market Simulator — Start screen (mobile)</title>{defs()}
  <g id="background">
    <rect width="390" height="844" fill="url(#bgGrad)"/>
    <ellipse cx="330" cy="240" rx="220" ry="220" fill="url(#glowCyan)"/>
    <ellipse cx="40" cy="760" rx="180" ry="160" fill="url(#glowViolet)"/>
  </g>

  <g id="top-nav">
    <rect x="24" y="28" width="32" height="32" rx="9" fill="#f8fafc"/>
    <rect x="31" y="41" width="4" height="11" rx="2" fill="{BG}"/>
    <rect x="37" y="36" width="4" height="16" rx="2" fill="{BG}"/>
    <rect x="43" y="44" width="4" height="8" rx="2" fill="{BG}"/>
    <text x="66" y="50" font-family="{FONT}" font-size="16" font-weight="700" fill="{TEXT}">AI Market Simulator</text>
    <rect x="306" y="31" width="60" height="26" rx="13" fill="#0f1a2e" stroke="{PANEL_BORDER}"/>
    <circle cx="321" cy="44" r="4" fill="{GREEN}"/>
    <text x="330" y="48" font-family="{MONO}" font-size="10" fill="{MUTED}">LIVE</text>
  </g>

  <g id="hero-visual">
    <image href="{hero_uri}" x="24" y="104" width="342" height="176" preserveAspectRatio="xMidYMid slice" clip-path="url(#heroClipMobile)"/>
    <rect x="24" y="104" width="342" height="176" rx="18" fill="none" stroke="{PANEL_BORDER}"/>
    <rect x="38" y="118" width="126" height="28" rx="14" fill="#07101e" fill-opacity="0.86" stroke="{PANEL_BORDER}"/>
    <circle cx="54" cy="132" r="4" fill="{GREEN}"/>
    <text x="64" y="136" font-family="{MONO}" font-size="10" fill="{TEXT}">LIVE · open</text>
  </g>

  <g id="hero-copy">
    <text x="24" y="314" font-family="{MONO}" font-size="10" letter-spacing="1.6" fill="{CYAN}">AI PAPER-TRADING ARENA</text>
    <text x="24" y="354" font-family="{FONT}" font-size="32" font-weight="800" letter-spacing="-0.8" fill="{TEXT}">Four AI traders.</text>
    <text x="24" y="392" font-family="{FONT}" font-size="32" font-weight="800" letter-spacing="-0.8" fill="{TEXT}">One market. Same rules.</text>
    <text x="24" y="428" font-family="{FONT}" font-size="13" fill="{MUTED}">$10,000 each. Identical data, fills and fees.</text>
    <text x="24" y="448" font-family="{FONT}" font-size="13" fill="{MUTED}">Every forecast is graded after five sessions.</text>

    <g id="cta-start">
      <rect x="24" y="470" width="342" height="46" rx="13" fill="#f8fafc"/>
      <text x="195" y="499" text-anchor="middle" font-family="{FONT}" font-size="16" font-weight="700" fill="{BG}">Start replay</text>
    </g>
    <g id="cta-live">
      <rect x="24" y="526" width="342" height="46" rx="13" fill="#0f1a2e" stroke="{PANEL_BORDER}"/>
      <circle cx="156" cy="549" r="5" fill="{GREEN}"/>
      <text x="204" y="555" text-anchor="middle" font-family="{FONT}" font-size="16" font-weight="700" fill="{TEXT}">Go live</text>
    </g>
  </g>

  <g id="agent-cards">
    {mini_card(24, 592, 165, "Price AI", CYAN, "Trend + momentum", "LONG · SHORT")}
    {mini_card(201, 592, 165, "News AI", VIOLET, "Headline sentiment", "LONG · SHORT")}
    {mini_card(24, 690, 165, "Combined AI", AMBER, "Price + news blend", "LONG · SHORT")}
    {mini_card(201, 690, 165, "Neural AI", EMERALD, "MLP percentile rank", "LONG · SHORT")}
  </g>
  <g id="footer">
    <text x="24" y="812" font-family="{FONT}" font-size="10" fill="{FAINT}">Paper trading only. Headlines simulated. Not advice.</text>
  </g>
</svg>
"""


def main() -> None:
    if not HERO.exists():
        raise SystemExit(f"Missing hero image: {HERO}")
    hero_uri = data_uri(HERO)
    (OUT / "start-screen-desktop.svg").write_text(desktop_svg(hero_uri), encoding="utf-8")
    (OUT / "start-screen-mobile.svg").write_text(mobile_svg(hero_uri), encoding="utf-8")
    print("Wrote start-screen-desktop.svg and start-screen-mobile.svg")


if __name__ == "__main__":
    main()
