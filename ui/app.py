import streamlit as st
import requests
from datetime import datetime
import pandas as pd

# Backend API URL
API_URL = "http://localhost:8000"

st.set_page_config(page_title="FrontDesk Supervisor Dashboard", layout="wide")

# ==================== Sidebar Navigation ====================
st.sidebar.title("📋 Supervisor Dashboard")
page = st.sidebar.radio("Navigate", ["Pending Requests", "History", "Learned Answers"])

# ==================== Page 1: Pending Requests ====================
if page == "Pending Requests":
    st.title("⏳ Pending Help Requests")
    st.markdown("Review and respond to pending customer questions")
    
    # Fetch pending requests
    try:
        response = requests.get(f"{API_URL}/requests/pending")
        data = response.json()
        pending_requests = data.get("pending_requests", [])
        
        if not pending_requests:
            st.info("✅ No pending requests at the moment!")
        else:
            st.success(f"📊 Found {len(pending_requests)} pending request(s)")
            
            for idx, req in enumerate(pending_requests):
                with st.expander(f"🆔 Request: {req['id'][:8]}... | Customer: {req.get('customerId', 'N/A')}"):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.markdown(f"**❓ Question:**")
                        st.info(req.get('question_text', 'N/A'))
                        st.caption(f"⏰ Created: {req.get('created_at', 'N/A')}")
                    
                    with col2:
                        st.markdown("**👤 Customer Info:**")
                        st.text(f"ID: {req.get('customerId', 'N/A')}")
                    
                    st.markdown("---")
                    st.markdown("**✍️ Supervisor Response:**")
                    
                    answer = st.text_area(
                        "Your Answer",
                        key=f"answer_{req['id']}",
                        placeholder="Type your answer here..."
                    )
                    
                    col3, col4, col5 = st.columns([1, 1, 2])
                    
                    with col3:
                        link_to_kb = st.checkbox("Add to Knowledge Base", key=f"kb_{req['id']}")
                    
                    with col4:
                        if st.button("✅ Submit Answer", key=f"submit_{req['id']}"):
                            if answer.strip():
                                resolve_response = requests.post(
                                    f"{API_URL}/requests/{req['id']}/resolve",
                                    json={
                                        "answer_text": answer,
                                        "link_to_kb": link_to_kb,
                                        "unresolved": False
                                    }
                                )
                                if resolve_response.status_code == 200:
                                    st.success("✅ Response submitted successfully!")
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to submit response")
                            else:
                                st.warning("⚠️ Please enter an answer")
                    
                    with col5:
                        unresolved_reason = st.text_input(
                            "Reason (if marking unresolved)",
                            key=f"reason_{req['id']}",
                            placeholder="e.g., Need more info..."
                        )
                        if st.button("❌ Mark Unresolved", key=f"unresolved_{req['id']}"):
                            if unresolved_reason.strip():
                                resolve_response = requests.post(
                                    f"{API_URL}/requests/{req['id']}/resolve",
                                    json={
                                        "answer_text": "",
                                        "link_to_kb": False,
                                        "unresolved": True,
                                        "unresolved_reason": unresolved_reason
                                    }
                                )
                                if resolve_response.status_code == 200:
                                    st.success("✅ Marked as unresolved")
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to mark unresolved")
                            else:
                                st.warning("⚠️ Please provide a reason")
    
    except Exception as e:
        st.error(f"❌ Error fetching pending requests: {str(e)}")

# ==================== Page 2: History ====================
elif page == "History":
    st.title("📜 Request History")
    st.markdown("View resolved and unresolved requests")
    
    # Filter
    status_filter = st.selectbox("Filter by status", ["All", "resolved", "unresolved"])
    
    try:
        if status_filter == "All":
            response = requests.get(f"{API_URL}/requests/history")
        else:
            response = requests.get(f"{API_URL}/requests/history?status={status_filter}")
        
        data = response.json()
        history = data.get("history", [])
        
        if not history:
            st.info("No history records found")
        else:
            st.success(f"📊 Found {len(history)} record(s)")
            
            # Convert to DataFrame
            df_data = []
            for req in history:
                df_data.append({
                    "Request ID": req['id'][:12] + "...",
                    "Customer": req.get('customerId', 'N/A'),
                    "Question": req.get('question_text', 'N/A')[:50] + "...",
                    "Status": req.get('status', 'N/A'),
                    "Answer": req.get('answer_text', 'N/A')[:50] + "..." if req.get('answer_text') else "N/A",
                    "Resolved At": str(req.get('resolved_at', 'N/A'))[:19] if req.get('resolved_at') else "N/A"
                })
            
            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True)
    
    except Exception as e:
        st.error(f"❌ Error fetching history: {str(e)}")

# ==================== Page 3: Learned Answers ====================
elif page == "Learned Answers":
    st.title("📚 Knowledge Base")
    st.markdown("View and manage learned answers")
    
    # Add new entry section
    with st.expander("➕ Add New Knowledge Base Entry"):
        new_question = st.text_input("Question Pattern", placeholder="e.g., Do you offer spa services?")
        new_answer = st.text_area("Answer", placeholder="Yes, we offer various spa services...")
        
        if st.button("Add Entry"):
            if new_question.strip() and new_answer.strip():
                add_response = requests.post(
                    f"{API_URL}/knowledge_base/add",
                    json={
                        "question_pattern": new_question,
                        "answer_text": new_answer
                    }
                )
                if add_response.status_code == 200:
                    st.success("✅ Entry added successfully!")
                    st.rerun()
                else:
                    st.error("❌ Failed to add entry")
            else:
                st.warning("⚠️ Please fill in both fields")
    
    st.markdown("---")
    
    # Display KB entries
    try:
        response = requests.get(f"{API_URL}/knowledge_base")
        data = response.json()
        kb_entries = data.get("knowledge_base", [])
        
        if not kb_entries:
            st.info("No knowledge base entries yet")
        else:
            st.success(f"📊 {len(kb_entries)} entry/entries in knowledge base")
            
            # Search
            search_term = st.text_input("🔍 Search", placeholder="Search questions...")
            
            for entry in kb_entries:
                if search_term.lower() in entry.get('question_pattern', '').lower() or not search_term:
                    with st.expander(f"❓ {entry.get('question_pattern', 'N/A')[:60]}..."):
                        st.markdown(f"**Question:** {entry.get('question_pattern', 'N/A')}")
                        st.markdown(f"**Answer:** {entry.get('answer_text', 'N/A')}")
                        st.caption(f"Source: {entry.get('source', 'N/A')} | Created: {entry.get('created_at', 'N/A')}")
                        
                        if st.button(f"🗑️ Delete", key=f"delete_{entry['id']}"):
                            delete_response = requests.delete(f"{API_URL}/knowledge_base/{entry['id']}")
                            if delete_response.status_code == 200:
                                st.success("✅ Entry deleted")
                                st.rerun()
                            else:
                                st.error("❌ Failed to delete entry")
    
    except Exception as e:
        st.error(f"❌ Error fetching knowledge base: {str(e)}")

# Footer
st.sidebar.markdown("---")
st.sidebar.caption("FrontDesk HIL Demo v1.0")
