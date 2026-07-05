from flask import Flask, jsonify, request, session, redirect, url_for
import json
import os
from datetime import datetime

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "please-change-this-secret-key")
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 365

ACCESS_CODE = os.environ.get("ACCESS_CODE", "nvn-2607-x9k")

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

NAME = "Naveena"

QUOTES = [
    "Some people water gardens. You water everyone around you.",
    "You've spent years making everyone else's day easier. Today, let someone make yours easier.",
    "The house runs on your quiet effort. Today, quietly, it's your turn.",
    "You give in a hundred small ways nobody notices. We noticed.",
    "Even on the busiest days, you make room for everyone but yourself.",
    "You're the reason this family feels like home.",
    "A little rest doesn't mean you're doing less. It means you've earned it.",
    "Whatever today asks of you, know that you're loved before and after it.",
]

DEFAULT_TASKS = [
    "Drink water before the first meeting",
    "Actually eat lunch, not at your desk",
    "Step outside for five minutes",
    "Leave work at 9, not 9:30",
]

DEFAULT_COUPONS = [
    {"id": 1, "title": "Breakfast in bed", "detail": "No arguing, just say yes and stay under the blanket."},
    {"id": 2, "title": "One full day off cooking", "detail": "Redeemable any day. We'll figure out food."},
    {"id": 3, "title": "Movie night, your pick", "detail": "Even if it's the one we've all seen four times."},
    {"id": 4, "title": "30-minute foot rub", "detail": "No time limit if it's a really long day."},
    {"id": 5, "title": "Sleep in, phone stays off", "detail": "We'll handle the mornings."},
    {"id": 6, "title": "A chore, swapped for a nap", "detail": "Just point at the chore."},
    {"id": 7, "title": "Coffee run, no questions", "detail": "Whatever you're craving, we're getting it."},
    {"id": 8, "title": "One love letter, on demand", "detail": "Redeem anytime you want to hear it in writing."},
]

QUIZ = [
    {
        "q": "Who does Naveena love the most?",
        "options": ["Everyone, equally \u2764\ufe0f"],
        "correct": "Everyone, equally \u2764\ufe0f",
        "hint": "Trick question. There's only one right answer and you already picked it.",
    },
    {
        "q": "What is Nikhil's favorite dish?",
        "options": ["Chicken biryani", "Mummy's paneer biryani", "Mutton biryani", "Beef biryani"],
        "correct": "Mummy's paneer biryani",
        "hint": "It's not chicken, mutton, or beef. Think... home-cooked, paneer, and made with love.",
    },
    {
        "q": "What does Naveena call Nikhil?",
        "options": ["Bubu", "Niha", "Nikki baby", "Dhengis Khan"],
        "correct": "Nikki baby",
        "hint": "It's the one that sounds like a nickname, not a warlord.",
    },
    {
        "q": "What is Naveena's real job?",
        "options": ["HSBC employee", "Capgemini employee", "A goddess and the best human in the world"],
        "correct": "A goddess and the best human in the world",
        "hint": "Her job title definitely isn't on LinkedIn.",
    },
]


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    data = {
        "tasks": [{"text": t, "done": False} for t in DEFAULT_TASKS],
        "redeemed": {},
        "note_opened": False,
    }
    save_data(data)
    return data


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def day_index(length):
    day_of_year = datetime.now().timetuple().tm_yday
    return day_of_year % length


def is_birthday_today():
    now = datetime.now()
    return now.month == 7 and now.day == 8


@app.before_request
def require_login():
    allowed_routes = ("login", "static", "quiz", "get_quiz", "api_quiz_answer")
    if request.endpoint not in allowed_routes and not session.get("authorized"):
        return redirect(url_for("login"))
    if (
        request.endpoint not in allowed_routes
        and session.get("authorized")
        and not session.get("quiz_passed")
    ):
        return redirect(url_for("quiz"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        code = request.form.get("code", "")
        if code == ACCESS_CODE:
            session["authorized"] = True
            session.permanent = True
            return redirect(url_for("quiz"))
        error = "That's not quite it - try again."
    return LOGIN_HTML.replace("{{ERROR}}", f'<p class="error">{error}</p>' if error else "")


@app.route("/logout")
def logout():
    session.pop("authorized", None)
    session.pop("quiz_passed", None)
    return redirect(url_for("login"))


@app.route("/quiz")
def quiz():
    if not session.get("authorized"):
        return redirect(url_for("login"))
    if session.get("quiz_passed"):
        return redirect(url_for("index"))
    return QUIZ_HTML


@app.route("/api/quiz")
def get_quiz():
    if not session.get("authorized"):
        return jsonify({"error": "unauthorized"}), 401
    public_quiz = [{"q": item["q"], "options": item["options"]} for item in QUIZ]
    return jsonify({"quiz": public_quiz})


@app.route("/api/quiz_answer", methods=["POST"])
def api_quiz_answer():
    if not session.get("authorized"):
        return jsonify({"error": "unauthorized"}), 401
    index = request.json.get("index")
    answer = request.json.get("answer")
    if index is None or not (0 <= index < len(QUIZ)):
        return jsonify({"error": "invalid index"}), 400
    item = QUIZ[index]
    correct = answer == item["correct"]
    finished = False
    if correct and index == len(QUIZ) - 1:
        session["quiz_passed"] = True
        finished = True
    return jsonify({
        "correct": correct,
        "hint": item["hint"],
        "finished": finished,
        "is_birthday": is_birthday_today() if finished else False,
    })


@app.route("/")
def index():
    return PAGE_HTML


@app.route("/api/state")
def get_state():
    data = load_data()
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    return jsonify({
        "name": NAME,
        "greeting": greeting,
        "date": datetime.now().strftime("%A, %B %d"),
        "quote": QUOTES[day_index(len(QUOTES))],
        "tasks": data["tasks"],
        "coupons": DEFAULT_COUPONS,
        "redeemed": data["redeemed"],
        "is_birthday": is_birthday_today(),
    })


@app.route("/api/toggle_task", methods=["POST"])
def toggle_task():
    index = request.json.get("index")
    data = load_data()
    if index is None or not (0 <= index < len(data["tasks"])):
        return jsonify({"error": "invalid index"}), 400
    data["tasks"][index]["done"] = not data["tasks"][index]["done"]
    save_data(data)
    return jsonify({"tasks": data["tasks"]})


@app.route("/api/redeem", methods=["POST"])
def redeem():
    coupon_id = request.json.get("id")
    if coupon_id is None:
        return jsonify({"error": "missing id"}), 400
    data = load_data()
    data["redeemed"][str(coupon_id)] = True
    save_data(data)
    return jsonify({"redeemed": data["redeemed"]})


LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>For Naveena</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Work+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  html, body { margin:0; min-height:100vh; }
  body {
    display:flex; align-items:center; justify-content:center;
    font-family:'Work Sans',sans-serif; color:#22301F;
    background: linear-gradient(135deg, #1F2E1A, #33472A, #5A6E3F, #33472A);
    background-size: 300% 300%;
    animation: shift 16s ease infinite;
    overflow:hidden;
    position:relative;
  }
  @keyframes shift { 0%{background-position:0% 50%;} 50%{background-position:100% 50%;} 100%{background-position:0% 50%;} }
  canvas#fireflies { position:fixed; inset:0; z-index:0; }
  .box { position:relative; z-index:2; background:rgba(250,247,238,0.92); backdrop-filter: blur(6px); border:1px solid rgba(255,255,255,0.4); border-radius:20px; padding:38px 30px; max-width:340px; width:90%; text-align:center; box-shadow: 0 20px 60px rgba(0,0,0,0.35); }
  h1 { font-family:'Fraunces',serif; font-weight:600; font-size:26px; margin:0 0 8px; color:#26362A; }
  p.sub { color:#7C8A6E; font-size:14px; margin:0 0 20px; }
  input { width:100%; padding:14px; border-radius:10px; border:1px solid #DCD5BE; font-size:16px; text-align:center; margin-bottom:14px; font-family:inherit; }
  button { width:100%; padding:14px; border:none; border-radius:10px; background:#3F5A3B; color:#FAF7EE; font-size:15px; font-weight:500; cursor:pointer; font-family:inherit; transition: transform 0.15s ease; }
  button:hover { transform: translateY(-2px); }
  .error { color:#a5533d; font-size:13px; margin:-4px 0 14px; }
</style>
</head>
<body>
  <canvas id="fireflies"></canvas>
  <div class="box">
    <h1>&#127793; For Naveena</h1>
    <p class="sub">Enter the code to open your page</p>
    {{ERROR}}
    <form method="POST">
      <input type="password" name="code" placeholder="Access code" autofocus required>
      <button type="submit">Open</button>
    </form>
  </div>
<script>
const canvas = document.getElementById('fireflies');
const ctx = canvas.getContext('2d');
function resize(){ canvas.width = window.innerWidth; canvas.height = window.innerHeight; }
resize(); window.addEventListener('resize', resize);
const flies = Array.from({length: 26}, () => ({
  x: Math.random()*canvas.width, y: Math.random()*canvas.height,
  vx: (Math.random()-0.5)*0.4, vy: (Math.random()-0.5)*0.4,
  r: Math.random()*1.8+1, phase: Math.random()*Math.PI*2
}));
function tick(t){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  flies.forEach(f => {
    f.x += f.vx; f.y += f.vy;
    if (f.x < 0) f.x = canvas.width; if (f.x > canvas.width) f.x = 0;
    if (f.y < 0) f.y = canvas.height; if (f.y > canvas.height) f.y = 0;
    const glow = 0.4 + 0.6*Math.abs(Math.sin(t/1000 + f.phase));
    const grad = ctx.createRadialGradient(f.x,f.y,0,f.x,f.y,f.r*6);
    grad.addColorStop(0, `rgba(230,210,120,${glow})`);
    grad.addColorStop(1, 'rgba(230,210,120,0)');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(f.x,f.y,f.r*6,0,Math.PI*2); ctx.fill();
  });
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""

QUIZ_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>Quick quiz for Naveena</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Work+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  html, body { margin:0; min-height:100vh; }
  body {
    display:flex; align-items:center; justify-content:center;
    font-family:'Work Sans',sans-serif; color:#22301F;
    background: linear-gradient(135deg, #1F2E1A, #33472A, #5A6E3F, #33472A);
    background-size: 300% 300%;
    animation: shift 16s ease infinite;
    padding: 20px;
  }
  @keyframes shift { 0%{background-position:0% 50%;} 50%{background-position:100% 50%;} 100%{background-position:0% 50%;} }
  .font-display { font-family:'Fraunces',serif; font-weight:600; }
  .box { background:rgba(250,247,238,0.95); backdrop-filter: blur(6px); border-radius:22px; padding:34px 28px; max-width:420px; width:100%; text-align:center; box-shadow: 0 20px 60px rgba(0,0,0,0.35); }
  .progress { font-size:12px; letter-spacing:0.14em; text-transform:uppercase; color:#7C8A6E; margin-bottom:10px; }
  h1 { font-size:22px; margin:0 0 22px; color:#26362A; }
  .opt { display:block; width:100%; padding:14px; margin-bottom:10px; border-radius:12px; border:1px solid #DCD5BE; background:#FAF7EE; color:#26362A; font-size:15px; font-family:inherit; cursor:pointer; text-align:left; transition: all 0.15s ease; }
  .opt:hover { background:#EFEADC; transform: translateY(-1px); }
  .hint { display:none; margin-top:14px; padding:14px; border-radius:12px; background:#F3EAD2; color:#7A5C1E; font-size:14px; text-align:left; }
  .hint.show { display:block; }
  .celebrate { display:none; }
  .celebrate.show { display:block; }
  .celebrate h1 { font-size:26px; }
  .celebrate p { color:#556B4F; margin-bottom:20px; }
  .go-btn { width:100%; padding:14px; border:none; border-radius:10px; background:#3F5A3B; color:#FAF7EE; font-size:15px; font-weight:500; cursor:pointer; font-family:inherit; }
  .birthday-text { font-size:28px !important; background: linear-gradient(90deg,#C0432E,#E7C77A,#6E8C58,#C0432E); background-size: 300% 100%; -webkit-background-clip: text; background-clip: text; color: transparent; animation: bdayShine 2.5s linear infinite, bdayPulse 1.2s ease-in-out infinite; }
  @keyframes bdayShine { 0% { background-position: 0% 50%; } 100% { background-position: 300% 50%; } }
  @keyframes bdayPulse { 0%,100% { transform: scale(1); } 50% { transform: scale(1.06); } }
</style>
</head>
<body>
  <div class="box" id="quizBox">
    <div class="progress" id="progressLabel"></div>
    <h1 class="font-display" id="questionText">Loading...</h1>
    <div id="optionsList"></div>
    <div class="hint" id="hintBox"></div>
  </div>
  <div class="box celebrate" id="celebrateBox">
    <h1 class="font-display">&#127881; You know her best.</h1>
    <p>Alright, unlocking her page now...</p>
    <button class="go-btn" id="goBtn">Continue</button>
  </div>

<script>
let QUIZ = [];
let current = 0;

/* ---------- Celebration effects: confetti, fireworks, pop sound ---------- */
const fxCanvas = document.createElement('canvas');
fxCanvas.style.position = 'fixed';
fxCanvas.style.inset = '0';
fxCanvas.style.zIndex = '999';
fxCanvas.style.pointerEvents = 'none';
document.body.appendChild(fxCanvas);
const fxCtx = fxCanvas.getContext('2d');
function fxResize(){ fxCanvas.width = window.innerWidth; fxCanvas.height = window.innerHeight; }
fxResize();
window.addEventListener('resize', fxResize);

let fxParticles = [];
let fxRunning = false;

function fxLoop() {
  if (fxRunning) return;
  fxRunning = true;
  function step() {
    fxCtx.clearRect(0, 0, fxCanvas.width, fxCanvas.height);
    fxParticles.forEach(p => {
      p.vy += p.gravity;
      p.x += p.vx;
      p.y += p.vy;
      p.rotation += p.spin;
      p.life -= 1;
    });
    fxParticles = fxParticles.filter(p => p.life > 0 && p.y < fxCanvas.height + 60);
    fxParticles.forEach(p => {
      fxCtx.save();
      fxCtx.translate(p.x, p.y);
      fxCtx.rotate((p.rotation * Math.PI) / 180);
      fxCtx.globalAlpha = Math.max(p.life / p.maxLife, 0);
      fxCtx.fillStyle = p.color;
      if (p.shape === 'rect') {
        fxCtx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
      } else {
        fxCtx.beginPath();
        fxCtx.arc(0, 0, p.size, 0, Math.PI * 2);
        fxCtx.fill();
      }
      fxCtx.restore();
    });
    if (fxParticles.length > 0) {
      requestAnimationFrame(step);
    } else {
      fxRunning = false;
    }
  }
  requestAnimationFrame(step);
}

const FX_COLORS = ['#E7C77A', '#6E8C58', '#C0432E', '#3F5A3B', '#F1D3A6', '#A9D6E5', '#D9A5E0'];

function confettiBurst(x, y, count) {
  for (let i = 0; i < count; i++) {
    const angle = Math.random() * Math.PI * 2;
    const speed = Math.random() * 7 + 2;
    fxParticles.push({
      x, y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 3,
      gravity: 0.18,
      size: Math.random() * 6 + 4,
      color: FX_COLORS[Math.floor(Math.random() * FX_COLORS.length)],
      rotation: Math.random() * 360,
      spin: (Math.random() - 0.5) * 12,
      life: 90,
      maxLife: 90,
      shape: Math.random() > 0.5 ? 'rect' : 'circle',
    });
  }
  fxLoop();
}

function fireworksBurst(bursts) {
  for (let b = 0; b < bursts; b++) {
    setTimeout(() => {
      const x = Math.random() * window.innerWidth * 0.6 + window.innerWidth * 0.2;
      const y = Math.random() * window.innerHeight * 0.35 + window.innerHeight * 0.12;
      for (let i = 0; i < 55; i++) {
        const angle = (Math.PI * 2 * i) / 55;
        const speed = Math.random() * 4 + 3;
        fxParticles.push({
          x, y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed,
          gravity: 0.04,
          size: Math.random() * 3 + 2,
          color: FX_COLORS[Math.floor(Math.random() * FX_COLORS.length)],
          rotation: 0,
          spin: 0,
          life: 75,
          maxLife: 75,
          shape: 'circle',
        });
      }
      popSound();
    }, b * 350);
  }
  fxLoop();
}

function popSound() {
  try {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(650, audioCtx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(180, audioCtx.currentTime + 0.15);
    gain.gain.setValueAtTime(0.18, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.2);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + 0.2);
  } catch (e) {}
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function renderQuestion() {
  const item = QUIZ[current];
  document.getElementById("progressLabel").textContent = "Question " + (current + 1) + " of " + QUIZ.length;
  document.getElementById("questionText").textContent = item.q;
  document.getElementById("hintBox").classList.remove("show");
  const list = document.getElementById("optionsList");
  list.innerHTML = "";
  shuffle(item.options).forEach(opt => {
    const btn = document.createElement("button");
    btn.className = "opt";
    btn.textContent = opt;
    btn.onclick = () => submitAnswer(opt);
    list.appendChild(btn);
  });
}

function showCelebration(isBirthday) {
  document.getElementById("quizBox").style.display = "none";
  const box = document.getElementById("celebrateBox");
  if (isBirthday) {
    box.innerHTML = `
      <h1 class="font-display birthday-text">&#127881; Happy Birthday Naveena! &#127874;</h1>
      <p>You unlocked it on the exact right day. Everything below is for you today.</p>
      <button class="go-btn" id="goBtn">Open your day</button>
    `;
  } else {
    box.innerHTML = `
      <h1 class="font-display">&#127881; You know her best.</h1>
      <p>Alright, unlocking her page now...</p>
      <button class="go-btn" id="goBtn">Continue</button>
    `;
  }
  box.classList.add("show");
  document.getElementById("goBtn").onclick = () => {
    window.location.href = "/";
  };
}

function submitAnswer(answer) {
  fetch("/api/quiz_answer", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({index: current, answer: answer})
  }).then(r => r.json()).then(data => {
    if (data.correct) {
      popSound();
      confettiBurst(window.innerWidth / 2, window.innerHeight / 3, 45);
      if (data.finished) {
        fireworksBurst(5);
        setTimeout(() => showCelebration(data.is_birthday), 500);
      } else {
        current += 1;
        renderQuestion();
      }
    } else {
      const hintBox = document.getElementById("hintBox");
      hintBox.textContent = "Not quite. Hint: " + data.hint;
      hintBox.classList.add("show");
    }
  });
}

fetch("/api/quiz").then(r => r.json()).then(data => {
  QUIZ = data.quiz;
  renderQuestion();
});
</script>
</body>
</html>
"""

PAGE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>For Naveena</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700&family=Work+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  html, body { margin:0; }
  body {
    color: #22301F;
    font-family: 'Work Sans', sans-serif;
    -webkit-tap-highlight-color: transparent;
    background: linear-gradient(160deg, #E9E4D2, #DCE3C7 40%, #C9D4AE 70%, #B7C79A);
    background-size: 250% 250%;
    animation: bgshift 24s ease infinite;
    position: relative;
    overflow-x: hidden;
  }
  @keyframes bgshift { 0%{background-position:0% 0%;} 50%{background-position:100% 60%;} 100%{background-position:0% 0%;} }

  canvas#fireflies { position: fixed; inset: 0; z-index: 0; pointer-events: none; }
  #leafLayer { position: fixed; inset: 0; z-index: 1; pointer-events: none; overflow: hidden; }
  .leaf { position: absolute; top: -8vh; font-size: 20px; opacity: 0.85; will-change: transform; }
  @keyframes leafFall {
    0% { transform: translateY(0) translateX(0) rotate(0deg); opacity: 0; }
    8% { opacity: 0.9; }
    100% { transform: translateY(112vh) translateX(var(--drift)) rotate(380deg); opacity: 0.2; }
  }

  .font-display { font-family: 'Fraunces', serif; font-weight: 600; }
  .content { position: relative; z-index: 2; max-width: 980px; margin: 0 auto; padding: 0 20px; }

  /* Hero with tree + avatar */
  .hero { padding: 50px 0 20px; position: relative; }
  .hero-tree { position: absolute; right: -10px; top: -10px; width: 190px; opacity: 0.9; pointer-events: none; }
  @media (max-width:700px){ .hero-tree{ width:120px; top:-4px; } }
  .leafcluster { transform-origin: bottom center; animation: sway 5s ease-in-out infinite; }
  .leafcluster.b { animation-duration: 6.5s; animation-delay: 0.4s; }
  .leafcluster.c { animation-duration: 5.8s; animation-delay: 0.9s; }
  @keyframes sway { 0%,100% { transform: rotate(-4deg); } 50% { transform: rotate(4deg); } }

  .avatar-row { display: flex; align-items: center; gap: 16px; margin-bottom: 6px; }
  .avatar { width: 64px; height: 64px; flex-shrink: 0; animation: bob 3.5s ease-in-out infinite; }
  @keyframes bob { 0%,100%{ transform: translateY(0); } 50%{ transform: translateY(-4px); } }
  .avatar-eye { animation: blink 4.5s infinite; transform-origin: center; }
  .avatar-hand { transform-origin: 46px 40px; animation: wave 3.2s ease-in-out infinite; }
  @keyframes blink { 0%,88%,100% { transform: scaleY(1); } 92% { transform: scaleY(0.15); } }
  @keyframes wave { 0%,60%,100% { transform: rotate(0deg); } 68% { transform: rotate(18deg); } 76% { transform: rotate(-6deg); } 84% { transform: rotate(14deg); } }

  .eyebrow { display:flex; align-items:center; gap:8px; color:#4B5B3D; font-size: 13px; letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 6px; opacity:0.85; }
  h1 { font-size: 40px; margin: 0; color: #223018; }
  @media (min-width: 700px) { h1 { font-size: 54px; } }
  .quote { margin-top: 14px; max-width: 560px; font-size: 18px; font-style: italic; color: #3F5A3B; }

  .grid2 { display: grid; grid-template-columns: 1fr; gap: 20px; padding: 26px 0; }
  @media (min-width: 700px) { .grid2 { grid-template-columns: 1fr 1fr; } }
  .card { background: rgba(250,247,238,0.72); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.55); border-radius: 20px; padding: 24px; box-shadow: 0 10px 34px rgba(38,54,42,0.12); transition: transform 0.25s ease, box-shadow 0.25s ease; }
  .card:hover { transform: translateY(-3px); box-shadow: 0 16px 40px rgba(38,54,42,0.18); }
  .grove-card { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; position: relative; overflow: hidden; }
  .grove-caption { font-size: 12px; letter-spacing: 0.14em; text-transform: uppercase; color: #5C6B4C; margin-bottom: 6px; }
  .grove-status { font-size: 14px; color: #3F5A3B; margin-top: 6px; }

  .task-row { display: flex; align-items: center; gap: 12px; padding: 9px 0; cursor: pointer; background: none; border: none; width: 100%; text-align: left; font-size: 16px; font-family: inherit; }
  .checkbox { width: 24px; height: 24px; border-radius: 50%; border: 2px solid #A9B990; display: flex; align-items: center; justify-content: center; flex-shrink: 0; transition: all 0.2s ease; }
  .checkbox.done { background: #3F5A3B; border-color: #3F5A3B; color: #FAF7EE; }
  .task-text.done { text-decoration: line-through; color: #96A183; }

  .note-toggle { width: 100%; text-align: left; background: linear-gradient(135deg, #22301A, #3B4E2C); color: #EFEADC; border: none; border-radius: 20px; padding: 22px 24px; font-size: 18px; display: flex; align-items: center; justify-content: space-between; cursor: pointer; font-family: inherit; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }
  .note-body { background: rgba(250,247,238,0.85); backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,0.5); border-radius: 20px; padding: 22px 24px; margin-top: 10px; color: #33472A; line-height: 1.7; }

  .section-title { display: flex; align-items: center; gap: 8px; margin: 30px 0 16px; font-size: 24px; color: #223018; }
  .coupon-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; padding-bottom: 40px; }
  @media (min-width: 700px) { .coupon-grid { grid-template-columns: repeat(4, 1fr); } }
  .coupon { background: rgba(250,247,238,0.75); backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,0.55); border-radius: 16px; padding: 18px; text-align: left; cursor: pointer; font-family: inherit; transition: transform 0.2s ease, box-shadow 0.2s ease; }
  .coupon:hover { transform: translateY(-3px) scale(1.02); box-shadow: 0 12px 26px rgba(38,54,42,0.16); }
  .coupon.done { background: rgba(190,207,164,0.75); border-color: #A9B990; }
  .coupon-title { font-family: 'Fraunces', serif; font-weight: 600; margin-top: 10px; font-size: 15px; color: #223018; }
  .coupon-sub { font-size: 12px; color: #5C6B4C; margin-top: 4px; }

  .overlay { position: fixed; inset: 0; background: rgba(20,30,16,0.55); display: none; align-items: center; justify-content: center; padding: 20px; z-index: 10; }
  .overlay.open { display: flex; }
  .modal { background: #FAF7EE; border-radius: 20px; padding: 30px; max-width: 380px; width: 100%; position: relative; box-shadow: 0 30px 70px rgba(0,0,0,0.35); }
  .modal-close { position: absolute; top: 16px; right: 16px; background: none; border: none; font-size: 20px; color: #7C8A6E; cursor: pointer; }
  .modal h3 { font-family: 'Fraunces', serif; font-size: 24px; margin: 14px 0 4px; color: #223018; }
  .modal p { color: #3F5A3B; }
  .modal-btn { margin-top: 20px; width: 100%; padding: 14px; border: none; border-radius: 10px; background: #3F5A3B; color: #FAF7EE; font-size: 15px; font-weight: 500; cursor: pointer; font-family: inherit; }
  .modal-btn:disabled { background: #DCE3CD; color: #556B4F; cursor: default; }

  .footer { text-align: center; padding-bottom: 44px; font-size: 14px; color: #4B5B3D; opacity: 0.8; position: relative; z-index: 2; }

  @keyframes riseIn { from { opacity:0; transform: translateY(14px);} to {opacity:1; transform:translateY(0);} }
  .rise { animation: riseIn 0.7s ease both; }

  .birthday-banner { display:none; background: linear-gradient(135deg, #22301A, #3B4E2C); color:#F3EAD2; border-radius:20px; padding:22px 24px; margin-bottom:22px; text-align:center; box-shadow: 0 14px 34px rgba(0,0,0,0.25); }
  .birthday-banner.show { display:block; }
  .birthday-banner h2 { font-size:26px !important; margin:0; background: linear-gradient(90deg,#E7C77A,#F1D3A6,#E7C77A); background-size:300% 100%; -webkit-background-clip:text; background-clip:text; color:transparent; animation: bdayShine2 2.5s linear infinite; }
  @keyframes bdayShine2 { 0% { background-position:0% 50%; } 100% { background-position:300% 50%; } }
  .birthday-banner p { margin:6px 0 0; color:#DCE3C7; font-size:14px; }
</style>
</head>
<body>
<canvas id="fireflies"></canvas>
<div id="leafLayer"></div>

<div class="content">
  <div class="birthday-banner" id="birthdayBanner">
    <h2 class="font-display">&#127881; Happy Birthday, Naveena! &#127874;</h2>
    <p>Today's the day. Everything here is for you.</p>
  </div>
  <div class="hero rise">
    <svg class="hero-tree" viewBox="0 0 200 220">
      <rect x="92" y="140" width="16" height="70" rx="4" fill="#7A5C3E"/>
      <g class="leafcluster">
        <ellipse cx="100" cy="110" rx="55" ry="42" fill="#5E7A4C"/>
      </g>
      <g class="leafcluster b">
        <ellipse cx="70" cy="95" rx="34" ry="28" fill="#6E8C58"/>
      </g>
      <g class="leafcluster c">
        <ellipse cx="132" cy="100" rx="34" ry="26" fill="#4F6B3F"/>
      </g>
    </svg>

    <div class="avatar-row">
      <svg class="avatar" viewBox="0 0 80 80">
        <circle cx="40" cy="40" r="34" fill="#F1D3A6"/>
        <path d="M12 34 C12 12 30 4 40 4 C52 4 68 12 68 34 C68 40 62 34 56 30 C48 24 32 24 24 30 C18 34 12 40 12 34 Z" fill="#3B2A1E"/>
        <g class="avatar-eye"><circle cx="30" cy="42" r="3" fill="#2A2A2A"/></g>
        <g class="avatar-eye"><circle cx="50" cy="42" r="3" fill="#2A2A2A"/></g>
        <path d="M30 54 Q40 62 50 54" stroke="#7A3B2E" stroke-width="3" fill="none" stroke-linecap="round"/>
        <circle cx="40" cy="47" r="2" fill="#C0432E"/>
        <g class="avatar-hand">
          <ellipse cx="62" cy="34" rx="7" ry="11" fill="#F1D3A6" transform="rotate(20 62 34)"/>
        </g>
      </svg>
      <div class="eyebrow"><span id="dateLabel"></span></div>
    </div>

    <h1 class="font-display" id="greetingLine">Loading...</h1>
    <p class="quote" id="quoteText"></p>
  </div>

  <div class="grid2">
    <div class="card grove-card rise">
      <div class="grove-caption">Your grove, growing</div>
      <div id="treeSvg"></div>
      <div class="grove-status" id="groveStatus"></div>
    </div>
    <div class="card rise">
      <h2 class="font-display" style="margin:0 0 14px;font-size:20px;">Small things, just for today</h2>
      <div id="taskList"></div>
    </div>
  </div>

  <button class="note-toggle rise" id="noteToggle">
    <span>&#9825; A note, just because</span>
    <span id="noteToggleLabel">Open</span>
  </button>
  <div class="note-body" id="noteBody" style="display:none;">
    You've spent your whole life making sure everyone else had what they needed.
    This little page is one small way of saying: we see it, we're grateful for it,
    and we love you more than a webpage could ever really say. Happy birthday, Amma.
  </div>

  <div class="section-title font-display rise">Seed packets to plant whenever you like</div>
  <div class="coupon-grid" id="couponGrid"></div>

  <div class="footer">made with love, for the person who grows everything around her</div>
</div>

<div class="overlay" id="overlay">
  <div class="modal">
    <button class="modal-close" id="modalClose">&times;</button>
    <h3 id="modalTitle"></h3>
    <p id="modalDetail"></p>
    <button class="modal-btn" id="modalBtn">Plant this seed</button>
  </div>
</div>

<script>
let STATE = null;
let activeCouponId = null;

/* ---------- Celebration effects: confetti, fireworks, pop sound ---------- */
const fxCanvas = document.createElement('canvas');
fxCanvas.style.position = 'fixed';
fxCanvas.style.inset = '0';
fxCanvas.style.zIndex = '999';
fxCanvas.style.pointerEvents = 'none';
document.body.appendChild(fxCanvas);
const fxCtx = fxCanvas.getContext('2d');
function fxResize(){ fxCanvas.width = window.innerWidth; fxCanvas.height = window.innerHeight; }
fxResize();
window.addEventListener('resize', fxResize);

let fxParticles = [];
let fxRunning = false;

function fxLoop() {
  if (fxRunning) return;
  fxRunning = true;
  function step() {
    fxCtx.clearRect(0, 0, fxCanvas.width, fxCanvas.height);
    fxParticles.forEach(p => {
      p.vy += p.gravity;
      p.x += p.vx;
      p.y += p.vy;
      p.rotation += p.spin;
      p.life -= 1;
    });
    fxParticles = fxParticles.filter(p => p.life > 0 && p.y < fxCanvas.height + 60);
    fxParticles.forEach(p => {
      fxCtx.save();
      fxCtx.translate(p.x, p.y);
      fxCtx.rotate((p.rotation * Math.PI) / 180);
      fxCtx.globalAlpha = Math.max(p.life / p.maxLife, 0);
      fxCtx.fillStyle = p.color;
      if (p.shape === 'rect') {
        fxCtx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
      } else {
        fxCtx.beginPath();
        fxCtx.arc(0, 0, p.size, 0, Math.PI * 2);
        fxCtx.fill();
      }
      fxCtx.restore();
    });
    if (fxParticles.length > 0) {
      requestAnimationFrame(step);
    } else {
      fxRunning = false;
    }
  }
  requestAnimationFrame(step);
}

const FX_COLORS = ['#E7C77A', '#6E8C58', '#C0432E', '#3F5A3B', '#F1D3A6', '#A9D6E5', '#D9A5E0'];

function fireworksBurst(bursts) {
  for (let b = 0; b < bursts; b++) {
    setTimeout(() => {
      const x = Math.random() * window.innerWidth * 0.6 + window.innerWidth * 0.2;
      const y = Math.random() * window.innerHeight * 0.35 + window.innerHeight * 0.12;
      for (let i = 0; i < 55; i++) {
        const angle = (Math.PI * 2 * i) / 55;
        const speed = Math.random() * 4 + 3;
        fxParticles.push({
          x, y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed,
          gravity: 0.04,
          size: Math.random() * 3 + 2,
          color: FX_COLORS[Math.floor(Math.random() * FX_COLORS.length)],
          rotation: 0,
          spin: 0,
          life: 75,
          maxLife: 75,
          shape: 'circle',
        });
      }
      popSound();
    }, b * 350);
  }
  fxLoop();
}

function popSound() {
  try {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(650, audioCtx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(180, audioCtx.currentTime + 0.15);
    gain.gain.setValueAtTime(0.18, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.2);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + 0.2);
  } catch (e) {}
}

/* ---------- Fireflies canvas ---------- */
const canvas = document.getElementById('fireflies');
const ctx = canvas.getContext('2d');
function resizeCanvas(){ canvas.width = window.innerWidth; canvas.height = window.innerHeight; }
resizeCanvas();
window.addEventListener('resize', resizeCanvas);
const flies = Array.from({length: 22}, () => ({
  x: Math.random()*canvas.width, y: Math.random()*canvas.height,
  vx: (Math.random()-0.5)*0.35, vy: (Math.random()-0.5)*0.35,
  r: Math.random()*1.6+1, phase: Math.random()*Math.PI*2
}));
function tick(t){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  flies.forEach(f => {
    f.x += f.vx; f.y += f.vy;
    if (f.x < 0) f.x = canvas.width; if (f.x > canvas.width) f.x = 0;
    if (f.y < 0) f.y = canvas.height; if (f.y > canvas.height) f.y = 0;
    const glow = 0.35 + 0.55*Math.abs(Math.sin(t/1100 + f.phase));
    const grad = ctx.createRadialGradient(f.x,f.y,0,f.x,f.y,f.r*6);
    grad.addColorStop(0, `rgba(228,203,110,${glow})`);
    grad.addColorStop(1, 'rgba(228,203,110,0)');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(f.x,f.y,f.r*6,0,Math.PI*2); ctx.fill();
  });
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);

/* ---------- Falling leaves ---------- */
const leafEmojis = ['\\ud83c\\udf42','\\ud83c\\udf43','\\ud83c\\udf41'];
function spawnLeaf(){
  const layer = document.getElementById('leafLayer');
  const leaf = document.createElement('div');
  leaf.className = 'leaf';
  leaf.textContent = leafEmojis[Math.floor(Math.random()*leafEmojis.length)];
  const startX = Math.random()*100;
  const drift = (Math.random()*160-80) + 'px';
  const duration = (Math.random()*8+9);
  leaf.style.left = startX + 'vw';
  leaf.style.setProperty('--drift', drift);
  leaf.style.animation = `leafFall ${duration}s linear forwards`;
  layer.appendChild(leaf);
  setTimeout(() => leaf.remove(), duration*1000 + 500);
}
setInterval(spawnLeaf, 2600);
spawnLeaf();

/* ---------- Tree growth ---------- */
function treeSvg(stage) {
  let canopy = `<ellipse cx="100" cy="118" rx="40" ry="30" fill="#6E8C58" opacity="0.5"/>`;
  if (stage >= 1) {
    canopy += `<ellipse cx="100" cy="108" rx="52" ry="38" fill="#5E7A4C" class="leafcluster"/>`;
  }
  if (stage >= 2) {
    canopy += `<ellipse cx="72" cy="96" rx="30" ry="24" fill="#6E8C58" class="leafcluster b"/>
               <ellipse cx="128" cy="100" rx="30" ry="22" fill="#4F6B3F" class="leafcluster c"/>`;
  }
  let flowers = "";
  if (stage >= 3) {
    [[80,90],[118,86],[100,70],[64,102],[136,96]].forEach(([x,y]) => {
      flowers += `<circle cx="${x}" cy="${y}" r="4" fill="#E7C77A"/>`;
    });
  }
  let bird = "";
  if (stage >= 4) {
    bird = `<path d="M150 60 q6 -8 12 0 q-6 2 -6 6 q0 -4 -6 -6" fill="#3B2A1E"/>`;
  }
  return `
  <svg viewBox="0 0 200 220" width="200" height="200">
    <ellipse cx="100" cy="205" rx="70" ry="10" fill="#22301A" opacity="0.12"/>
    <rect x="90" y="140" width="20" height="68" rx="5" fill="#7A5C3E"/>
    ${canopy}
    ${flowers}
    ${bird}
  </svg>`;
}

function render() {
  document.getElementById("dateLabel").textContent = STATE.date;
  document.getElementById("greetingLine").textContent = STATE.greeting + ", " + STATE.name + ".";
  document.getElementById("quoteText").textContent = '"' + STATE.quote + '"';

  if (STATE.is_birthday) {
    document.getElementById("birthdayBanner").classList.add("show");
  }

  const redeemedCount = Object.values(STATE.redeemed).filter(Boolean).length;
  const total = STATE.coupons.length;
  const stage = Math.min(4, Math.floor((redeemedCount / total) * 5));
  document.getElementById("treeSvg").innerHTML = treeSvg(stage);
  document.getElementById("groveStatus").textContent =
    redeemedCount === 0 ? "Plant a seed by redeeming a coupon below." : redeemedCount + " of " + total + " seeds planted";

  const taskList = document.getElementById("taskList");
  taskList.innerHTML = "";
  STATE.tasks.forEach((t, i) => {
    const btn = document.createElement("button");
    btn.className = "task-row";
    btn.innerHTML = `
      <span class="checkbox ${t.done ? 'done' : ''}">${t.done ? '&#10003;' : ''}</span>
      <span class="task-text ${t.done ? 'done' : ''}">${t.text}</span>
    `;
    btn.onclick = () => toggleTask(i);
    taskList.appendChild(btn);
  });

  const couponGrid = document.getElementById("couponGrid");
  couponGrid.innerHTML = "";
  STATE.coupons.forEach(c => {
    const done = !!STATE.redeemed[c.id];
    const div = document.createElement("button");
    div.className = "coupon " + (done ? "done" : "");
    div.innerHTML = `
      <div style="font-size:18px;">&#127793;</div>
      <div class="coupon-title">${c.title}</div>
      <div class="coupon-sub">${done ? "Planted" : "Tap to plant"}</div>
    `;
    div.onclick = () => openModal(c);
    couponGrid.appendChild(div);
  });
}

function loadState() {
  fetch("/api/state").then(r => r.json()).then(data => {
    STATE = data;
    render();
    if (STATE.is_birthday) {
      setTimeout(() => fireworksBurst(6), 400);
    }
  });
}

function toggleTask(index) {
  fetch("/api/toggle_task", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({index})
  }).then(r => r.json()).then(data => {
    STATE.tasks = data.tasks;
    render();
  });
}

function openModal(coupon) {
  activeCouponId = coupon.id;
  document.getElementById("modalTitle").textContent = coupon.title;
  document.getElementById("modalDetail").textContent = coupon.detail;
  const already = !!STATE.redeemed[coupon.id];
  const btn = document.getElementById("modalBtn");
  btn.textContent = already ? "Already planted" : "Plant this seed";
  btn.disabled = already;
  document.getElementById("overlay").classList.add("open");
}

function closeModal() {
  document.getElementById("overlay").classList.remove("open");
  activeCouponId = null;
}

document.getElementById("modalClose").onclick = closeModal;
document.getElementById("overlay").onclick = (e) => {
  if (e.target.id === "overlay") closeModal();
};
document.getElementById("modalBtn").onclick = () => {
  if (!activeCouponId) return;
  fetch("/api/redeem", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({id: activeCouponId})
  }).then(r => r.json()).then(data => {
    STATE.redeemed = data.redeemed;
    render();
    closeModal();
  });
};

document.getElementById("noteToggle").onclick = () => {
  const body = document.getElementById("noteBody");
  const label = document.getElementById("noteToggleLabel");
  const isOpen = body.style.display === "block";
  body.style.display = isOpen ? "none" : "block";
  label.textContent = isOpen ? "Open" : "Close";
};

loadState();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
