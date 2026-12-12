import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v2 as components
from web3 import Web3

# ==========================================
# KONFIGURASI
# ==========================================
import base64
import math


def star_points(cx, cy, r_out, r_in):
    """Titik-titik bintang lima sudut."""
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def token_icon():
    """Gambar token emas berbintang untuk ikon tab browser."""
    try:
        from PIL import Image, ImageDraw

        size = 256
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        def lerp(c1, c2, t):
            return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)

        for i in range(40):  # tepi koin: gelap di luar, terang ke dalam
            inset = i * 0.9
            d.ellipse([inset, inset, size - 1 - inset, size - 1 - inset],
                      fill=lerp((180, 83, 9), (251, 191, 36), i / 39))
        for i in range(30):  # permukaan koin
            inset = 38 + i * 1.6
            d.ellipse([inset, inset, size - 1 - inset, size - 1 - inset],
                      fill=lerp((245, 158, 11), (253, 230, 138), i / 29))
        d.polygon(star_points(128, 132, 66, 27), fill=(180, 83, 9, 255))
        d.polygon(star_points(128, 128, 62, 25), fill=(255, 251, 235, 255))
        return img
    except Exception:
        return "⭐"


st.set_page_config(page_title="Loyalty Reward System", page_icon=token_icon(), layout="wide")



def get_secret(name, default=None):
    """Baca dari st.secrets; kalau tidak ada, pakai nilai default (mode lokal)."""
    try:
        return st.secrets[name]
    except Exception:
        return default


RPC_URL = get_secret("SEPOLIA_RPC_URL", "http://127.0.0.1:8545")
PROJECT_DIR = Path(__file__).parent
DEPLOYMENT_PATH = PROJECT_DIR / "deployment.json"
ABI_PATH = PROJECT_DIR / "abi" / "LoyaltyRewardToken.json"
MAX_PROBE = 500  # batas aman saat membaca array tanpa getter length
ZERO = "0x0000000000000000000000000000000000000000"

def _coin_svg():
    star = " ".join(f"{x:.1f},{y:.1f}" for x, y in star_points(50, 52, 24, 9.6))
    star_back = " ".join(f"{x:.1f},{y:.1f}" for x, y in star_points(50, 54, 24, 9.6))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<defs>
<linearGradient id="g1" x1="0.15" y1="0.1" x2="0.85" y2="0.9"><stop offset="0" stop-color="#FFF3B0"/><stop offset="0.45" stop-color="#FBBF24"/><stop offset="1" stop-color="#B45309"/></linearGradient>
<linearGradient id="g2" x1="0.1" y1="0.1" x2="0.9" y2="0.9"><stop offset="0" stop-color="#FDE68A"/><stop offset="1" stop-color="#F59E0B"/></linearGradient>
<linearGradient id="g3" x1="0.2" y1="0" x2="0.8" y2="1"><stop offset="0" stop-color="#FFFBEB"/><stop offset="1" stop-color="#FCD34D"/></linearGradient>
</defs>
<circle cx="50" cy="50" r="47" fill="url(#g1)"/>
<circle cx="50" cy="50" r="47" fill="none" stroke="#FFF7CC" stroke-opacity="0.6" stroke-width="1.5"/>
<circle cx="50" cy="50" r="42.5" fill="none" stroke="#B45309" stroke-opacity="0.35" stroke-width="1" stroke-dasharray="1.6 3"/>
<circle cx="50" cy="50" r="37" fill="url(#g2)" stroke="#B45309" stroke-opacity="0.55" stroke-width="2"/>
<polygon points="{star_back}" fill="#B45309" fill-opacity="0.45" stroke="#B45309" stroke-opacity="0.45" stroke-width="2" stroke-linejoin="round"/>
<polygon points="{star}" fill="url(#g3)" stroke="#B45309" stroke-opacity="0.5" stroke-width="1.2" stroke-linejoin="round"/>
<path d="M17 38 A36 36 0 0 1 40 16" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="3" fill="none" stroke-linecap="round"/>
</svg>"""


COIN_URI = "data:image/svg+xml;base64," + base64.b64encode(_coin_svg().encode()).decode()

# Palet kalem: slate gelap + sage/teal lembut + pasir hangat
ACCENT = "#6FB3A5"

# ==========================================
# DESAIN UI
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --teal: #2DD4BF; --violet: #8B5CF6; --pink: #F472B6; --amber: #FBBF24;
    --ink: #EAF0FB; --muted: #93A4BF; --glass: rgba(255,255,255,0.045); --line: rgba(255,255,255,0.09);
}
@property --ang { syntax: '<angle>'; inherits: false; initial-value: 0deg; }

html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
h1, h2, h3, .lr-title, .lr-value { font-family: 'Space Grotesk', 'Inter', sans-serif; }

/* ---------- Latar aurora bergerak ---------- */
.stApp { isolation: isolate; background: #0A1020; color: var(--ink); }
[data-testid="stAppViewContainer"], .main { background: transparent; }
.stApp::before {
    content: ''; position: fixed; inset: -20%; z-index: -1; pointer-events: none;
    background:
        radial-gradient(40% 35% at 20% 20%, rgba(45,212,191,.22), transparent 70%),
        radial-gradient(35% 40% at 80% 15%, rgba(139,92,246,.24), transparent 70%),
        radial-gradient(40% 40% at 70% 85%, rgba(244,114,182,.16), transparent 70%);
    filter: blur(30px);
    animation: aurora 22s ease-in-out infinite alternate;
}
.stApp::after {
    content: ''; position: fixed; inset: 0; z-index: -1; pointer-events: none;
    background-image: radial-gradient(rgba(255,255,255,.06) 1px, transparent 1px);
    background-size: 26px 26px;
    -webkit-mask-image: radial-gradient(ellipse at center, #000 30%, transparent 80%);
    mask-image: radial-gradient(ellipse at center, #000 30%, transparent 80%);
}
@keyframes aurora {
    0%   { transform: translate3d(0,0,0) scale(1); }
    50%  { transform: translate3d(4%,3%,0) scale(1.08); }
    100% { transform: translate3d(-4%,-2%,0) scale(1.03); }
}
@keyframes fadeUp { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
@keyframes pop { 0% { opacity: 0; transform: scale(.94); } 100% { opacity: 1; transform: none; } }
@keyframes floaty { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
@keyframes spin { to { --ang: 360deg; } }
@keyframes shimmer { to { background-position: 200% 0; } }
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes ping {
    0%   { box-shadow: 0 0 0 0 rgba(45,212,191,.6); }
    70%  { box-shadow: 0 0 0 9px rgba(45,212,191,0); }
    100% { box-shadow: 0 0 0 0 rgba(45,212,191,0); }
}
@keyframes glow {
    0%,100% { box-shadow: 0 0 0 0 rgba(45,212,191,0), 0 0 18px rgba(45,212,191,.15); }
    50%     { box-shadow: 0 0 0 3px rgba(45,212,191,.12), 0 0 34px rgba(45,212,191,.35); }
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1150px; }

/* Elemen muncul halus */
.element-container, div[data-testid="stElementContainer"] {
    animation: fadeUp .55s cubic-bezier(.2,.7,.2,1) both;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(19,29,46,.92), rgba(12,18,32,.96));
    border-right: 1px solid var(--line);
    backdrop-filter: blur(12px);
}
section[data-testid="stSidebar"] h1 {
    font-size: 1.3rem;
    background: linear-gradient(90deg, var(--teal), var(--violet));
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
section[data-testid="stSidebar"] label[data-baseweb="radio"] {
    padding: 9px 12px; margin: 2px 0; border-radius: 12px;
    border: 1px solid transparent; transition: all .25s ease;
}
section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover {
    background: rgba(45,212,191,.09); transform: translateX(5px);
}
section[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) {
    background: linear-gradient(90deg, rgba(45,212,191,.2), rgba(139,92,246,.14));
    border-color: rgba(45,212,191,.35); box-shadow: 0 0 18px rgba(45,212,191,.12);
}

h1, h2, h3 { color: var(--ink); letter-spacing: -0.01em; }

/* ---------- Hero dengan border gradient berputar ---------- */
.lr-hero {
    position: relative; overflow: hidden;
    border: 1.5px solid transparent; border-radius: 22px;
    padding: 28px 32px; margin-bottom: 20px;
    display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap;
    background:
        linear-gradient(135deg, #111C33, #14233A 55%, #122A33) padding-box,
        conic-gradient(from var(--ang), var(--teal), var(--violet), var(--pink), var(--amber), var(--teal)) border-box;
    box-shadow: 0 24px 60px -30px rgba(139,92,246,.5);
    animation: spin 7s linear infinite, fadeUp .7s both;
}
.lr-hero::after {
    content: ''; position: absolute; right: -60px; top: -60px; width: 230px; height: 230px;
    border-radius: 50%; pointer-events: none;
    background: radial-gradient(circle, rgba(45,212,191,.28), transparent 70%);
    animation: floaty 7s ease-in-out infinite;
}
.lr-eyebrow { font-size: .72rem; letter-spacing: .2em; color: #7EE7D6; font-weight: 700; }
.lr-hero h1 { margin: 6px 0; padding: 0; font-size: 2.1rem; display: flex; align-items: center; gap: 12px; }
.lr-coinwrap { display: inline-block; perspective: 500px; animation: floaty 3.2s ease-in-out infinite; }
.lr-coin {
    display: block; width: 60px; height: 60px;
    filter: drop-shadow(0 8px 16px rgba(251,191,36,.45));
    animation: coinflip 7s ease-in-out infinite;
}
@keyframes coinflip { 0%, 68%, 100% { transform: rotateY(0deg); } 84% { transform: rotateY(360deg); } }
.lr-brand { display: flex; align-items: center; gap: 10px; margin: 2px 0 12px 0; }
.lr-brand .lr-coinwrap { animation: none; }
.lr-brand img { width: 32px; height: 32px; display: block; filter: drop-shadow(0 4px 10px rgba(251,191,36,.4)); animation: coinflip 7s ease-in-out infinite; }
.lr-brand span {
    font-family: 'Space Grotesk', 'Inter', sans-serif; font-weight: 700; font-size: 1.25rem;
    background: linear-gradient(90deg, var(--teal), var(--violet));
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.lr-title {
    background: linear-gradient(90deg, #E6FFFA, #99F6E4, #C4B5FD, #F9A8D4, #E6FFFA);
    background-size: 200% 100%; -webkit-background-clip: text; background-clip: text; color: transparent;
    animation: shimmer 6s linear infinite;
}
.lr-hero p { margin: 0; color: var(--muted); font-size: .96rem; position: relative; z-index: 1; }

/* ---------- Chip ---------- */
.chip {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 6px 13px; margin: 3px 5px 3px 0; border-radius: 999px;
    font-size: .8rem; font-weight: 500; color: #CBD6EA;
    background: rgba(255,255,255,.05); border: 1px solid var(--line);
    backdrop-filter: blur(8px); transition: transform .2s, border-color .2s;
    animation: pop .5s both; position: relative; z-index: 1;
}
.chip:hover { transform: translateY(-2px); border-color: rgba(45,212,191,.5); }
.chip.ok { background: rgba(45,212,191,.1); border-color: rgba(45,212,191,.35); color: #99F6E4; }
.chip.warn { background: rgba(251,191,36,.1); border-color: rgba(251,191,36,.35); color: #FDE68A; }
.chip.owner { background: rgba(139,92,246,.14); border-color: rgba(139,92,246,.45); color: #DDD6FE; }
.chip.live::before {
    content: ''; width: 8px; height: 8px; border-radius: 50%;
    background: var(--teal); animation: ping 1.8s infinite;
}

/* ---------- Kartu kaca ---------- */
.lr-card {
    position: relative; overflow: hidden; height: 100%;
    background: var(--glass); border: 1px solid var(--line); border-radius: 18px;
    padding: 18px 20px 16px; backdrop-filter: blur(10px);
    transition: transform .35s cubic-bezier(.2,.7,.2,1), border-color .3s, box-shadow .3s;
    animation: pop .6s cubic-bezier(.2,.7,.2,1) both;
}
.lr-card::before {
    content: ''; position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(120deg, transparent 30%, rgba(255,255,255,.08) 50%, transparent 70%);
    transform: translateX(-120%); transition: transform .8s ease;
}
.lr-card:hover {
    transform: translateY(-6px); border-color: rgba(45,212,191,.45);
    box-shadow: 0 18px 40px -18px rgba(45,212,191,.35);
}
.lr-card:hover::before { transform: translateX(120%); }
div[data-testid="stColumn"]:nth-child(2) .lr-card, div[data-testid="column"]:nth-child(2) .lr-card { animation-delay: .08s; }
div[data-testid="stColumn"]:nth-child(3) .lr-card, div[data-testid="column"]:nth-child(3) .lr-card { animation-delay: .16s; }
div[data-testid="stColumn"]:nth-child(4) .lr-card, div[data-testid="column"]:nth-child(4) .lr-card { animation-delay: .24s; }
.lr-card::after {
    content: ''; position: absolute; left: 0; top: 0; height: 3px; width: 34%;
    background: linear-gradient(90deg, var(--teal), var(--violet)); border-radius: 0 0 3px 0;
    transition: width .45s cubic-bezier(.2,.7,.2,1);
}
.lr-card:hover::after { width: 100%; }
.lr-label { font-size: .74rem; color: var(--muted); font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
.lr-value {
    font-size: 1.85rem; font-weight: 700; margin-top: 10px; line-height: 1.1;
    background: linear-gradient(90deg, #fff, #A7F3D0 60%, #C4B5FD);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.lr-hint { font-size: .78rem; color: #7C8DAA; margin-top: 6px; }

/* ---------- Judul halaman ---------- */
.lr-pagehead { margin: 4px 0 18px; animation: fadeUp .6s both; }
.lr-pagehead h2 { margin: 0; padding: 0; font-size: 1.75rem; font-weight: 700; display: inline-block; }
.lr-pagehead h2::after {
    content: ''; display: block; height: 3px; width: 55%; margin-top: 6px; border-radius: 3px;
    background: linear-gradient(90deg, var(--teal), var(--violet), transparent);
    transform-origin: left; animation: grow .9s .2s both cubic-bezier(.2,.7,.2,1);
}
.lr-sub { color: var(--muted); margin: 8px 0 0 0; font-size: .93rem; }

/* ---------- Metric bawaan ---------- */
div[data-testid="stMetric"] {
    background: var(--glass); padding: 16px 18px; border-radius: 16px; border: 1px solid var(--line);
}
div[data-testid="stMetricLabel"] { color: var(--muted); }

/* ---------- Tombol ---------- */
.stButton button, div[data-testid="stFormSubmitButton"] button {
    position: relative; overflow: hidden; color: #fff; border: none; border-radius: 12px;
    padding: .55rem 1.3rem; font-weight: 600; letter-spacing: .01em;
    background: linear-gradient(135deg, #14B8A6, #7C3AED);
    box-shadow: 0 10px 24px -12px rgba(124,58,237,.7);
    transition: transform .2s, box-shadow .2s, filter .2s;
}
.stButton button::before, div[data-testid="stFormSubmitButton"] button::before {
    content: ''; position: absolute; top: 0; left: -120%; width: 60%; height: 100%;
    background: linear-gradient(120deg, transparent, rgba(255,255,255,.35), transparent);
    transform: skewX(-20deg); transition: left .6s ease;
}
.stButton button:hover, div[data-testid="stFormSubmitButton"] button:hover {
    color: #fff; transform: translateY(-2px) scale(1.02); filter: brightness(1.08);
    box-shadow: 0 16px 30px -12px rgba(20,184,166,.75);
}
.stButton button:hover::before, div[data-testid="stFormSubmitButton"] button:hover::before { left: 140%; }
.stButton button:active, div[data-testid="stFormSubmitButton"] button:active { transform: translateY(0) scale(.98); }

/* ---------- Form & container ---------- */
div[data-testid="stForm"] {
    background: var(--glass); border: 1px solid var(--line); border-radius: 18px;
    padding: 22px; backdrop-filter: blur(10px);
}
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; }
div[data-testid="stVerticalBlockBorderWrapper"]:has(.lr-pending) {
    border: 1px solid rgba(45,212,191,.5) !important; background: rgba(45,212,191,.05);
    animation: glow 2.2s ease-in-out infinite;
}

/* ---------- Input ---------- */
div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-baseweb="select"] > div {
    background: rgba(8,14,26,.7) !important; border-radius: 12px !important;
}
div[data-baseweb="input"] { border: 1px solid rgba(255,255,255,.1) !important; transition: border-color .25s, box-shadow .25s; }
div[data-baseweb="input"]:focus-within { border-color: var(--teal) !important; box-shadow: 0 0 0 3px rgba(45,212,191,.18); }

/* ---------- Tab ---------- */
button[data-baseweb="tab"] { color: var(--muted); font-weight: 500; transition: color .2s; }
button[data-baseweb="tab"]:hover { color: #E6FFFA; }
button[data-baseweb="tab"][aria-selected="true"] { color: #99F6E4; }
div[data-baseweb="tab-highlight"] {
    background: linear-gradient(90deg, var(--teal), var(--violet)) !important; height: 3px !important; border-radius: 3px;
}

/* ---------- Alert & tabel ---------- */
div[data-testid="stAlert"] { border-radius: 14px; backdrop-filter: blur(8px); }
div[data-testid="stDataFrame"] {
    border: 1px solid var(--line); border-radius: 14px; overflow: hidden;
    transition: box-shadow .3s, border-color .3s;
}
div[data-testid="stDataFrame"]:hover { border-color: rgba(45,212,191,.35); box-shadow: 0 14px 34px -22px rgba(45,212,191,.6); }
hr { border-color: rgba(255,255,255,.08) !important; }
code { color: #99F6E4 !important; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,.15); border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: rgba(45,212,191,.5); }

/* Hormati pengguna yang mematikan animasi */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# KOMPONEN METAMASK
# ==========================================
WALLET_HTML = """
<div>
<button id="connect">Connect MetaMask</button>
<p id="status">Wallet belum terhubung.</p>
</div>
"""
WALLET_CSS = """
button {
    background: linear-gradient(135deg, #14B8A6, #7C3AED); color: #fff; border: 0;
    padding: 11px 20px; border-radius: 12px; cursor: pointer; font-weight: 600;
    font-family: inherit; font-size: .95rem;
    box-shadow: 0 10px 24px -12px rgba(124,58,237,.7);
    transition: transform .2s, box-shadow .2s, filter .2s;
    animation: pulse 2.6s ease-in-out infinite;
}
button:hover { transform: translateY(-2px) scale(1.03); filter: brightness(1.1);
               box-shadow: 0 16px 30px -12px rgba(20,184,166,.8); animation: none; }
button:active { transform: scale(.97); }
p { color: #93A4BF; overflow-wrap: anywhere; font-size: .9rem; margin: 10px 0 0 0; }
@keyframes pulse {
    0%,100% { box-shadow: 0 10px 24px -12px rgba(124,58,237,.7), 0 0 0 0 rgba(45,212,191,0); }
    50%     { box-shadow: 0 10px 24px -12px rgba(124,58,237,.7), 0 0 0 6px rgba(45,212,191,.18); }
}
@media (prefers-reduced-motion: reduce) { button { animation: none; transition: none; } }
"""
WALLET_JS = """
export default function(component) {
    const {parentElement, setStateValue} = component;
    const button = parentElement.querySelector("#connect");
    const status = parentElement.querySelector("#status");
    let mounted = true;

    async function connect() {
        if (!window.ethereum) { status.textContent = "MetaMask tidak ditemukan."; return; }
        try {
            const accounts = await window.ethereum.request({method: "eth_requestAccounts"});
            const chainId = await window.ethereum.request({method: "eth_chainId"});
            if (!mounted) return;
            setStateValue("wallet", {address: accounts[0], chainId: chainId, connected: true});
            status.textContent = "Wallet terhubung: " + accounts[0];
        } catch (error) {
            status.textContent = "Koneksi gagal: " + error.message;
        }
    }

    button.addEventListener("click", connect);
    if (window.ethereum) {
        window.ethereum.on("accountsChanged", connect);
        window.ethereum.on("chainChanged", connect);
    }
    return () => { mounted = false; button.removeEventListener("click", connect); };
}
"""
wallet_component = components.component(
    name="loyalty_wallet", html=WALLET_HTML, css=WALLET_CSS, js=WALLET_JS
)

TX_HTML = """
<div>
<button id="send">Konfirmasi di MetaMask</button>
<p id="txstatus">Klik tombol, lalu setujui di popup MetaMask.</p>
</div>
"""
TX_JS = """
export default function(component) {
    const {data, parentElement, setTriggerValue} = component;
    const button = parentElement.querySelector("#send");
    const status = parentElement.querySelector("#txstatus");

    async function send() {
        try {
            if (!window.ethereum) throw new Error("MetaMask tidak ditemukan.");
            status.textContent = "Menunggu persetujuan di MetaMask...";
            const hash = await window.ethereum.request({
                method: "eth_sendTransaction",
                params: [{from: data.from, to: data.to, data: data.data}],
            });
            status.textContent = "Terkirim: " + hash;
            setTriggerValue("result", {id: data.id, hash: hash, error: ""});
        } catch (error) {
            status.textContent = "Dibatalkan atau gagal: " + error.message;
            setTriggerValue("result", {id: data.id, hash: "", error: error.message});
        }
    }

    button.addEventListener("click", send);
    return () => button.removeEventListener("click", send);
}
"""
tx_component = components.component(
    name="loyalty_tx", html=TX_HTML, css=WALLET_CSS, js=TX_JS
)

# ==========================================
# KONEKSI BLOCKCHAIN
# ==========================================
w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    st.error("RPC tidak terhubung. Periksa SEPOLIA_RPC_URL di secrets, "
             "atau jalankan `npx hardhat node` untuk mode lokal.")
    st.stop()

NETWORK_NAME = {31337: "Hardhat Local", 11155111: "Sepolia Testnet"}.get(
    w3.eth.chain_id, f"Chain {w3.eth.chain_id}"
)

secret_address = get_secret("CONTRACT_ADDRESS")
if secret_address:
    CONTRACT_ADDRESS = Web3.to_checksum_address(secret_address)
else:
    if not DEPLOYMENT_PATH.exists():
        st.error("deployment.json tidak ditemukan. Deploy kontrak dahulu.")
        st.stop()
    with open(DEPLOYMENT_PATH) as f:
        deployment = json.load(f)
    CONTRACT_ADDRESS = Web3.to_checksum_address(deployment["address"])

if ABI_PATH.exists():
    abi_source = ABI_PATH
else:
    artifact_files = list((PROJECT_DIR / "artifacts" / "contracts").rglob("LoyaltyRewardToken.json"))
    if not artifact_files:
        st.error("ABI tidak ditemukan. Jalankan deploy (scripts/deploy.js) agar abi/LoyaltyRewardToken.json dibuat.")
        st.stop()
    abi_source = artifact_files[0]

with open(abi_source) as f:
    ABI = json.load(f)["abi"]

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=ABI)

# Cek kesehatan: pastikan alamat di deployment.json benar-benar kontrak ini
try:
    owner_address = contract.functions.owner().call()
except Exception:
    code_size = len(w3.eth.get_code(CONTRACT_ADDRESS))
    st.error(
        "Kontrak di alamat deployment.json tidak cocok dengan ABI LoyaltyRewardToken. "
        "Biasanya karena node Hardhat di-restart atau kontrak diubah tanpa deploy ulang."
    )
    st.write("Alamat di deployment.json:")
    st.code(CONTRACT_ADDRESS)
    st.write(f"Ukuran kode di alamat itu: {code_size} byte"
             + (" (kosong, tidak ada kontrak)" if code_size == 0 else ""))
    st.write("ABI dibaca dari:")
    st.code(str(abi_source))
    st.info(
        "Perbaikan: jalankan `npx hardhat compile`, lalu "
        "`npx hardhat run scripts/deploy.js --network localhost`, "
        "kemudian refresh halaman ini."
    )
    st.stop()

# ==========================================
# HELPER TAMPILAN
# ==========================================
def short(addr):
    return f"{addr[:6]}…{addr[-4:]}" if addr else "-"


def card(label, value, hint=""):
    st.markdown(
        f'<div class="lr-card"><div class="lr-label">{label}</div>'
        f'<div class="lr-value">{value}</div><div class="lr-hint">{hint}</div></div>',
        unsafe_allow_html=True,
    )


def page_header(title, subtitle):
    st.markdown(
        f'<div class="lr-pagehead"><h2>{title}</h2><div class="lr-sub">{subtitle}</div></div>',
        unsafe_allow_html=True,
    )


# ==========================================
# FUNGSI MEMBACA DATA DARI SMART CONTRACT
# ==========================================
def get_merchants():
    total = contract.functions.getTotalMerchant().call()
    rows = []
    for i in range(total):
        mid = contract.functions.listIdMerchant(i).call()
        m = contract.functions.daftarMerchant(mid).call()
        rows.append({"ID Merchant": m[0], "Nama": m[1], "Terdaftar": m[2]})
    return rows


def get_rewards():
    """listTokenIdReward tidak punya getter length -> baca indeks sampai revert."""
    rows = []
    for i in range(MAX_PROBE):
        try:
            token_id = contract.functions.listTokenIdReward(i).call()
        except Exception:
            break
        r = contract.functions.getReward(token_id).call()
        rows.append({
            "Token ID": r[0],
            "Customer": r[1],
            "Merchant ID": r[2],
            "Transaction ID": r[3],
            "Poin (LRT)": r[4],
            "Waktu": datetime.fromtimestamp(r[5]).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return rows


def get_customers(rewards):
    """Kontrak tidak punya array customer -> ambil dari penerima reward."""
    rows = []
    for addr in sorted({r["Customer"] for r in rewards}):
        c = contract.functions.daftarCustomer(addr).call()
        saldo = contract.functions.saldoPoinCustomer(addr).call()
        rows.append({"Wallet": addr, "Nama": c[1], "Saldo Poin (LRT)": saldo})
    return rows


# ==========================================
# SIDEBAR
# ==========================================
st.sidebar.markdown(
    f'<div class="lr-brand"><img src="{COIN_URI}" alt="token"><span>Loyalty System</span></div>',
    unsafe_allow_html=True,
)
menu = st.sidebar.radio(
    "Navigasi",
    ["Dashboard", "Data Management", "Form Input", "Detail Data", "Wallet & Transaction"],
)
st.sidebar.divider()
st.sidebar.caption("Merchant Blockchain Lab")

# ==========================================
# HERO
# ==========================================
st.markdown(
    '<div class="lr-hero"><div>'
    '<div class="lr-eyebrow">BLOCKCHAIN LOYALTY PLATFORM</div>'
    f'<h1><span class="lr-coinwrap"><img class="lr-coin" src="{COIN_URI}" alt="token"></span>'
    '<span class="lr-title">Loyalty Reward System</span></h1>'
    '<p>Kelola merchant, customer, dan reward poin yang tercatat di smart contract.</p>'
    '</div><div>'
    f'<span class="chip ok live">{NETWORK_NAME}</span>'
    f'<span class="chip">Chain {w3.eth.chain_id}</span>'
    f'<span class="chip">Block {w3.eth.block_number}</span>'
    '</div></div>',
    unsafe_allow_html=True,
)

# ==========================================
# WALLET (dipakai semua halaman)
# ==========================================
with st.container(border=True):
    wallet_result = wallet_component(
        key="loyalty_wallet_key",
        default={"wallet": {"address": "", "chainId": "", "connected": False}},
        on_wallet_change=lambda: None,
    )

wallet = wallet_result.wallet
address = None
can_sign = False
wallet_msg = ("info", "Hubungkan MetaMask untuk menggunakan aplikasi.")

if wallet and wallet.get("connected") and wallet.get("address"):
    try:
        wallet_chain = int(wallet["chainId"], 16)
        if wallet_chain != w3.eth.chain_id:
            wallet_msg = ("warning", f"Jaringan MetaMask berbeda dengan RPC aplikasi. "
                                     f"Pindah ke {NETWORK_NAME} (Chain ID {w3.eth.chain_id}).")
        else:
            address = Web3.to_checksum_address(wallet["address"])
            can_sign = True  # transaksi ditandatangani MetaMask, bukan server
            wallet_msg = ("success", "Wallet berhasil terhubung.")
    except (ValueError, TypeError):
        wallet_msg = ("error", "Chain ID wallet tidak valid.")

getattr(st, wallet_msg[0])(wallet_msg[1])

is_owner = bool(address) and address.lower() == owner_address.lower()
is_customer = bool(address) and contract.functions.daftarCustomer(address).call()[0] != ZERO

if address:
    role_chip = (
        '<span class="chip owner">Owner</span>' if is_owner
        else '<span class="chip ok">Customer</span>' if is_customer
        else '<span class="chip warn">Belum terdaftar</span>'
    )
    saldo_eth = float(w3.from_wei(w3.eth.get_balance(address), "ether"))
    st.markdown(
        f'<span class="chip">{short(address)}</span>{role_chip}'
        f'<span class="chip">{saldo_eth:,.4f} ETH</span>',
        unsafe_allow_html=True,
    )

st.write("")

# ==========================================
# TRANSAKSI + LOG STATUS
# ==========================================
if "tx_log" not in st.session_state:
    st.session_state.tx_log = []


def log_tx(nama, status, tx_hash="-", detail=""):
    st.session_state.tx_log.insert(0, {
        "Waktu": datetime.now().strftime("%H:%M:%S"),
        "Fungsi": nama,
        "Status": status,
        "Tx Hash": tx_hash,
        "Detail": detail,
    })


def send_transaction(nama_fungsi, function):
    """Siapkan transaksi, lalu minta MetaMask menandatangani (tanpa private key di server)."""
    if not address:
        st.error("Hubungkan wallet terlebih dahulu.")
        return False

    try:
        # build_transaction juga memperkirakan gas, jadi kalau kontrak akan menolak, errornya muncul di sini
        built = function.build_transaction({"from": address})
    except Exception as error:
        st.error("Transaksi ditolak kontrak sebelum dikirim.")
        st.caption(str(error))
        log_tx(nama_fungsi, "Gagal", "-", str(error)[:120])
        return False

    st.session_state.tx_counter = st.session_state.get("tx_counter", 0) + 1
    st.session_state.pending_tx = {
        "id": st.session_state.tx_counter,
        "name": nama_fungsi,
        "from": address,
        "to": CONTRACT_ADDRESS,
        "data": built["data"],
    }
    st.rerun()


def render_pending_tx():
    """Tampilkan hasil transaksi terakhir dan tombol konfirmasi MetaMask untuk transaksi yang menunggu."""
    notice = st.session_state.pop("tx_notice", None)
    if notice:
        level, text, tx_hash = notice
        getattr(st, level)(text)
        if level == "success":
            st.balloons()
        if tx_hash:
            st.code(tx_hash)
            if w3.eth.chain_id == 11155111:
                st.markdown(f"[Lihat di Sepolia Etherscan](https://sepolia.etherscan.io/tx/{tx_hash})")

    pending = st.session_state.get("pending_tx")
    if not pending:
        return

    with st.container(border=True):
        st.markdown('<div class="lr-pending"></div>', unsafe_allow_html=True)
        st.markdown(f"**Transaksi menunggu: {pending['name']}**")
        res = tx_component(
            key=f"tx_{pending['id']}",
            data=pending,
            on_result_change=lambda: None,
        )
        if st.button("Batalkan", key=f"cancel_{pending['id']}"):
            st.session_state.pending_tx = None
            st.rerun()

        result = getattr(res, "result", None)
        if result:
            st.session_state.pending_tx = None
            if result.get("error"):
                log_tx(pending["name"], "Gagal", "-", result["error"][:120])
                st.session_state.tx_notice = ("error", "Transaksi dibatalkan atau gagal: " + result["error"], "")
                st.rerun()
            tx_hash = result["hash"]
            with st.spinner("Menunggu transaksi dikonfirmasi di jaringan..."):
                try:
                    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=240)
                    ok = receipt.status == 1
                except Exception as error:
                    ok = False
                    log_tx(pending["name"], "Timeout", tx_hash, str(error)[:120])
            if ok:
                log_tx(pending["name"], "Berhasil", tx_hash)
                st.session_state.tx_notice = ("success", f"{pending['name']} berhasil.", tx_hash)
            else:
                log_tx(pending["name"], "Gagal", tx_hash)
                st.session_state.tx_notice = ("error", f"{pending['name']} gagal atau belum terkonfirmasi.", tx_hash)
            st.rerun()


render_pending_tx()


# ==========================================
# 1. DASHBOARD
# ==========================================
if menu == "Dashboard":
    page_header("Dashboard", "Ringkasan kondisi jaringan dan data loyalty saat ini.")

    merchants = get_merchants()
    rewards = get_rewards()
    customers = get_customers(rewards)
    total_poin_diberikan = sum(r["Poin (LRT)"] for r in rewards)
    poin_beredar = sum(c["Saldo Poin (LRT)"] for c in customers)

    c1, c2, c3 = st.columns(3)
    with c1:
        card("Status Blockchain", "Terhubung", f"RPC aktif ({NETWORK_NAME})")
    with c2:
        card("Chain ID", w3.eth.chain_id, NETWORK_NAME)
    with c3:
        card("Latest Block", w3.eth.block_number, "Blok terbaru")

    st.write("")
    c4, c5, c6, c7 = st.columns(4)
    with c4:
        card("Total Merchant", len(merchants), "Terdaftar di kontrak")
    with c5:
        card("Total Reward", len(rewards), "NFT yang di-mint")
    with c6:
        card("Poin Diberikan", f"{total_poin_diberikan}", "LRT")
    with c7:
        card("Poin Beredar", f"{poin_beredar}", "Saldo customer (LRT)")

    if rewards:
        st.write("")
        st.subheader("Poin per Merchant")
        df = pd.DataFrame(rewards).groupby("Merchant ID", as_index=False)["Poin (LRT)"].sum()
        df["Merchant ID"] = df["Merchant ID"].astype(str)
        st.bar_chart(df, x="Merchant ID", y="Poin (LRT)", color=ACCENT, height=240)

    st.divider()
    st.subheader("Informasi Smart Contract")
    st.write("Nama:", "LoyaltyRewardToken")
    st.write("Alamat Kontrak:")
    st.code(CONTRACT_ADDRESS)
    st.write("Owner Kontrak:")
    st.code(owner_address)

# ==========================================
# 2. DATA MANAGEMENT
# ==========================================
elif menu == "Data Management":
    page_header("Data Management", "Semua data dibaca langsung dari smart contract.")

    tab_m, tab_r, tab_c = st.tabs(["Merchant", "Reward", "Customer"])

    with tab_m:
        merchants = get_merchants()
        if merchants:
            st.dataframe(pd.DataFrame(merchants), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada merchant.")

    rewards = get_rewards()
    with tab_r:
        if rewards:
            st.dataframe(pd.DataFrame(rewards), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada reward yang diberikan.")

    with tab_c:
        customers = get_customers(rewards)
        if customers:
            st.dataframe(pd.DataFrame(customers), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada customer yang menerima reward.")
        st.caption("Daftar ini berisi customer yang pernah menerima reward "
                   "(kontrak tidak menyimpan array seluruh customer).")

    if st.button("Muat ulang data"):
        st.rerun()

# ==========================================
# 3. FORM INPUT
# ==========================================
elif menu == "Form Input":
    page_header("Form Input", "Tambah data baru ke smart contract. Setiap form divalidasi sebelum dikirim.")

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Daftar Customer", "Tambah Merchant", "Berikan Reward", "Tukar Poin"]
    )

    # --- Daftar customer
    with tab1:
        with st.form("register_customer"):
            nama = st.text_input("Nama Customer")
            submit = st.form_submit_button("Daftar Customer")
        if submit:
            if not address:
                st.error("Hubungkan wallet terlebih dahulu.")
            elif not nama.strip():
                st.warning("Nama tidak boleh kosong.")
            elif is_customer:
                st.warning("Wallet ini sudah terdaftar.")
            else:
                send_transaction("daftarCustomerBaru", contract.functions.daftarCustomerBaru(nama.strip()))

    # --- Tambah merchant
    with tab2:
        if address and not is_owner:
            st.warning(f"Hanya owner yang dapat menambah merchant. Owner kontrak: {short(owner_address)}")
        with st.form("add_merchant"):
            merchant_id = st.number_input("ID Merchant", min_value=1, step=1)
            merchant_name = st.text_input("Nama Merchant")
            submit = st.form_submit_button("Tambah Merchant")
        if submit:
            if not address:
                st.error("Hubungkan wallet terlebih dahulu.")
            elif not is_owner:
                st.error("Hanya owner yang dapat menambah merchant.")
            elif not merchant_name.strip():
                st.warning("Nama merchant wajib diisi.")
            elif contract.functions.daftarMerchant(int(merchant_id)).call()[0] != 0:
                st.warning("ID Merchant sudah terdaftar.")
            else:
                send_transaction(
                    "tambahMerchant",
                    contract.functions.tambahMerchant(int(merchant_id), merchant_name.strip()),
                )

    # --- Berikan reward
    with tab3:
        if address and not is_owner:
            st.warning(
                f"Hanya owner yang dapat memberikan reward. "
                f"Ganti akun MetaMask ke owner kontrak: {short(owner_address)}"
            )
        with st.form("give_reward"):
            customer_address = st.text_input("Alamat Wallet Customer")
            merchant_id = st.number_input("ID Merchant", min_value=1, step=1, key="rw_mid")
            transaction_id = st.text_input("ID Transaksi")
            jumlah = st.number_input("Jumlah Poin", min_value=1, step=1)
            submit = st.form_submit_button("Berikan Reward")
        if submit:
            if not address:
                st.error("Hubungkan wallet terlebih dahulu.")
            elif not is_owner:
                st.error("Hanya owner yang dapat memberikan reward.")
            elif not Web3.is_address(customer_address):
                st.error("Alamat wallet customer tidak valid.")
            elif not transaction_id.strip():
                st.warning("ID Transaksi wajib diisi.")
            else:
                cust = Web3.to_checksum_address(customer_address)
                if contract.functions.daftarCustomer(cust).call()[0] == ZERO:
                    st.error("Customer belum terdaftar. Minta customer mendaftar dulu di tab Daftar Customer.")
                elif contract.functions.daftarMerchant(int(merchant_id)).call()[0] == 0:
                    st.error("Merchant tidak ditemukan.")
                else:
                    send_transaction(
                        "berikanReward",
                        contract.functions.berikanReward(
                            cust, int(merchant_id), transaction_id.strip(), int(jumlah)
                        ),
                    )

    # --- Tukar poin
    with tab4:
        if not address:
            st.info("Hubungkan wallet untuk menukar poin.")
        else:
            saldo = contract.functions.saldoPoinCustomer(address).call()
            st.metric("Saldo Poin", f"{saldo} LRT")
            with st.form("redeem_points"):
                jumlah_tukar = st.number_input("Jumlah poin yang ditukar", min_value=1, step=1)
                submit = st.form_submit_button("Tukar Poin")
            if submit:
                if not is_customer:
                    st.error("Wallet ini belum terdaftar sebagai customer.")
                elif jumlah_tukar > saldo:
                    st.error("Saldo poin tidak mencukupi.")
                else:
                    send_transaction("tukarPoin", contract.functions.tukarPoin(int(jumlah_tukar)))

# ==========================================
# 4. DETAIL DATA
# ==========================================
elif menu == "Detail Data":
    page_header("Detail Data", "Lihat detail merchant atau reward berdasarkan ID unik.")
    tab_m, tab_r = st.tabs(["Detail Merchant", "Detail Reward (NFT)"])

    with tab_m:
        mid = st.number_input("ID Merchant", min_value=1, step=1, key="detail_mid")
        if st.button("Lihat Merchant"):
            m = contract.functions.daftarMerchant(int(mid)).call()
            if m[2]:
                st.success("Merchant ditemukan.")
                a, b = st.columns(2)
                a.metric("ID", m[0])
                b.metric("Nama", m[1])
                jml = [r for r in get_rewards() if r["Merchant ID"] == int(mid)]
                st.write("Jumlah reward dari merchant ini:", len(jml))
            else:
                st.warning("Merchant tidak ditemukan.")

    with tab_r:
        token_id = st.number_input("Token ID", min_value=1, step=1, key="detail_tid")
        if st.button("Lihat Reward"):
            try:
                r = contract.functions.getReward(int(token_id)).call()
                nft_owner = contract.functions.getOwner(int(token_id)).call()
                st.success("Data reward ditemukan.")
                c1, c2 = st.columns(2)
                c1.metric("Token ID", r[0])
                c2.metric("Jumlah Poin", f"{r[4]} LRT")
                st.write("Customer:", r[1])
                st.write("Pemilik NFT saat ini:", nft_owner)
                st.write("Merchant ID:", r[2])
                st.write("Transaction ID:", r[3])
                st.write("Waktu:", datetime.fromtimestamp(r[5]).strftime("%Y-%m-%d %H:%M:%S"))
            except Exception:
                st.error("Data reward tidak ditemukan.")

# ==========================================
# 5. WALLET & TRANSACTION
# ==========================================
elif menu == "Wallet & Transaction":
    page_header("Wallet & Transaction", "Informasi wallet yang terhubung dan status transaksi pada sesi ini.")

    if address:
        st.subheader("Alamat Wallet")
        st.code(address)

        c1, c2, c3 = st.columns(3)
        with c1:
            card("Saldo ETH", f"{float(w3.from_wei(w3.eth.get_balance(address), 'ether')):.4f}", "ETH")
        with c2:
            card("Saldo Poin", contract.functions.saldoPoinCustomer(address).call(), "LRT")
        with c3:
            card("Peran", "Owner" if is_owner else "Customer" if is_customer else "Belum terdaftar", "Di kontrak")

        if is_customer:
            nama_cust = contract.functions.daftarCustomer(address).call()[1]
            st.success(f"Terdaftar sebagai customer: {nama_cust}")
        else:
            st.info("Wallet ini belum terdaftar sebagai customer.")
    else:
        st.info("Hubungkan wallet MetaMask untuk melihat informasi.")

    st.divider()
    st.subheader("Status Transaksi (sesi ini)")
    if st.session_state.tx_log:
        st.dataframe(pd.DataFrame(st.session_state.tx_log), use_container_width=True, hide_index=True)
    else:
        st.caption("Belum ada transaksi pada sesi ini.")

# ==========================================
# FOOTER
# ==========================================
st.divider()
st.caption("Loyalty Reward System | Solidity, Hardhat, Web3.py & MetaMask")