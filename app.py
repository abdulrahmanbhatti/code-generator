import streamlit as st
import requests
import json
import base64
import time
from io import BytesIO
import re

# Page configuration
st.set_page_config(
    page_title="ReqForge - AI Requirements-to-Code Generator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f8f7f4 0%, #f2f0eb 100%);
    }
    .main-header {
        text-align: center;
        padding: 2rem;
        background: linear-gradient(135deg, #d4522a 0%, #e8874e 100%);
        border-radius: 20px;
        margin-bottom: 2rem;
        color: white;
    }
    .feature-card {
        background: white;
        padding: 1rem;
        border-radius: 12px;
        border-left: 4px solid #d4522a;
        margin: 1rem 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    .diagram-container {
        background: white;
        padding: 1rem;
        border-radius: 12px;
        margin: 1rem 0;
        border: 1px solid #e2ddd5;
    }
    .success-badge {
        background: #2a7d4f;
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        display: inline-block;
        font-size: 0.8rem;
    }
    .tab-content {
        padding: 1rem;
        background: white;
        border-radius: 12px;
        margin-top: 0.5rem;
    }
    .stButton > button {
        background: #d4522a;
        color: white;
        border: none;
        padding: 0.5rem 2rem;
        font-weight: bold;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        background: #bf4820;
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(212,82,42,0.3);
    }
    .code-block {
        background: #1a1814;
        padding: 1rem;
        border-radius: 8px;
        color: #e2ddd5;
        font-family: 'Courier New', monospace;
        font-size: 0.85rem;
        overflow-x: auto;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'generated_data' not in st.session_state:
    st.session_state.generated_data = {}
if 'api_key' not in st.session_state:
    st.session_state.api_key = ""
if 'generated' not in st.session_state:
    st.session_state.generated = False

# Header
st.markdown("""
<div class="main-header">
    <h1>⚡ ReqForge</h1>
    <p style="font-size: 1.2rem;">AI-Powered Requirements-to-Code Generator</p>
    <p style="font-size: 0.9rem; opacity: 0.9;">Powered by Groq Llama 3.3</p>
</div>
""", unsafe_allow_html=True)

# Sidebar for API Key and Configuration
with st.sidebar:
    st.markdown("### 🔐 Configuration")
    api_key_input = st.text_input("Groq API Key", type="password", 
                                   placeholder="gsk_...",
                                   value=st.session_state.api_key)
    if api_key_input:
        st.session_state.api_key = api_key_input
    
    st.markdown("---")
    st.markdown("### 📝 Generation Settings")
    programming_lang = st.selectbox(
        "Programming Language",
        ["Python", "JavaScript", "TypeScript", "Java", "C#", "Go"]
    )
    project_type = st.selectbox(
        "Project Type",
        ["Web Application", "REST API", "Microservices", "CLI Tool", "Mobile Backend"]
    )
    
    st.markdown("---")
    st.markdown("### 📊 Features")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("✓ UML Diagrams")
        st.markdown("✓ ER Diagrams")
    with col2:
        st.markdown("✓ SQL Schema")
        st.markdown("✓ Code Generation")
    
    st.markdown("---")
    st.markdown("### 🚀 Quick Tips")
    st.info("""
    - Be specific in requirements
    - Include entities and relationships
    - Mention tech stack preferences
    - Describe user interactions
    """)

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📝 Software Requirements")
    requirements_text = st.text_area(
        "Describe your system in detail",
        height=200,
        placeholder="Example: Build an e-commerce platform where users can register, browse products by category, add items to cart, place orders, and make payments. Admin users can manage products, view orders, and update inventory. Include user authentication, product reviews, and order tracking features.",
        help="Be as specific as possible for better results"
    )
    
    # File upload option
    uploaded_file = st.file_uploader("Or upload a requirements file (.txt, .md)", type=['txt', 'md'])
    if uploaded_file:
        requirements_text = uploaded_file.read().decode('utf-8')
        st.success(f"✅ Loaded: {uploaded_file.name}")

with col2:
    st.markdown("### 🎯 Quick Examples")
    examples = {
        "E-Commerce": "Build an e-commerce platform with user registration, product catalog, shopping cart, checkout, and admin panel for product and order management.",
        "Task Manager": "Create a task management app where users can create projects, add tasks with due dates, assign team members, and track progress with status updates.",
        "Blog Platform": "Develop a blogging platform with user accounts, post creation with tags, comments system, and admin moderation capabilities.",
        "Hotel Booking": "Build a hotel booking system with room search, availability checking, reservation management, payment integration, and review system."
    }
    
    for name, example in examples.items():
        if st.button(f"📋 {name}", key=f"example_{name}"):
            requirements_text = example
            st.rerun()

# Generate Button
st.markdown("---")
col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
with col_btn2:
    generate_button = st.button("⚡ GENERATE EVERYTHING", use_container_width=True, 
                                disabled=not st.session_state.api_key or not requirements_text)

# API Call Function
def call_groq(prompt, response_format="json_object"):
    if not st.session_state.api_key:
        st.error("Please enter your Groq API key in the sidebar")
        return None
    
    headers = {
        "Authorization": f"Bearer {st.session_state.api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 4096
    }
    
    if response_format == "json_object":
        payload["response_format"] = {"type": "json_object"}
    
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            if response_format == "json_object":
                # Extract JSON from the response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
            return content
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        st.error(f"Request failed: {str(e)}")
        return None

# Generate all artifacts
if generate_button:
    if not requirements_text:
        st.warning("Please enter your requirements")
    elif not st.session_state.api_key:
        st.warning("Please enter your Groq API key in the sidebar")
    else:
        with st.spinner("🤖 AI is analyzing your requirements..."):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Step 1: Analysis
            status_text.text("📊 Analyzing requirements...")
            progress_bar.progress(10)
            
            analysis_prompt = f"""You are a software architect. Analyze these requirements and return a JSON object with the following structure:
            {{
                "entities": ["entity1", "entity2"],
                "actors": ["actor1", "actor2"],
                "functionalRequirements": ["FR1", "FR2"],
                "nonFunctionalRequirements": ["NFR1"],
                "modules": ["Module1", "Module2"],
                "features": ["Feature1", "Feature2"],
                "relationships": ["Relationship1"],
                "summary": "Brief summary of the system"
            }}
            
            Requirements: {requirements_text}
            Language: {programming_lang}
            Type: {project_type}"""
            
            analysis = call_groq(analysis_prompt)
            if analysis:
                st.session_state.generated_data['analysis'] = analysis
                progress_bar.progress(25)
                
                # Step 2: UML Diagrams
                status_text.text("📐 Generating UML diagrams...")
                progress_bar.progress(30)
                
                uml_prompt = f"""Generate Mermaid.js diagrams for the following system. Return a JSON object:
                {{
                    "useCase": "flowchart LR\\n  User-->Login",
                    "classDiagram": "classDiagram\\n  class User {{\\n    +String name\\n    +login()\\n  }}",
                    "sequence": "sequenceDiagram\\n  User->>System: Action"
                }}
                
                System Summary: {analysis.get('summary', requirements_text)}
                Entities: {', '.join(analysis.get('entities', ['User', 'Product']))}
                Actors: {', '.join(analysis.get('actors', ['User', 'Admin']))}"""
                
                uml = call_groq(uml_prompt)
                if uml:
                    st.session_state.generated_data['uml'] = uml
                    progress_bar.progress(45)
                
                # Step 3: ERD and Schema
                status_text.text("🗄️ Building ER diagram and SQL schema...")
                progress_bar.progress(50)
                
                erd_prompt = f"""Generate database design based on these entities. Return JSON:
                {{
                    "mermaid": "erDiagram\\n  USER ||--o{{ ORDER : places",
                    "sql": "CREATE TABLE users (id INT PRIMARY KEY AUTO_INCREMENT, name VARCHAR(100) NOT NULL);\\nCREATE TABLE orders (id INT PRIMARY KEY, user_id INT, FOREIGN KEY (user_id) REFERENCES users(id));",
                    "tables": [
                        {{
                            "name": "users",
                            "columns": [
                                {{"name": "id", "type": "INT", "key": "PK", "nullable": false}},
                                {{"name": "name", "type": "VARCHAR(100)", "key": "", "nullable": false}}
                            ]
                        }}
                    ]
                }}
                
                Entities: {', '.join(analysis.get('entities', ['User']))}
                Relationships: {', '.join(analysis.get('relationships', ['has many']))}"""
                
                erd = call_groq(erd_prompt)
                if erd:
                    st.session_state.generated_data['erd'] = erd
                    progress_bar.progress(65)
                
                # Step 4: Code Generation
                status_text.text("💻 Writing code skeleton...")
                progress_bar.progress(70)
                
                code_prompt = f"""Generate code skeleton for {programming_lang} ({project_type}). Return JSON:
                {{
                    "folderStructure": "project/\\n├── src/\\n│   ├── models/\\n│   ├── routes/\\n│   └── app.{programming_lang.lower()[:3] if programming_lang != 'Go' else 'go'}",
                    "models": "// Model definitions for {', '.join(analysis.get('entities', ['User', 'Product']))}",
                    "routes": "// API route definitions",
                    "main": "// Main application entry point"
                }}
                
                System: {analysis.get('summary', requirements_text)}"""
                
                code = call_groq(code_prompt)
                if code:
                    st.session_state.generated_data['code'] = code
                    progress_bar.progress(85)
                
                # Step 5: Explanation
                status_text.text("📝 Preparing documentation...")
                progress_bar.progress(90)
                
                explanation_prompt = f"""Write comprehensive explanations. Return JSON:
                {{
                    "requirementInterpretation": "How the requirements were interpreted",
                    "architectureDecisions": "Key architectural decisions and why",
                    "umlExplanation": "What the UML diagrams represent",
                    "erdExplanation": "Database design rationale",
                    "codeExplanation": "Code structure and patterns used",
                    "nextSteps": ["Step 1 for implementation", "Step 2", "Step 3"]
                }}
                
                System: {analysis.get('summary', requirements_text)}"""
                
                explanation = call_groq(explanation_prompt)
                if explanation:
                    st.session_state.generated_data['explanation'] = explanation
                    progress_bar.progress(100)
                    status_text.text("✅ Generation complete!")
                    st.session_state.generated = True
                    time.sleep(1)
                    status_text.empty()
                    progress_bar.empty()
                else:
                    st.error("Failed to generate explanation")
            else:
                st.error("Failed to analyze requirements")

# Display Results
if st.session_state.generated:
    st.markdown("---")
    st.markdown("## 📊 Generated Artifacts")
    
    # Create tabs for different sections
    tabs = st.tabs(["📋 Analysis", "📐 UML Diagrams", "🗄️ ERD & Schema", "💻 Code", "📚 Documentation"])
    
    # Tab 1: Analysis
    with tabs[0]:
        analysis_data = st.session_state.generated_data.get('analysis', {})
        
        if analysis_data:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### 🎭 Actors")
                for actor in analysis_data.get('actors', []):
                    st.markdown(f"- {actor}")
                
                st.markdown("#### 🧩 Entities")
                for entity in analysis_data.get('entities', []):
                    st.markdown(f"- {entity}")
                
                st.markdown("#### 📦 Modules")
                for module in analysis_data.get('modules', []):
                    st.markdown(f"- {module}")
            
            with col2:
                st.markdown("#### ✅ Functional Requirements")
                for req in analysis_data.get('functionalRequirements', []):
                    st.markdown(f"- {req}")
                
                st.markdown("#### ⚡ Features")
                for feature in analysis_data.get('features', []):
                    st.markdown(f"- {feature}")
            
            if analysis_data.get('summary'):
                st.markdown("#### 📝 Summary")
                st.info(analysis_data['summary'])
    
    # Tab 2: UML Diagrams
    with tabs[1]:
        uml_data = st.session_state.generated_data.get('uml', {})
        
        if uml_data:
            diagram_tabs = st.tabs(["Use Case", "Class Diagram", "Sequence Diagram"])
            
            with diagram_tabs[0]:
                if uml_data.get('useCase'):
                    st.markdown("#### Use Case Diagram")
                    st.graphviz_chart(uml_data['useCase'])
                    with st.expander("View Mermaid Code"):
                        st.code(uml_data['useCase'], language='mermaid')
                else:
                    st.info("Use case diagram not generated")
            
            with diagram_tabs[1]:
                if uml_data.get('classDiagram'):
                    st.markdown("#### Class Diagram")
                    st.graphviz_chart(uml_data['classDiagram'])
                    with st.expander("View Mermaid Code"):
                        st.code(uml_data['classDiagram'], language='mermaid')
                else:
                    st.info("Class diagram not generated")
            
            with diagram_tabs[2]:
                if uml_data.get('sequence'):
                    st.markdown("#### Sequence Diagram")
                    st.graphviz_chart(uml_data['sequence'])
                    with st.expander("View Mermaid Code"):
                        st.code(uml_data['sequence'], language='mermaid')
                else:
                    st.info("Sequence diagram not generated")
    
    # Tab 3: ERD & Schema
    with tabs[2]:
        erd_data = st.session_state.generated_data.get('erd', {})
        
        if erd_data:
            erd_tabs = st.tabs(["ER Diagram", "SQL Schema", "Table Structure"])
            
            with erd_tabs[0]:
                if erd_data.get('mermaid'):
                    st.markdown("#### Entity Relationship Diagram")
                    st.graphviz_chart(erd_data['mermaid'])
                    with st.expander("View Mermaid Code"):
                        st.code(erd_data['mermaid'], language='mermaid')
                else:
                    st.info("ER diagram not generated")
            
            with erd_tabs[1]:
                if erd_data.get('sql'):
                    st.markdown("#### SQL Schema")
                    st.code(erd_data['sql'], language='sql')
                else:
                    st.info("SQL schema not generated")
            
            with erd_tabs[2]:
                if erd_data.get('tables'):
                    for table in erd_data['tables']:
                        st.markdown(f"#### 📊 {table.get('name', 'Table')}")
                        if table.get('columns'):
                            cols_data = []
                            for col in table['columns']:
                                cols_data.append({
                                    'Column': col.get('name', ''),
                                    'Type': col.get('type', ''),
                                    'Key': col.get('key', ''),
                                    'Nullable': 'Yes' if col.get('nullable') else 'No'
                                })
                            st.dataframe(cols_data, use_container_width=True)
                else:
                    st.info("Table structure not generated")
    
    # Tab 4: Code
    with tabs[3]:
        code_data = st.session_state.generated_data.get('code', {})
        
        if code_data:
            code_tabs = st.tabs(["Folder Structure", "Models", "Routes", "Main"])
            
            with code_tabs[0]:
                if code_data.get('folderStructure'):
                    st.code(code_data['folderStructure'], language='bash')
                else:
                    st.info("Folder structure not generated")
            
            with code_tabs[1]:
                if code_data.get('models'):
                    st.code(code_data['models'], language=programming_lang.lower())
                else:
                    st.info("Models code not generated")
            
            with code_tabs[2]:
                if code_data.get('routes'):
                    st.code(code_data['routes'], language=programming_lang.lower())
                else:
                    st.info("Routes code not generated")
            
            with code_tabs[3]:
                if code_data.get('main'):
                    st.code(code_data['main'], language=programming_lang.lower())
                else:
                    st.info("Main code not generated")
    
    # Tab 5: Documentation
    with tabs[4]:
        explanation_data = st.session_state.generated_data.get('explanation', {})
        
        if explanation_data:
            st.markdown("### 🎯 Requirement Interpretation")
            st.markdown(explanation_data.get('requirementInterpretation', 'Not available'))
            
            st.markdown("### 🏗️ Architecture Decisions")
            st.markdown(explanation_data.get('architectureDecisions', 'Not available'))
            
            st.markdown("### 📐 UML Explanation")
            st.markdown(explanation_data.get('umlExplanation', 'Not available'))
            
            st.markdown("### 🗄️ Database Design")
            st.markdown(explanation_data.get('erdExplanation', 'Not available'))
            
            st.markdown("### 💻 Code Structure")
            st.markdown(explanation_data.get('codeExplanation', 'Not available'))
            
            if explanation_data.get('nextSteps'):
                st.markdown("### 🚀 Next Steps")
                for i, step in enumerate(explanation_data['nextSteps'], 1):
                    st.markdown(f"{i}. {step}")
    
    # Download buttons
    st.markdown("---")
    st.markdown("## 📥 Download Options")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📦 Download Source Code", use_container_width=True):
            st.info("Source code download feature - would generate ZIP in production")
    
    with col2:
        if st.button("📐 Download UML", use_container_width=True):
            st.info("UML diagram download - would export as SVG")
    
    with col3:
        if st.button("🗄️ Download SQL", use_container_width=True):
            st.info("SQL schema download - would save as .sql file")
    
    with col4:
        if st.button("📄 Download Report", use_container_width=True):
            st.info("Report download - would generate markdown file")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #8a8480; font-size: 0.8rem;">
    <p>Built with ❤️ using Groq API | ReqForge - Transform requirements into code instantly</p>
</div>
""", unsafe_allow_html=True)
