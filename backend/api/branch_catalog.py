"""
Comprehensive Engineering & Technology Branch Encyclopedia and 8-Semester Syllabus Guide.

Aligned with:
  - AICTE Model Curriculum for Undergraduate Degree Courses in Engineering & Technology (NEP 2020)
  - Savitribai Phule Pune University (SPPU), University of Mumbai (MU), & DBATU Curricula
  - IIT / NIT / IIIT Undergraduate Core Curriculum & GATE Examination Paper Codes

Covers 100% of branches across Maharashtra CAP (MHT-CET) and All-India JoSAA/CSAB.
"""

import re
from typing import Any, Dict, List, Optional

OFFICIAL_CURRICULUM_SOURCES = {
    "aicte_model_curriculum": "https://www.aicte-india.org/education/model-syllabus",
    "nptel_courses": "https://nptel.ac.in/courses",
    "sppu_syllabus": "http://www.unipune.ac.in/university_files/syllabi.htm",
    "mumbai_university": "https://mu.ac.in/syllabus",
    "dbatu_syllabus": "https://dbatu.ac.in/syllabus/",
    "gate_official": "https://gate2026.iitg.ac.in",
}

COMMON_SEM_1 = {
    "sem": 1,
    "title": "Semester 1 — Engineering Mathematics & Sciences I",
    "subjects": [
        "Engineering Mathematics I (Linear Algebra, Calculus & Differential Equations)",
        "Engineering Physics / Applied Chemistry",
        "Basic Electrical & Electronics Engineering",
        "Programming for Problem Solving (C / Python Fundamentals)",
        "Engineering Graphics & CAD Drafting",
    ],
    "labs": [
        "C / Python Programming Lab",
        "Physics / Chemistry Lab & AutoCAD Workshop",
    ],
}

COMMON_SEM_2 = {
    "sem": 2,
    "title": "Semester 2 — Engineering Foundations & Computation II",
    "subjects": [
        "Engineering Mathematics II (Multivariable Calculus, Series & Complex Analysis)",
        "Applied Chemistry / Engineering Physics",
        "Engineering Mechanics & Strength Fundamentals",
        "Data Structures Basics / Object-Oriented Programming",
        "Indian Knowledge System, Ethics & Technical Communication (NEP)",
    ],
    "labs": [
        "Data Structures / OOP Lab",
        "Design Thinking, Maker-Space & Manufacturing Workshop",
    ],
}


def _sem(num: int, title: str, subjects: List[str], labs: List[str]) -> Dict[str, Any]:
    return {"sem": num, "title": title, "subjects": subjects, "labs": labs}


BRANCH_CATALOG: List[Dict[str, Any]] = [
    {
        "slug": "computer-science-engineering",
        "title": "Computer Engineering / Computer Science & Engineering",
        "short_code": "CSE / CE",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech", "B.Tech + M.Tech Dual Degree"],
        "aicte_credits": "160–164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CS (Computer Science & IT)", "DA (Data Science & AI)"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 60, "math_pct": 22, "hardware_labs_pct": 10, "core_design_pct": 8},
        "overview": (
            "The flagship computing discipline covering algorithms, operating systems, computer architecture, "
            "databases, networks, distributed systems, and modern software engineering."
        ),
        "sibling_difference": (
            "Computer Engineering (MHT-CET) and Computer Science & Engineering (CSE) have ~95% identical syllabi "
            "and 100% identical campus placement eligibility. CE includes 1–2 extra microprocessor/embedded interfacing labs."
        ),
        "ideal_for": [
            "Students who enjoy logical problem-solving, algorithms, and building software systems",
            "Aspirants targeting high-package product software, quant, cloud, or AI engineering roles",
        ],
        "think_twice_if": [
            "You strongly dislike coding, debugging, or continuous self-learning of new tech stacks",
        ],
        "tools_and_technologies": [
            "C / C++", "Python", "Java", "SQL & PostgreSQL", "Linux / Git", "Docker & Cloud (AWS/GCP)", "React / Node.js", "PyTorch",
        ],
        "career_roles": [
            "Software Development Engineer (SDE)",
            "Backend / Distributed Systems Engineer",
            "Cloud & DevOps / SRE Architect",
            "Machine Learning / AI Engineer",
            "Product Engineer / Full-Stack Developer",
            "Cybersecurity & Systems Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹20 LPA (Tier-1 IIT/NIT/COEP/VJTI/SPIT: ₹18 – ₹55+ LPA)",
            "mid_career_lpa": "₹18 – ₹50+ LPA",
            "psu_govt_scope": "ISRO, BARC, DRDO, IOCL, ONGC, NIC & RBI Grade-B DSIM/IT via GATE CS",
        },
        "top_recruiters": [
            "Google", "Microsoft", "Amazon", "Goldman Sachs", "PhonePe", "D.E. Shaw", "JPMorgan Chase", "TCS Digital",
        ],
        "higher_studies": "MS in CS / AI (US/Europe), M.Tech CSE at IITs/IISc via GATE CS/DA, or MBA (IIMs).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Core Data Structures & Digital Logic", [
                "Discrete Mathematics & Graph Theory",
                "Data Structures & Algorithms",
                "Digital Logic Design & Computer Organization",
                "Object-Oriented Programming (Java / C++)",
                "Computer Graphics / Web Fundamentals",
            ], ["Data Structures & OOP Lab", "Digital Logic & Microprocessor Lab"]),
            _sem(4, "Semester 4 — Operating Systems, DBMS & Architecture", [
                "Design & Analysis of Algorithms",
                "Operating Systems",
                "Database Management Systems (DBMS)",
                "Computer Architecture & Microprocessors",
                "Probability, Statistics & Numerical Methods",
            ], ["OS & Linux System Calls Lab", "SQL & Database Engineering Lab"]),
            _sem(5, "Semester 5 — Networks, Theory of Computation & Software Engg", [
                "Computer Networks (TCP/IP, Routing & Socket Programming)",
                "Theory of Computation & Formal Languages",
                "Software Engineering & Agile System Design",
                "Artificial Intelligence Fundamentals",
                "Department Elective I (Cloud Computing / HCI / Distributed Systems)",
            ], ["Computer Networks Lab", "Full-Stack / Mini-Project Lab"]),
            _sem(6, "Semester 6 — Compilers, Machine Learning & Security", [
                "Compiler Design",
                "Machine Learning & Data Warehousing",
                "Cryptography & Network Security",
                "Cloud Native & Microservices Architecture",
                "Department Elective II (Big Data / Image Processing / Blockchain)",
            ], ["Machine Learning & Compilers Lab", "Pre-Final Minor Project"]),
            _sem(7, "Semester 7 — Deep Learning, High-Performance Systems & Capstone I", [
                "Deep Learning / Natural Language Processing",
                "Distributed & High-Performance Computing",
                "Open Elective I (FinTech / Product Management / IoT)",
                "Major B.Tech Capstone Project — Phase I",
            ], ["Deep Learning & Cloud Deployment Lab", "Capstone Design Studio I"]),
            _sem(8, "Semester 8 — Industry Internship & Major Capstone II", [
                "Semester-Long Industry Internship / Research Thesis",
                "System Scalability, DevOps & MLOps (Elective)",
                "Major B.Tech Capstone Project — Phase II",
            ], ["6-Month Industry Internship / Major Thesis Defense"]),
        ],
    },
    {
        "slug": "information-technology",
        "title": "Information Technology",
        "short_code": "IT",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CS (Computer Science & IT)", "DA (Data Science & AI)"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 65, "math_pct": 18, "hardware_labs_pct": 5, "core_design_pct": 12},
        "overview": (
            "Focuses on software development, cloud infrastructure, enterprise databases, web/mobile platforms, "
            "cybersecurity, and full-stack system architecture with minimal low-level hardware overhead."
        ),
        "sibling_difference": (
            "Smartest cutoff arbitrage in MHT-CET & JoSAA (IIIT Allahabad IT!): 92%+ identical subjects and "
            "virtually 100% identical software placement access as CSE, often closing 0.2–0.6 %ile lower."
        ),
        "ideal_for": [
            "Students focused purely on software engineering, cloud, web/app architecture, and data platforms",
            "Students looking for Tier-1 campus software placements at slightly more accessible cutoffs than CS",
        ],
        "think_twice_if": [
            "You specifically want chip design, VLSI, or low-level hardware architecture",
        ],
        "tools_and_technologies": [
            "Python", "Java", "TypeScript / Next.js", "PostgreSQL / MongoDB", "AWS / Kubernetes", "REST & GraphQL", "Go",
        ],
        "career_roles": [
            "Software Development Engineer (SDE)",
            "Cloud Solutions & DevOps Engineer",
            "Full-Stack & Mobile Platform Engineer",
            "Data Engineer / Analytics Engineer",
            "Information Security Analyst",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹19 LPA (VJTI/PICT/IIIT-A IT: ₹16 – ₹50+ LPA)",
            "mid_career_lpa": "₹18 – ₹48+ LPA",
            "psu_govt_scope": "Eligible for GATE CS paper; NIC, CDAC, SEBI IT, RBI & Banking Specialist IT Officer",
        },
        "top_recruiters": [
            "Amazon", "Microsoft", "Atlassian", "Deutsche Bank", "Barclays", "Oracle", "Mastercard", "Persistent",
        ],
        "higher_studies": "MS in CS / Information Systems / Data Science, M.Tech CSE via GATE CS, MBA.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Data Structures, OOP & Discrete Structures", [
                "Discrete Structures & Combinatorics",
                "Data Structures & Algorithms",
                "Object-Oriented Programming Paradigms",
                "Digital Logic & Computer Organization",
                "Database Management Systems",
            ], ["DSA & Java Lab", "Relational Database (SQL) Lab"]),
            _sem(4, "Semester 4 — OS, Networks & Web Engineering", [
                "Operating Systems",
                "Computer Networks",
                "Design & Analysis of Algorithms",
                "Probability & Applied Statistics",
                "Full-Stack Web Technologies",
            ], ["Unix/OS System Programming Lab", "Modern Web Engineering Lab"]),
            _sem(5, "Semester 5 — Software Engineering, Cloud & AI", [
                "Software Engineering & Design Patterns",
                "Theory of Computation",
                "Cloud Computing & Virtualization",
                "Machine Learning Foundations",
                "Elective I (Mobile Computing / NoSQL & Big Data)",
            ], ["Cloud & Containerization Lab", "Software Design Mini-Project"]),
            _sem(6, "Semester 6 — Distributed Systems, InfoSec & Data Science", [
                "Distributed Systems & Microservices",
                "Information & Cyber Security",
                "Data Science & Business Intelligence",
                "DevOps & CI/CD Engineering",
                "Elective II (UI/UX Engineering / IoT Platforms)",
            ], ["Cyber Security & Penetration Testing Lab", "Data Analytics Lab"]),
            _sem(7, "Semester 7 — Enterprise Architecture & Deep Learning", [
                "Deep Learning & Generative AI Applications",
                "Information Retrieval & Search Engines",
                "Enterprise Cloud Security (Elective)",
                "Capstone Project — Phase I",
            ], ["AI Application Studio", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Industry Internship & Production Capstone", [
                "6-Month Software Industry Internship",
                "IT Governance & Product Strategy",
                "Capstone Project — Phase II",
            ], ["Industry Internship Evaluation & Final Viva"]),
        ],
    },
    {
        "slug": "ai-and-data-science",
        "title": "Artificial Intelligence and Data Science",
        "short_code": "AI & DS",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160–164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["DA (Data Science & AI — Dedicated IIT GATE Paper)", "CS"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 55, "math_pct": 32, "hardware_labs_pct": 3, "core_design_pct": 10},
        "overview": (
            "Combines core computer science (DSA, OS, DBMS, CN) with probability, linear algebra, statistical modeling, "
            "big-data pipelines, machine learning, deep learning, and large language models."
        ),
        "sibling_difference": (
            "Replaces hardware/compiler courses from traditional CS with Statistics, Data Engineering, ML, NLP, and MLOps. "
            "Eligible for nearly all SDE + Data Scientist campus drives and has its own dedicated GATE 'DA' paper!"
        ),
        "ideal_for": [
            "Students strong in both Python programming and mathematics (probability, matrices, calculus)",
            "Aspirants targeting AI Engineer, Data Scientist, Quant Analyst, or SDE careers",
        ],
        "think_twice_if": [
            "You dislike statistics, probability, or linear algebra",
        ],
        "tools_and_technologies": [
            "Python", "PyTorch / TensorFlow", "SQL / Spark / Kafka", "Scikit-Learn", "LLM / RAG Pipelines", "C++", "Tableau / PowerBI",
        ],
        "career_roles": [
            "Data Scientist / Applied Scientist",
            "Machine Learning / GenAI Engineer",
            "Data Engineer (Spark / Cloud Data Warehouses)",
            "Software Development Engineer (SDE)",
            "Quantitative & Risk Modeling Analyst",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6.5 – ₹22 LPA (Top Autonomous/IIT/IIIT: ₹18 – ₹50+ LPA)",
            "mid_career_lpa": "₹20 – ₹55+ LPA",
            "psu_govt_scope": "GATE DA & CS accepted by DRDO, ISRO, IOCL & IISc/IIT M.Tech AI programs",
        },
        "top_recruiters": [
            "Microsoft", "Amazon", "Quantiphi", "Fractal Analytics", "JPMorgan Chase", "NVIDIA", "ZS Associates", " Mu Sigma",
        ],
        "higher_studies": "M.Tech in AI / Data Science via GATE DA, MS in Data Science / ML abroad.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — DSA, Probability & Linear Algebra for AI", [
                "Discrete Mathematics & Logic",
                "Data Structures & Algorithms",
                "Probability, Random Variables & Statistical Inference",
                "Database Management Systems",
                "Object-Oriented Programming in Python & C++",
            ], ["DSA Lab", "Python Data Manipulation & SQL Lab"]),
            _sem(4, "Semester 4 — OS, Algorithms & Exploratory Data Analytics", [
                "Design & Analysis of Algorithms",
                "Operating Systems",
                "Linear Algebra & Optimization Techniques",
                "Foundations of Artificial Intelligence",
                "Exploratory Data Analysis & Visualization",
            ], ["Statistical Modeling Lab (R / Python)", "OS & Algorithms Lab"]),
            _sem(5, "Semester 5 — Machine Learning, Big Data & Computer Networks", [
                "Supervised & Unsupervised Machine Learning",
                "Computer Networks",
                "Big Data Engineering (Hadoop, Spark & NoSQL)",
                "Data Warehousing & ETL Pipelines",
                "Elective I (Time-Series Forecasting / Cloud Data Platforms)",
            ], ["Machine Learning Lab", "Apache Spark & Big Data Lab"]),
            _sem(6, "Semester 6 — Deep Learning, NLP & Computer Vision", [
                "Deep Neural Networks (CNNs, Transformers & Diffusion)",
                "Natural Language Processing & Large Language Models",
                "Computer Vision & Image Analytics",
                "Software Engineering & MLOps",
                "Elective II (Reinforcement Learning / Recommender Systems)",
            ], ["PyTorch Deep Learning & NLP Lab", "End-to-End ML Deployment Project"]),
            _sem(7, "Semester 7 — Generative AI, Ethics & Domain Analytics", [
                "Generative AI, RAG & Agentic Systems",
                "Responsible AI, Privacy & Data Governance",
                "Financial / Healthcare Analytics (Elective)",
                "Major AI Capstone Project — Phase I",
            ], ["LLM Fine-Tuning & Vector DB Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — AI/Data Science Internship & Capstone II", [
                "6-Month Data Science / SDE Industry Internship",
                "Scalable Distributed AI Systems",
                "Major AI Capstone Project — Phase II",
            ], ["Industry Project Evaluation & Thesis Defense"]),
        ],
    },
    {
        "slug": "ai-and-machine-learning",
        "title": "Artificial Intelligence and Machine Learning (AIML / CSE-AIML)",
        "short_code": "AI & ML",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160–164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["DA (Data Science & AI)", "CS (Computer Science & IT)"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 58, "math_pct": 30, "hardware_labs_pct": 4, "core_design_pct": 8},
        "overview": (
            "CSE-rooted specialization retaining all core computer science pillars while diving deep into neural networks, "
            "reinforcement learning, autonomous agents, computer vision, and generative AI."
        ),
        "sibling_difference": (
            "CSE (AIML) carries the 'Computer Science and Engineering' prefix on degrees at most universities, keeping "
            "full SDE eligibility while focusing more on model architecture & deep learning than business BI."
        ),
        "ideal_for": [
            "Students aiming for both top SDE roles and applied ML / GenAI / Robotics intelligence roles",
        ],
        "think_twice_if": [
            "You prefer non-programming management or pure mechanical/civil fieldwork",
        ],
        "tools_and_technologies": [
            "Python", "C++", "PyTorch", "CUDA Basics", "HuggingFace", "LangChain", "Docker", "Kubernetes",
        ],
        "career_roles": [
            "Machine Learning Engineer",
            "Generative AI / LLM Engineer",
            "Computer Vision & Autonomous Systems Engineer",
            "Software Development Engineer (SDE)",
            "MLOps & AI Infrastructure Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6.5 – ₹22 LPA (Premier Campuses: ₹18 – ₹52+ LPA)",
            "mid_career_lpa": "₹20 – ₹55+ LPA",
            "psu_govt_scope": "GATE CS & GATE DA for DRDO AI Labs, ISRO, BARC & IIT M.Tech",
        },
        "top_recruiters": [
            "NVIDIA", "Google", "Microsoft", "Amazon", "Adobe", "Samsung R&D", "Qualcomm", "KPIT",
        ],
        "higher_studies": "MS in Machine Learning / Robotics / CS; M.Tech AI at IISc / IIT Bombay / IIT Madras.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Core DSA, Discrete Math & AI Foundations", [
                "Data Structures & Algorithms",
                "Discrete Mathematics",
                "Linear Algebra & Probability for ML",
                "Object-Oriented Programming",
                "Digital Systems & Computer Organization",
            ], ["DSA & C++/Python Lab", "Numerical & Matrix Computing Lab"]),
            _sem(4, "Semester 4 — Algorithms, OS, DBMS & Classical AI", [
                "Design & Analysis of Algorithms",
                "Operating Systems",
                "Database Management Systems",
                "Artificial Intelligence: Search, Heuristics & Knowledge Graphs",
                "Statistical Optimization Methods",
            ], ["AI Search & Game Agents Lab", "OS & DBMS Lab"]),
            _sem(5, "Semester 5 — Machine Learning, Computer Networks & Theory", [
                "Machine Learning (Regression, SVM, Ensembles, Clustering)",
                "Computer Networks",
                "Theory of Computation",
                "Software Engineering",
                "Elective I (Pattern Recognition / Cloud Computing)",
            ], ["Scikit-Learn & Feature Engineering Lab", "Networks Lab"]),
            _sem(6, "Semester 6 — Deep Learning, Computer Vision & NLP", [
                "Deep Learning Architectures & Representation Learning",
                "Computer Vision & Video Processing",
                "Natural Language Processing & Transformers",
                "Reinforcement Learning & Sequential Decision Making",
                "Elective II (Edge AI / Speech Processing)",
            ], ["Deep Learning & Vision Lab", "NLP & Transformer Mini-Project"]),
            _sem(7, "Semester 7 — GenAI, MLOps & Autonomous Systems", [
                "Generative Models, LLMs & Multimodal AI",
                "MLOps, Model Compression & Production Serving",
                "AI Safety, Alignment & Explainable AI (XAI)",
                "Capstone Project — Phase I",
            ], ["MLOps & GPU Inference Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Industry AI Internship & Thesis", [
                "6-Month Industry AI / Software Internship",
                "Advanced Research Seminar",
                "Capstone Project — Phase II",
            ], ["Industry Internship & Final Defense"]),
        ],
    },
    {
        "slug": "cyber-security-iot-blockchain",
        "title": "CSE (Cyber Security, IoT & Blockchain Technology)",
        "short_code": "Cyber / IoT",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CS (Computer Science & IT)"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 55, "math_pct": 18, "hardware_labs_pct": 15, "core_design_pct": 12},
        "overview": (
            "Computer Science core augmented with offensive/defensive cybersecurity, cryptography, cloud security, "
            "connected IoT embedded nodes, digital forensics, and distributed ledger protocols."
        ),
        "sibling_difference": (
            "Retains full CSE core (DSA, OS, DBMS, CN) so students sit for regular SDE placements while gaining high-demand "
            "NIC/CERT-In/Banking/Cloud Security skills."
        ),
        "ideal_for": [
            "Students fascinated by ethical hacking, network defense, cryptography, smart IoT devices, and secure software",
        ],
        "think_twice_if": [
            "You have zero interest in networking protocols, Linux internals, or system security",
        ],
        "tools_and_technologies": [
            "Kali Linux", "Wireshark", "Burp Suite", "Python / Rust / C", "AWS IAM & Cloud Security", "ESP32 / MQTT", "Solidity",
        ],
        "career_roles": [
            "Application & Cloud Security Engineer",
            "Penetration Tester / Ethical Hacker (Red Team)",
            "SOC & Threat Intelligence Engineer",
            "Software Development Engineer (SDE)",
            "IoT Security & Embedded Systems Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹18 LPA (Product Cloud Security: ₹16 – ₹40 LPA)",
            "mid_career_lpa": "₹18 – ₹45+ LPA",
            "psu_govt_scope": "CERT-In, NTRO, DRDO, RBI Cyber Cell, IB & Defence Cyber Agency",
        },
        "top_recruiters": [
            "Palo Alto Networks", "CrowdStrike", "Cisco", "Zscaler", "Deloitte Cyber", "JPMorgan Chase", "Quick Heal",
        ],
        "higher_studies": "MS in Cybersecurity / Information Assurance; M.Tech InfoSec at IITs/IIITs via GATE CS.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — DSA, Computer Organization & Linux Internals", [
                "Data Structures & Algorithms",
                "Discrete Mathematics & Number Theory",
                "Digital Logic & Microcontrollers",
                "Object-Oriented Programming",
                "Linux System Administration & Shell Scripting",
            ], ["DSA Lab", "Linux & Scripting Security Lab"]),
            _sem(4, "Semester 4 — OS, DBMS & Computer Networks", [
                "Operating Systems & Kernel Security",
                "Computer Networks & Protocol Analysis",
                "Database Management Systems",
                "Design & Analysis of Algorithms",
                "Sensors, Actuators & IoT Architecture",
            ], ["Packet Analysis (Wireshark) Lab", "IoT Prototyping Lab"]),
            _sem(5, "Semester 5 — Applied Cryptography & Web/Network Security", [
                "Applied Cryptography & Public Key Infrastructure",
                "Web Application Security (OWASP Top 10) & Secure Coding",
                "Embedded & Industrial IoT Protocols (MQTT, CoAP, LoRaWAN)",
                "Software Engineering",
                "Elective I (Cloud Infrastructure Security)",
            ], ["Vulnerability Assessment & Pentesting Lab", "Cryptography Lab"]),
            _sem(6, "Semester 6 — Digital Forensics, Blockchain & Zero-Trust", [
                "Ethical Hacking & Red/Blue Team Operations",
                "Blockchain Architecture & Smart Contract Security",
                "Digital Forensics & Incident Response",
                "AI for Threat & Anomaly Detection",
                "Elective II (5G & Wireless Security)",
            ], ["Digital Forensics & SOC Lab", "Smart Contract Audit Project"]),
            _sem(7, "Semester 7 — Zero-Trust Cloud, Compliance & Capstone I", [
                "DevSecOps & Container Security",
                "Cyber Law, GDPR/DPDP Privacy & Risk Governance",
                "Malware Reverse Engineering (Elective)",
                "Major Security/IoT Capstone — Phase I",
            ], ["DevSecOps Pipeline Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Security/SDE Internship & Capstone II", [
                "6-Month Cybersecurity / SDE Industry Internship",
                "Capstone Project — Phase II",
            ], ["Industry Internship & Security Audit Defense"]),
        ],
    },
    {
        "slug": "electronics-and-telecommunication",
        "title": "Electronics & Telecommunication / Communication Engineering (ENTC / ECE)",
        "short_code": "ENTC / ECE",
        "domain_group": "Electronics, VLSI & Electrical",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162–166 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["EC (Electronics & Communication)", "CS", "IN"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 32, "math_pct": 28, "hardware_labs_pct": 28, "core_design_pct": 12},
        "overview": (
            "The dual-engine evergreen branch bridging semiconductor VLSI chip design, embedded firmware, signal processing, "
            "5G/6G wireless communication, IoT, AND software engineering."
        ),
        "sibling_difference": (
            "MHT-CET calls it 'Electronics and Telecommunication Engg (ENTC)', while NITs/IIITs/IITs call it 'ECE'. "
            "85%+ of campus IT/Software companies allow ENTC/ECE students, PLUS India's booming semiconductor fabs/design centers hire exclusively from ECE/EE!"
        ),
        "ideal_for": [
            "Students who want BOTH software placement eligibility AND core semiconductor/VLSI/embedded hardware careers",
            "Students comfortable with calculus, Fourier/Laplace transforms, circuits, and C/Verilog coding",
        ],
        "think_twice_if": [
            "You struggle heavily with circuit analysis, electromagnetics, or wave mathematics",
        ],
        "tools_and_technologies": [
            "Verilog / SystemVerilog", "Cadence / Synopsys EDA", "Embedded C / C++", "ARM Cortex / STM32 / FPGA", "MATLAB / Simulink", "Python",
        ],
        "career_roles": [
            "VLSI RTL Design / Verification Engineer",
            "Embedded Firmware & Systems Engineer",
            "Software Development Engineer (SDE)",
            "RF, 5G/6G Wireless & Signal Processing Engineer",
            "Hardware & SoC Architect",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5.5 – ₹18 LPA (Top VLSI — Nvidia/Qualcomm/TI: ₹20 – ₹45+ LPA)",
            "mid_career_lpa": "₹18 – ₹50+ LPA (Semiconductor Principal Engineers command top pay)",
            "psu_govt_scope": "ISRO, BEL, DRDO, BARC, AAI, BSNL, NTPC & Indian Engineering Services (ESE) via GATE EC",
        },
        "top_recruiters": [
            "Texas Instruments", "Qualcomm", "NVIDIA", "AMD", "Intel", "Samsung Semiconductor", "Bosch", "Siemens",
        ],
        "higher_studies": "M.Tech in VLSI / Microelectronics / Communication at IITs/IISc via GATE EC (huge placement ROI!).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Electronic Devices, Digital Circuits & Signals", [
                "Signals & Systems",
                "Electronic Devices & Semiconductor Physics",
                "Digital System Design (Combinational & Sequential)",
                "Network Theory & Circuit Analysis",
                "Data Structures & C/C++ Programming",
            ], ["Analog & Digital Electronics Lab", "DSA & C++ Lab"]),
            _sem(4, "Semester 4 — Analog Circuits, Microcontrollers & Communication", [
                "Analog Integrated Circuits & Op-Amps",
                "Principles of Analog & Digital Communication",
                "Microcontrollers & ARM Embedded Architecture",
                "Electromagnetic Field Theory & Transmission Lines",
                "Probability & Random Processes",
            ], ["Linear IC & PCB Design Lab", "8051 / ARM Microcontroller Interfacing Lab"]),
            _sem(5, "Semester 5 — DSP, Control Systems & Verilog HDL", [
                "Digital Signal Processing (DSP)",
                "Control Systems Engineering",
                "CMOS Digital VLSI Design & Verilog HDL",
                "Antennas & Wave Propagation",
                "Elective I (Operating Systems / DBMS / IoT Networks)",
            ], ["DSP & MATLAB Simulation Lab", "FPGA & Verilog RTL Lab"]),
            _sem(6, "Semester 6 — Wireless 5G, Embedded RTOS & Computer Networks", [
                "Cellular, 5G Wireless & Optical Fiber Communication",
                "Embedded Linux & Real-Time Operating Systems (RTOS)",
                "Computer Communication Networks",
                "Microwave & Radar Engineering",
                "Elective II (Machine Learning for Signal Processing / ASIC Verification)",
            ], ["RTOS & Embedded Systems Lab", "RF & Optical Comm Lab"]),
            _sem(7, "Semester 7 — SoC Architecture, Mixed-Signal VLSI & Capstone I", [
                "System-on-Chip (SoC) & Low-Power VLSI Design",
                "Image & Speech Signal Processing",
                "Automotive Electronics / Satellite Comm (Elective)",
                "Major B.Tech Project — Phase I",
            ], ["Cadence / EDA VLSI Layout Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Semiconductor / Software Internship & Capstone II", [
                "6-Month VLSI / Embedded / SDE Industry Internship",
                "Major B.Tech Project — Phase II",
            ], ["Industry Internship & Hardware Prototype Viva"]),
        ],
    },
    {
        "slug": "electronics-and-computer-engineering",
        "title": "Electronics & Computer Engineering / Electronics & Computer Science (ECS)",
        "short_code": "ECM / ECS",
        "domain_group": "Electronics, VLSI & Electrical",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160–164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CS", "EC"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 50, "math_pct": 20, "hardware_labs_pct": 20, "core_design_pct": 10},
        "overview": (
            "Modern 50:50 hybrid branch eliminating heavy RF/antenna theory from ENTC and replacing it with full "
            "CS software courses (DSA, OS, DBMS, CN, AI/ML) alongside VLSI & embedded systems."
        ),
        "sibling_difference": (
            "Significantly more coding-oriented than traditional ENTC/EE: ideal for students wanting CSE software jobs "
            "plus IoT/Edge-AI/Embedded hardware versatility."
        ),
        "ideal_for": [
            "Students who want CS software placements at Mumbai/Pune autonomous colleges when pure CS cutoffs close slightly higher",
        ],
        "think_twice_if": [
            "You want pure civil/mechanical/chemical plant engineering",
        ],
        "tools_and_technologies": [
            "C++ / Python / Java", "SQL", "Embedded C & RTOS", "Verilog / FPGA", "Linux", "Cloud & IoT",
        ],
        "career_roles": [
            "Software Development Engineer (SDE)",
            "Embedded Software & Edge-AI Engineer",
            "IoT & Firmware Architect",
            "VLSI Verification Engineer",
            "Full-Stack / Systems Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹17 LPA",
            "mid_career_lpa": "₹16 – ₹44 LPA",
            "psu_govt_scope": "Eligible to appear in either GATE CS or GATE EC based on career track",
        },
        "top_recruiters": [
            "KPIT", "Bosch", "Siemens", "Qualcomm", "Oracle", "JPMorgan Chase", "Capgemini", "TCS Digital",
        ],
        "higher_studies": "MS in CS or Computer Engineering (CE); M.Tech CSE or VLSI via GATE.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Data Structures, Digital Circuits & Electronic Devices", [
                "Data Structures & Algorithms",
                "Discrete Mathematics",
                "Analog & Digital Electronic Circuits",
                "Object-Oriented Programming",
                "Computer Organization & Architecture",
            ], ["DSA Lab", "Digital & Analog Circuits Lab"]),
            _sem(4, "Semester 4 — OS, DBMS & Microcontrollers", [
                "Operating Systems",
                "Database Management Systems",
                "Design & Analysis of Algorithms",
                "Microcontrollers & Embedded Interfacing",
                "Signals & Linear Systems",
            ], ["OS & SQL Lab", "ARM Microcontroller Lab"]),
            _sem(5, "Semester 5 — Computer Networks, VLSI & Software Engineering", [
                "Computer Networks",
                "CMOS VLSI Design & HDL",
                "Software Engineering & Cloud Basics",
                "Machine Learning",
                "Elective I (RTOS / Web Technologies)",
            ], ["Verilog FPGA Lab", "Networks & Full-Stack Mini-Project"]),
            _sem(6, "Semester 6 — Edge AI, IoT Systems & Cyber Security", [
                "Embedded Linux & Edge AI",
                "Information & Network Security",
                "Industrial IoT & Sensor Networks",
                "Deep Learning",
                "Elective II (Distributed Systems / SoC Testing)",
            ], ["Edge AI & IoT Lab", "Minor Hardware-Software Co-Design Project"]),
            _sem(7, "Semester 7 — Cloud-IoT Integration & Capstone I", [
                "Hardware-Software Co-Design",
                "Cloud Native Architecture (Elective)",
                "Capstone Project — Phase I",
            ], ["Co-Design Studio", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Industry Internship & Capstone II", [
                "6-Month Software / Embedded Industry Internship",
                "Capstone Project — Phase II",
            ], ["Internship & Final Viva"]),
        ],
    },
    {
        "slug": "vlsi-design-and-technology",
        "title": "Electronics Engineering (VLSI Design & Embedded Technology)",
        "short_code": "VLSI",
        "domain_group": "Electronics, VLSI & Electrical",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters — AICTE India Semiconductor Mission Track)",
        "gate_papers": ["EC (Electronics & Communication)", "EE"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 30, "math_pct": 25, "hardware_labs_pct": 35, "core_design_pct": 10},
        "overview": (
            "Specialized AICTE India-Semiconductor-Mission curriculum dedicated to IC fabrication, RTL design, "
            "SystemVerilog UVM verification, physical design, analog/mixed-signal ICs, and FPGA prototyping."
        ),
        "sibling_difference": (
            "Gives undergraduate students skills normally taught only in IIT M.Tech Microelectronics/VLSI programs, "
            "directly targeting Nvidia, Qualcomm, TI, Micron, Tata Electronics & AMD chip teams."
        ),
        "ideal_for": [
            "Students excited by how CPUs, GPUs, AI accelerators, and nanoscale chips are designed and verified",
        ],
        "think_twice_if": [
            "You only want web/app development and dislike semiconductor physics & digital timing",
        ],
        "tools_and_technologies": [
            "Verilog / SystemVerilog / UVM", "Cadence Virtuoso", "Synopsys Design Compiler", "TCL / Perl / Python", "SPICE", "FPGA",
        ],
        "career_roles": [
            "ASIC / RTL Design Engineer",
            "Design Verification (DV / UVM) Engineer",
            "Physical Design & STA Engineer",
            "Analog / Mixed-Signal Layout Engineer",
            "FPGA & Post-Silicon Validation Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹7 – ₹24 LPA (Global Chip MNCs: ₹20 – ₹45+ LPA)",
            "mid_career_lpa": "₹22 – ₹60+ LPA",
            "psu_govt_scope": "SCL Mohali (ISRO Semiconductor Complex), DRDO GAETEC, BEL & India Semiconductor Mission",
        },
        "top_recruiters": [
            "NVIDIA", "Qualcomm", "Texas Instruments", "AMD", "MediaTek", "Synopsys", "Cadence", "Tata Electronics",
        ],
        "higher_studies": "MS/PhD in Electrical & Computer Engineering (ECE) or M.Tech VLSI via GATE EC.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Semiconductor Physics & Digital Design", [
                "Semiconductor Device Physics & Models",
                "Digital Logic & RTL Fundamentals",
                "Network Analysis",
                "Signals & Systems",
                "C++ & Scripting (Python / TCL)",
            ], ["SPICE Device Simulation Lab", "Digital HDL Lab"]),
            _sem(4, "Semester 4 — CMOS Circuits, Analog ICs & Computer Architecture", [
                "CMOS Digital VLSI Circuits",
                "Analog CMOS Circuit Design",
                "Computer Architecture & RISC-V Processors",
                "Microfabrication & Cleanroom Process Technology",
                "Microcontrollers & Interfacing",
            ], ["CMOS Schematic & Layout Lab", "RISC-V Architecture Lab"]),
            _sem(5, "Semester 5 — Verilog/SystemVerilog, Timing & Verification", [
                "ASIC Design Flow & Logic Synthesis",
                "SystemVerilog & Functional Verification (UVM)",
                "Static Timing Analysis (STA)",
                "Embedded Systems & SoC Buses (AMBA AXI)",
                "Elective I (Memory Design / RFIC)",
            ], ["SystemVerilog Verification Lab", "Synthesis & STA Lab"]),
            _sem(6, "Semester 6 — Physical Design, DFT & Mixed-Signal ICs", [
                "VLSI Physical Design (Floorplanning, Placement, CTS & Routing)",
                "Design for Testability (DFT, Scan & BIST)",
                "Mixed-Signal IC Design (ADC / DAC / PLL)",
                "Hardware Accelerators for AI",
                "Elective II (Semiconductor Packaging & Reliability)",
            ], ["RTL-to-GDSII Physical Design Tapeout Lab", "DFT Lab"]),
            _sem(7, "Semester 7 — Low-Power SoC & Tapeout Capstone I", [
                "Low-Power VLSI & FinFET / Nanosheet Devices",
                "Post-Silicon Validation & ATE Testing",
                "Chip Tapeout Capstone — Phase I",
            ], ["Open-Source Sky130 / Commercial PDK Tapeout Studio"]),
            _sem(8, "Semester 8 — Semiconductor Industry Internship & Capstone II", [
                "6-Month Semiconductor / EDA Industry Internship",
                "Chip Tapeout Capstone — Phase II",
            ], ["Silicon Verification & Final Defense"]),
        ],
    },
    {
        "slug": "electrical-engineering",
        "title": "Electrical Engineering / Electrical & Electronics (EE / EEE)",
        "short_code": "EE / EEE",
        "domain_group": "Electronics, VLSI & Electrical",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["EE (Electrical Engineering)", "IN", "EC"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 22, "math_pct": 32, "hardware_labs_pct": 30, "core_design_pct": 16},
        "overview": (
            "Covers power generation, smart grids, EV power electronics & motor drives, control theory, high-voltage "
            "engineering, renewable energy systems, and analog/digital electronics."
        ),
        "sibling_difference": (
            "At IITs, EE includes VLSI, Signal Processing & ML alongside Power. At State CAP colleges, EE focuses more on "
            "Power Systems, EV Drives, Control & Automation, with massive PSU/Mahavitaran/MSEDCL/GATE opportunities."
        ),
        "ideal_for": [
            "Students targeting EV powertrains, renewable smart grids, core PSUs (NTPC/PGCIL), ESE, or IIT EE",
        ],
        "think_twice_if": [
            "You dislike vector calculus,phasors, differential equations, and electrical machine labs",
        ],
        "tools_and_technologies": [
            "MATLAB / Simulink", "ETAP / PSCAD", "PLC & SCADA", "Power Electronics / DSP Controllers", "Python", "SPICE",
        ],
        "career_roles": [
            "EV Powertrain & BMS Engineer",
            "Power Electronics & Drives Engineer",
            "Smart Grid & Renewable Energy Engineer",
            "PSU Executive Engineer (PGCIL, NTPC, BHEL, MSEDCL)",
            "Control, PLC/SCADA & Automation Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5 – ₹15 LPA (IIT EE / PSUs: ₹16 – ₹40+ LPA)",
            "mid_career_lpa": "₹14 – ₹38 LPA",
            "psu_govt_scope": "Highest PSU seat count via GATE EE — PGCIL, NTPC, ONGC, IOCL, BHEL, Mahagenco, Mahatransco & UPSC ESE",
        },
        "top_recruiters": [
            "Siemens", "ABB", "Schneider Electric", "Tata Power", "L&T Electrical", "Bajaj Auto (EV)", "Ather", "Texas Instruments",
        ],
        "higher_studies": "M.Tech in Power Electronics / VLSI / Control at IITs via GATE EE; MS in ECE/Energy Systems.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Network Analysis, DC Machines & Analog/Digital Electronics", [
                "Electrical Circuit Analysis & Synthesis",
                "Electrical Machines I (Transformers & DC Machines)",
                "Analog & Digital Electronics",
                "Electromagnetic Fields",
                "Numerical Methods & Python Programming",
            ], ["Electrical Machines Lab I", "Analog & Digital Circuits Lab"]),
            _sem(4, "Semester 4 — AC Machines, Power Systems I & Measurements", [
                "Electrical Machines II (Synchronous & Induction Motors)",
                "Power Generation, Transmission & Distribution",
                "Electrical & Electronic Measurements",
                "Signals & Systems",
                "Microcontrollers & DSP Processors",
            ], ["AC Machines Lab II", "Measurements & Microcontroller Lab"]),
            _sem(5, "Semester 5 — Power Electronics, Control Systems & Power Analysis", [
                "Power Electronics (Converters, Inverters & Choppers)",
                "Linear & Digital Control Systems",
                "Power System Analysis (Load Flow & Faults)",
                "Switchgear & Power System Protection",
                "Elective I (Data Structures / IoT Smart Metering)",
            ], ["Power Electronics Lab", "Control Systems & Relay Protection Lab"]),
            _sem(6, "Semester 6 — Electric Drives, EV Systems & High Voltage", [
                "Electric Motor Drives & EV Traction Control",
                "High Voltage Engineering",
                "Solar PV, Wind & Smart Microgrid Systems",
                "PLC, SCADA & Industrial Automation",
                "Elective II (Battery Management Systems / Embedded C)",
            ], ["EV Drives & Simulink Lab", "PLC & Smart Grid Lab"]),
            _sem(7, "Semester 7 — Power System Operation, FACTS & Capstone I", [
                "Power System Stability, HVDC & FACTS",
                "Energy Auditing & Smart Grid Economics",
                "AI in Power & Control (Elective)",
                "Capstone Project — Phase I",
            ], ["ETAP Power System Simulation Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Core / EV / PSU Internship & Capstone II", [
                "6-Month Core Electrical / EV Industry Internship",
                "Capstone Project — Phase II",
            ], ["Industry Internship & Hardware Project Defense"]),
        ],
    },
    {
        "slug": "mechanical-engineering",
        "title": "Mechanical Engineering (Including Sandwich Pattern)",
        "short_code": "MECH",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["ME (Mechanical Engineering)", "XE (Engineering Sciences)", "PI"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 15, "math_pct": 28, "hardware_labs_pct": 27, "core_design_pct": 30},
        "overview": (
            "The broadest physical engineering discipline spanning solid mechanics, CAD/CAE simulation, thermodynamics, "
            "fluid dynamics, heat transfer, robotics, EV thermal management, and smart manufacturing."
        ),
        "sibling_difference": (
            "Mechanical [Sandwich] (offered at COEP/PVG/etc.) embeds two 6-month paid industrial training semesters inside "
            "top Pune manufacturing/automotive plants while graduating in the same 4 years!"
        ),
        "ideal_for": [
            "Students passionate about machines, automotive/aerospace R&D, robotics, CAD/FEA simulation, or PSUs",
        ],
        "think_twice_if": [
            "You expect pure remote IT work from Day 1 without learning simulation/coding or core R&D skills",
        ],
        "tools_and_technologies": [
            "SolidWorks / CATIA / Creo", "ANSYS (FEA & CFD)", "AutoCAD", "MATLAB", "CNC / 3D Additive Manufacturing", "Python",
        ],
        "career_roles": [
            "Mechanical R&D & Product Design Engineer",
            "FEA / CFD Simulation & Thermal Engineer (EV / Aero)",
            "Automotive Powertrain & Vehicle Dynamics Engineer",
            "Robotics & Manufacturing Automation Engineer",
            "PSU Officer (ONGC, IOCL, BARC, NTPC, HPCL, DRDO)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹4.5 – ₹12 LPA (COEP/VJTI/IIT/PSUs: ₹10 – ₹24 LPA)",
            "mid_career_lpa": "₹12 – ₹32 LPA",
            "psu_govt_scope": "Top PSU recruitment via GATE ME (ONGC, IOCL, BPCL, GAIL, BARC, ISRO, Railways/IRMS)",
        },
        "top_recruiters": [
            "Bajaj Auto", "Tata Motors", "Mahindra & Mahindra", "Mercedes-Benz R&D", "Cummins", "L&T", "Dassault Systèmes", "Godrej",
        ],
        "higher_studies": "MS in Robotics / Automotive / Aerospace (Germany/US), M.Tech Design/Thermal at IITs, MBA Operations (NITIE/IIM Mumbai).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Strength of Materials, Thermodynamics & Materials", [
                "Strength of Materials (Solid Mechanics)",
                "Engineering Thermodynamics",
                "Materials Science & Metallurgy",
                "Manufacturing Processes (Casting, Welding & Forming)",
                "3D Computer-Aided Machine Drawing",
            ], ["Strength of Materials Testing Lab", "3D CAD Modeling (SolidWorks/Creo) Lab"]),
            _sem(4, "Semester 4 — Fluid Mechanics, Kinematics & Machining", [
                "Fluid Mechanics & Hydraulic Machines",
                "Kinematics of Machinery (Mechanisms & Cams)",
                "Applied Thermodynamics (IC Engines, Turbines & Compressors)",
                "Theory of Metal Cutting & CNC Machining",
                "Numerical & Statistical Methods",
            ], ["Fluid Mechanics & Turbomachinery Lab", "CNC & Metrology Lab"]),
            _sem(5, "Semester 5 — Heat Transfer, Machine Design I & Dynamics", [
                "Heat & Mass Transfer",
                "Design of Machine Elements I",
                "Dynamics of Machinery & Vibrations",
                "Mechatronics & Industrial Sensors",
                "Elective I (Additive Manufacturing / Composite Materials)",
            ], ["Heat Transfer Lab", "Dynamics & Vibration Measurement Lab"]),
            _sem(6, "Semester 6 — FEA, CAD/CAM, HVAC & Machine Design II", [
                "Finite Element Analysis (FEA)",
                "Design of Transmission Systems (Gears, Bearings & Drives)",
                "Refrigeration, Air Conditioning & EV Battery Thermal Management",
                "CAD/CAM & CIM Automation",
                "Elective II (Computational Fluid Dynamics - CFD / Robotics)",
            ], ["ANSYS FEA & CFD Simulation Lab", "RAC & Thermal Engineering Lab"]),
            _sem(7, "Semester 7 — Industrial Engineering, Robotics & Capstone I", [
                "Operations Research & Supply Chain Optimization",
                "Automobile & Electric Vehicle Engineering",
                "Industrial Robotics & Digital Twin Systems",
                "Major Design Capstone — Phase I (BAJA / Formula Student / R&D)",
            ], ["Robotics & Pneumatics/Hydraulics Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — OEM / R&D Internship & Capstone II", [
                "6-Month Automotive / Core R&D Industry Internship",
                "Major Design Capstone — Phase II",
            ], ["Prototype Testing & Final Viva"]),
        ],
    },
    {
        "slug": "robotics-automation-mechatronics",
        "title": "Automation & Robotics / Mechatronics Engineering",
        "short_code": "ROBOTICS",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["ME", "EC", "IN", "XE"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 35, "math_pct": 22, "hardware_labs_pct": 25, "core_design_pct": 18},
        "overview": (
            "Interdisciplinary fusion of mechanical kinematics, embedded electronics, control theory, ROS2 software, "
            "computer vision, and Industry 4.0 factory automation."
        ),
        "sibling_difference": (
            "Bridges Mechanical, Electronics, and AI: ideal for autonomous mobile robots, drones, surgical/industrial arms, "
            "and EV smart systems."
        ),
        "ideal_for": [
            "Hands-on builders who love robotics clubs, drones, ROS, embedded microcontrollers, and physical AI",
        ],
        "think_twice_if": [
            "You want a purely theoretical or non-technical curriculum",
        ],
        "tools_and_technologies": [
            "ROS / ROS2 (Robot Operating System)", "C++ / Python", "MATLAB / Simulink", "SolidWorks", "PLC & Industrial Arms (ABB/Fanuc)", "OpenCV",
        ],
        "career_roles": [
            "Robotics Software & Autonomy Engineer (ROS2 / SLAM)",
            "Mechatronics & Control Systems Engineer",
            "Industrial Automation & Smart Factory Engineer",
            "Drone / UAV Flight Control Engineer",
            "Embedded Vision Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5 – ₹16 LPA",
            "mid_career_lpa": "₹14 – ₹38 LPA",
            "psu_govt_scope": "DRDO Robotics (CAIR/R&DE Pune), ISRO Inertial Systems, BARC Division of Remote Handling",
        },
        "top_recruiters": [
            "ABB Robotics", "Fanuc", "Siemens", "Bosch", "GreyOrange", "Addverb Technologies", "Tata Elxsi", "KPIT",
        ],
        "higher_studies": "MS in Robotics / Autonomous Systems (CMU, ETH, TU Munich, RWTH Aachen); M.Tech Robotics at IITs.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Mechanics, Electronics & Python/C++", [
                "Strength of Materials & Mechanisms",
                "Analog & Digital Electronics",
                "Sensors, Transducers & Signal Conditioning",
                "Data Structures & C++/Python",
                "Linear Algebra & Differential Equations",
            ], ["Sensors & Electronics Lab", "C++ & Python Programming Lab"]),
            _sem(4, "Semester 4 — Kinematics, Microcontrollers & Actuators", [
                "Robot Kinematics & Dynamics",
                "Microcontrollers & Embedded Interfacing",
                "Electrical Drives, Servo & Stepper Actuators",
                "Hydraulics & Pneumatics Control",
                "3D CAD & Mechanism Simulation",
            ], ["Microcontroller & Motor Control Lab", "Pneumatics/Hydraulics & CAD Lab"]),
            _sem(5, "Semester 5 — Control Theory, ROS & PLC Automation", [
                "Modern Control Systems & State-Space Design",
                "Robot Operating System (ROS2) & Motion Planning",
                "PLC, SCADA & Industrial Networking",
                "Machine Vision & Image Processing",
                "Elective I (Additive Manufacturing / Drone Aerodynamics)",
            ], ["ROS2 & Gazebo Simulation Lab", "PLC & Industrial Manipulator Lab"]),
            _sem(6, "Semester 6 — Autonomous Navigation (SLAM), AI & Embedded RTOS", [
                "Autonomous Mobile Robots, LiDAR & SLAM",
                "Machine Learning & Reinforcement Learning for Robotics",
                "Real-Time Embedded Systems (RTOS)",
                "Finite Element Analysis for Mechatronic Structures",
                "Elective II (Human-Robot Interaction / Medical Robotics)",
            ], ["Autonomous Robot Navigation Lab", "Computer Vision & Edge AI Lab"]),
            _sem(7, "Semester 7 — Digital Twins, Swarm/Cobots & Capstone I", [
                "Collaborative Robots (Cobots) & Safety Standards",
                "Industry 4.0 & Cyber-Physical Systems",
                "Robotics Capstone — Phase I",
            ], ["Mechatronics Integration Studio", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Robotics / Automation Internship & Capstone II", [
                "6-Month Robotics / Automotive / Factory Automation Internship",
                "Robotics Capstone — Phase II",
            ], ["Live Robot Demonstration & Viva"]),
        ],
    },
    {
        "slug": "civil-engineering",
        "title": "Civil, Structural & Environmental Engineering",
        "short_code": "CIVIL",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CE (Civil Engineering)", "ES (Environmental Science & Engg)", "GE (Geomatics)"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 10, "math_pct": 26, "hardware_labs_pct": 28, "core_design_pct": 36},
        "overview": (
            "Designs and builds skyscrapers, metro rail networks, expressways, bridges, dams, smart urban infrastructure, "
            "water treatment plants, and earthquake-resistant structures."
        ),
        "sibling_difference": (
            "Unmatched Class-1 Government Gazette Officer opportunities (UPSC ESE/IES, MPSC Maharashtra Engineering Services "
            "PWD & Water Resources, NHAI, Metro Corporations) plus construction & real-estate entrepreneurship."
        ),
        "ideal_for": [
            "Students targeting Class-1 Govt Engineering Services (MPSC MES / UPSC ESE), infrastructure giants, or structural consulting",
        ],
        "think_twice_if": [
            "You dislike site supervision, structural mechanics, or surveying fieldwork",
        ],
        "tools_and_technologies": [
            "AutoCAD Civil 3D", "STAAD.Pro / ETABS", "Revit BIM (Building Information Modeling)", "Primavera P6 / MS Project", "ArcGIS / Total Station",
        ],
        "career_roles": [
            "Structural Design Engineer (High-Rise & Bridges)",
            "Class-1 Asst. Executive Engineer (MPSC PWD / WRD / UPSC CPWD)",
            "BIM (Building Information Modeling) & Digital Construction Specialist",
            "Transportation, Metro & Highway Engineer",
            "Construction Project Manager",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹4 – ₹10 LPA (L&T / IIT / PSUs / Govt Class-1: ₹9 – ₹18 LPA + perks)",
            "mid_career_lpa": "₹12 – ₹30+ LPA (Independent contractors/consultants scale much higher)",
            "psu_govt_scope": "Largest Govt Class-1 gazetted intake in India via MPSC MES, UPSC ESE, NHAI, NBCC, RITES, IRCON & BMC/PMC",
        },
        "top_recruiters": [
            "Larsen & Toubro (L&T)", "Afcons", "Shapoorji Pallonji", "Tata Projects", "WSP", "AECOM", "Godrej Properties", "MahaMetro",
        ],
        "higher_studies": "M.Tech Structural / Geotechnical / Construction Mgmt (NICMAR / IITs); MPSC / UPSC Civil & Engg Services.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Strength of Materials, Surveying & Building Tech", [
                "Mechanics of Solids / Strength of Materials",
                "Building Materials & Concrete Technology",
                "Geomatics & Modern Surveying (Total Station, GPS & LiDAR)",
                "Fluid Mechanics",
                "Engineering Geology",
            ], ["Concrete & Material Testing Lab", "Digital Surveying Field Camp"]),
            _sem(4, "Semester 4 — Structural Analysis I, Geotech & Hydraulics", [
                "Structural Analysis I (Determinate & Indeterminate Structures)",
                "Geotechnical Engineering & Soil Mechanics",
                "Open Channel Hydraulics & Hydrology",
                "Building Planning, CAD & BIM Basics",
                "Environmental Engineering I (Water Supply & Treatment)",
            ], ["Soil Mechanics Lab", "Revit BIM & Civil CAD Lab"]),
            _sem(5, "Semester 5 — RCC Design, Transportation & Foundation Engg", [
                "Design of Reinforced Concrete Structures (IS 456)",
                "Foundation Engineering",
                "Transportation, Highway & Pavement Engineering",
                "Structural Analysis II (Matrix & Stiffness Methods)",
                "Environmental Engineering II (Wastewater & Solid Waste)",
            ], ["Highway & Bitumen Lab", "Environmental Water Quality Lab"]),
            _sem(6, "Semester 6 — Steel Structures, Estimation & Project Mgmt", [
                "Design of Steel Structures (IS 800)",
                "Quantity Surveying, Contracts, Tendering & Valuation",
                "Construction Project Management (CPM/PERT & Primavera)",
                "Water Resources & Irrigation Engineering",
                "Elective I (Metro & Railway Engg / Green Buildings)",
            ], ["STAAD.Pro / ETABS Structural Design Lab", "Estimation & Tendering Studio"]),
            _sem(7, "Semester 7 — Prestressed Concrete, Earthquake Design & Capstone I", [
                "Earthquake-Resistant Structural Design (IS 1893)",
                "Prestressed Concrete & Bridge Engineering",
                "GIS & Remote Sensing in Infrastructure (Elective)",
                "Major Infrastructure Capstone — Phase I",
            ], ["Dynamic Structural Modeling Lab", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Site / Structural Consulting Internship & Capstone II", [
                "6-Month Infrastructure / BIM / Govt PWD Internship",
                "Major Infrastructure Capstone — Phase II",
            ], ["Project Report & Structural Viva"]),
        ],
    },
    {
        "slug": "chemical-and-petrochemical",
        "title": "Chemical & Petrochemical Engineering",
        "short_code": "CHEM",
        "domain_group": "Chemical, Materials, Bio & Special",
        "degree_types": ["B.E.", "B.Tech", "B.Chem.Engg (ICT Mumbai)"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["CH (Chemical Engineering)", "PE"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 14, "math_pct": 34, "hardware_labs_pct": 24, "core_design_pct": 28},
        "overview": (
            "Applies mass/energy balances, thermodynamics, fluid transport, reaction kinetics, and process control to scale "
            "up green hydrogen, battery materials, pharmaceuticals, petrochemicals, semiconductors, and FMCG manufacturing."
        ),
        "sibling_difference": (
            "Contrary to myth, Chemical Engineering is 80% Physics & Differential Equations (fluid flow, heat/mass transfer, "
            "reactor design) and only ~20% Chemistry! ICT Mumbai & IIT Bombay are global powerhouses."
        ),
        "ideal_for": [
            "Students strong in physical chemistry, calculus, thermodynamics, energy transition, or aiming for ONGC/IOCL/Reliance/HUL",
        ],
        "think_twice_if": [
            "You think Chemical Engineering is purely memorizing organic chemistry reactions",
        ],
        "tools_and_technologies": [
            "Aspen Plus / Aspen HYSYS", "MATLAB", "ANSYS Fluent (CFD)", "COMSOL Multiphysics", "Python", "DCS Process Control",
        ],
        "career_roles": [
            "Process Design & Simulation Engineer",
            "Green Hydrogen, Battery & Clean-Energy Engineer",
            "PSU Refinery & Petrochemical Officer (IOCL, BPCL, HPCL, ONGC, GAIL)",
            "FMCG & Pharmaceutical Supply/Process Engineer",
            "Process Safety & Sustainability Consultant",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5.5 – ₹14 LPA (ICT Mumbai / IITs / PSUs / HUL: ₹12 – ₹28 LPA)",
            "mid_career_lpa": "₹15 – ₹38 LPA",
            "psu_govt_scope": "Exceptional GATE CH ratio for IOCL, ONGC, BPCL, HPCL, GAIL, BARC & NFC",
        },
        "top_recruiters": [
            "Reliance Industries", "Hindustan Unilever (HUL)", "ExxonMobil", "Shell", "BPCL", "Asian Paints", "Dr. Reddy's", "Honeywell UOP",
        ],
        "higher_studies": "World-leading MS/PhD fellowships in Chemical/Materials/Energy Engineering in US & Europe; M.Tech via GATE CH.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Process Calculations, Fluid Flow & Thermodynamics I", [
                "Material & Energy Balance Computations",
                "Chemical Engineering Fluid Mechanics",
                "Chemical Engineering Thermodynamics I",
                "Physical & Organic Process Chemistry",
                "Mechanical Operations (Particle & Separation Tech)",
            ], ["Fluid Flow & Mechanical Operations Lab", "Process Chemistry Lab"]),
            _sem(4, "Semester 4 — Heat Transfer, Mass Transfer I & Thermodynamics II", [
                "Process Heat Transfer & Heat Exchanger Design",
                "Mass Transfer I (Diffusion, Absorption & Extraction)",
                "Chemical Engineering Thermodynamics II (Phase & Reaction Equilibria)",
                "Numerical Methods in Chemical Engineering",
                "Materials of Construction & Corrosion",
            ], ["Heat Transfer Lab", "Numerical Computing (MATLAB/Python) Lab"]),
            _sem(5, "Semester 5 — Chemical Reaction Engineering & Mass Transfer II", [
                "Chemical Reaction Engineering I (Ideal & Non-Ideal Reactors)",
                "Mass Transfer II (Distillation, Drying & Membrane Separation)",
                "Process Instrumentation & Control",
                "Chemical Process Technology",
                "Elective I (Polymer Tech / Petrochemical Processes)",
            ], ["Mass Transfer Lab", "Reaction Kinetics & Process Control Lab"]),
            _sem(6, "Semester 6 — Heterogeneous Catalysis, Plant Design & Safety", [
                "Chemical Reaction Engineering II (Catalysis & Multiphase Reactors)",
                "Process Equipment Design & Drawing",
                "Plant Design, Process Economics & Optimization",
                "Chemical Process Safety & HAZOP Analysis",
                "Elective II (Green Hydrogen, Fuel Cells & Battery Tech)",
            ], ["Aspen Plus / HYSYS Process Simulation Lab", "Equipment Design Studio"]),
            _sem(7, "Semester 7 — Transport Phenomena, Biochemical Engg & Plant Project I", [
                "Transport Phenomena (Momentum, Heat & Mass)",
                "Biochemical & Pharmaceutical Process Engineering",
                "Plant Design Capstone Project — Phase I",
            ], ["CFD & Bioprocess Lab", "Plant Design Phase I"]),
            _sem(8, "Semester 8 — Refinery / R&D Internship & Plant Design II", [
                "6-Month Process Industry / R&D Internship",
                "Plant Design Capstone Project — Phase II",
            ], ["Complete Plant Feasibility & HAZOP Defense"]),
        ],
    },
    {
        "slug": "mathematics-and-computing",
        "title": "Mathematics and Computing (MnC)",
        "short_code": "MnC",
        "domain_group": "Interdisciplinary, Maths & Architecture",
        "degree_types": ["B.Tech", "BS", "Integrated M.Sc. / Dual Degree"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters — Premier IIT/NIT/IIIT Branch)",
        "gate_papers": ["CS", "DA", "MA (Mathematics)", "ST"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 45, "math_pct": 45, "hardware_labs_pct": 2, "core_design_pct": 8},
        "overview": (
            "Elite IIT/NIT/IIIT program blending pure & applied mathematics, stochastic calculus, optimization, "
            "algorithms, cryptography, quantitative finance, and deep learning."
        ),
        "sibling_difference": (
            "Second-highest closing rank after CSE at IIT Delhi, IIT Guwahati, IIT BHU, IIT Hyderabad & top NITs! "
            "Preferred #1 target for High-Frequency Trading (HFT), Quant Research, AI Research, and top SDE roles."
        ),
        "ideal_for": [
            "JEE toppers who love rigorous mathematics, probability, algorithms, quantitative trading, and AI research",
        ],
        "think_twice_if": [
            "You dislike proof-based abstract algebra, real analysis, or stochastic calculus",
        ],
        "tools_and_technologies": [
            "C++ (Low-Latency)", "Python", "PyTorch / JAX", "R", "MATLAB", "SQL", "CUDA",
        ],
        "career_roles": [
            "Quantitative Researcher / HFT Quant Developer",
            "Machine Learning & AI Research Scientist",
            "Software Development Engineer (SDE)",
            "Derivatives & Algorithmic Trading Strategist",
            "Cryptography & Security Researcher",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹16 – ₹60+ LPA (HFTs & Global Banks at IITs/NITs pay top-of-market packages)",
            "mid_career_lpa": "₹30 – ₹80+ LPA",
            "psu_govt_scope": "DRDO SAG (Cryptography), ISRO, RBI DSIM & Academic PhD tracks",
        },
        "top_recruiters": [
            "Jane Street", "Tower Research", "Quadeye", "Goldman Sachs", "D.E. Shaw", "Google", "Microsoft", "JP Morgan Quant",
        ],
        "higher_studies": "PhD/MS in Financial Engineering (MFE), CS, Operations Research, or Applied Math at top global universities.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Real Analysis, Linear Algebra & Data Structures", [
                "Real & Complex Analysis",
                "Advanced Linear Algebra",
                "Data Structures & Algorithms",
                "Discrete Mathematics & Graph Theory",
                "Probability Theory",
            ], ["DSA in C++ Lab", "Computational Linear Algebra Lab"]),
            _sem(4, "Semester 4 — Stochastic Processes, Optimization & OS/DBMS", [
                "Stochastic Processes & Markov Chains",
                "Design & Analysis of Algorithms",
                "Linear & Convex Optimization",
                "Operating Systems",
                "Database Management Systems",
            ], ["Optimization & Monte-Carlo Simulation Lab", "OS & DBMS Lab"]),
            _sem(5, "Semester 5 — Numerical PDEs, Statistical Inference & Theory of Computation", [
                "Statistical Inference & Multivariate Analysis",
                "Numerical Analysis & Scientific Computing",
                "Theory of Computation",
                "Modern Algebra & Number Theory",
                "Computer Networks",
            ], ["Scientific Computing & Parallel C++ Lab", "Statistical Inference Lab"]),
            _sem(6, "Semester 6 — Financial Mathematics, Machine Learning & Cryptography", [
                "Financial Engineering & Stochastic Calculus (Black-Scholes)",
                "Machine Learning & Probabilistic Graphical Models",
                "Cryptography & Coding Theory",
                "Compiler / Distributed Systems (Elective)",
            ], ["Quant Finance & Algorithmic Backtesting Lab", "ML Lab"]),
            _sem(7, "Semester 7 — Deep Learning, High-Performance Computing & Thesis I", [
                "Deep Learning & Reinforcement Learning",
                "GPU & High-Performance Scientific Computing",
                "Game Theory & Mechanism Design (Elective)",
                "B.Tech Research Project — Phase I",
            ], ["GPU/JAX Computing Lab", "Research Thesis I"]),
            _sem(8, "Semester 8 — Quant / AI / SDE Internship & Thesis II", [
                "Quant / Software / Research Internship",
                "B.Tech Research Project — Phase II",
            ], ["Final Thesis Defense"]),
        ],
    },
    {
        "slug": "aerospace-and-aeronautical",
        "title": "Aerospace & Aeronautical Engineering",
        "short_code": "AERO",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech", "Dual Degree (IIT Bombay / IIT Madras / IIT Kharagpur / IIT Kanpur)"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["AE (Aerospace Engineering)", "ME", "XE"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 22, "math_pct": 36, "hardware_labs_pct": 20, "core_design_pct": 22},
        "overview": (
            "Covers subsonic/supersonic aerodynamics, jet & rocket propulsion, orbital mechanics, lightweight composite "
            "structures, avionics flight control, and UAV/drone engineering."
        ),
        "sibling_difference": (
            "Aeronautical focuses on atmospheric aircraft & UAVs; Aerospace covers both aircraft AND space launch vehicles/satellites."
        ),
        "ideal_for": [
            "Students passionate about aircraft, rockets, ISRO/DRDO, private space-tech startups, CFD, and UAV autonomy",
        ],
        "think_twice_if": [
            "You dislike partial differential equations, fluid mechanics, and control dynamics",
        ],
        "tools_and_technologies": [
            "ANSYS Fluent (CFD)", "NASTRAN / ABAQUS", "CATIA V5", "MATLAB / Simulink", "XFLR5", "Python / C++",
        ],
        "career_roles": [
            "Aerodynamics & CFD Engineer",
            "Propulsion & Gas Turbine Engineer",
            "Flight Mechanics, GNC (Guidance, Navigation & Control) Engineer",
            "Aerospace Structural & Composites Analyst",
            "UAV / Space-Tech Systems Engineer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹16 LPA (IIT Aero / Airbus / Boeing / ISRO: ₹14 – ₹30+ LPA)",
            "mid_career_lpa": "₹16 – ₹42 LPA",
            "psu_govt_scope": "ISRO, HAL, DRDO (ADA, ADE, GTRE, DRDL), NAL & DGCA",
        },
        "top_recruiters": [
            "Airbus India", "Boeing", "GE Aerospace", "Rolls-Royce", "HAL", "Skyroot Aerospace", "Agnikul Cosmos", "ideaForge",
        ],
        "higher_studies": "MS/PhD in Aerospace/CFD/GNC; M.Tech Aerospace at IIT Bombay/Madras/Kanpur/IISc via GATE AE.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Fluid Mechanics, Solid Mechanics & Thermodynamics", [
                "Incompressible Fluid Mechanics",
                "Mechanics of Aerospace Solids",
                "Engineering Thermodynamics",
                "Introduction to Flight & Atmosphere",
                "Numerical Methods & Python/MATLAB",
            ], ["Subsonic Wind Tunnel Lab I", "Structures & Materials Lab"]),
            _sem(4, "Semester 4 — Aerodynamics I, Aerospace Structures & Propulsion I", [
                "Aerodynamics I (Airfoil & Finite Wing Theory)",
                "Aerospace Thin-Walled Structures",
                "Aircraft & Rocket Propulsion I",
                "Materials & Composite Structures",
                "Signals & Flight Instrumentation",
            ], ["Wind Tunnel Testing Lab II", "CATIA Aerospace CAD Lab"]),
            _sem(5, "Semester 5 — Compressible Gas Dynamics, Flight Mechanics & Propulsion II", [
                "Compressible & Supersonic Aerodynamics",
                "Flight Mechanics: Performance & Static Stability",
                "Jet Engines, Turbomachinery & Rocket Propulsion II",
                "Finite Element Methods in Aero Structures",
                "Automatic Control Systems",
            ], ["Supersonic / Schlieren Flow Lab", "Propulsion & Combustion Lab"]),
            _sem(6, "Semester 6 — Spaceflight Mechanics, CFD, Avionics & Dynamic Stability", [
                "Flight Dynamic Stability & Autopilot Control",
                "Orbital Mechanics & Spacecraft Attitude Dynamics",
                "Computational Fluid Dynamics (CFD)",
                "Avionics, Navigation & Radar Systems",
                "Elective I (UAV / Drone Design & Autonomy)",
            ], ["CFD Simulation Lab", "Flight Simulator & Avionics Lab"]),
            _sem(7, "Semester 7 — Aeroelasticity, Hypersonics & Aircraft/Rocket Design I", [
                "Aeroelasticity & Structural Vibrations",
                "Aircraft / Launch Vehicle Conceptual Design — Phase I",
                "Hypersonic Flow / Satellite Systems (Elective)",
            ], ["Conceptual Aircraft Design Studio I"]),
            _sem(8, "Semester 8 — Aerospace R&D Internship & Design Capstone II", [
                "6-Month Aerospace / Defence / UAV Internship",
                "Aircraft / Launch Vehicle Design — Phase II",
            ], ["Design Review & Wind-Tunnel / UAV Flight Defense"]),
        ],
    },
    {
        "slug": "instrumentation-and-control",
        "title": "Instrumentation & Control Engineering",
        "short_code": "INSTR",
        "domain_group": "Electronics, VLSI & Electrical",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["IN (Instrumentation Engineering)", "EC", "EE"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 28, "math_pct": 26, "hardware_labs_pct": 30, "core_design_pct": 16},
        "overview": (
            "Specializes in industrial sensors, precision measurement electronics, PLC/DCS/SCADA refinery & plant "
            "automation, control theory, biomedical instruments, and embedded IoT."
        ),
        "sibling_difference": (
            "Hidden gem at COEP Pune, Cummins Pune & NIT Trichy: smaller batch sizes, nearly 85%+ placement rates across "
            "both global automation/EPC firms (Honeywell, Emerson, Yokogawa) AND campus software companies!"
        ),
        "ideal_for": [
            "Students seeking Tier-1 college brand (COEP / Cummins / NITs) at accessible cutoffs with strong software + automation placements",
        ],
        "think_twice_if": [
            "You want pure structural civil construction",
        ],
        "tools_and_technologies": [
            "LabVIEW", "PLC / DCS / SCADA", "MATLAB / Simulink", "Embedded C / Python", "HART / Fieldbus Industrial IoT",
        ],
        "career_roles": [
            "Control & Instrumentation (C&I) Automation Engineer",
            "DCS / PLC Systems Engineer",
            "Embedded & Test Validation Engineer",
            "Software Development Engineer",
            "PSU Instrumentation Officer (ONGC, IOCL, GAIL, HPCL via GATE IN)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5.5 – ₹15 LPA (COEP/Cummins/NIT Trichy: ₹9 – ₹22 LPA)",
            "mid_career_lpa": "₹14 – ₹36 LPA",
            "psu_govt_scope": "Dedicated GATE 'IN' paper with low competition and direct ONGC, IOCL, GAIL, BHEL, NALCO recruitment",
        },
        "top_recruiters": [
            "Honeywell Automation", "Emerson", "Yokogawa", "Schneider Electric", "Rockwell Automation", "Siemens", "Reliance",
        ],
        "higher_studies": "M.Tech Control / VLSI / AI at IITs via GATE IN; MS in Robotics & Control.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Sensors, Analog Circuits & Network Theory", [
                "Sensors & Transducers",
                "Linear Integrated Circuits & Signal Conditioning",
                "Digital Electronics",
                "Circuit Theory & Electrical Measurements",
                "Data Structures & Python/C++",
            ], ["Transducers & Measurement Lab", "Analog/Digital Circuits Lab"]),
            _sem(4, "Semester 4 — Control Systems, Microcontrollers & Signals", [
                "Feedback Control Systems",
                "Microcontrollers & Embedded Systems",
                "Signals & Digital Signal Processing",
                "Industrial Electronic Instrumentation",
                "Pneumatic & Hydraulic Actuators",
            ], ["Control Systems Lab", "Microcontroller & LabVIEW Lab"]),
            _sem(5, "Semester 5 — Process Control, Analytical & Biomedical Instruments", [
                "Process Loop Control (PID, Cascade & Feedforward)",
                "Analytical & Optical Instrumentation",
                "Biomedical Instrumentation",
                "Power Electronics & Drives",
                "Elective I (DBMS / Computer Networks)",
            ], ["Process Control Loop Lab", "Biomedical & Analytical Lab"]),
            _sem(6, "Semester 6 — PLC, DCS, SCADA & Modern Control", [
                "Industrial Automation: PLC, SCADA & DCS",
                "State-Space & Optimal Control",
                "Industrial Data Networks & IIoT",
                "Machine Learning for Fault Diagnostics",
                "Elective II (Robotics / Smart Sensors)",
            ], ["DCS & PLC Automation Lab", "IIoT & Smart Sensor Project"]),
            _sem(7, "Semester 7 — Project Engineering (P&ID) & Capstone I", [
                "Instrumentation Project Engineering (P&ID, Safety SIS & SIL)",
                "Autonomous Control Systems (Elective)",
                "Capstone Project — Phase I",
            ], ["P&ID Engineering Studio", "Capstone Phase I"]),
            _sem(8, "Semester 8 — Automation / Software Internship & Capstone II", [
                "6-Month Automation / EPC / Software Industry Internship",
                "Capstone Project — Phase II",
            ], ["Internship & Final Viva"]),
        ],
    },
    {
        "slug": "production-and-industrial",
        "title": "Production, Manufacturing & Industrial Engineering",
        "short_code": "PROD / PIE",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["PI (Production & Industrial Engineering)", "ME"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 18, "math_pct": 28, "hardware_labs_pct": 22, "core_design_pct": 32},
        "overview": (
            "Combines precision manufacturing, robotics/CNC, CAD/CAM, Lean Six-Sigma quality engineering, operations "
            "research, supply-chain analytics, and industrial management."
        ),
        "sibling_difference": (
            "Lighter on fluid/thermal theory than Mechanical and much heavier on Operations Research, Supply Chain, "
            "Data Analytics & Management — making PIE/Production graduates favorites for FMCG, Consulting & MBA!"
        ),
        "ideal_for": [
            "Students eyeing Supply Chain, Operations Consulting, Analytics, Manufacturing R&D, or IIM Mumbai / MBA",
        ],
        "think_twice_if": [
            "You only want pure chip semiconductor physics",
        ],
        "tools_and_technologies": [
            "Python / SQL / PowerBI", "SAP ERP", "Arena / AnyLogic Simulation", "SolidWorks / Mastercam", "Six-Sigma Minitab",
        ],
        "career_roles": [
            "Supply Chain & Operations Analyst",
            "Manufacturing & Process Excellence Engineer",
            "Management / Strategy Consultant",
            "Quality & Six-Sigma Reliability Engineer",
            "Product / Data Analyst",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5.5 – ₹15 LPA (VJTI / COEP Mfg / IIT-NIT PIE: ₹10 – ₹24 LPA)",
            "mid_career_lpa": "₹15 – ₹40 LPA",
            "psu_govt_scope": "GATE PI & ME for BHEL, HAL, BEL, IOCL & IIM Mumbai (formerly NITIE) PGDIE/MBA",
        },
        "top_recruiters": [
            "P&G", "HUL", "Asian Paints", "Flipkart Supply Chain", "Amazon Operations", "Deloitte", "Bajaj Auto", "Tata Motors",
        ],
        "higher_studies": "MBA in Operations/Supply Chain (IIMs / ISB), MS in Industrial Engineering & Operations Research (IEOR).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Manufacturing Processes, Mechanics & Metrology", [
                "Strength of Materials",
                "Foundry, Forming & Joining Technology",
                "Engineering Metrology & Quality Inspection",
                "Materials & Metallurgy",
                "Probability & Applied Statistics",
            ], ["Metrology & Precision Measurement Lab", "Manufacturing Workshop"]),
            _sem(4, "Semester 4 — Machining, Tool Design & Operations Research I", [
                "Metal Cutting & CNC Tool Engineering",
                "Design of Jigs, Fixtures & Dies",
                "Operations Research I (Linear, Integer & Network Optimization)",
                "Kinematics & Theory of Machines",
                "Thermal & Fluid Systems Basics",
            ], ["CNC Machining Lab", "Optimization Modeling (Python) Lab"]),
            _sem(5, "Semester 5 — Work Study, Quality Six-Sigma & CAD/CAM", [
                "Work System Design, Ergonomics & Productivity",
                "Statistical Quality Control, Lean & Six-Sigma",
                "CAD/CAM & Additive Manufacturing",
                "Production Planning & Inventory Control",
                "Elective I (Data Analytics & SQL)",
            ], ["CAD/CAM & 3D Printing Lab", "Six-Sigma Statistical Lab"]),
            _sem(6, "Semester 6 — Supply Chain, Discrete Simulation & Robotics", [
                "Supply Chain & Logistics Engineering",
                "Discrete-Event System Simulation",
                "Industrial Robotics & Flexible Manufacturing Systems",
                "Engineering Economics, Costing & Finance",
                "Elective II (Product Lifecycle Management / ERP)",
            ], ["Supply Chain & Plant Simulation Lab", "Automation Lab"]),
            _sem(7, "Semester 7 — Industry 4.0, Smart Factories & Capstone I", [
                "Smart Manufacturing & Digital Twins",
                "Project Management & Decision Analysis",
                "Capstone Project — Phase I",
            ], ["Smart Factory Analytics Studio"]),
            _sem(8, "Semester 8 — Six-Month Sandwich / Operations Internship", [
                "6-Month Industrial / Supply-Chain / Consulting Internship",
                "Capstone Project — Phase II",
            ], ["Industrial Project & Final Defense"]),
        ],
    },
    {
        "slug": "metallurgical-and-materials",
        "title": "Metallurgical & Materials Engineering",
        "short_code": "META",
        "domain_group": "Chemical, Materials, Bio & Special",
        "degree_types": ["B.E.", "B.Tech", "Dual Degree"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["MT (Metallurgical Engineering)", "XE"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 16, "math_pct": 24, "hardware_labs_pct": 35, "core_design_pct": 25},
        "overview": (
            "Studies semiconductor electronic materials, EV battery cathodes/anodes, aerospace superalloys, "
            "nanomaterials, computational materials science, corrosion, and advanced steel/metal processing."
        ),
        "sibling_difference": (
            "Offered at elite institutes only (IITs, NITs, COEP Pune, VNIT Nagpur)! Lighter academic workload gives "
            "students flexibility for coding/finance minors while preserving strong core R&D and MS/PhD pathways."
        ),
        "ideal_for": [
            "Students unlocking top IIT / NIT / COEP campus ecosystems with interest in EV batteries, semiconductors, alloys, or analytics/SDE",
        ],
        "think_twice_if": [
            "You dislike physical metallurgy, crystal structures, and thermodynamics",
        ],
        "tools_and_technologies": [
            "Thermo-Calc", "XRD / SEM / TEM Characterization", "Python / Molecular Dynamics (LAMMPS)", "ANSYS",
        ],
        "career_roles": [
            "Materials & Battery R&D Scientist",
            "Semiconductor Packaging & Failure Analysis Engineer",
            "Metallurgical Process & Alloy Engineer",
            "Data / Business Analyst & Software Engineer (Non-Core Campus)",
            "PSU Officer (SAIL, RINL, IOCL, BARC, MIDHANI via GATE MT)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹16 LPA (IIT/NIT/COEP non-core + core: ₹10 – ₹25+ LPA)",
            "mid_career_lpa": "₹14 – ₹36 LPA",
            "psu_govt_scope": "SAIL, MIDHANI, BARC, DRDO DMRL, ISRO VSSC & IOCL via GATE MT",
        },
        "top_recruiters": [
            "Tata Steel", "JSW Steel", "Vedanta", "Hindalco", "Reliance New Energy", "Micron", "Applied Materials", "Deloitte",
        ],
        "higher_studies": "Extremely high global fully-funded PhD/MS acceptance rate in Materials Science & Semiconductor Materials.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Physical Metallurgy, Thermodynamics & Crystallography", [
                "Metallurgical Thermodynamics & Kinetics",
                "Structure of Materials & X-Ray Diffraction",
                "Transport Phenomena in Materials Processing",
                "Mechanical Behavior of Materials",
                "Computational Methods in Python",
            ], ["Metallography & Microscopy Lab", "Mechanical Testing Lab"]),
            _sem(4, "Semester 4 — Phase Transformations, Extractive Metallurgy & Ceramics", [
                "Phase Transformations & Heat Treatment",
                "Ironmaking & Non-Ferrous Extractive Metallurgy",
                "Functional Ceramics, Polymers & Composites",
                "Electrochemistry & Corrosion Engineering",
            ], ["Heat Treatment Lab", "Corrosion & Electrochemistry Lab"]),
            _sem(5, "Semester 5 — Electronic/Energy Materials, Characterization & Forming", [
                "Materials Characterization (SEM, TEM, EDS, DSC)",
                "Steelmaking & Solidification Processing",
                "Metal Forming, Welding & Powder Metallurgy",
                "Electronic, Magnetic & Semiconductor Materials",
            ], ["Electron Microscopy & XRD Lab", "Foundry & Forming Lab"]),
            _sem(6, "Semester 6 — Battery Materials, Computational Materials & NDT", [
                "Materials for Li-Ion Batteries, Fuel Cells & Solar Photovoltaics",
                "Computational Materials Science (DFT & Phase-Field Basics)",
                "Non-Destructive Testing (NDT) & Failure Analysis",
                "Nanomaterials & Surface Engineering",
            ], ["Computational Materials Lab", "NDT & Failure Analysis Lab"]),
            _sem(7, "Semester 7 — Aerospace Superalloys & Research Capstone I", [
                "Aerospace Alloys & Additive Manufacturing Metallurgy",
                "B.Tech Capstone Project — Phase I",
            ], ["Advanced Materials R&D Lab"]),
            _sem(8, "Semester 8 — R&D / Industry Internship & Capstone II", [
                "6-Month Industry / National Lab Internship",
                "B.Tech Capstone Project — Phase II",
            ], ["Thesis Defense"]),
        ],
    },
    {
        "slug": "biotech-and-biomedical",
        "title": "Biotechnology & Biomedical Engineering",
        "short_code": "BIO",
        "domain_group": "Chemical, Materials, Bio & Special",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["BT (Biotechnology)", "BM (Biomedical Engineering)", "XL"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 24, "math_pct": 20, "hardware_labs_pct": 38, "core_design_pct": 18},
        "overview": (
            "Applies engineering principles, bioinformatics, AI protein modeling, medical imaging, and bioprocess "
            "reactors to healthcare devices, biopharmaceuticals, diagnostics, and genomics."
        ),
        "sibling_difference": (
            "Biotechnology focuses on bioprocesses, vaccines, genetic engineering & computational biology; "
            "Biomedical focuses on medical imaging (MRI/CT), prosthetics, biosensors & hospital med-tech devices."
        ),
        "ideal_for": [
            "Students interested in med-tech, bioinformatics, pharma R&D, AI in healthcare, or global MS/PhD research",
        ],
        "think_twice_if": [
            "You have zero interest in life sciences, medical instrumentation, or research/analytics",
        ],
        "tools_and_technologies": [
            "Python / Biopython / R", "BLAST & Genomics Pipelines", "MATLAB Medical Image Processing", "Bioreactor Control",
        ],
        "career_roles": [
            "Bioinformatics & Computational Biology Scientist",
            "Medical Device R&D & Clinical Engineer",
            "Bioprocess & Vaccine Manufacturing Engineer",
            "Healthcare Data / Pharma Strategy Consultant",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹4.5 – ₹14 LPA (IITs/NITs consulting/analytics/med-tech: ₹10 – ₹22 LPA)",
            "mid_career_lpa": "₹12 – ₹32 LPA",
            "psu_govt_scope": "ICMR, CSIR Labs, DBT, CDSCO Drug Regulatory & BIS via GATE BT/BM",
        },
        "top_recruiters": [
            "GE HealthCare", "Siemens Healthineers", "Philips", "Biocon", "Serum Institute", "Dr. Reddy's", "ZS Associates", "IQVIA",
        ],
        "higher_studies": "MS/PhD in Bioengineering / Bioinformatics (US, Germany, Switzerland, Singapore).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Biochemistry, Cell Biology & Bioprocess Calculations", [
                "Biochemistry & Molecular Biology",
                "Microbiology & Immunology",
                "Stoichiometry & Bioprocess Calculations",
                "Biomedical Sensors & Electronics",
            ], ["Molecular Biology Lab", "Biosensors Lab"]),
            _sem(4, "Semester 4 — Genetics, Fluid/Heat Operations & Biostatistics", [
                "Genetic Engineering & rDNA Technology",
                "Unit Operations in Bioprocessing",
                "Biostatistics & Python for Bioinformatics",
                "Human Anatomy, Physiology & Biomechanics",
            ], ["Genetic Engineering Lab", "Biostatistics & R/Python Lab"]),
            _sem(5, "Semester 5 — Bioreactor Engineering, Bioinformatics & Medical Imaging", [
                "Bioreactor Design & Fermentation Kinetics",
                "Genomics, Proteomics & Structural Bioinformatics",
                "Medical Imaging Systems (X-Ray, Ultrasound, CT, MRI)",
                "Downstream Purification Processes",
            ], ["Bioreactor Fermentation Lab", "Bioinformatics Sequence & Docking Lab"]),
            _sem(6, "Semester 6 — AI in Healthcare, Drug Design & Regulatory Affairs", [
                "Machine Learning for Medical Diagnostics & Drug Discovery",
                "Biomaterials, Prosthetics & Tissue Engineering",
                "FDA / CDSCO Medical & Biopharma Regulations",
            ], ["Medical Signal & Image Processing Lab", "Downstream Processing Lab"]),
            _sem(7, "Semester 7 — Synthetic Biology / Wearable MedTech & Capstone I", [
                "CRISPR Synthetic Biology / Wearable Health IoT",
                "B.Tech Research Capstone — Phase I",
            ], ["Capstone Research Lab I"]),
            _sem(8, "Semester 8 — Biopharma / MedTech Internship & Capstone II", [
                "6-Month MedTech / Biopharma / Research Lab Internship",
                "B.Tech Research Capstone — Phase II",
            ], ["Thesis Defense"]),
        ],
    },
    {
        "slug": "chemical-technology-specializations",
        "title": "Specialized Chemical Tech: Food, Pharma, Polymer, Surface Coating, Oil & Dyestuff",
        "short_code": "CHEM-TECH",
        "domain_group": "Chemical, Materials, Bio & Special",
        "degree_types": ["B.Tech"],
        "aicte_credits": "164 Credits (4 Years • 8 Semesters — Flagship ICT Mumbai & LIT Nagpur Specializations)",
        "gate_papers": ["CH", "XE (Polymer / Food Science)", "XL"],
        "difficulty_level": "Moderate–High",
        "workload_split": {"coding_pct": 10, "math_pct": 25, "hardware_labs_pct": 42, "core_design_pct": 23},
        "overview": (
            "Niche high-ROI B.Tech specializations pioneered by ICT Mumbai and LIT Nagpur covering Polymer/Plastics, "
            "Surface Coating (Paints), Pharmaceuticals & Fine Chemicals, Food Engineering, Oils/Surfactants, and Dyestuffs."
        ),
        "sibling_difference": (
            "Near-monopoly industry demand: institutes like ICT Mumbai and LIT Nagpur supply R&D leaders to Asian Paints, "
            "Pidilite, HUL, Nestlé, Sun Pharma, Reliance Polymers, and BASF!"
        ),
        "ideal_for": [
            "Students targeting ICT Mumbai, LIT Nagpur, UDCT-style R&D, FMCG formulation, paints/polymers, or funded US PhDs",
        ],
        "think_twice_if": [
            "You dislike chemistry formulation labs and process engineering",
        ],
        "tools_and_technologies": [
            "HPLC / GC-MS / FTIR", "Rheometers", "Polymer Extrusion & Molding", "Aspen Plus", "Formulation Design of Experiments (DoE)",
        ],
        "career_roles": [
            "Formulation & R&D Scientist (Paints, Polymers, Cosmetics, Pharma, Food)",
            "Process Development & Scale-Up Engineer",
            "Quality Assurance & Regulatory Specialist",
            "Technical Product Manager (Specialty Chemicals)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹15 LPA (ICT Mumbai / LIT Nagpur: ₹8 – ₹18 LPA)",
            "mid_career_lpa": "₹15 – ₹38 LPA",
            "psu_govt_scope": "FSSAI, BIS, IOCL R&D, HPCL Green R&D & CSIR-NCL Pune",
        },
        "top_recruiters": [
            "Asian Paints", "Berger Paints", "Pidilite", "HUL", "ITC", "Nestlé", "Mondelez", "Cipla", "BASF", "Dow Chemical",
        ],
        "higher_studies": "Over 35–45% of ICT Mumbai graduates win fully-funded direct PhD/MS fellowships at top US/EU universities.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Process Calculations, Organic Chemistry & Fluid/Heat Ops", [
                "Organic & Analytical Chemistry",
                "Material & Energy Balances",
                "Fluid Flow & Heat Transfer Operations",
                "Raw Materials & Specialty Monomers / Ingredients",
            ], ["Analytical Instrumentation Lab", "Unit Operations Lab"]),
            _sem(4, "Semester 4 — Mass Transfer, Reaction Kinetics & Domain Chemistry I", [
                "Mass Transfer Operations",
                "Chemical Reaction Engineering",
                "Domain Core I (Polymer Synthesis / Food Chemistry / API Synthesis / Resin Tech)",
                "Thermodynamics & Colloid/Interface Science",
            ], ["Synthesis & Formulation Lab I", "Mass Transfer Lab"]),
            _sem(5, "Semester 5 — Formulation Science, Rheology & Equipment Design", [
                "Domain Core II (Rheology, Emulsions, Coatings, Processing & Packaging)",
                "Process Control & Instrumentation",
                "Process Equipment Design",
            ], ["Pilot-Plant Processing & Testing Lab", "Instrumental Analysis (HPLC/FTIR) Lab"]),
            _sem(6, "Semester 6 — Sustainable Green Chemistry, Quality & Scale-Up", [
                "Green & Sustainable Specialty Technology",
                "Quality Control, GMP / FSSAI / ISO Standards",
                "Plant Economics & Industrial Safety",
            ], ["Product Formulation & Shelf-Life Studio"]),
            _sem(7, "Semester 7 — New Product Development & R&D Thesis I", [
                "Advanced Functional Coatings / Biopolymers / Nutraceuticals",
                "B.Tech R&D Project — Phase I",
            ], ["R&D Formulation Project I"]),
            _sem(8, "Semester 8 — Industrial R&D Internship & Thesis II", [
                "6-Month FMCG / Paint / Pharma / Polymer R&D Internship",
                "B.Tech R&D Project — Phase II",
            ], ["Industrial Defense"]),
        ],
    },
    {
        "slug": "cs-business-and-design",
        "title": "Computer Science & Business Systems (CSBS) / Computer Science & Design (CSD)",
        "short_code": "CSBS / CSD",
        "domain_group": "Computer, IT & AI",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160 Credits (AICTE + TCS Industry-Co-Designed Curriculum)",
        "gate_papers": ["CS", "DA"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 58, "math_pct": 20, "hardware_labs_pct": 4, "core_design_pct": 18},
        "overview": (
            "Full Computer Science core paired with product management, financial analytics, enterprise strategy (CSBS) "
            "or human-computer interaction, UI/UX, 3D graphics & game/AR-VR engineering (CSD)."
        ),
        "sibling_difference": (
            "100% eligible for regular campus SDE placements while preparing students directly for Product Manager, "
            "FinTech Analyst, Design Technologist, and Tech-MBA trajectories."
        ),
        "ideal_for": [
            "Students combining strong coding skills with product thinking, startups, UI/UX design, or FinTech",
        ],
        "think_twice_if": [
            "You want pure hardware VLSI or heavy mechanical manufacturing",
        ],
        "tools_and_technologies": [
            "Python / Java / C++", "React / Next.js", "SQL", "Figma / Unity / Three.js (CSD)", "Financial & Business Analytics (CSBS)",
        ],
        "career_roles": [
            "Software Development Engineer (SDE)",
            "Associate Product Manager (APM)",
            "UI/UX Engineer & Interactive Graphics Developer",
            "FinTech & Business Technology Analyst",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹6 – ₹18 LPA (IIIT Delhi CSD / Top Pune-Mumbai Autonomous: ₹12 – ₹35+ LPA)",
            "mid_career_lpa": "₹18 – ₹48+ LPA",
            "psu_govt_scope": "Eligible for GATE CS & DA",
        },
        "top_recruiters": [
            "TCS Research & Digital", "Microsoft", "Adobe", "Razorpay", "Deloitte", "JPMorgan Chase", "Persistent",
        ],
        "higher_studies": "MBA (IIMs / ISB), MS in CS / Human-Computer Interaction (HCI).",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — DSA, Discrete Math & Product/Design Thinking", [
                "Data Structures & Algorithms",
                "Discrete Mathematics & Linear Algebra",
                "Object-Oriented Programming",
                "Fundamentals of Economics / Design Thinking & HCI",
                "Statistical Modeling",
            ], ["DSA Lab", "Product Prototyping / UI Studio"]),
            _sem(4, "Semester 4 — OS, DBMS, Algorithms & Software Systems", [
                "Operating Systems",
                "Database Management Systems",
                "Design & Analysis of Algorithms",
                "Software Engineering",
                "Financial Cost Accounting (CSBS) / Computer Graphics & Animation (CSD)",
            ], ["DBMS & OS Lab", "Interactive Web/Graphics Lab"]),
            _sem(5, "Semester 5 — Networks, AI/ML & Business/Design Strategy", [
                "Computer Networks",
                "Machine Learning",
                "Compiler / Cloud Computing",
                "Operations Research & Marketing Analytics (CSBS) / AR-VR & Game Design (CSD)",
            ], ["ML & Cloud Lab", "Product Sprint Project"]),
            _sem(6, "Semester 6 — InfoSec, Enterprise Systems & Deep Learning", [
                "Information Security",
                "Modern Web & Cloud Microservices",
                "FinTech & Enterprise Strategy / Multimodal UX Engineering",
                "Deep Learning & GenAI",
            ], ["Full-Stack Product Lab", "Minor Capstone"]),
            _sem(7, "Semester 7 — Digital Transformation & Capstone I", [
                "IT Product Management & Startup Monetization",
                "Major Capstone — Phase I",
            ], ["Capstone Studio I"]),
            _sem(8, "Semester 8 — SDE / Product Internship & Capstone II", [
                "6-Month Software / Product Industry Internship",
                "Major Capstone — Phase II",
            ], ["Product Launch & Viva"]),
        ],
    },
    {
        "slug": "automobile-engineering",
        "title": "Automobile Engineering",
        "short_code": "AUTO",
        "domain_group": "Core Mechanical, Civil & Aero",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "162 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["ME", "XE"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 18, "math_pct": 22, "hardware_labs_pct": 32, "core_design_pct": 28},
        "overview": (
            "Specializes in electric & hybrid vehicle powertrains, battery management systems, chassis & suspension "
            "dynamics, ADAS automotive electronics, and aerodynamics."
        ),
        "sibling_difference": (
            "Shares first 2 years with Mechanical Engineering, then focuses dedicatedly on EV powertrains, vehicle dynamics, "
            "homologation (ARAI), and automotive embedded CAN networks."
        ),
        "ideal_for": [
            "Students passionate about Formula Bharat / Supra SAE, EVs, two-wheelers/cars, and Pune-Chakan / Chennai auto hubs",
        ],
        "think_twice_if": [
            "You want a general branch outside mobility and mechanical systems",
        ],
        "tools_and_technologies": [
            "CATIA / Alias", "CarSim / Adams", "ANSYS", "MATLAB / Simulink (BMS & Powertrain)", "CANalyzer",
        ],
        "career_roles": [
            "EV Powertrain & Battery Pack Engineer",
            "Vehicle Dynamics, NVH & Crash Safety Engineer",
            "ADAS & Automotive Embedded Calibration Engineer",
            "Homologation & Testing Engineer (ARAI / ICAT)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹4.5 – ₹12 LPA",
            "mid_career_lpa": "₹12 – ₹30 LPA",
            "psu_govt_scope": "RTO Motor Vehicle Inspector (MPSC AMVI), ARAI Pune, VRDE DRDO",
        },
        "top_recruiters": [
            "Tata Motors Passenger & EV", "Bajaj Auto", "Mahindra Electric", "Mercedes-Benz R&D", "KPIT", "Skoda-VW Pune", "Ola Electric",
        ],
        "higher_studies": "MS in Automotive Engineering (RWTH Aachen / Esslingen Germany, Clemson US); M.Tech via GATE ME.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Solid Mechanics, Thermodynamics & Auto Components", [
                "Strength of Materials",
                "Thermodynamics & Heat Transfer",
                "Automotive Chassis, Suspension & Steering Systems",
                "Materials & Manufacturing",
            ], ["Auto Chassis Disassembly Lab", "3D CAD Lab"]),
            _sem(4, "Semester 4 — IC Engines, Fluid Mechanics & Automotive Electricals", [
                "IC Engines, Fuels & Emission Norms (BS-VI)",
                "Fluid Mechanics",
                "Automotive Transmission & Driveline",
                "Automotive Sensors, ECUs & CAN Protocol",
            ], ["Engine Dynamometer & Emissions Lab", "Auto Electronics Lab"]),
            _sem(5, "Semester 5 — Electric & Hybrid Vehicles, Vehicle Design & FEA", [
                "Electric & Hybrid Vehicle Architecture",
                "Design of Automotive Components",
                "Finite Element Analysis",
                "Vehicle Aerodynamics & Styling",
            ], ["EV Motor & Controller Lab", "FEA Crash/Structural Lab"]),
            _sem(6, "Semester 6 — Vehicle Dynamics, Battery Packs & ADAS", [
                "Vehicle Dynamics (Ride, Handling & Braking)",
                "Li-Ion Battery Pack Thermal & BMS Design",
                "Autonomous Driving (ADAS) & Functional Safety (ISO 26262)",
                "NVH (Noise, Vibration & Harshness)",
            ], ["Vehicle Testing & NVH Lab", "Simulink BMS Modeling Lab"]),
            _sem(7, "Semester 7 — Homologation, Motorsport & Vehicle Capstone I", [
                "Vehicle Homologation, Crashworthiness & Regulations",
                "Full Vehicle Prototype Capstone — Phase I",
            ], ["Prototype Fabrication Bay"]),
            _sem(8, "Semester 8 — OEM / EV R&D Internship & Capstone II", [
                "6-Month Automotive OEM / Tier-1 R&D Internship",
                "Vehicle Capstone — Phase II",
            ], ["Track Testing & Viva"]),
        ],
    },
    {
        "slug": "textile-mining-agri-fire",
        "title": "Specialized Core: Textile, Mining, Agricultural & Fire/Safety Engineering",
        "short_code": "CORE-SPEC",
        "domain_group": "Chemical, Materials, Bio & Special",
        "degree_types": ["B.E.", "B.Tech"],
        "aicte_credits": "160–164 Credits (4 Years • 8 Semesters)",
        "gate_papers": ["TF (Textile)", "MN (Mining)", "AG (Agricultural)", "XE"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 12, "math_pct": 22, "hardware_labs_pct": 36, "core_design_pct": 30},
        "overview": (
            "High-placement specialized government/autonomous branches including Technical Textiles (VJTI/ICT/DKTE), "
            "Mining (VNIT/IITs/GCOE), Agricultural Engineering (MPKV/IIT Kgp), and Fire & HSE Safety Engineering."
        ),
        "sibling_difference": (
            "Low graduate supply across India creates strong niche PSU/regulatory ratios (Coal India & Vedanta for Mining; "
            "ONGC/Refineries HSE for Fire & Safety; Technical Composites/Apparel MNCs for VJTI/ICT Textile)!"
        ),
        "ideal_for": [
            "Students leveraging VJTI / ICT / VNIT / IIT brand access or targeting Coal India, HSE Safety, or Agri-Tech PSUs",
        ],
        "think_twice_if": [
            "You are unwilling to relocate to industrial/plant/project locations for core roles (unless pivoting to IT/MBA)",
        ],
        "tools_and_technologies": [
            "GIS & Mine Planning (Surpac/Datamine)", "HAZOP & Fire CFD", "Technical Composite Weaving CAD", "Python / Analytics",
        ],
        "career_roles": [
            "PSU Mining / Safety Officer (Coal India, ONGC, IOCL, Vedanta)",
            "Technical Textiles & Composite Materials Engineer",
            "Agri-Tech, Irrigation & Food Supply-Chain Engineer",
            "Campus Analytics / Tech / Management Trainee (VJTI / IIT / NIT)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹5 – ₹15 LPA (Coal India / ONGC / IITs: ₹12 – ₹22 LPA)",
            "mid_career_lpa": "₹12 – ₹30 LPA",
            "psu_govt_scope": "Coal India Limited (CIL), NMDC, ONGC Fire/Safety, NABARD & State Agri Depts via dedicated GATE papers",
        },
        "top_recruiters": [
            "Coal India", "Vedanta", "Tata Steel", "Welspun", "Arvind Advanced Materials", "Reliance HSE", "Mahindra Agri", "John Deere",
        ],
        "higher_studies": "MBA (Agri-Business IIM Ahmedabad/Lucknow, General MBA), M.Tech at IIT Delhi/Kharagpur/ISM Dhanbad.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Domain Materials, Mechanics & Fluid/Thermal Foundations", [
                "Mechanics of Solids & Fluids",
                "Domain Foundation I (Polymer/Fibre Science | Geology | Soil & Water | Fire Chemistry)",
                "Thermodynamics & Electrical Basics",
                "Statistical & Computational Methods",
            ], ["Domain Testing Lab I", "CAD & Instrumentation Lab"]),
            _sem(4, "Semester 4 — Core Process Operations & Machinery", [
                "Domain Core II (Yarn/Fabric Engg | Drilling & Blasting | Farm Machinery | Fire Hydraulics)",
                "Process Instrumentation & Control",
                "Environmental & Sustainability Engineering",
            ], ["Core Machinery & Field Lab"]),
            _sem(5, "Semester 5 — Advanced Engineering Systems & Safety", [
                "Domain Core III (Technical Textiles & Composites | Underground/Surface Mining | Smart Irrigation | HAZOP)",
                "Operations Research & Industrial Management",
                "Data Analytics & Automation",
            ], ["Simulation & Design Lab"]),
            _sem(6, "Semester 6 — Quality, Automation & Regulatory Standards", [
                "Automation, GIS / IoT & Quality Assurance",
                "Statutory Regulations, Economics & Costing",
                "Minor Industry Project",
            ], ["Quality & Compliance Lab"]),
            _sem(7, "Semester 7 — Specialized Electives & Major Capstone I", [
                "Advanced Industry Elective",
                "Capstone Project — Phase I",
            ], ["Capstone Phase I"]),
            _sem(8, "Semester 8 — Six-Month Plant / PSU / Corporate Internship", [
                "Industry Internship & Training",
                "Capstone Project — Phase II",
            ], ["Final Viva"]),
        ],
    },
    {
        "slug": "engineering-physics-and-sciences",
        "title": "Engineering Physics & BS-MS Interdisciplinary Sciences",
        "short_code": "EP / BS-MS",
        "domain_group": "Interdisciplinary, Maths & Architecture",
        "degree_types": ["B.Tech (Engineering Physics)", "BS (4-Year)", "BS-MS Dual Degree"],
        "aicte_credits": "162 Credits (Premier IIT / NIT Research & Quantum Tech Track)",
        "gate_papers": ["PH (Physics)", "EC", "CS", "DA"],
        "difficulty_level": "High",
        "workload_split": {"coding_pct": 30, "math_pct": 42, "hardware_labs_pct": 20, "core_design_pct": 8},
        "overview": (
            "Elite IIT/NIT degree uniting quantum mechanics,quantum computing, photonics/lasers, semiconductor nano-devices, "
            "computational physics, and electronics."
        ),
        "sibling_difference": (
            "Ideal launchpad for Quantum Computing, Photonics, Semiconductor Device R&D, Quant Finance, and direct PhDs at MIT/Caltech/Stanford."
        ),
        "ideal_for": [
            "JEE Advanced / Main students passionate about Quantum Computing, Theoretical/Applied Physics, Semiconductors, or Quant/AI",
        ],
        "think_twice_if": [
            "You dislike quantum mechanics, electrodynamics, and mathematical physics",
        ],
        "tools_and_technologies": [
            "Qiskit (Quantum Computing)", "Python / C++", "COMSOL / Lumerical Photonics", "LabVIEW", "Cleanroom Lithography",
        ],
        "career_roles": [
            "Quantum Computing & Algorithms Researcher",
            "Semiconductor Device & Photonics R&D Engineer",
            "Quantitative Analyst & AI Engineer",
            "Software Development Engineer (IIT/NIT Campus)",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹12 – ₹38 LPA (IIT EP Campus Avg ~₹18–24 LPA)",
            "mid_career_lpa": "₹22 – ₹55+ LPA",
            "psu_govt_scope": "BARC Scientific Officer, ISRO SAC/URSC, DRDO LASTEC/SSPL & TIFR",
        },
        "top_recruiters": [
            "IBM Quantum", "Applied Materials", "TSMC / Micron", "Google", "Goldman Sachs", "ISRO", "Texas Instruments",
        ],
        "higher_studies": "Top-tier global direct-PhD admissions in Quantum Science, Physics, ECE & Applied Physics.",
        "syllabus_semesters": [
            COMMON_SEM_1,
            COMMON_SEM_2,
            _sem(3, "Semester 3 — Quantum Mechanics I, Electrodynamics & DSA", [
                "Quantum Mechanics I",
                "Classical Mechanics & Relativity",
                "Electromagnetic Theory",
                "Data Structures & Scientific Python",
            ], ["Modern Physics & Optics Lab", "Computational Physics Lab"]),
            _sem(4, "Semester 4 — Statistical Physics, Solid-State & Analog/Digital Electronics", [
                "Statistical Mechanics & Thermodynamics",
                "Solid-State & Semiconductor Physics",
                "Analog & Digital Electronics",
                "Mathematical Methods in Physics",
            ], ["Electronics & Microprocessor Lab", "Solid-State Lab"]),
            _sem(5, "Semester 5 — Quantum Computing, Lasers/Photonics & Nuclear/Nano Physics", [
                "Quantum Information & Quantum Computing",
                "Lasers, Fiber Optics & Photonics",
                "Nanotechnology & Thin-Film Devices",
                "Signals & Control / Machine Learning",
            ], ["Laser & Photonics Lab", "Qiskit Quantum Simulation Lab"]),
            _sem(6, "Semester 6 — VLSI Nanoelectronics, Cryogenics & Astrophysics/Plasma", [
                "Semiconductor Nano-Device Fabrication",
                "Instrumentation, Vacuum & Cryogenic Tech",
                "Department Elective (Computational Materials / Deep Learning / Astrophysics)",
            ], ["Cleanroom & Characterization Lab"]),
            _sem(7, "Semester 7 — Research Thesis I & Advanced Electives", [
                "Quantum Hardware / Photonics / AI Elective",
                "B.Tech Research Thesis — Phase I",
            ], ["Research Lab I"]),
            _sem(8, "Semester 8 — Global Lab / R&D Internship & Thesis II", [
                "Research Internship / Industry Project",
                "B.Tech Research Thesis — Phase II",
            ], ["Thesis Defense"]),
        ],
    },
    {
        "slug": "architecture-and-planning",
        "title": "Architecture (B.Arch) & Urban Planning (B.Plan)",
        "short_code": "ARCH / PLAN",
        "domain_group": "Interdisciplinary, Maths & Architecture",
        "degree_types": ["B.Arch (5 Years • Council of Architecture)", "B.Plan (4 Years)"],
        "aicte_credits": "180–240 Credits (CoA / AICTE Studio-Driven Curriculum)",
        "gate_papers": ["AR (Architecture & Planning)"],
        "difficulty_level": "Moderate",
        "workload_split": {"coding_pct": 8, "math_pct": 14, "hardware_labs_pct": 20, "core_design_pct": 58},
        "overview": (
            "Studio-centered spatial design, sustainable green buildings, structural aesthetics, BIM parametric modeling, "
            "smart-city transit planning, and urban infrastructure policy."
        ),
        "sibling_difference": (
            "Admitted via JEE Main Paper 2A/2B (NITs/SPAs), JEE Adv AAT (IITs), or NATA + MHT-CET Architecture CAP."
        ),
        "ideal_for": [
            "Creative visual thinkers interested in sustainable architecture, urban design, BIM, interior spatial design, or UI/UX",
        ],
        "think_twice_if": [
            "You dislike intensive architectural studio drafting, physical model-making, and design critiques",
        ],
        "tools_and_technologies": [
            "AutoCAD", "Revit BIM", "Rhino & Grasshopper (Parametric)", "SketchUp", "Lumion / V-Ray", "ArcGIS (Planning)",
        ],
        "career_roles": [
            "Licensed Architect (CoA Registered)",
            "BIM & Parametric Computational Designer",
            "Urban & Smart-City Transport Planner",
            "Product / Spatial UX / Game Environment Designer",
        ],
        "salary_bands_india": {
            "entry_lpa": "₹4.5 – ₹12 LPA (IITs/SPAs + UX/BIM MNCs: ₹10 – ₹22 LPA)",
            "mid_career_lpa": "₹14 – ₹40+ LPA (Design principals & independent firms scale widely)",
            "psu_govt_scope": "Town Planning Dept, Smart Cities Mission, Metro Authorities, CPWD Architect & HUDCO via GATE AR",
        },
        "top_recruiters": [
            "Hafeez Contractor", "Morphogenesis", "Gensler", "AECOM", "WSP", "JLL", "CBRE", "Godrej Properties",
        ],
        "higher_studies": "M.Arch / M.Plan / Master of Design (M.Des at IIT Bombay IDC / NID via CEED & GATE AR).",
        "syllabus_semesters": [
            _sem(1, "Year 1 — Basic Design Studio, Visual Arts & Building Construction I", [
                "Architectural Design Studio I",
                "Building Materials & Construction I",
                "Architectural Graphics & Perspective Drawing",
                "History of World & Indian Architecture",
            ], ["Design Studio I", "Model Making Workshop"]),
            _sem(2, "Year 1 Sem 2 — Climatology, Structural Mechanics & CAD", [
                "Architectural Design Studio II",
                "Climatology & Passive Solar Architecture",
                "Mechanics of Structures",
                "2D/3D Computer-Aided Architectural Drafting",
            ], ["Climate Responsive Studio", "CAD Lab"]),
            _sem(3, "Year 2 — Residential/Institutional Studios, Surveying & Services", [
                "Architectural Design Studio III & IV",
                "Building Services (Water, Acoustics, HVAC, Electrical & Fire)",
                "Surveying & Site Planning",
                "RCC & Steel Structural Systems",
            ], ["Building Services Lab", "Site Documentation Tour"]),
            _sem(4, "Year 3 — High-Rise/Urban Studios, BIM & Parametric Design", [
                "Architectural Design Studio V & VI",
                "Building Information Modeling (Revit BIM) & Parametric Rhino",
                "Landscape Architecture & Interior Design",
                "Specification, Estimation & Costing",
            ], ["Revit BIM & Rendering Studio"]),
            _sem(5, "Year 4 — Urban Planning, Housing, Green Ratings (IGBC/GRIHA) & Thesis Prep", [
                "Urban Design & Regional Housing Studio",
                "Sustainable Green Building Codes (ECBC, GRIHA, LEED)",
                "Professional Practice, CoA Ethics & Building Byelaws",
                "Architectural Dissertation",
            ], ["Urban GIS & Smart-City Studio"]),
            _sem(6, "Year 5 — Practical Architectural Internship & Design Thesis", [
                "Full-Semester Registered Architectural Firm Internship",
                "Final Architectural / Urban Planning Design Thesis",
            ], ["Jury Portfolio & Thesis Defense"]),
        ],
    },
]

_BY_SLUG: Dict[str, Dict[str, Any]] = {b["slug"]: b for b in BRANCH_CATALOG}


def match_branch_slug(raw_branch: str) -> str:
    """Deterministic classifier mapping ANY MHT-CET (140+) or JoSAA (256+) branch name to its exact catalog slug."""
    b = (raw_branch or "").strip().lower()
    if not b:
        return "computer-science-engineering"

    if any(k in b for k in ("architecture", "planning", "b.arch", "b.plan")) and "naval" not in b and "computer" not in b:
        return "architecture-and-planning"
    if "mathematics and computing" in b or b in ("mathematics", "statistics and data science", "computational mathematics"):
        return "mathematics-and-computing"
    if "physics" in b or b in ("chemistry", "chemical sciences", "economics", "earth sciences", "biological sciences"):
        return "engineering-physics-and-sciences"
    if any(k in b for k in ("cyber", "iot", "internet of things", "block chain", "blockchain", "information security")):
        return "cyber-security-iot-blockchain"
    if any(k in b for k in ("business system", "computer science and design", "design")) and ("computer" in b or "cs" in b):
        return "cs-business-and-design"
    if ("machine learning" in b or "aiml" in b or "ai & ml" in b) and "data science" not in b:
        return "ai-and-machine-learning"
    if any(k in b for k in ("data science", "artificial intelligence")):
        return "ai-and-data-science"
    if "vlsi" in b or "microelectronics" in b:
        return "vlsi-design-and-technology"
    if ("electronics" in b or "electrical" in b) and "computer" in b:
        return "electronics-and-computer-engineering"
    if "information technology" in b and "computer science and information" not in b:
        return "information-technology"
    if any(k in b for k in ("computer", "software")):
        return "computer-science-engineering"
    if any(k in b for k in ("instrumentation",)):
        return "instrumentation-and-control"
    if any(k in b for k in ("telecommunication", "communication", "electronics engineering", "electronics and")):
        return "electronics-and-telecommunication"
    if "electrical" in b or "energy engineering" in b or "power" in b:
        return "electrical-engineering"
    if any(k in b for k in ("robotics", "mechatronics", "automation")):
        return "robotics-automation-mechatronics"
    if any(k in b for k in ("aerospace", "aeronautical", "avionics")):
        return "aerospace-and-aeronautical"
    if "automobile" in b or "automotive" in b:
        return "automobile-engineering"
    if any(k in b for k in ("production", "industrial", "manufacturing")):
        return "production-and-industrial"
    if any(k in b for k in ("mechanical", "marine", "naval", "ocean")):
        return "mechanical-engineering"
    if any(k in b for k in ("civil", "structural", "environmental", "infrastructure", "construction")):
        return "civil-engineering"
    if any(k in b for k in ("metallurg", "material", "ceramic")):
        return "metallurgical-and-materials"
    if any(k in b for k in ("bio", "biomed", "biotech", "genetic")):
        return "biotech-and-biomedical"
    if any(
        k in b
        for k in (
            "food",
            "pharma",
            "polymer",
            "plastic",
            "surface coating",
            "paint",
            "oil",
            "dyestuff",
            "printing",
            "packaging",
            "packing",
        )
    ):
        return "chemical-technology-specializations"
    if any(k in b for k in ("chemical", "petro")):
        return "chemical-and-petrochemical"
    if any(k in b for k in ("textile", "carpet", "fashion", "fibre", "man made", "mining", "mineral", "petroleum", "fire", "safety", "agricultur", "dairy", "logistics")):
        return "textile-mining-agri-fire"
    return "mechanical-engineering"


def get_branch_profile(slug_or_name: str) -> Optional[Dict[str, Any]]:
    key = (slug_or_name or "").strip().lower()
    if key in _BY_SLUG:
        return _BY_SLUG[key]
    matched_slug = match_branch_slug(slug_or_name)
    return _BY_SLUG.get(matched_slug)
