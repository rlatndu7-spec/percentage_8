# -*- coding: utf-8 -*-
"""
초등 6학년 백분율 디지털 학습지 (Streamlit)
- 교수학습과정안(6-1-4, 06차시) 기반: 줄넘기 상황 → 백분율 뜻 → 비율을 백분율로 나타내기
- 페르소나: 수학을 어려워하는 학생 / 직관적·즉각적 보상 / 실생활 연결
실행: streamlit run percentage_app.py
"""
import streamlit as st

st.set_page_config(page_title="백분율 모험", page_icon="⭐", layout="centered")

# ----------------------------- 상태 초기화 -----------------------------
TOTAL_STARS = 6
if "stars" not in st.session_state:
    st.session_state.stars = set()          # 획득한 별 id 집합
if "grid" not in st.session_state:
    st.session_state.grid = [False] * 100   # 100칸 색칠 상태
if "converted" not in st.session_state:
    st.session_state.converted = False      # 미션1 변환(100분 맞추기) 여부
if "m1_guess" not in st.session_state:
    st.session_state.m1_guess = None        # 미션1 1단계: 누가 더 잘했을지 예상
if "cards" not in st.session_state:
    st.session_state.cards = [False, False, False, False]  # 카드 뒤집기

def add_star(sid):
    is_new = sid not in st.session_state.stars
    st.session_state.stars.add(sid)
    return is_new

def has_star(sid):
    return sid in st.session_state.stars

# ----------------------------- 효과음 -----------------------------
import math, wave, struct, io, base64

@st.cache_data
def _make_wav(notes, sr=22050, vol=0.4, fade=0.02):
    """notes: [(주파수, 길이초), ...] 를 이어붙여 WAV(base64) 생성. 순수 파이썬."""
    frames = bytearray()
    for f, d in notes:
        n = int(sr * d)
        fn = max(1, int(sr * fade))
        for i in range(n):
            t = i / sr
            s = math.sin(2 * math.pi * f * t)
            # 페이드 인/아웃 (클릭음 제거)
            env = 1.0
            if i < fn:
                env = i / fn
            elif i > n - fn:
                env = (n - i) / fn
            frames += struct.pack("<h", int(s * env * vol * 32767))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(bytes(frames))
    return base64.b64encode(buf.getvalue()).decode()

# 정답: "딩-동" 상승 / 별: "도미솔도" 팡파레
SND_CORRECT = _make_wav([(660, 0.10), (880, 0.16)])
SND_STAR = _make_wav([(523, 0.09), (659, 0.09), (784, 0.09), (1047, 0.20)])

def play_sound(b64):
    """자동재생 오디오를 삽입. 매번 다른 키로 넣어 재실행 시에도 재생되도록."""
    import random
    uid = random.randint(0, 1_000_000)
    st.markdown(
        f'<audio autoplay id="snd{uid}">'
        f'<source src="data:audio/wav;base64,{b64}" type="audio/wav"></audio>',
        unsafe_allow_html=True)

# ----------------------------- 스타일 -----------------------------
st.markdown("""
<style>
.big-num { font-size: 26px; font-weight: 700; color: #185FA5; }
.concept-box { background:#F4F8FF; border:1px solid #D6E4F5; border-radius:12px; padding:16px 18px; }
.bar-bg { background:#EEF1F5; border-radius:6px; height:30px; overflow:hidden; }
.success-msg { color:#0F6E56; font-weight:600; }
.hint-msg { color:#8A6D1F; }
.stButton>button { border-radius:10px; }
</style>
""", unsafe_allow_html=True)

# ----------------------------- 그림(SVG) 헬퍼 -----------------------------
import math

def pizza_svg(slices=5, filled=3, size=150):
    """원을 slices조각으로 나누고 filled개를 색칠한 피자 그림."""
    cx = cy = size / 2
    r = size / 2 - 6
    parts = []
    for i in range(slices):
        a0 = -math.pi / 2 + 2 * math.pi * i / slices
        a1 = -math.pi / 2 + 2 * math.pi * (i + 1) / slices
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        large = 1 if (a1 - a0) > math.pi else 0
        color = "#F2A93B" if i < filled else "#FCEFD6"
        parts.append(
            f"<path d='M{cx:.1f},{cy:.1f} L{x0:.1f},{y0:.1f} "
            f"A{r:.1f},{r:.1f} 0 {large} 1 {x1:.1f},{y1:.1f} Z' "
            f"fill='{color}' stroke='#C9821F' stroke-width='2'/>")
    return (f"<svg viewBox='0 0 {size} {size}' width='{size}' height='{size}' "
            f"xmlns='http://www.w3.org/2000/svg'>{''.join(parts)}</svg>")

def bar10_svg(filled=8, total=10, width=300, height=46):
    """10칸 막대에서 filled칸을 색칠한 그림."""
    gap = 3
    cw = (width - gap * (total - 1)) / total
    cells = []
    for i in range(total):
        x = i * (cw + gap)
        color = "#378ADD" if i < filled else "#FFFFFF"
        cells.append(
            f"<rect x='{x:.1f}' y='0' width='{cw:.1f}' height='{height}' rx='4' "
            f"fill='{color}' stroke='#9DB4CC' stroke-width='1.5'/>")
    return (f"<svg viewBox='0 0 {width} {height}' width='100%' height='{height}' "
            f"preserveAspectRatio='xMidYMid meet' "
            f"xmlns='http://www.w3.org/2000/svg'>{''.join(cells)}</svg>")

# ----------------------------- 진행도 헤더 -----------------------------
st.title("⭐ 백분율 대모험")
st.caption("오늘의 목표: 비율(분수·소수)을 백분율로 나타낼 수 있다!")

stars = len(st.session_state.stars)
st.progress(stars / TOTAL_STARS, text=f"백분율 마스터까지  {stars} / {TOTAL_STARS} ⭐")
st.markdown("<div style='font-size:20px; letter-spacing:2px; color:#EF9F27;'>"
            + "★" * stars + "☆" * (TOTAL_STARS - stars) + "</div>", unsafe_allow_html=True)
st.divider()

# ============================================================
# 미션 1 : 줄넘기 대결
# ============================================================
st.subheader("미션 1. 줄넘기 대결! 누가 더 잘했을까?")
st.write("준기는 목표 **50분 중 40분**, 연수는 목표 **25분 중 21분** 줄넘기를 했어요. "
         "두 친구 중 누가 자기 목표에 **더 가깝게** 줄넘기를 했을까요?")

def bar(label, value, max_value, color):
    pct = int(value / max_value * 100)
    st.markdown(
        f"<div style='display:flex;justify-content:space-between;font-size:13px;color:#555;'>"
        f"<span>{label}</span><span>{value} / {max_value}</span></div>"
        f"<div class='bar-bg'><div style='width:{pct}%;height:100%;background:{color};"
        f"color:#fff;font-size:12px;display:flex;align-items:center;justify-content:flex-end;"
        f"padding-right:8px;box-sizing:border-box;'>{value}</div></div>",
        unsafe_allow_html=True)

# ---- 1단계: 누가 더 잘했을지 예상하기 ----
st.markdown("**1단계. 먼저 예상해 볼까요?**")
guess = st.radio(
    "m1_guess_radio",
    ["🐰 준기", "🐢 연수", "잘 모르겠어요"],
    index=None, horizontal=True, label_visibility="collapsed", key="m1_guess_radio")
if guess:
    st.session_state.m1_guess = guess
    st.info("좋아요! 그런데 목표 시간이 서로 달라서 그냥은 비교하기 어려워요. "
            "**둘 다 목표가 100분이었다면** 몇 분 한 셈인지 맞춰서 확인해 봐요. 👇")

# ---- 2단계: 막대그래프로 100분 기준 맞추기 ----
if st.session_state.m1_guess is not None:
    st.markdown("**2단계. 막대그래프로 100분 기준에 맞춰 확인하기**")
    if not st.session_state.converted:
        bar("🐰 준기 (50분 중 40분)", 40, 50, "#378ADD")
        st.write("")
        bar("🐢 연수 (25분 중 21분)", 21, 25, "#D85A30")
        st.write("")
        if st.button("목표 100분으로 맞춰보기 ✨", type="primary"):
            st.session_state.converted = True
            add_star("m1")
            st.session_state["_play_m1"] = True
            st.rerun()
        st.caption("버튼을 누르면 준기는 2배, 연수는 4배 해서 둘 다 100분 기준이 돼요.")
    else:
        bar("🐰 준기 → 100분 중 80분", 80, 100, "#378ADD")
        st.write("")
        bar("🐢 연수 → 100분 중 84분", 84, 100, "#D85A30")
        # 학생 예상과 정답(연수) 비교 피드백
        if st.session_state.m1_guess == "🐢 연수":
            st.success("예상이 맞았어요! 100분 기준으로 준기 **80%**, 연수 **84%** → "
                       "**연수가 목표에 더 가깝게 했어요!** ⭐")
        else:
            st.success("확인해 볼까요? 100분 기준으로 준기 **80%**, 연수 **84%** → "
                       "**연수가 목표에 더 가깝게 했어요!** ⭐")
        if st.session_state.pop("_play_m1", False):
            play_sound(SND_STAR)

st.divider()

# ============================================================
# 미션 2 : 100칸 색칠
# ============================================================
st.subheader("미션 2. 픽셀 아트로 그림 완성하기!")
st.markdown(
    "여기는 **100칸짜리 도화지**예요. 아래 **하트 모양**을 보고 똑같이 칠해볼까요? 💙  \n"
    "칸을 칠하면서 아래 숫자가 어떻게 바뀌는지 살펴보세요!")

# 완성 목표 그림(하트) 패턴 — 10x10
HEART = [
    0,0,1,1,0,0,1,1,0,0,
    0,1,1,1,1,1,1,1,1,0,
    1,1,1,1,1,1,1,1,1,1,
    1,1,1,1,1,1,1,1,1,1,
    1,1,1,1,1,1,1,1,1,1,
    0,1,1,1,1,1,1,1,1,0,
    0,0,1,1,1,1,1,1,0,0,
    0,0,0,1,1,1,1,0,0,0,
    0,0,0,0,1,1,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,
]
heart_total = sum(HEART)  # 채워야 할 칸 수

# 미리보기(목표 그림)
preview = ""
for r in range(10):
    for c in range(10):
        preview += "💙" if HEART[r * 10 + c] else "⬜"
    preview += "<br>"
with st.expander(f"🎯 목표 그림 보기 (하트는 {heart_total}칸 = {heart_total}%)"):
    st.markdown(f"<div style='font-size:16px; line-height:1.1; letter-spacing:1px;'>{preview}</div>",
                unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
if c1.button("하트 자동 완성 💙"):
    st.session_state.grid = [bool(v) for v in HEART]; st.rerun()
if c2.button("반만 칠하기"):
    half = [False] * 100
    cnt = 0
    for i in range(100):
        if HEART[i] and cnt < heart_total // 2:
            half[i] = True; cnt += 1
    st.session_state.grid = half; st.rerun()
if c3.button("지우기"):
    st.session_state.grid = [False] * 100; st.rerun()

# 10x10 클릭 가능한 도화지
for r in range(10):
    cols = st.columns(10, gap="small")
    for c in range(10):
        idx = r * 10 + c
        on = st.session_state.grid[idx]
        label = "💙" if on else "⬜"
        if cols[c].button(label, key=f"cell_{idx}"):
            st.session_state.grid[idx] = not on
            st.rerun()

filled = sum(st.session_state.grid)
empty = 100 - filled
st.markdown(f"그림 완성도: <span class='big-num'>{filled}</span>칸 = "
            f"<span class='big-num'>{filled}%</span>", unsafe_allow_html=True)
st.caption(f"칠한 칸 {filled}% + 빈 칸 {empty}% = 100%  ·  도화지 전체는 항상 100%예요!")

# 목표 하트와 정확히 일치하는지 확인
matched = [bool(st.session_state.grid[i]) == bool(HEART[i]) for i in range(100)]
if filled >= 30:
    new_star = add_star("m2")
    if all(matched):
        st.success(f"와! 하트를 완성했어요 💙 **{filled}칸 = {filled}%** — 색칠한 칸이 그대로 퍼센트! ⭐")
    else:
        st.success(f"좋아요! **{filled}칸 = {filled}%**. 색칠한 칸이 그대로 퍼센트예요! ⭐")
    if new_star:
        play_sound(SND_STAR)
else:
    st.caption(f"30칸 넘게 색칠해서 별을 받아보세요! 지금 {filled}% 완성 (목표 하트는 {heart_total}%)")

st.divider()

# ============================================================
# 개념 정리
# ============================================================
st.subheader("개념. 백분율이란?")
st.markdown("""
<div class='concept-box'>
<b>백분율</b> = 기준량을 <b style='color:#185FA5;'>100</b>으로 봤을 때의 비율. 기호는 <b>%</b>!<br>
아래 셋은 모두 <b>같은 양</b>이에요. 100으로 맞추니 비교가 쉽죠!
</div>
""", unsafe_allow_html=True)
st.latex(r"\frac{40}{50}\;=\;0.8\;=\;80\%")

st.divider()

# ============================================================
# 미션 3 : 분수·소수 → 백분율  (탭 3개: 방법 / 도움말 / 연습)
# ============================================================
st.subheader("미션 3. 분수·소수를 백분율로 바꾸기")
st.write("먼저 「분수·소수가 뭐였지?」로 개념을 떠올리고, "
         "「바꾸는 방법」을 읽은 다음 「연습 문제」에 도전해 봐요!")

tab_basic, tab_way, tab_quiz, tab_more = st.tabs(
    ["🧩 분수·소수가 뭐였지?", "📘 바꾸는 방법", "✏️ 연습 문제", "🔥 연습 문제 더 풀기"])

# ---------- 탭 1: 분수·소수 개념 ----------
with tab_basic:
    st.markdown("##### 🍕 분수 — 전체를 똑같이 나눈 것 중 몇 개")
    st.markdown(
        "피자 한 판을 똑같이 **5조각**으로 나누고 그중 **3조각**을 먹으면 이렇게 써요.  \n"
        "아래 숫자(분모)는 **몇 조각으로 나눴는지**, 위 숫자(분자)는 **그중 몇 개인지**예요.")
    pz1, pz2 = st.columns([1, 1])
    with pz1:
        st.markdown(pizza_svg(5, 3, 150), unsafe_allow_html=True)
    with pz2:
        st.write("")
        st.latex(r"\frac{3}{5}")
        st.caption("5조각 중 3조각을 색칠 🍕")

    st.markdown("##### 🔢 소수 — 1보다 작은 부분을 점(.)으로 나타낸 것")
    st.markdown(
        "1을 똑같이 **10칸**으로 나눴을 때 몇 칸인지로 나타내요.  \n"
        "아래 막대처럼 **10칸 중 8칸**을 칠하면 **0.8** 이에요.")
    st.markdown(bar10_svg(8, 10), unsafe_allow_html=True)
    st.markdown(
        "<div class='concept-box' style='line-height:2; margin-top:10px;'>"
        "<b style='color:#185FA5;'>0.8</b> = 10칸 중 8칸 &nbsp;·&nbsp; "
        "<b style='color:#185FA5;'>0.5</b> = 10칸 중 5칸 (반쪽!)"
        "</div>", unsafe_allow_html=True)

    st.info("👉 분수도 소수도 **\"전체 중 얼마인지\"**를 나타내는 같은 친구예요. "
            "이걸 100 기준으로 바꾼 게 바로 **백분율(%)** 이고요!")

# ---------- 탭 2: 바꾸는 방법 ----------
with tab_way:
    st.markdown("##### 방법 ① 소수 → 백분율 (제일 쉬워요!)")
    st.markdown(
        "소수에 **100을 곱하고 % 붙이기**, 끝!  \n"
        "소수점을 **오른쪽으로 두 칸** 옮긴다고 생각하면 쉬워요.")
    a, b, c = st.columns(3)
    a.info("0.**8** → 0.80 → **80%**")
    b.info("0.**45** → **45%**")
    c.info("0.**07** → **7%**")

    st.markdown("##### 방법 ② 분수 → 백분율")
    st.markdown("분모를 **100으로 만들기**가 핵심! 분모가 100이 되면 분자가 바로 %예요.")
    st.latex(r"\frac{40}{50}\xrightarrow{\times 2}\frac{80}{100}=80\%")
    st.latex(r"\frac{3}{5}\xrightarrow{\times 20}\frac{60}{100}=60\%")
    st.latex(r"\frac{21}{25}\xrightarrow{\times 4}\frac{84}{100}=84\%")
    st.caption("💡 분모를 100으로 만들 때는 위(분자)와 아래(분모)에 똑같은 수를 곱해요.")

# ---------- 연습 문제 렌더링 헬퍼 ----------
def render_quiz(q, key):
    """문제 하나를 그린다. q는 dict. 별 보상은 q.get('star')가 있을 때만."""
    st.markdown(f"**{q['title']}**")
    if q.get("latex"):
        st.latex(q["latex"])
    with st.expander("💡 힌트 보기"):
        st.write(q["hint"])
    choice = st.radio(key, q["options"], index=None,
                      horizontal=True, label_visibility="collapsed", key=key)
    if choice == q["answer"]:
        st.success("정답이에요! ⭐")
        st.latex(q["solution"])
        # 방금 맞힌 순간에만 정답음 1회 재생
        played_key = f"_played_{key}"
        if not st.session_state.get(played_key):
            play_sound(SND_CORRECT)
            st.session_state[played_key] = True
        st.write("")
        return True
    else:
        st.session_state[f"_played_{key}"] = False
        if choice is not None:
            st.warning("조금 달라요. 힌트를 보고 다시 골라봐요!")
    st.write("")
    return False

# 기본 연습 문제 5개 (5문제 모두 맞히면 별 1개)
BASE_QUIZ = [
    {"title": "Q1. 다음 분수는 몇 %일까요?", "latex": r"\frac{3}{5}",
     "options": ["35%", "60%", "50%", "65%"], "answer": "60%",
     "hint": "분모 5를 100으로 만들려면 **20배**! 그럼 분자 3도 20배 해요.",
     "solution": r"\frac{3}{5}=\frac{3\times 20}{5\times 20}=\frac{60}{100}=60\%"},
    {"title": "Q2. 소수 0.45 는 몇 %일까요?", "latex": None,
     "options": ["4.5%", "450%", "45%", "0.45%"], "answer": "45%",
     "hint": "소수에 **100을 곱해요**. 소수점을 오른쪽으로 두 칸 옮기면 돼요.",
     "solution": r"0.45\times 100=45\%"},
    {"title": "Q3. 다음 분수는 몇 %일까요?", "latex": r"\frac{1}{4}",
     "options": ["14%", "25%", "40%", "4%"], "answer": "25%",
     "hint": "분모 4를 100으로 만들려면 **25배**! 분자 1도 25배 해요.",
     "solution": r"\frac{1}{4}=\frac{1\times 25}{4\times 25}=\frac{25}{100}=25\%"},
    {"title": "Q4. 소수 0.7 은 몇 %일까요?", "latex": None,
     "options": ["7%", "0.7%", "70%", "700%"], "answer": "70%",
     "hint": "0.7에 **100을 곱해요**. 0.70 → 70.",
     "solution": r"0.7\times 100=70\%"},
    {"title": "Q5. 다음 분수는 몇 %일까요?", "latex": r"\frac{9}{10}",
     "options": ["9%", "19%", "90%", "99%"], "answer": "90%",
     "hint": "분모 10을 100으로 만들려면 **10배**! 분자 9도 10배 해요.",
     "solution": r"\frac{9}{10}=\frac{9\times 10}{10\times 10}=\frac{90}{100}=90\%"},
]

# 더 풀기 연습 문제 10개 (별 보상 없음 — 자유 연습)
MORE_QUIZ = [
    {"title": "①  분수를 백분율로", "latex": r"\frac{1}{2}",
     "options": ["2%", "50%", "12%", "20%"], "answer": "50%",
     "hint": "분모 2를 100으로 만들려면 50배! 분자 1도 50배.",
     "solution": r"\frac{1}{2}=\frac{50}{100}=50\%"},
    {"title": "②  분수를 백분율로", "latex": r"\frac{2}{5}",
     "options": ["25%", "40%", "20%", "45%"], "answer": "40%",
     "hint": "분모 5를 100으로 만들려면 20배! 분자 2도 20배.",
     "solution": r"\frac{2}{5}=\frac{2\times 20}{5\times 20}=\frac{40}{100}=40\%"},
    {"title": "③  소수를 백분율로", "latex": None,
     "options": ["3%", "30%", "0.3%", "300%"], "answer": "30%",
     "hint": "0.3에 100을 곱해요. 0.30 → 30.",
     "solution": r"0.3\times 100=30\%"},
    {"title": "④  분수를 백분율로", "latex": r"\frac{7}{10}",
     "options": ["7%", "17%", "70%", "77%"], "answer": "70%",
     "hint": "분모 10을 100으로 만들려면 10배! 분자 7도 10배.",
     "solution": r"\frac{7}{10}=\frac{70}{100}=70\%"},
    {"title": "⑤  소수를 백분율로", "latex": None,
     "options": ["6%", "60%", "0.6%", "600%"], "answer": "60%",
     "hint": "0.6에 100을 곱해요. 0.60 → 60.",
     "solution": r"0.6\times 100=60\%"},
    {"title": "⑥  분수를 백분율로", "latex": r"\frac{3}{4}",
     "options": ["34%", "75%", "43%", "70%"], "answer": "75%",
     "hint": "분모 4를 100으로 만들려면 25배! 분자 3도 25배.",
     "solution": r"\frac{3}{4}=\frac{3\times 25}{4\times 25}=\frac{75}{100}=75\%"},
    {"title": "⑦  소수를 백분율로", "latex": None,
     "options": ["12.5%", "125%", "1.25%", "0.125%"], "answer": "125%",
     "hint": "1보다 큰 소수도 똑같이 100을 곱해요. 1.25 → 125.",
     "solution": r"1.25\times 100=125\%"},
    {"title": "⑧  분수를 백분율로", "latex": r"\frac{13}{20}",
     "options": ["13%", "65%", "33%", "26%"], "answer": "65%",
     "hint": "분모 20을 100으로 만들려면 5배! 분자 13도 5배.",
     "solution": r"\frac{13}{20}=\frac{13\times 5}{20\times 5}=\frac{65}{100}=65\%"},
    {"title": "⑨  소수를 백분율로", "latex": None,
     "options": ["5%", "50%", "0.05%", "5.5%"], "answer": "5%",
     "hint": "0.05에 100을 곱해요. 0.05 → 5.",
     "solution": r"0.05\times 100=5\%"},
    {"title": "⑩  분수를 백분율로", "latex": r"\frac{18}{25}",
     "options": ["18%", "72%", "43%", "82%"], "answer": "72%",
     "hint": "분모 25를 100으로 만들려면 4배! 분자 18도 4배.",
     "solution": r"\frac{18}{25}=\frac{18\times 4}{25\times 4}=\frac{72}{100}=72\%"},
]

# ---------- 탭 3: 연습 문제 (기본 5개) ----------
with tab_quiz:
    st.caption("5문제를 모두 맞히면 별을 받아요! 막히면 '힌트 보기'를 누르고, 맞히면 풀이가 수식으로 나와요.")
    results = []
    for i, q in enumerate(BASE_QUIZ):
        results.append(render_quiz(q, key=f"base_q{i}"))
    solved = sum(results)
    if solved == len(BASE_QUIZ):
        new_star = add_star("quiz5")
        st.success(f"5문제 모두 정답! 별 획득 ⭐  ({solved}/{len(BASE_QUIZ)})")
        if new_star and not st.session_state.get("_played_quiz5"):
            play_sound(SND_STAR)
            st.session_state["_played_quiz5"] = True
    else:
        st.info(f"지금까지 {solved} / {len(BASE_QUIZ)} 문제 정답! 다 맞히면 별을 받아요.")

# ---------- 탭 4: 연습 문제 더 풀기 (10개) ----------
with tab_more:
    st.caption("더 풀어보고 싶은 친구를 위한 10문제예요. (별 보상은 없지만 실력이 쑥쑥! 🔥)")
    for i, q in enumerate(MORE_QUIZ):
        render_quiz(q, key=f"more_q{i}")

st.divider()

# ============================================================
# 미션 4 : 실생활 카드
# ============================================================
st.subheader("미션 4. 백분율은 우리 주변에 가득!")
st.write("카드를 눌러보세요. 생활 속 어디에 %가 숨어 있는지 찾아봐요. (모두 뒤집으면 별 획득!)")

card_data = [
    ("🛍️", "30% 할인", "10000원짜리가 3000원 싸져요"),
    ("🔋", "배터리 85%", "100칸 중 85칸 남았다는 뜻"),
    ("🌧️", "비 올 확률 60%", "100번 중 60번은 비가 와요"),
    ("🧃", "과즙 100%", "전부 다 과일즙이라는 뜻"),
]

cc = st.columns(2)
for i, (face, title, body) in enumerate(card_data):
    col = cc[i % 2]
    if st.session_state.cards[i]:
        col.markdown(
            f"<div class='concept-box' style='text-align:center;min-height:96px;'>"
            f"<div style='font-weight:700;color:#185FA5;'>{title}</div>"
            f"<div style='font-size:13px;color:#555;margin-top:6px;'>{body}</div></div>",
            unsafe_allow_html=True)
    else:
        if col.button(f"{face}\n\n눌러보기", key=f"card_{i}"):
            st.session_state.cards[i] = True
            st.rerun()

if all(st.session_state.cards):
    new_star = add_star("m4")
    st.success("백분율이 이렇게 자주 쓰여요! 다 찾았어요 ⭐")
    if new_star:
        play_sound(SND_STAR)
else:
    st.caption("카드를 모두 뒤집어 보세요!")

st.divider()

# ============================================================
# 미션 5 : 성취 평가 (정의 / 넓이 비율 / 구하는 방법)
# ============================================================
st.subheader("미션 5. 마지막 성취 평가")
st.write("배운 내용을 확인해 봐요. 세 문제를 **모두 맞히면 별 1개**를 받아요!")

def play_correct_once(tag):
    pkey = f"_played_{tag}"
    if not st.session_state.get(pkey):
        play_sound(SND_CORRECT)
        st.session_state[pkey] = True

# 평가 1 — 백분율의 정의
st.markdown("**평가 1. 백분율의 뜻으로 알맞은 것은?**")
with st.expander("💡 힌트 보기"):
    st.write("'백(百)'은 **100**을 뜻해요. 무엇을 100으로 봤을까요?")
e1 = st.radio(
    "e1",
    ["기준량을 1로 봤을 때의 비율",
     "기준량을 100으로 봤을 때의 비율",
     "두 수를 더한 값",
     "비교하는 양에서 기준량을 뺀 값"],
    index=None, label_visibility="collapsed", key="eval1")
e1_ok = (e1 == "기준량을 100으로 봤을 때의 비율")
if e1_ok:
    st.success("정답! 백분율은 기준량을 100으로 봤을 때의 비율이에요. 기호는 % ⭐")
    play_correct_once("eval1")
elif e1 is not None:
    st.session_state["_played_eval1"] = False
    st.warning("다시 생각해 봐요. 힌트를 보면 도움이 돼요!")

st.write("")

# 평가 2 — 화단/텃밭 넓이 비율
st.markdown("**평가 2. 화단의 넓이는 14㎡, 텃밭의 넓이는 25㎡ 입니다. "
            "화단의 넓이는 텃밭의 넓이의 몇 %일까요?**")
with st.expander("💡 힌트 보기"):
    st.write("(화단 ÷ 텃밭) × 100 으로 구해요. "
             "텃밭(기준량) **25를 100으로 만들려면 4배**! 그럼 화단 14도 4배 해요.")
e2 = st.radio("e2", ["39%", "56%", "44%", "64%"], index=None,
              horizontal=True, label_visibility="collapsed", key="eval2")
e2_ok = (e2 == "56%")
if e2_ok:
    st.success("정답이에요! ⭐")
    st.latex(r"\frac{14}{25}=\frac{14\times 4}{25\times 4}=\frac{56}{100}=56\%")
    play_correct_once("eval2")
elif e2 is not None:
    st.session_state["_played_eval2"] = False
    st.warning("조금 달라요. 힌트를 보고 다시 골라봐요!")

st.write("")

# 평가 3 — 백분율 구하는 방법
st.markdown("**평가 3. 비율을 백분율로 바르게 구한 것은?**")
with st.expander("💡 힌트 보기"):
    st.write("비율에는 꼭 **100을 곱해야** 백분율이 돼요. "
             "0.3은 30%, 4분의 1은 25%, 0.6은 60%랍니다.")
e3 = st.radio(
    "e3",
    ["소수 0.3 → 3%",
     "20분의 7 → (7÷20)×100 = 35%",
     "4분의 1 → 14%",
     "소수 0.6 → 0.6%"],
    index=None, label_visibility="collapsed", key="eval3")
e3_ok = (e3 == "20분의 7 → (7÷20)×100 = 35%")
if e3_ok:
    st.success("정답! 비율에 100을 곱하면 백분율이에요. ⭐")
    st.latex(r"\frac{7}{20}=7\div 20=0.35,\quad 0.35\times 100=35\%")
    play_correct_once("eval3")
elif e3 is not None:
    st.session_state["_played_eval3"] = False
    st.warning("조금 달라요. 힌트를 보고 다시 골라봐요!")

# 세 평가를 모두 맞히면 별 1개
eval_solved = sum([e1_ok, e2_ok, e3_ok])
if eval_solved == 3:
    new_star = add_star("eval3all")
    st.success("성취 평가 3문제 모두 정답! 별 획득 ⭐")
    if new_star and not st.session_state.get("_played_eval_all"):
        play_sound(SND_STAR)
        st.session_state["_played_eval_all"] = True
else:
    st.info(f"성취 평가 {eval_solved} / 3 정답! 모두 맞히면 별을 받아요.")

# ============================================================
# 피날레
# ============================================================
ACTIVITY_STARS = {"m1", "m2", "quiz5", "m4", "eval3all"}
# 활동 별 5개를 모두 모으면 보너스(마스터) 별 1개 추가 → 총 6개
if ACTIVITY_STARS.issubset(st.session_state.stars):
    add_star("master")

if len(st.session_state.stars) >= TOTAL_STARS:
    st.divider()
    st.balloons()
    st.success("🏆 **별 6개 완성! 백분율 마스터!**\n\n"
               "백분율의 뜻을 알고, 분수·소수를 백분율로 바꾸고, 넓이까지 비교했어요. "
               "이제 무엇이든 100으로 맞춰 비교할 수 있어요!")
    if not st.session_state.get("_played_finale"):
        play_sound(SND_STAR)
        st.session_state["_played_finale"] = True

# 다시하기
st.divider()
if st.button("처음부터 다시하기 🔄"):
    keys = ["stars", "grid", "converted", "cards", "m1_guess", "m1_guess_radio",
            "eval1", "eval2", "eval3", "_play_m1", "_played_finale",
            "_played_quiz5", "_played_eval_all"]
    keys += [f"base_q{i}" for i in range(5)]
    keys += [f"more_q{i}" for i in range(10)]
    keys += [f"_played_{k}" for k in ["eval1", "eval2", "eval3", "finale", "quiz5", "eval_all"]]
    keys += [f"_played_base_q{i}" for i in range(5)]
    keys += [f"_played_more_q{i}" for i in range(10)]
    for k in keys:
        if k in st.session_state:
            del st.session_state[k]
    st.rerun()
