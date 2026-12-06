"""Small hand-made vocabularies used by the CV parser and the matcher.

Keeping these as plain lists on purpose: they're easy to read, easy to extend,
and good enough for Indian CVs without pulling in an NLP model.
"""

# canonical name -> aliases (lowercase). Order matters a little: longer / more
# specific aliases first so "iit bombay" wins over a bare "bombay".
SCHOOLS = {
    "IIT Bombay": ["iit bombay", "iit-bombay", "iitb", "indian institute of technology bombay", "indian institute of technology, bombay"],
    "IIT Delhi": ["iit delhi", "iit-delhi", "iitd", "indian institute of technology delhi", "indian institute of technology, delhi"],
    "IIT Madras": ["iit madras", "iit-madras", "iitm", "indian institute of technology madras", "indian institute of technology, madras"],
    "IIT Kanpur": ["iit kanpur", "iit-kanpur", "iitk", "indian institute of technology kanpur", "indian institute of technology, kanpur"],
    "IIT Kharagpur": ["iit kharagpur", "iit-kharagpur", "iit kgp", "iitkgp", "indian institute of technology kharagpur", "indian institute of technology, kharagpur"],
    "IIT Roorkee": ["iit roorkee", "iit-roorkee", "iitr", "indian institute of technology roorkee", "indian institute of technology, roorkee"],
    "IIT Guwahati": ["iit guwahati", "iitg", "indian institute of technology guwahati"],
    "IIT Hyderabad": ["iit hyderabad", "iith", "indian institute of technology hyderabad"],
    "IIT BHU": ["iit bhu", "iit (bhu)", "iit varanasi"],
    "IIIT Hyderabad": ["iiit hyderabad", "iiit-h", "iiith", "international institute of information technology, hyderabad", "international institute of information technology hyderabad"],
    "IIIT Delhi": ["iiit delhi", "iiit-d", "iiitd", "indraprastha institute of information technology"],
    "IIIT Bangalore": ["iiit bangalore", "iiit-b", "iiitb", "iiit bengaluru"],
    "BITS Pilani": ["bits pilani", "bits-pilani", "birla institute of technology and science", "bits goa", "bits hyderabad"],
    "NIT Trichy": ["nit trichy", "nit tiruchirappalli", "nitt"],
    "NIT Surathkal": ["nit surathkal", "nitk"],
    "NIT Warangal": ["nit warangal", "nitw"],
    "DTU": ["delhi technological university", "dtu", "delhi college of engineering", "dce"],
    "NSUT": ["netaji subhas", "nsut", "nsit"],
    "VIT": ["vellore institute of technology", "vit vellore", "vit university"],
    "Manipal Institute of Technology": ["manipal institute of technology", "manipal university", "mit manipal"],
    "Jadavpur University": ["jadavpur university"],
    "HBTU Kanpur": ["hbtu", "harcourt butler"],
    "NMIMS": ["nmims", "narsee monjee"],
    "Wilson College": ["wilson college"],
    "AIIMS Delhi": ["aiims"],
    "IIM Ahmedabad": ["iim ahmedabad", "iima", "indian institute of management ahmedabad"],
    "IIM Bangalore": ["iim bangalore", "iimb", "indian institute of management bangalore"],
    "IIM Calcutta": ["iim calcutta", "iimc", "indian institute of management calcutta"],
    "ISB": ["indian school of business", "isb hyderabad"],
    "Stanford University": ["stanford"],
    "MIT": ["massachusetts institute of technology"],
    "Carnegie Mellon University": ["carnegie mellon", "cmu"],
    "ETH Zurich": ["eth zurich", "eth zürich"],
    "NTU Singapore": ["nanyang technological", "ntu singapore"],
    "McGill University": ["mcgill"],
    "INSEAD": ["insead"],
}

COMPANIES = [
    "Flipkart", "Myntra", "Amazon", "Google", "Microsoft", "Meta", "Facebook", "Twitter",
    "Yahoo", "Adobe", "Oracle", "Salesforce", "Uber", "Ola", "Swiggy", "Zomato", "Paytm",
    "PhonePe", "Razorpay", "CRED", "Zerodha", "Groww", "Freshworks", "Zoho", "InMobi",
    "Sony", "Samsung", "Infosys", "TCS", "Wipro", "Accenture", "Deloitte", "Goldman Sachs",
    "JPMorgan", "Morgan Stanley", "Credit Suisse", "McKinsey", "Boston Consulting Group",
    "Bain & Company", "ITC", "Hindustan Unilever", "Kotak Mahindra", "ISRO", "DRDO",
    "Schlumberger", "IBM Research", "Microsoft Research", "UIDAI", "AI4Bharat", "PayU",
    "Citrus Pay", "Freecharge", "Directi", "Media.net", "Atlassian", "Intuit", "Walmart",
    "Nvidia", "Qualcomm", "Texas Instruments", "Intel", "Cisco", "SAP", "Visa", "Mastercard",
    "American Express", "Juspay", "Postman", "BrowserStack", "Meesho", "Udaan", "Dunzo",
    "Unacademy", "BYJU'S", "Vedantu", "Sharechat", "Dream11", "MakeMyTrip", "OYO",
    "Nykaa", "Lenskart", "Urban Company", "Zepto", "Blinkit", "Rapido", "Housing.com",
    "SocialCops", "Fab.com", "InterviewBit", "Elance", "Konotor", "RecruiterBox", "Runnr",
    "Marsplay", "Eduflix", "Flatchat", "Chaayos", "Bundl", "KiranaKart", "Amadeus",
    "Aspada Investment", "iSPIRT", "Flock", "Gojek", "Grab", "Stripe", "Shopify",
]

COMPANY_ALIASES = {
    "bcg": "Boston Consulting Group",
    "boston consulting": "Boston Consulting Group",
    "bain": "Bain & Company",
    "jp morgan": "JPMorgan",
    "j.p. morgan": "JPMorgan",
    "goldman": "Goldman Sachs",
    "aws": "Amazon",
    "amazon web services": "Amazon",
    "kotak": "Kotak Mahindra",
    "tata consultancy": "TCS",
    "byjus": "BYJU'S",
    "byju's": "BYJU'S",
    "phone pe": "PhonePe",
    "x corp": "Twitter",
}

SKILLS = [
    "Python", "Java", "Go", "Golang", "Rust", "C++", "C", "JavaScript", "TypeScript", "Kotlin",
    "Swift", "Dart", "Flutter", "React", "React Native", "Next.js", "Node.js", "Vue", "Angular",
    "Django", "FastAPI", "Flask", "Spring", "Spring Boot", "Ruby on Rails", "PHP", "Haskell",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Kafka", "Elasticsearch", "GraphQL",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform", "Linux", "Git",
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision", "PyTorch", "TensorFlow",
    "scikit-learn", "Pandas", "NumPy", "Spark", "Airflow", "dbt", "Tableau", "Power BI",
    "Excel", "Data Analysis", "Statistics", "LLM", "RAG", "LangChain",
    "Android", "iOS", "Figma", "Product Management", "UI/UX", "System Design",
    "Embedded", "Arduino", "MATLAB", "CAD", "SolidWorks", "Verilog", "IoT",
    "Growth", "SEO", "Marketing", "Sales", "Operations", "Finance", "Financial Modelling",
]

# skill -> engineering areas used on the startup side
SKILL_AREAS = {
    "backend": ["Python", "Java", "Go", "Golang", "Rust", "C++", "Node.js", "Django", "FastAPI",
                "Flask", "Spring", "Spring Boot", "Ruby on Rails", "PHP", "Haskell", "SQL",
                "PostgreSQL", "MySQL", "MongoDB", "Redis", "Kafka", "GraphQL", "System Design"],
    "frontend": ["JavaScript", "TypeScript", "React", "Next.js", "Vue", "Angular"],
    "mobile": ["Kotlin", "Swift", "Dart", "Flutter", "React Native", "Android", "iOS"],
    "data": ["SQL", "Pandas", "NumPy", "Spark", "Airflow", "dbt", "Tableau", "Power BI",
             "Data Analysis", "Statistics", "Excel"],
    "ml": ["Machine Learning", "Deep Learning", "NLP", "Computer Vision", "PyTorch",
           "TensorFlow", "scikit-learn", "LLM", "RAG", "LangChain"],
    "infra": ["Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform", "Linux", "Kafka"],
    "devtools": ["Git", "Docker", "Kubernetes", "GraphQL", "TypeScript"],
    "security": ["Linux"],
    "design": ["Figma", "UI/UX"],
    "product": ["Product Management", "Growth"],
    "hardware": ["Embedded", "Arduino", "MATLAB", "CAD", "SolidWorks", "Verilog", "IoT"],
    "embedded": ["Embedded", "Arduino", "Verilog", "IoT", "C", "C++"],
}

# sector -> words that suggest the user cares about it
SECTOR_WORDS = {
    "fintech": ["fintech", "payments", "upi", "banking", "lending", "trading", "investing", "finance", "insurance"],
    "devtools": ["developer tools", "devtools", "apis", "open source", "infrastructure", "dev tools"],
    "saas": ["saas", "b2b", "enterprise software", "crm"],
    "ai": ["ai", "artificial intelligence", "machine learning", "llm", "genai", "nlp"],
    "commerce": ["ecommerce", "e-commerce", "retail", "quick commerce", "d2c", "marketplace"],
    "consumer": ["consumer", "consumer internet", "social", "marketplace"],
    "edtech": ["edtech", "education", "learning"],
    "healthtech": ["healthtech", "health", "fitness", "wearables", "medical"],
    "mobility": ["mobility", "transport", "ride hailing", "logistics"],
    "climate": ["climate", "ev", "electric vehicles", "energy", "sustainability"],
    "spacetech": ["space", "spacetech", "aerospace", "rockets", "satellites"],
    "media": ["media", "content", "audio", "creator", "entertainment"],
}

CITIES = {
    "Bengaluru": ["bengaluru", "bangalore"],
    "Mumbai": ["mumbai", "bombay"],
    "Delhi": ["delhi", "new delhi"],
    "Gurugram": ["gurugram", "gurgaon"],
    "Noida": ["noida"],
    "Hyderabad": ["hyderabad"],
    "Chennai": ["chennai", "madras"],
    "Pune": ["pune"],
    "Kolkata": ["kolkata", "calcutta"],
    "Ahmedabad": ["ahmedabad"],
    "Jaipur": ["jaipur"],
    "Remote": ["remote"],
}

# cities that are close enough to count as "same place" for an intro line
CITY_REGION = {
    "Delhi": "NCR", "Gurugram": "NCR", "Noida": "NCR",
}
