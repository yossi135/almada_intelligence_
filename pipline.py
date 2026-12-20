
import random
import streamlit as st
from question_and_answer import ask



# ================= PAGE CONFIG =================
st.set_page_config(
    page_title="Almada Intelligence",
    page_icon="🤖",
    layout="wide"
)

# ================= SESSION STATE =================
if "messages" not in st.session_state:
    st.session_state.messages = []

# ================= THEME SETTINGS =================
with st.sidebar:
    dark_mode = st.toggle("🌙 Dark Mode", value=False)

if dark_mode:
    colors = {
        "bg": "#111827",
        "sidebar": "#172235",
        "card": "#1E293B",
        "surface": "#26364A",
        "text": "#F1F5F9",
        "muted": "#B0BECF",
        "border": "#3B4B60",
        "primary": "#111827",
        "primary_hover": "#FFC15A",
        "input": "#1E293B",
        "source": "#D4DFEB"
    }
else:
    colors = {
        "bg": "#F3F6FA",
        "sidebar": "#E8EEF5",
        "card": "#FFFFFF",
        "surface": "#F8FAFC",
        "text": "#1E293B",
        "muted": "#64748B",
        "border": "#D7E0EA",
        "primary":"#E8EEF5",
        "primary_hover": "#B96F12",
        "input": "#FFFFFF",
        "source": "#52647A"
    }

# ================= CUSTOM CSS =================
st.markdown(f"""
<style>

.stApp {{
    background-color: {colors["bg"]};
    color: {colors["text"]};
}}

.block-container {{
    padding-top: 2rem;
    max-width: 1150px;
}}

header[data-testid="stHeader"] {{
    background-color: transparent;
}}

#MainMenu, footer {{
    visibility: hidden;
}}

/* ===== Sidebar ===== */

[data-testid="stSidebar"] {{
    background-color: {colors["sidebar"]};
    border-right: 1px solid {colors["border"]};
}}

[data-testid="stSidebar"] * {{
    color: {colors["text"]};
}}

[data-testid="stSidebar"] hr {{
    border-color: {colors["border"]};
}}

/* ===== General Text ===== */

.stMarkdown,
.stMarkdown p,
.stMarkdown li,
.stMarkdown label {{
    color: {colors["text"]};
}}

.stCaption,
[data-testid="stCaptionContainer"] {{
    color: {colors["muted"]} !important;
}}

/* ===== Main Header ===== */

.main-title {{
    color: {colors["text"]} !important;
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -0.7px;
}}

.subtitle {{
    color: {colors["muted"]} !important;
    font-size: 15px;
}}

.header-line {{
    height: 4px;
    width: 75px;
    background: {colors["primary"]};
    border-radius: 5px;
    margin-top: 12px;
    margin-bottom: 22px;
}}

/* ===== Chat Messages ===== */

[data-testid="stChatMessage"] {{
    background-color: {colors["card"]};
    border: 1px solid {colors["border"]};
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 12px;
}}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span {{
    color: {colors["text"]};
}}

/* ===== Chat Input ===== */

[data-testid="stChatInput"] textarea {{
    background-color: {colors["input"]} !important;
    color: {colors["text"]} !important;
    border: 1px solid {colors["border"]} !important;
    border-radius: 12px !important;
}}

[data-testid="stChatInput"] textarea::placeholder {{
    color: {colors["muted"]} !important;
}}

/* ===== Buttons ===== */

.stButton > button {{
    background-color: {colors["primary"]};
    color: #FFFFFF !important;
    border: 1px solid {colors["primary"]};
    border-radius: 9px;
    font-weight: 600;
    transition: 0.2s ease;
}}

.stButton > button:hover {{
    background-color: {colors["primary_hover"]};
    border-color: {colors["primary_hover"]};
    color: #FFFFFF !important;
}}

/* ===== Expander / Sources ===== */

[data-testid="stExpander"] {{
    background-color: {colors["card"]};
    border: 1px solid {colors["border"]};
    border-radius: 12px;
}}

[data-testid="stExpander"] summary {{
    color: {colors["primary"]} !important;
    font-weight: 600;
}}

[data-testid="stExpander"] summary:hover {{
    color: {colors["primary_hover"]} !important;
}}

/* ===== Alerts ===== */

[data-testid="stAlert"] {{
    border-radius: 10px;
}}

/* ===== Slider ===== */

[data-testid="stSlider"] {{
    color: {colors["primary"]};
}}

/* ===== Chat Input Outer Background ===== */

[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {{
    background-color: {colors["primary"]} !important;
    background-image: none !important;
}}
/* ===== Select / Input ===== */

[data-baseweb="select"] > div {{
    background-color: {colors["input"]};
    border-color: {colors["border"]};
    color: {colors["text"]};
}}

/* ===== Divider ===== */

hr {{
    border-color: {colors["border"]} !important;
}}

/* ===== Chat Input - Rectangular Design ===== */

[data-testid="stChatInput"] {{
    width: 100% !important;
    max-width: 100% !important;
}}

[data-testid="stChatInput"] > div {{
    border-radius: 12px !important;
    min-height: 55px !important;
}}

[data-testid="stChatInput"] textarea {{
    border-radius: 10px !important;
    min-height: 42px !important;
    padding: 12px !important;
}}

/* Send Button */
[data-testid="stChatInput"] button {{
    border-radius: 9px !important;
}}
</style>
""", unsafe_allow_html=True)


# ================= HELPER FUNCTIONS =================

def is_not_found(answer):
    normalized = answer.strip().rstrip(".!؟ ")
    return normalized == "مش لاقي ده في الملف"


def show_sources(docs):

    if not docs:
        return

    with st.expander("📚 View Retrieved Sources"):

        for i, doc in enumerate(docs, 1):

            st.markdown(f"**Source {i}**")

            st.write(
                "Sheet:",
                doc.metadata.get("sheet_name", "N/A")
            )

            st.write(
                "Project:",
                doc.metadata.get("project_name", "N/A")
            )

            st.write(
                "Title:",
                doc.metadata.get("title", "N/A")
            )

            st.caption(doc.page_content[:500])

            st.divider()





# ================= SIDEBAR =================

with st.sidebar:

    st.markdown("## 🤖 Almada Intelligence")

    st.image("almada.png", width=180)

    st.caption("Enterprise Knowledge Assistant")

    st.divider()

    st.markdown("### ⚙️ Settings")

    top_k = st.slider(
        "Retrieved Documents",
        min_value=1,
        max_value=10,
        value=3
    )

    st.divider()

    st.markdown("### 🏗️ Knowledge Base")

    st.markdown("""
    - Price Analysis
    - Contractors
    - Financial Reports
    """)

    st.divider()

    if st.button("＋ New Conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ================= MAIN HEADER =================

st.markdown(
    '<div class="main-title">Almada Intelligence</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Your intelligent assistant for project data and financial insights.'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="header-line"></div>',
    unsafe_allow_html=True
)


# ================= WELCOME =================

if not st.session_state.messages:

    st.markdown("### Welcome! How can I help you?")

    st.caption(
        "Ask questions about project costs, contractors, "
        "financial reports and engineering data."
    )


# ================= DISPLAY HISTORY =================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            # Previous not-found notice
            if message.get("notice"):

                 st.warning('')
            # Show sources only when relevant
            elif message.get("sources"):

                show_sources(message["sources"])


# ================= CHAT INPUT =================

question = st.chat_input(
    "Ask anything about your project data..."
)

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("Searching knowledge base..."):

            try:

                answer, docs = ask(question, k=top_k)

                st.markdown(answer)

                notice = None
                saved_docs = []

                # No relevant information found
                if is_not_found(answer):
                    st.warning('')

                # Relevant information found
                else:

                    saved_docs = docs

                    show_sources(saved_docs)

                # Save conversation
                st.session_state.messages.append({

                    "role": "assistant",

                    "content": answer,

                    "sources": saved_docs,

                    "notice": notice

                })

            except Exception as e:

                st.error(f"An error occurred: {e}")
