import streamlit as st
from account_access import account_login, admin_sidebar, user_sidebar, ta_sidebar
from st_supabase_connection import SupabaseConnection
# Initialize connection.
conn = st.connection("supabase",type=SupabaseConnection)

# -----------------------------------------------------------------------------
# VARIABLE SETUP
# -----------------------------------------------------------------------------
if 'chap1' not in st.session_state:
    st.session_state.chap1 = 'https://docs.google.com/presentation/d/1lMt_ClWRpOvYL8TwWzTrHzXQY7I8VRiH/edit?usp=sharing&ouid=103874424269682400963&rtpof=true&sd=true'

if 'chap2' not in st.session_state:
    st.session_state.chap2 = 'https://docs.google.com/presentation/d/1PYgohbTkSI-ZE9vooRSKzsgo8oIzDKE-/edit?slide=id.p1#slide=id.p1'

if 'chap3' not in st.session_state:
    st.session_state.chap3 = 'https://docs.google.com/presentation/d/18KWVzFAzHWMXW5-MvPdAm5t0lNOru0we/edit?slide=id.p1#slide=id.p1'

if 'chap4' not in st.session_state:
    st.session_state.chap4 = 'https://docs.google.com/presentation/d/1o2AX6vwP9byjz_kAZ6bn9nLtOCp6Hcft/edit?slide=id.p1#slide=id.p1'

if 'chap5' not in st.session_state:
    st.session_state.chap5 = 'https://docs.google.com/presentation/d/1x7eB4FewPvM7hCEw4gljSK1VTzcsqlNU/edit?slide=id.p1#slide=id.p1'

if 'chap6' not in st.session_state:
    st.session_state.chap6 = 'https://docs.google.com/presentation/d/15fWLF3GzU8tYSTyLi6T5dDm_NpD5Cm4u/edit?slide=id.p1#slide=id.p1'

if 'chap7' not in st.session_state:
    st.session_state.chap7 = 'https://docs.google.com/presentation/d/1991Z13sQGMea5WrXH2_BFWB4V0P3Oas8/edit?slide=id.p1#slide=id.p1'

if 'chap8' not in st.session_state:
    st.session_state.chap8 = 'https://docs.google.com/presentation/d/1IzhqDLa1wpXjDWzOHHvbyFaN0i9SWoFQ/edit?slide=id.p1#slide=id.p1'

updateSlides = [
    {"SlideNum": "1", "desc": "Review recent class slides & notes."},
    {"SlideNum": "2", "desc": "Review recent class slides & notes."},
    {"SlideNum": "3", "desc": "Review recent class slides & notes."},
    {"SlideNum": "4", "desc": "Review recent class slides & notes."},
    {"SlideNum": "5", "desc": "Review recent class slides & notes."},
    {"SlideNum": "6", "desc": "Review recent class slides & notes."},
    {"SlideNum": "7", "desc": "Review recent class slides & notes."},
    {"SlideNum": "8", "desc": "Review recent class slides & notes."}
]

rows = conn.table("lectures_page").select("*").order("chapter", desc=False).execute()

# -----------------------------------------------------------------------------
# FRONT END FUNCTIONS
# -----------------------------------------------------------------------------
def updateSlide(chapter_index):
    chapter_number = chapter_index + 1
    slide_key = f"chap{chapter_number}Update"
    new_url = st.session_state.get(slide_key, "")
    if new_url:
        matching_rows = [
            row for row in rows.data
            if str(row.get("chapter")) == str(chapter_number)
        ]
        if len(matching_rows) != 1:
            st.error(f"Could not identify one Supabase record for Chapter {chapter_number}.")
            return

        conn.table("lectures_page").update({"link": new_url}).eq("id", matching_rows[0]["id"]).execute()
        st.session_state[f"chap{chapter_number}"] = new_url
        st.success(f"Chapter {chapter_number} slides updated successfully!")
    else:
        st.warning(f"Please enter a valid URL for Chapter {chapter_number} slides.")

# -----------------------------------------------------------------------------
# LECTURES PAGE
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Lectures", layout="wide")
st.title("Lectures")

def lec_update():
    st.info("🔓 Admin Mode Active.")
    with st.expander("Slides Update"):
        for i, col in enumerate(updateSlides):
            with st.container(border=True):
                col1, col2 = st.columns([1, 1])
                with col1:
                    st.text_input(label=f"Update Chapter {col['SlideNum']} Slides", key=f"chap{col['SlideNum']}Update", placeholder=f"Enter new URL for Chapter {col['SlideNum']} Slides")
                with col2:
                    st.button(f"Update Chapter {col['SlideNum']} Slides", key=f"chap{col['SlideNum']}UpdateButton", on_click=lambda i=i: updateSlide(i))

def lectures():
    if not rows.data:
        st.info("No lectures found.")

    with st.expander("Lecture Quick Views"):
        for row in rows.data:
            st.page_link(f"{row['link']}", label=f"{row['title']}")

    st.write("---")

    for row in rows.data:
        with st.expander(f"{row['title']}"):
            st.iframe(f"{row['link']}", height=600)

# -----------------------------------------------------------------------------
# SIDEBAR & AUTHENTICATION
# -----------------------------------------------------------------------------
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if "ta_authenticated" not in st.session_state:
        st.session_state["ta_authenticated"] = False

if st.session_state["authenticated"]:
    lec_update()
    lectures()
    admin_sidebar()
elif st.session_state["ta_authenticated"]:
    lectures()
    ta_sidebar()
else:
    lectures()
    user_sidebar()
account_login()
