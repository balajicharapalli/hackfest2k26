import streamlit as st
import os
from dotenv import load_dotenv
from tempfile import NamedTemporaryFile
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import time

# Load environment variables
load_dotenv()
os.environ['HF_TOKEN'] = os.getenv("HF_TOKEN")
os.environ['GROQ_API_KEY'] = os.getenv("GROQ_API_KEY")

# Initialize LLM
llm = ChatGroq(model="qwen/qwen3-32b", api_key=os.getenv("GROQ_API_KEY"))

# Define Prompts
evaluation_prompt = ChatPromptTemplate.from_template("""
Analyze this resume and provide ONLY:
1. Resume Score (out of 10)
2. Key Changes Needed (3-4 bullet points, max 1 line each)
3. Eligible Job Roles (3-4 roles, max 1 line each)

Resume:
{context}

Be concise and specific.
""")

job_search_prompt = ChatPromptTemplate.from_template("""
Based on this resume, suggest job titles and keywords to search for job portals.

Resume:
{context}

Provide ONLY 3 job titles (one per line, no numbers or extra text).
Example format:
Python Developer
Data Analyst
Full Stack Engineer
""")

technical_prompt = ChatPromptTemplate.from_template("""
Generate exactly 10 technical interview questions based on this resume.
Format: Number. Question only (no answers).

Resume:
{context}

Generate only the 10 questions. Nothing else.
""")

non_technical_prompt = ChatPromptTemplate.from_template("""
Generate exactly 10 non-technical interview questions based on this resume.
Format: Number. Question only (no answers).

Resume:
{context}

Generate only the 10 questions. Nothing else.
""")

# Function to process resume
def process_resume(uploaded_file):
    """Extract text from PDF"""
    try:
        with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_file.write(uploaded_file.read())
            temp_file_path = temp_file.name

        loader = PyPDFLoader(temp_file_path)
        docs = loader.load()

        os.remove(temp_file_path)
        
        return docs
    except Exception as e:
        st.error(f"Error processing resume: {e}")
        return None

def get_answer(prompt_template, context_text):
    """Simple LLM call with prompt template"""
    try:
        prompt = prompt_template.format(context=context_text)
        response = llm.invoke(prompt)
        return response.content
    except Exception as e:
        return f"Error: {e}"

def scrape_indeed_jobs(job_title):
    """Scrape jobs from Indeed"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        url = f"https://www.indeed.com/jobs?q={quote(job_title)}&limit=10&sort=date"
        
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        jobs = []
        job_cards = soup.find_all('div', class_='job_seen_beacon')[:5]
        
        for job in job_cards:
            try:
                title_elem = job.find('h2', class_='jobTitle')
                company_elem = job.find('span', class_='companyName')
                location_elem = job.find('div', class_='companyLocation')
                link_elem = job.find('a', class_='jcs-JobTitle')
                
                if title_elem and company_elem and link_elem:
                    job_title = title_elem.get_text(strip=True)
                    company = company_elem.get_text(strip=True)
                    location = location_elem.get_text(strip=True) if location_elem else "Remote"
                    job_url = link_elem.get('href', '')
                    if job_url and not job_url.startswith('http'):
                        job_url = f"https://www.indeed.com{job_url}"
                    
                    jobs.append({
                        'title': job_title,
                        'company': company,
                        'location': location,
                        'url': job_url,
                        'source': 'Indeed'
                    })
            except:
                continue
        
        return jobs
    except Exception as e:
        return []

def scrape_linkedin_jobs(job_title):
    """Scrape jobs from LinkedIn"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        url = f"https://www.linkedin.com/jobs/search/?keywords={quote(job_title)}"
        
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        jobs = []
        job_cards = soup.find_all('div', class_='base-card')[:5]
        
        for job in job_cards:
            try:
                title_elem = job.find('h3', class_='base-search-card__title')
                company_elem = job.find('h4', class_='base-search-card__subtitle')
                location_elem = job.find('span', class_='job-search-card__location')
                link_elem = job.find('a', class_='base-card__full-link')
                
                if title_elem and company_elem and link_elem:
                    job_title_text = title_elem.get_text(strip=True)
                    company = company_elem.get_text(strip=True)
                    location = location_elem.get_text(strip=True) if location_elem else "Remote"
                    job_url = link_elem.get('href', '')
                    
                    jobs.append({
                        'title': job_title_text,
                        'company': company,
                        'location': location,
                        'url': job_url,
                        'source': 'LinkedIn'
                    })
            except:
                continue
        
        return jobs
    except Exception as e:
        return []

def scrape_naukri_jobs(job_title):
    """Scrape jobs from Naukri"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        url = f"https://www.naukri.com/search?k={quote(job_title)}"
        
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        jobs = []
        job_cards = soup.find_all('article', class_='jobTuple')[:5]
        
        for job in job_cards:
            try:
                title_elem = job.find('a', class_='jobTitle')
                company_elem = job.find('a', class_='companyName')
                location_elem = job.find('span', class_='locWc')
                
                if title_elem and company_elem:
                    job_title_text = title_elem.get_text(strip=True)
                    company = company_elem.get_text(strip=True)
                    location = location_elem.get_text(strip=True) if location_elem else "India"
                    job_url = title_elem.get('href', '')
                    if job_url and not job_url.startswith('http'):
                        job_url = f"https://www.naukri.com{job_url}"
                    
                    jobs.append({
                        'title': job_title_text,
                        'company': company,
                        'location': location,
                        'url': job_url,
                        'source': 'Naukri'
                    })
            except:
                continue
        
        return jobs
    except Exception as e:
        return []

def search_jobs(job_titles):
    """Search for jobs across multiple platforms"""
    all_jobs = []
    titles_list = [t.strip() for t in job_titles.strip().split('\n') if t.strip()]
    
    for title in titles_list[:3]:
        # Try Indeed
        indeed_jobs = scrape_indeed_jobs(title)
        all_jobs.extend(indeed_jobs[:2])
        time.sleep(0.5)
        
        # Try LinkedIn
        linkedin_jobs = scrape_linkedin_jobs(title)
        all_jobs.extend(linkedin_jobs[:2])
        time.sleep(0.5)
        
        # Try Naukri
        naukri_jobs = scrape_naukri_jobs(title)
        all_jobs.extend(naukri_jobs[:2])
        time.sleep(0.5)
    
    # Remove duplicates based on title + company
    seen = set()
    unique_jobs = []
    for job in all_jobs:
        key = (job['title'].lower(), job['company'].lower())
        if key not in seen:
            seen.add(key)
            unique_jobs.append(job)
    
    return unique_jobs[:15]  # Return top 15 unique jobs

# Streamlit UI
st.set_page_config(page_title="Resume Toolkit", layout="centered")
st.title("📄 Resume Evaluation Toolkit")

# Sidebar
st.sidebar.header("📋 Upload Resume")
uploaded_file = st.sidebar.file_uploader("Upload your resume (PDF only)", type=["pdf"])

if uploaded_file:
    st.sidebar.success("✅ Resume uploaded!")
    
    option = st.sidebar.radio(
        "Choose an Option:",
        ["Resume Evaluation", "Job Search", "Interview Preparation"]
    )

    try:
        with st.spinner("Processing..."):
            docs = process_resume(uploaded_file)
            
            if docs is None:
                st.error("Failed to process resume.")
            else:
                resume_text = "\n".join([doc.page_content for doc in docs])

                # ==================== RESUME EVALUATION ====================
                if option == "Resume Evaluation":
                    st.header("📊 Resume Evaluation")
                    
                    evaluation_response = get_answer(evaluation_prompt, resume_text)
                    st.markdown(evaluation_response)

                # ==================== JOB SEARCH ====================
                elif option == "Job Search":
                    st.header("🔍 Recently Posted Jobs")
                    
                    with st.spinner("Analyzing resume and finding jobs..."):
                        job_titles = get_answer(job_search_prompt, resume_text)
                    
                    with st.spinner("Scraping job postings from Indeed, LinkedIn, Naukri..."):
                        jobs = search_jobs(job_titles)
                    
                    if jobs:
                        st.subheader(f"🎯 Found {len(jobs)} Job Opportunities")
                        
                        for i, job in enumerate(jobs, 1):
                            with st.expander(f"{i}. {job['title']} - {job['company']}"):
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.write(f"**Company:** {job['company']}")
                                    st.write(f"**Location:** {job['location']}")
                                with col2:
                                    st.write(f"**Source:** {job['source']}")
                                    st.markdown(f"[Apply Now]({job['url']})")
                    else:
                        st.info("No jobs found. Try uploading a resume with clearer job titles.")

                # ==================== INTERVIEW PREPARATION ====================
                elif option == "Interview Preparation":
                    st.header("🎤 Interview Questions")
                    
                    interview_type = st.radio(
                        "Select Interview Type:",
                        ["Technical", "Non-Technical"],
                        horizontal=True
                    )

                    if interview_type == "Technical":
                        if st.button("📝 Load Technical Questions", key="tech", use_container_width=True):
                            with st.spinner("Generating questions..."):
                                st.session_state.tech_questions = get_answer(technical_prompt, resume_text)
                        
                        if 'tech_questions' in st.session_state:
                            questions = st.session_state.tech_questions.split('\n')
                            questions = [q.strip() for q in questions if q.strip()]
                            
                            st.subheader("💻 Technical Interview Questions")
                            
                            for i, question in enumerate(questions[:10], 1):
                                if question and question[0].isdigit():
                                    with st.expander(f"{question[:70]}..."):
                                        st.write(question)

                    else:  # Non-Technical
                        if st.button("📝 Load Non-Technical Questions", key="non_tech", use_container_width=True):
                            with st.spinner("Generating questions..."):
                                st.session_state.non_tech_questions = get_answer(non_technical_prompt, resume_text)
                        
                        if 'non_tech_questions' in st.session_state:
                            questions = st.session_state.non_tech_questions.split('\n')
                            questions = [q.strip() for q in questions if q.strip()]
                            
                            st.subheader("👥 Non-Technical Interview Questions")
                            
                            for i, question in enumerate(questions[:10], 1):
                                if question and question[0].isdigit():
                                    with st.expander(f"{question[:70]}..."):
                                        st.write(question)

    except Exception as e:
        st.error(f"❌ Error: {str(e)}")

else:
    st.info("📁 Upload a resume to get started")