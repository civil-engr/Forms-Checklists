import streamlit as st
import json
import os
import pandas as pd

# Make the text larger on radio buttons
st.markdown("""
    <style>
    /* Targets the main label above the radio buttons */
    div[data-testid="stRadio"] label p {
        font-size: 14px !important;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

# Remove Streamlit's default "Deploy button"
st.markdown("""
    <style>
    .stAppDeployButton {
        display:none;
    }
    </style>
    """, unsafe_allow_html=True)

# ---------- Insurance against closing the tab, sudden software restart etc.

# Initially i was using JSON to do this, but since I've simplified the output, 
# It might be possible to integrate the othe csv and md write-outs here.
DB_FILE = "persistent_state.json"

def load_persistence():
    """Load data from local file into session_state on startup."""
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            data = json.load(f)
            for key, value in data.items():
                st.session_state[key] = value

def save_persistence():
    """Save current session_state to local file."""
    # We filter for only the keys we want to save (form fields)
    to_save = {k: v for k, v in st.session_state.items() if k not in ["ignore_list"]}
    with open(DB_FILE, "w") as f:
        json.dump(to_save, f, ensure_ascii=True)

# Run the loader once at the very start
if "initialized" not in st.session_state:
    load_persistence()
    st.session_state.initialized = True

# --- 3. THE UI ---
st.title("FD / Civil Plans Full Checklist")

# Sidebar Status
with st.sidebar:
    if st.button("Clear Progress / Start Fresh"):
        if os.path.exists(DB_FILE):
            os.remove(DB_FILE)
        st.session_state.clear()
        st.rerun()
    
    if os.path.exists(DB_FILE):
        st.caption(f"✅ Progress auto-saved to {DB_FILE}")

    st.title("File Management")
    
    # Uploading section
    uploaded_file = st.file_uploader("Open existing Markdown", type="md")
    
    st.divider()
    
    # # Saving section
    # st.subheader("Save Options")
    # # Let the user define the name (defaulting to 'report.md')
    # file_name_input = st.text_input("Export Filename", value="infrastructure_report.md")
    
    # # Ensure it ends with .md
    # if not file_name_input.endswith(".md"):
    #     file_name_input += ".md"

# --- Load the dataframe into memory

if 'survey_df' not in st.session_state:
    # Load your file once and store it in session state
    st.session_state.df = pd.read_csv("Criteria.txt",sep="|")
    st.session_state.df = st.session_state.df.set_axis(["ParagraphNum", "Criterion"], axis=1)
    st.session_state.df["Follow-Up"] = "1248"
    st.session_state.df["Comment"] = ""

# Options for review: Items can be good as-is, you can apply a comment as you go, or you need consult internally or with applicant
status_options= ["N/A", "Good", "Comment Added", "Do Quant Check", "Ask within CoA", "Ask Applicant"]


######  -------- ACTUAL FORM STARTS BELOW ----------- ##########

# --- General Info ---
with st.expander("Project Overview", expanded=True):
    proj_name = st.text_input("Project Name")
    rsn = st.text_input("RSN")
    refs = st.text_area("Related EDNs and RSNs")
    summary = st.text_area("Project Summary")
    md_status = st.text_input("Date of MD signature")
    pd_status = st.text_input("Date of PD signature")
    conditional_comments = st.text_area("List all conditional comments")

# Style note: variables starting with an 'f_' are handled after the questionnaire by getting flagged for comment 

for index, row in st.session_state.df.iterrows():
    st.markdown(f"##### {row['ParagraphNum']}")
    response = st.radio(
        label = f'{row["Criterion"]}', 
        options=status_options,
        index=0,
        key = row["ParagraphNum"],
        horizontal=True
    )
    comment = st.text_input("Comment", key=index)
    st.session_state.df.loc[index, "Follow-Up"] = response
    st.session_state.df.loc[index, "Comment"] = comment
    # st.session_state.df.loc[index, ""]

# TODO: break up giant list with SDDTC section identifiers and "with st.expander(...):" components to manage visual clutter

if st.button("Submit"):
    st.write("Finalize Review:", st.session_state.df)

# --- GENERATION LOGIC ---
# For general use: dump output to csv for tracking in Excel
if st.button("Generate Excel File"):
    # df_issues = st.session_state.df[st.session_state.df["Follow-Up"] != "Good"]
    csv_issues = st.session_state.df.to_csv(index=False, encoding='ascii')

    # TODO: Allow Excel download via openpyxl and put each type of follow-up on a separate sheet
    st.download_button(
        label="Download CSV",
        data=csv_issues,
        file_name=f'{proj_name}_{rsn}_checklist.csv',
        mime='text/csv',
        icon=':material/download:'
    )


# # In development: Markdown outpout for use with Obsidian (scw personal)
if st.button("Generate Markdown Draft", use_container_width=True):
    
    # Build the string manually for total control over styling
    md_output = f'''# FD Review: {proj_name}
**RSN:** {rsn}

**Related EDNs/RSNs:** {refs}

**Project Summary:** {summary}

**Date PD Signed:** {pd_status}

### Review Notes
- (add notes here)

'''
    # for index, row in st.session_state.df.iterrows():
    #     if row['Follow-Up'] != "Good":
    #         md_output += f"#### {row['ParagraphNum']} - {row['Criterion']} \n{row['Follow-Up']}\n" 

    st.divider()
    # st.subheader("Preview")
    # st.markdown(md_output)
    
    st.download_button("Download .md File", data=md_output, file_name=f"{proj_name}_{rsn}_Notes.md")