import re
import textwrap
from collections import Counter
import streamlit as st

st.set_page_config(page_title="GCSE Essay Marker — Free, No APIs", page_icon="📝", layout="wide")
st.title("📝 GCSE English Essay Marker (100% Free • No API keys)")
st.caption("Rule-based AO scoring for English Lit/Language. Good for MVP testing and UX validation.")

# ---------------------------
# Sidebar config
# ---------------------------
with st.sidebar:
    st.subheader("Context")
    exam_board = st.selectbox("Exam board", ["Edexcel", "AQA", "OCR"], index=0)
    qual = st.selectbox("Qualification", ["GCSE English Literature", "GCSE English Language", "A-Level English"],
                        index=0)
    paper = st.text_input("Paper", value="Paper 1: Shakespeare and Post–1914 Literature")
    question_ref = st.text_input("Question reference", value="Macbeth Q1(a)/(b)")
    total_marks = st.number_input("Total marks available", 10, 40, 20, 1)
    emphasise_ao1 = st.checkbox("Emphasise AO1 (interpretation & evidence)", True)
    emphasise_ao2 = st.checkbox("Emphasise AO2 (language/form/structure + terminology)", True)
    emphasise_ao3 = st.checkbox("Emphasise AO3 (context)", True)
    st.markdown("---")
    st.markdown("This version uses **heuristics only** (no AI). You can deploy on Streamlit Cloud for free.")

# ---------------------------
# Input areas
# ---------------------------
st.markdown("### 1) Paste the question/extract/context")
question_text = st.text_area(
    "Question / extract / context (paste enough for the marker to know what you're answering)",
    value=textwrap.dedent("""\
        Edexcel GCSE English Literature — Paper 1 (May 17, 2023)
        Section A: Shakespeare — Macbeth
        1(a) Explore how Shakespeare presents the character of Lady Macbeth in this extract.
        1(b) In this extract, Lady Macbeth appears to have power over her husband. Explain the importance of power elsewhere in the play.
    """).strip(),
    height=140
)

st.markdown("### 2) Paste the student's essay")
essay = st.text_area("Student essay (typed/pasted)", height=300, placeholder="Paste the essay here...")

st.markdown("### 3) (Optional) Extra info used for tailored feedback")
chosen_text = st.text_input("Set text (e.g. Macbeth)", value="Macbeth")
theme_keywords = st.text_input("Key theme(s) (comma-separated)",
                               value="power, ambition, guilt, fate, kingship, masculinity, deception")

# ---------------------------
# Heuristic resources
# ---------------------------
TECHNIQUE_TERMS = {
    # Language/structure terminology – AO2 signal words
    "metaphor", "simile", "imagery", "motif", "symbol", "semantic field", "alliteration", "sibilance",
    "caesura", "enjambment", "iambic pentameter", "volta", "juxtaposition", "oxymoron", "pathetic fallacy",
    "hyperbole", "imperative", "interrogative", "exclamative", "persona", "diction", "connotation", "denotation",
    "monosyllabic", "polysyllabic", "syntax", "structure", "dramatic irony", "foreshadowing", "antithesis",
    "soliloquy", "aside", "stage directions", "dynamic", "static", "anaphora", "epiphora", "asyndeton", "polysyndeton"
}

CONNECTIVES = {
    # Coherence markers (helps AO1)
    "furthermore", "moreover", "in addition", "however", "therefore", "thus", "consequently",
    "nevertheless", "nonetheless", "alternatively", "similarly", "in contrast", "on the other hand",
    "for example", "for instance", "additionally", "nonetheless", "hence", "overall", "ultimately"
}

CONTEXT_CUES = {
    # AO3 context: Macbeth/Shakespeare/Jacobean
    "jacobean", "elizabethan", "divine right", "regicide", "patriarchal", "king james", "gunpowder plot",
    "witchcraft", "supernatural", "great chain of being", "courtly", "monarchy", "tyranny", "usurpation",
    "catholic", "protestant", "audience", "contemporary audience", "historical context", "biblical", "theology"
}

PLAY_WIDE_CUES = {
    # Whole-play awareness – character/plot references outside the extract
    "act 1", "act 2", "act 3", "act 4", "act 5", "banquo", "macduff", "malcolm", "duncan", "porter scene",
    "apparitions", "banquo’s ghost", "out, damned spot", "tomorrow and tomorrow", "thane of cawdor", "birnam wood",
    "caesars", "equivocation", "king at the end", "dead butcher"
}

QUOTE_PATTERN = r"[\"“”‘’'][^\"“”‘’']{1,120}[\"“”‘’']"  # crude quoted-segment detector


def tokenize(text):
    return re.findall(r"[A-Za-z']+", text.lower())


def sentence_split(text):
    return re.split(r"(?<=[.!?])\s+", text.strip())


def count_quotes(text):
    return len(re.findall(QUOTE_PATTERN, text))


def count_terms(text, vocab):
    tokens = tokenize(text)
    token_str = " " + " ".join(tokens) + " "
    count = 0
    for term in vocab:
        if " " in term:
            count += len(re.findall(r"\b" + re.escape(term) + r"\b", token_str))
        else:
            count += tokens.count(term)
    return count


def paragraph_count(text):
    paras = [p for p in text.split("\n") if p.strip()]
    return len(paras)


# ---------------------------
# Scoring heuristics (simple but explainable)
# ---------------------------
def score_ao1(text):
    tokens = tokenize(text)
    words = len(tokens)
    paras = paragraph_count(text)
    conns = count_terms(text, CONNECTIVES)
    quotes = count_quotes(text)
    play_refs = count_terms(text, PLAY_WIDE_CUES)
    focus_hits = count_terms(text, set(w.strip() for w in theme_keywords.lower().split(",")))

    # crude normalisation
    density_quotes = quotes / max(1, words / 150)  # quotes per 150 words
    density_conns = conns / max(1, words / 150)

    score = 0
    # thesis & paragraphing proxies
    if words >= 120: score += 2
    if paras >= 3: score += 2
    # cohesion/evidence
    if density_conns >= 1: score += 2
    if density_quotes >= 0.7:
        score += 3
    elif density_quotes >= 0.3:
        score += 2
    elif density_quotes >= 0.1:
        score += 1
    # text-wide references
    if play_refs >= 2:
        score += 3
    elif play_refs == 1:
        score += 2
    # apparent focus on theme/question
    if focus_hits >= 3:
        score += 3
    elif focus_hits == 2:
        score += 2
    elif focus_hits == 1:
        score += 1

    # scale to 10
    return min(10, score)


def score_ao2(text):
    words = len(tokenize(text))
    tech = count_terms(text, TECHNIQUE_TERMS)
    quotes = count_quotes(text)

    density_tech = tech / max(1, words / 150)
    density_quotes = quotes / max(1, words / 150)

    score = 0
    if density_tech >= 2.5:
        score += 5
    elif density_tech >= 1.5:
        score += 4
    elif density_tech >= 0.8:
        score += 3
    elif density_tech >= 0.4:
        score += 2
    elif density_tech > 0:
        score += 1

    if density_quotes >= 0.7:
        score += 3
    elif density_quotes >= 0.3:
        score += 2
    elif density_quotes >= 0.1:
        score += 1

    # bonus for naming specific devices + linking to effect (look for “suggests”, “implies”, “therefore”)
    effect_words = {"suggests", "implies", "reveals", "therefore", "so that", "in order to", "positions the audience",
                    "evokes"}
    effects = count_terms(text, effect_words)
    if effects >= 3:
        score += 2
    elif effects >= 1:
        score += 1

    return min(10, score)


def score_ao3(text):
    words = len(tokenize(text))
    ctx = count_terms(text, CONTEXT_CUES)
    play_refs = count_terms(text, PLAY_WIDE_CUES)

    density_ctx = ctx / max(1, words / 150)

    score = 0
    if density_ctx >= 1.5:
        score += 5
    elif density_ctx >= 0.7:
        score += 4
    elif density_ctx >= 0.3:
        score += 3
    elif density_ctx > 0:
        score += 2

    # context integrated with text-wide awareness
    if play_refs >= 3:
        score += 3
    elif play_refs == 2:
        score += 2
    elif play_refs == 1:
        score += 1

    return min(10, score)


def band_from_subscore(x):
    if x <= 2: return "Level 1"
    if x <= 5: return "Level 2"
    if x <= 7: return "Level 3"
    if x <= 9: return "Level 4"
    return "Level 5"


def combine_scores(a1, a2, a3, emphasise_ao1=True, emphasise_ao2=True, emphasise_ao3=True, total=20):
    # Weighted average → total mark
    w1 = 1.0 if emphasise_ao1 else 0.6
    w2 = 1.0 if emphasise_ao2 else 0.6
    w3 = 1.0 if emphasise_ao3 else 0.6
    raw = (a1 * w1 + a2 * w2 + a3 * w3) / (w1 + w2 + w3)  # 0..10
    # map 0..10 → 0..total
    mark = round((raw / 10) * total)
    return max(0, min(total, mark))


# ---------------------------
# Feedback generation
# ---------------------------
def strengths(a1, a2, a3, text):
    out = []
    if a1 >= 6: out.append("Clear focus with a logical structure and multiple paragraphs (AO1).")
    if count_quotes(text) >= 2: out.append("Uses direct quotation as evidence to support points (AO1).")
    if a2 >= 6: out.append("Accurate use of subject terminology with links to effect on the audience/reader (AO2).")
    if a3 >= 5: out.append(
        "Relevant context (e.g., Jacobean beliefs, Divine Right, witchcraft) is integrated, not bolted on (AO3).")
    if count_terms(text, CONNECTIVES) >= 3: out.append("Good range of linking connectives improving cohesion (AO1).")
    if not out: out.append(
        "Some relevant ideas are beginning to develop; with more evidence and analysis this will strengthen (AO1/AO2).")
    return out


def improvements(a1, a2, a3, text):
    out = []
    if a1 < 6:
        out.append(
            "State a clear line of argument in the introduction and keep each paragraph tied to that argument (AO1).")
        out.append("Increase evidence density: aim for 1–2 short quotes per paragraph (AO1).")
    if a2 < 6:
        out.append(
            "Name the device then explain the effect (e.g., **metaphor** → what idea/feeling does it create?) (AO2).")
        out.append(
            "Use precise terms like **imperatives, interrogatives, motif, dramatic irony, soliloquy** where relevant (AO2).")
    if a3 < 6:
        out.append("Integrate context smoothly (e.g., *To a Jacobean audience…*), not as a separate bolt-on (AO3).")
        out.append(
            f"Make whole-play links (e.g., Banquo’s ghost, Macduff, Act 5 resolution) to show development across {chosen_text} (AO3).")
    # generic clarity
    if len(sentence_split(text)) < 5:
        out.append("Build fuller paragraphs with topic sentence → evidence → analysis → mini-conclusion.")
    return out


def model_outline(question_text, chosen_text, theme_keywords):
    themes = [t.strip() for t in theme_keywords.split(",") if t.strip()]
    theme_hint = ", ".join(themes[:3]) if themes else "the key theme"
    return textwrap.dedent(f"""
    **Model Answer Outline (next band up)**

    **Intro (thesis):** One-sentence answer to the question, naming {chosen_text}, writer, and main argument about {theme_hint}.
    **Paragraph 1 (extract focus):**
    - Point: How the extract shows your argument.
    - Evidence: 1–2 short quotes (embed).
    - Analysis: 2–3 claims about language/structure (name devices) → effect on audience → why it matters.
    - Micro-context: 1 line (e.g., Divine Right, Jacobean views) linked to the quote.

    **Paragraph 2 (elsewhere in the text):**
    - Point: Where the same idea develops or changes (Act/scene, character e.g., Banquo, Macduff, Malcolm).
    - Evidence: Short quote.
    - Analysis: Method + effect. Link back to the question.

    **Paragraph 3 (consequences + message):**
    - Point: Effects of the theme on plot/characters (e.g., tyranny → downfall).
    - Evidence: Short quote.
    - Analysis: Writer’s intent; how a contemporary audience might respond differently from a modern one.

    **Conclusion:** Synthesize the line of argument in one punchy sentence.
    """)


# ---------------------------
# Run
# ---------------------------
if st.button("🔎 Mark Essay (Free Heuristics)"):
    if not essay.strip():
        st.warning("Please paste the student's essay first.")
    else:
        ao1 = score_ao1(essay)
        ao2 = score_ao2(essay)
        ao3 = score_ao3(essay)

        mark = combine_scores(ao1, ao2, ao3, emphasise_ao1, emphasise_ao2, emphasise_ao3, total_marks)
        band = band_from_subscore(round((ao1 + ao2 + ao3) / 3))

        st.success(f"**Mark: {mark}/{int(total_marks)}**  • Estimated Band: **{band}**")
        st.markdown(f"""
        **AO Breakdown**  
        - AO1 (ideas, structure, evidence): **{ao1}/10**  
        - AO2 (methods + effect + terminology): **{ao2}/10**  
        - AO3 (context integration): **{ao3}/10**
        """)

        st.markdown("#### ✅ Specific strengths")
        for s in strengths(ao1, ao2, ao3, essay):
            st.write(f"- {s}")

        st.markdown("#### 💡 Specific improvements")
        for s in improvements(ao1, ao2, ao3, essay):
            st.write(f"- {s}")

        st.markdown("#### ✍️ Model answer outline (use to rewrite at the next level)")
        st.write(model_outline(question_text, chosen_text, theme_keywords))

        # Download
        bundle = textwrap.dedent(f"""
        Mark: {mark}/{int(total_marks)} | Band: {band}

        AO1: {ao1}/10
        AO2: {ao2}/10
        AO3: {ao3}/10

        Strengths:
        - """ + "\n- ".join(strengths(ao1, ao2, ao3, essay)) + "\n\n" +
                                 "Improvements:\n- " + "\n- ".join(improvements(ao1, ao2, ao3, essay)) + "\n\n" +
                                 model_outline(question_text, chosen_text, theme_keywords)
                                 )
        st.download_button("⬇️ Download feedback (.txt)", data=bundle.encode("utf-8"),
                           file_name="gcse_feedback.txt", mime="text/plain")

with st.expander("ℹ️ How this free marker works"):
    st.markdown("""
- **Heuristics** only: counts quotes, subject terminology, context cues, whole-play references, connectives, paragraphing.
- Converts those signals to **AO1/AO2/AO3** subscores (each /10), then maps to the chosen total (e.g., /20).
- You can tune signal lists (terminology, context cues) to match exam board language.
- This is designed for **MVP testing**. Once you validate demand, you can bolt on OCR and/or an LLM upstream, keeping this logic as a baseline checker.
""")
