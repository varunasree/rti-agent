import streamlit as st
import requests
import io
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from database import get_all_cases, get_dashboard_stats, get_case_by_id
from datetime import date

st.set_page_config(
    page_title="RTI Justice Agent",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Hide default streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Main background */
    .stApp {
        background-color: #f0f4f8;
    }
    
    /* Hero banner */
    .hero {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        padding: 40px 30px;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 30px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    }
    .hero h1 {
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 8px;
        letter-spacing: -1px;
    }
    .hero p {
        font-size: 1.1rem;
        opacity: 0.85;
        margin: 0;
    }
    .hero .tagline {
        font-size: 0.9rem;
        opacity: 0.6;
        margin-top: 8px;
    }
    
    /* Info cards */
    .info-card {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        margin-bottom: 15px;
        border-left: 4px solid #2196F3;
    }
    
    /* Result cards */
    .result-card {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        margin-bottom: 15px;
    }
    
    .dept-badge {
        display: inline-block;
        background: #e3f2fd;
        color: #1565c0;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 10px;
    }
    
    .deadline-badge {
        display: inline-block;
        background: #fff3e0;
        color: #e65100;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    
    /* RTI letter styling */
    .rti-letter-box {
        background: #fafafa;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 25px 30px;
        font-family: 'Georgia', serif;
        font-size: 0.92rem;
        line-height: 1.8;
        white-space: pre-wrap;
        color: #1a1a1a;
    }
    
    /* Step indicators */
    .step-item {
        display: flex;
        align-items: center;
        padding: 8px 0;
        font-size: 0.9rem;
        color: #424242;
    }
    
    /* Metric cards */
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
    }
    .metric-num {
        font-size: 2.5rem;
        font-weight: 800;
        color: #1565c0;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #757575;
        margin-top: 4px;
    }
    
    /* Status badges */
    .status-pending { color: #e65100; font-weight: 600; }
    .status-resolved { color: #2e7d32; font-weight: 600; }
    .status-appeal { color: #6a1b9a; font-weight: 600; }
    
    /* Sidebar */
    .css-1d391kg {
        background: #1a2332;
    }
</style>
""", unsafe_allow_html=True)

API_URL = "http://localhost:8000"

# Sidebar navigation
with st.sidebar:
    st.markdown("### ⚖️ RTI Justice Agent")
    st.markdown("---")
    page = st.radio(
        "Navigate",
        ["🏠 Submit Problem", "📊 Dashboard", "🔍 Track My Case"],
        label_visibility="collapsed"
    )
    st.markdown("---")
    st.markdown("##### About")
    st.markdown("RTI Justice Agent helps every Indian citizen file a Right to Information application in 60 seconds using AI agents.")
    st.markdown("---")
    st.markdown("##### Legal Note")
    st.markdown("*This tool generates RTI applications for informational purposes. Always verify PIO details before filing.*")

# ─────────────────────────────────────────
# PAGE 1 — SUBMIT PROBLEM
# ─────────────────────────────────────────
if page == "🏠 Submit Problem":
    
    st.markdown("""
    <div class="hero">
        <h1>⚖️ RTI Justice Agent</h1>
        <p>India's first autonomous multi-agent RTI application system</p>
        <p class="tagline">Powered by 5 AI Agents • Free for every citizen • Legally accurate</p>
    </div>
    """, unsafe_allow_html=True)
    
    col_main, col_side = st.columns([2, 1])
    
    with col_main:
        st.markdown("#### Step 1 — Describe Your Problem")
        problem_text = st.text_area(
            "What is your government-related problem?",
            placeholder="Example: My road in Velachery, Chennai has been broken for 6 months. I have complained to the Greater Chennai Corporation 3 times. No action has been taken and residents are facing difficulty.",
            height=130,
            label_visibility="collapsed"
        )
        
        st.markdown("#### Step 2 — Your Details *(for auto-filling the RTI letter)*")
        
        c1, c2 = st.columns(2)
        with c1:
            citizen_name = st.text_input("Full Name", placeholder="Ravi Kumar")
            address_line1 = st.text_input("Address Line 1", placeholder="123, Anna Nagar")
            pincode = st.text_input("PIN Code", placeholder="600040")
        with c2:
            phone_number = st.text_input("Phone Number", placeholder="+91 9876543210")
            address_line2 = st.text_input("Address Line 2", placeholder="Chennai, Tamil Nadu")
            email = st.text_input("Email (optional)", placeholder="ravi@email.com")
        
        city = st.selectbox(
            "City",
            ["Chennai", "Coimbatore", "Madurai", "Salem", "Trichy",
             "Delhi", "Mumbai", "Bangalore", "Hyderabad", "Kolkata", "Other"]
        )
    
    with col_side:
        st.markdown("#### How It Works")
        st.markdown("""
        <div class="info-card">
            <div class="step-item">🔍 <b>&nbsp;Agent 1</b>&nbsp;— Identifies responsible department</div>
            <div class="step-item">📍 <b>&nbsp;Agent 2</b>&nbsp;— Finds the correct officer (PIO)</div>
            <div class="step-item">✍️ <b>&nbsp;Agent 3</b>&nbsp;— Drafts legally correct RTI letter</div>
            <div class="step-item">💾 <b>&nbsp;Agent 4</b>&nbsp;— Saves case with 30-day tracker</div>
            <div class="step-item">⏰ <b>&nbsp;Agent 5</b>&nbsp;— Auto-generates appeal if no reply</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("#### Your Rights")
        st.markdown("""
        <div class="info-card">
            <p>Under <b>RTI Act 2005</b>, every Indian citizen can demand information from any government office.</p>
            <p>🕐 Government <b>must reply within 30 days</b></p>
            <p>💰 Filing fee is just <b>₹10</b></p>
            <p>⚖️ PIO can be <b>fined ₹25,000</b> for non-compliance</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    if st.button("🚀 Generate My RTI Application", type="primary", use_container_width=True):
        if not problem_text:
            st.error("Please describe your problem before generating!")
        elif not citizen_name:
            st.error("Please enter your name so it can be filled in the RTI letter!")
        else:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.info("🔍 Classifier Agent — Identifying responsible government department...")
            progress_bar.progress(20)
            
            try:
                # Build enriched problem with address details
                full_problem = f"{problem_text}\n\nApplicant: {citizen_name}, {address_line1}, {address_line2}, PIN: {pincode}, Phone: {phone_number}"
                
                status_text.info("📍 PIO Finder Agent — Searching for the correct government officer...")
                progress_bar.progress(40)
                
                response = requests.post(
                    f"{API_URL}/generate-rti",
                    json={
                        "problem": problem_text,
                        "citizen_name": citizen_name or "Citizen",
                        "phone_number": phone_number or "",
                        "city": city,
                        "address": f"{address_line1}, {address_line2}, PIN: {pincode}",
                        "email": email or ""
                    },
                    timeout=120
                )
                
                status_text.info("✍️ Drafting Agent — Writing your legally correct RTI letter...")
                progress_bar.progress(70)
                
                if response.status_code == 200:
                    result = response.json()
                    progress_bar.progress(90)
                    
                    # Replace placeholders in RTI letter with actual details
                    rti_letter = result["rti_letter"]
                    if citizen_name:
                        rti_letter = rti_letter.replace("[Your Name]", citizen_name)
                        rti_letter = rti_letter.replace("[Applicant Name]", citizen_name)
                    if address_line1:
                        full_address = f"{address_line1}, {address_line2}, PIN: {pincode}"
                        rti_letter = rti_letter.replace("[Your Address]", full_address)
                        rti_letter = rti_letter.replace("[Address]", full_address)
                    if phone_number:
                        rti_letter = rti_letter.replace("[Phone Number]", phone_number)
                        rti_letter = rti_letter.replace("[Your Phone]", phone_number)
                    if email:
                        rti_letter = rti_letter.replace("[Email ID]", email)
                        rti_letter = rti_letter.replace("[Your Email]", email)
                    if pincode:
                        rti_letter = rti_letter.replace("[PIN]", pincode)
                        rti_letter = rti_letter.replace("[Pin Code]", pincode)
                    if city:
                        rti_letter = rti_letter.replace("[City, State, PIN]", f"{city} - {pincode}")
                    
                    progress_bar.progress(100)
                    status_text.success("✅ RTI Application Ready!")
                    
                    # Results
                    st.markdown("---")
                    st.markdown("## Your RTI Application")
                    
                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric("Case ID", f"#{result['case_id']}")
                    r2.metric("Department", result['department'][:20] + "..." if len(result['department']) > 20 else result['department'])
                    r3.metric("Deadline", result['deadline_date'])
                    r4.metric("Status", "Filed ✅")
                    
                    st.markdown("---")
                    
                    col_pio, col_letter = st.columns([1, 2])
                    
                    with col_pio:
                        st.markdown("#### 📍 Send Your Letter To")
                        st.markdown(f"""
                        <div class="result-card">
                            <span class="dept-badge">{result['department']}</span><br><br>
                            {result['pio_details'].replace(chr(10), '<br>')}
                            <br><br>
                            <span class="deadline-badge">📅 Reply deadline: {result['deadline_date']}</span>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        st.markdown("#### ℹ️ What to Do Next")
                        st.markdown("""
                        1. **Print** this letter
                        2. **Attach** ₹10 Postal Order (for Central Govt) 
                        3. **Send** by Registered Post to PIO address
                        4. **Keep** the receipt safely
                        5. **Wait** 30 days for reply
                        6. We will **auto-remind** you if no reply comes
                        """)
                    
                    with col_letter:
                        st.markdown("#### ✍️ Your RTI Letter")
                        st.markdown(f'<div class="rti-letter-box">{rti_letter}</div>', unsafe_allow_html=True)
                        
                        # Generate PDF
                        buffer = io.BytesIO()
                        doc = SimpleDocTemplate(
                            buffer, 
                            pagesize=A4,
                            rightMargin=inch,
                            leftMargin=inch,
                            topMargin=inch,
                            bottomMargin=inch
                        )
                        styles = getSampleStyleSheet()
                        
                        # Custom styles
                        normal_style = ParagraphStyle(
                            'CustomNormal',
                            parent=styles['Normal'],
                            fontName='Times-Roman',
                            fontSize=11,
                            leading=18,
                            spaceAfter=6
                        )
                        
                        story = []
                        for line in rti_letter.split('\n'):
                            if line.strip():
                                story.append(Paragraph(line, normal_style))
                            else:
                                story.append(Spacer(1, 10))
                        
                        doc.build(story)
                        buffer.seek(0)
                        
                        st.download_button(
                            label="📥 Download as PDF — Ready to Print",
                            data=buffer,
                            file_name=f"RTI_Application_Case_{result['case_id']}.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )
                        
                        st.info(f"💾 Case #{result['case_id']} saved. The Follow Up Agent will automatically track your 30-day deadline and generate a First Appeal if the government does not reply by {result['deadline_date']}.")
                
                else:
                    status_text.error(f"Error generating RTI: {response.text}")
                    
            except requests.exceptions.ConnectionError:
                status_text.error("Cannot connect to backend server!")
                st.info("Open a new terminal and run: uvicorn main:app --reload --port 8000")
            except Exception as e:
                status_text.error(f"Something went wrong: {str(e)}")

# ─────────────────────────────────────────
# PAGE 2 — DASHBOARD
# ─────────────────────────────────────────
elif page == "📊 Dashboard":
    st.markdown("## 📊 RTI Cases Dashboard")
    st.markdown("This dashboard shows all RTI applications filed through this system and their current status.")
    
    try:
        total, pending, resolved, appeals = get_dashboard_stats()
        
        st.markdown("### Overview")
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-num">{total}</div>
                <div class="metric-label">Total Cases Filed</div>
            </div>
            """, unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-num" style="color:#e65100">{pending}</div>
                <div class="metric-label">Awaiting Government Reply</div>
            </div>
            """, unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-num" style="color:#2e7d32">{resolved}</div>
                <div class="metric-label">Resolved Cases</div>
            </div>
            """, unsafe_allow_html=True)
        with c4:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-num" style="color:#6a1b9a">{appeals}</div>
                <div class="metric-label">Appeals Filed</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("### All RTI Cases")
        st.markdown("Every case filed through this system is tracked here automatically.")
        
        cases = get_all_cases()
        
        if cases:
            import pandas as pd
            df = pd.DataFrame(cases, columns=[
                'ID', 'Created At', 'Phone', 'Name', 'Problem',
                'Department', 'Level', 'City', 'PIO Details',
                'RTI Letter', 'Filing Date', 'Deadline Date',
                'Status', 'Appeal Letter', 'Appeal Filed Date'
            ])
            
            # Calculate days remaining
            def days_remaining(deadline):
                try:
                    d = date.fromisoformat(str(deadline))
                    diff = (d - date.today()).days
                    if diff > 0:
                        return f"⏰ {diff} days left"
                    elif diff == 0:
                        return "🚨 Due TODAY"
                    else:
                        return f"❌ Overdue by {abs(diff)} days"
                except:
                    return "Unknown"
            
            df['Days Remaining'] = df['Deadline Date'].apply(days_remaining)
            
            display_df = df[['ID', 'Name', 'Department', 'City', 'Filing Date', 'Deadline Date', 'Days Remaining', 'Status']]
            display_df.columns = ['Case ID', 'Citizen Name', 'Department', 'City', 'Filed On', 'Deadline', 'Time Left', 'Status']
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            # Department breakdown
            if len(cases) > 1:
                st.markdown("---")
                st.markdown("### Cases by Department")
                dept_counts = df['Department'].value_counts()
                st.bar_chart(dept_counts)
        else:
            st.info("No cases filed yet. Go to Submit Problem to file your first RTI!")
            
    except Exception as e:
        st.error(f"Database connection error: {str(e)}")
        st.info("Make sure PostgreSQL is running and DATABASE_URL is correct in .env file")

# ─────────────────────────────────────────
# PAGE 3 — TRACK MY CASE
# ─────────────────────────────────────────
elif page == "🔍 Track My Case":
    st.markdown("## 🔍 Track Your RTI Case")
    st.markdown("Enter your Case ID to see the current status, deadline, and any appeal letters generated.")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        case_id_input = st.number_input("Enter Case ID", min_value=1, step=1, value=1)
        track_btn = st.button("🔍 Track This Case", type="primary", use_container_width=True)
    
    if track_btn:
        try:
            case = get_case_by_id(int(case_id_input))
            
            if case:
                st.markdown("---")
                st.success(f"✅ Case #{case[0]} Found!")
                
                # Status and deadline
                col_a, col_b, col_c, col_d = st.columns(4)
                col_a.metric("Case ID", f"#{case[0]}")
                col_b.metric("Department", case[5][:15] + "..." if case[5] and len(case[5]) > 15 else case[5])
                col_c.metric("Filed On", case[11])
                
                # Days remaining calculation
                try:
                    deadline_str = str(case[12])
                    deadline = date.fromisoformat(deadline_str)
                    days_left = (deadline - date.today()).days
                    col_d.metric("Days Left", days_left)
                    
                    if days_left > 5:
                        st.success(f"✅ {days_left} days remaining for government to reply. Deadline: {case[12]}")
                    elif days_left > 0:
                        st.warning(f"⚠️ Only {days_left} days left! Government must reply by {case[12]}. Prepare your First Appeal.")
                    elif days_left == 0:
                        st.error(f"🚨 Deadline is TODAY ({case[12]})! File your First Appeal immediately.")
                    else:
                        st.error(f"❌ Deadline passed {abs(days_left)} days ago. First Appeal should be filed.")
                except Exception as date_err:
                    col_d.metric("Deadline", str(case[12]))
                
                st.markdown("---")
                
                # Case details
                col_info, col_status = st.columns(2)
                
                with col_info:
                    st.markdown("#### Case Details")
                    st.markdown(f"""
                    | Field | Details |
                    |-------|---------|
                    | **Citizen Name** | {case[3] or 'Not provided'} |
                    | **Phone** | {case[2] or 'Not provided'} |
                    | **Department** | {case[5] or 'Unknown'} |
                    | **Level** | {case[6] or 'Unknown'} |
                    | **City** | {case[7] or 'Unknown'} |
                    | **Filing Date** | {case[11]} |
                    | **Deadline** | {case[12]} |
                    | **Status** | {case[13] or 'awaiting_reply'} |
                    """)
                
                with col_status:
                    st.markdown("#### What To Do Next")
                    status = case[13] or 'awaiting_reply'
                    
                    if status == 'awaiting_reply':
                        st.info("""
                        **Your RTI is filed and waiting for reply.**
                        
                        1. Wait for government to reply within 30 days
                        2. If you receive a reply — come back and update status
                        3. If no reply comes — our agent will auto-generate your First Appeal
                        """)
                    elif status == 'appeal_filed':
                        st.warning("""
                        **First Appeal has been filed.**
                        
                        1. Send the First Appeal letter to the First Appellate Authority
                        2. Wait 30 more days for response
                        3. If still no reply — Second Appeal to Information Commission
                        """)
                    elif status == 'resolved':
                        st.success("**Your case is resolved! RTI worked! 🎉**")
                
                st.markdown("---")
                st.markdown("#### Your RTI Letter")
                if case[9]:
                    st.markdown(f'<div class="rti-letter-box">{case[9]}</div>', unsafe_allow_html=True)
                
                if case[13] == 'appeal_filed' and case[14]:
                    st.markdown("---")
                    st.markdown("#### First Appeal Letter (Auto-generated by Follow Up Agent)")
                    st.markdown(f'<div class="rti-letter-box">{case[14]}</div>', unsafe_allow_html=True)
                
                # Update status buttons
                st.markdown("---")
                st.markdown("#### Update Case Status")
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("✅ Mark as Resolved (Got satisfactory reply)", use_container_width=True):
                        from database import update_case_status
                        update_case_status(int(case_id_input), 'resolved')
                        st.success("Case marked as resolved! RTI worked!")
                        st.rerun()
                with col_btn2:
                    if st.button("📝 Got reply but not satisfied", use_container_width=True):
                        from database import update_case_status
                        update_case_status(int(case_id_input), 'appeal_needed')
                        st.warning("Status updated. Prepare your First Appeal using the auto-generated letter above.")
                        st.rerun()
                    
            else:
                st.error(f"Case #{case_id_input} not found. Please check your Case ID.")
                st.info("Your Case ID was shown when you generated your RTI application.")
                
        except Exception as e:
            st.error(f"Error tracking case: {str(e)}")