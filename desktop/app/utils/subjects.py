"""
Large course/subject dictionary for autocomplete (English + Persian).
K-12 through general university; specialized research topics intentionally light.
"""

from __future__ import annotations

from typing import List

SUBJECTS_EN: List[str] = [
    # ── Math ──
    "Mathematics", "Math", "Basic Mathematics", "General Mathematics",
    "Arithmetic", "Algebra", "Pre-Algebra", "Elementary Algebra", "Intermediate Algebra",
    "Geometry", "Plane Geometry", "Solid Geometry", "Analytic Geometry",
    "Trigonometry", "Pre-Calculus", "Calculus", "Calculus 1", "Calculus 2", "Calculus 3", "Calculus 4",
    "Differential Calculus", "Integral Calculus", "Multivariable Calculus",
    "Linear Algebra", "Abstract Algebra", "Modern Algebra",
    "Discrete Mathematics", "Number Theory", "Set Theory",
    "Statistics", "Probability", "Probability and Statistics", "Applied Statistics",
    "Differential Equations", "Ordinary Differential Equations", "Partial Differential Equations",
    "Engineering Mathematics", "Advanced Mathematics", "Business Mathematics",
    "Mathematics 1", "Mathematics 2", "Mathematics 3", "Mathematics 4",
    "Finite Mathematics", "Numerical Analysis", "Complex Analysis", "Real Analysis",
    "Topology", "Graph Theory", "Combinatorics", "Optimization", "Operations Research",
    # ── Physics ──
    "Physics", "General Physics", "Basic Physics", "Applied Physics",
    "Physics 1", "Physics 2", "Physics 3",
    "Mechanics", "Classical Mechanics", "Quantum Mechanics",
    "Thermodynamics", "Electromagnetism", "Optics", "Waves", "Acoustics",
    "Modern Physics", "Nuclear Physics", "Solid State Physics", "Astrophysics",
    "Fluid Mechanics", "Statics", "Dynamics", "Electricity and Magnetism",
    # ── Chemistry ──
    "Chemistry", "General Chemistry", "Basic Chemistry", "Applied Chemistry",
    "Chemistry 1", "Chemistry 2", "Chemistry 3",
    "Organic Chemistry", "Inorganic Chemistry", "Physical Chemistry", "Analytical Chemistry",
    "Biochemistry", "Environmental Chemistry", "Industrial Chemistry", "Polymer Chemistry",
    # ── Biology / Life sciences ──
    "Biology", "General Biology", "Basic Biology", "Biology 1", "Biology 2",
    "Botany", "Zoology", "Anatomy", "Physiology", "Human Anatomy", "Human Physiology",
    "Microbiology", "Genetics", "Ecology", "Evolution", "Cell Biology", "Molecular Biology",
    "Biotechnology", "Immunology", "Neuroscience", "Marine Biology",
    # ── Earth / Environment ──
    "Science", "General Science", "Integrated Science", "Earth Science",
    "Geography", "Physical Geography", "Human Geography", "World Geography",
    "Geology", "Meteorology", "Oceanography", "Environmental Science", "Ecology and Environment",
    "Astronomy", "Climate Science",
    # ── Language arts (English & others) ──
    "English", "English Language", "English Literature", "Literature",
    "Reading", "Writing", "Creative Writing", "Academic Writing", "Technical Writing",
    "Grammar", "Composition", "Rhetoric", "Speech", "Debate", "Public Speaking",
    "ESL", "EFL", "English as a Second Language", "Business English", "Technical English",
    "Persian", "Persian Literature", "Farsi", "Arabic", "Arabic Literature",
    "French", "German", "Spanish", "Italian", "Chinese", "Japanese", "Turkish", "Russian",
    "Latin", "Greek", "Language Arts", "Linguistics", "Translation", "Interpretation",
    # ── History / Social studies ──
    "History", "World History", "Ancient History", "Modern History", "Contemporary History",
    "American History", "European History", "Asian History", "Middle Eastern History",
    "Islamic History", "Iranian History", "National History",
    "Social Studies", "Civics", "Citizenship", "Government", "Political Science",
    "Sociology", "Anthropology", "Psychology", "Developmental Psychology", "Educational Psychology",
    "Philosophy", "Ethics", "Logic", "Critical Thinking", "Religious Studies", "Theology",
    "Islamic Studies", "Quran Studies", "Comparative Religion",
    "Economics", "Microeconomics", "Macroeconomics", "Development Economics", "International Economics",
    "Law", "Introduction to Law", "Constitutional Law", "Business Law", "International Law",
    # ── Arts / PE ──
    "Art", "Fine Arts", "Visual Arts", "Drawing", "Painting", "Sculpture", "Design",
    "Graphic Design", "Digital Art", "Art History", "Photography",
    "Music", "Music Theory", "Choir", "Orchestra", "Instrumental Music",
    "Drama", "Theater", "Film Studies", "Media Studies",
    "Physical Education", "PE", "Health", "Health Education", "Sports", "Fitness",
    "Nutrition",
    # ── Computer / IT ──
    "Computer Science", "Computing", "ICT", "Information Technology", "Information Systems",
    "Introduction to Computers", "Computer Basics", "Digital Literacy",
    "Introduction to Programming", "Programming", "Programming 1", "Programming 2",
    "Python Programming", "Java Programming", "C Programming", "C++ Programming",
    "Data Structures", "Algorithms", "Algorithm Design",
    "Database", "Database Systems", "Database Management", "SQL",
    "Operating Systems", "Computer Networks", "Network Security", "Cybersecurity",
    "Software Engineering", "Software Design", "Object Oriented Programming",
    "Web Development", "Web Design", "Frontend Development", "Backend Development",
    "Mobile App Development", "Android Development", "iOS Development",
    "Artificial Intelligence", "Machine Learning", "Deep Learning", "Data Science",
    "Data Mining", "Big Data", "Cloud Computing", "Distributed Systems",
    "Computer Architecture", "Compiler Design", "Human Computer Interaction",
    "Information Security", "Cryptography", "Internet of Things", "IoT",
    "Game Development", "Computer Graphics", "Multimedia",
    # ── Engineering ──
    "Engineering", "Introduction to Engineering", "Engineering Drawing", "Technical Drawing",
    "Civil Engineering", "Mechanical Engineering", "Electrical Engineering", "Electronics",
    "Electronic Circuits", "Digital Logic", "Control Systems", "Signals and Systems",
    "Chemical Engineering", "Industrial Engineering", "Materials Science", "Metallurgy",
    "Architecture", "Architectural Design", "Urban Planning", "Surveying",
    "Thermodynamics for Engineers", "Heat Transfer", "Fluid Mechanics for Engineers",
    "Strength of Materials", "Structural Analysis", "Construction Management",
    "Power Systems", "Electric Machines", "Telecommunications", "Robotics",
    "Mechatronics", "Automotive Engineering", "Aerospace Engineering", "Biomedical Engineering",
    "Petroleum Engineering", "Mining Engineering", "Environmental Engineering",
    # ── Business / Management ──
    "Business", "Business Studies", "Introduction to Business", "Entrepreneurship",
    "Management", "Principles of Management", "Strategic Management", "Project Management",
    "Human Resource Management", "HRM", "Organizational Behavior", "Leadership",
    "Marketing", "Digital Marketing", "Consumer Behavior", "Advertising",
    "Accounting", "Financial Accounting", "Managerial Accounting", "Cost Accounting",
    "Finance", "Corporate Finance", "Investment", "Banking",
    "International Business", "Supply Chain Management", "Operations Management",
    "Business Ethics", "E-Commerce", "Retail Management",
    # ── Education ──
    "Education", "Introduction to Education", "Pedagogy", "Curriculum Development",
    "Educational Technology", "Classroom Management", "Assessment and Evaluation",
    "Special Education", "Early Childhood Education", "Teaching Methods",
    # ── Medicine / Health (general) ──
    "Medicine", "Introduction to Medicine", "Nursing", "Public Health", "Epidemiology",
    "Pharmacology", "Pathology", "First Aid", "Medical Terminology",
    "Dentistry", "Pharmacy", "Physiotherapy", "Occupational Health",
    # ── Agriculture / Other ──
    "Agriculture", "Agronomy", "Horticulture", "Animal Science", "Food Science",
    "Veterinary Science", "Forestry", "Fisheries",
    "Library Science", "Journalism", "Communication", "Mass Communication",
    "Tourism", "Hospitality Management", "Culinary Arts",
    "Home Economics", "Life Skills", "Career Education", "Study Skills",
    # Numbered variants common in curricula
    "English 1", "English 2", "English 3", "English 4",
    "History 1", "History 2", "Science 1", "Science 2",
    "Computer 1", "Computer 2", "Lab", "Workshop", "Seminar", "Thesis", "Project",
    "Internship", "Practicum", "Capstone", "Research Methods", "Research Project",
]

SUBJECTS_FA: List[str] = [
    # ── ریاضی ──
    "ریاضی", "ریاضیات", "ریاضی پایه", "ریاضیات عمومی",
    "حساب", "جبر", "جبر مقدماتی", "جبر متوسط",
    "هندسه", "هندسه مسطحه", "هندسه فضایی", "هندسه تحلیلی",
    "مثلثات", "حسابان", "پیش‌حسابان",
    "حسابان ۱", "حسابان ۲", "حسابان ۳", "حسابان ۴",
    "حساب دیفرانسیل", "حساب انتگرال", "حساب چندمتغیره",
    "جبر خطی", "جبر مجرد", "ریاضیات گسسته", "نظریه اعداد",
    "آمار", "احتمال", "آمار و احتمال", "آمار کاربردی",
    "معادلات دیفرانسیل", "معادلات دیفرانسیل معمولی", "معادلات دیفرانسیل با مشتقات جزئی",
    "ریاضیات مهندسی", "ریاضیات پیشرفته", "ریاضی بازرگانی",
    "ریاضی ۱", "ریاضی ۲", "ریاضی ۳", "ریاضی ۴",
    "آنالیز عددی", "آنالیز حقیقی", "آنالیز مختلط", "توپولوژی",
    "نظریه گراف", "ترکیبیات", "بهینه‌سازی", "تحقیق در عملیات",
    # ── فیزیک ──
    "فیزیک", "فیزیک عمومی", "فیزیک پایه", "فیزیک کاربردی",
    "فیزیک ۱", "فیزیک ۲", "فیزیک ۳",
    "مکانیک", "مکانیک کلاسیک", "مکانیک کوانتومی",
    "ترمودینامیک", "الکترومغناطیس", "اپتیک", "امواج", "آکوستیک",
    "فیزیک مدرن", "فیزیک هسته‌ای", "فیزیک حالت جامد", "اخترفیزیک",
    "مکانیک سیالات", "استاتیک", "دینامیک", "الکتریسیته و مغناطیس",
    # ── شیمی ──
    "شیمی", "شیمی عمومی", "شیمی پایه", "شیمی کاربردی",
    "شیمی ۱", "شیمی ۲", "شیمی ۳",
    "شیمی آلی", "شیمی معدنی", "شیمی فیزیک", "شیمی تجزیه",
    "بیوشیمی", "شیمی محیط زیست", "شیمی صنعتی", "شیمی پلیمر",
    # ── زیست ──
    "زیست", "زیست‌شناسی", "زیست عمومی", "زیست ۱", "زیست ۲",
    "گیاه‌شناسی", "جانورشناسی", "آناتومی", "فیزیولوژی",
    "آناتومی انسان", "فیزیولوژی انسان",
    "میکروبیولوژی", "ژنتیک", "بوم‌شناسی", "تکامل", "زیست سلولی", "زیست مولکولی",
    "بیوتکنولوژی", "ایمنی‌شناسی", "علوم اعصاب",
    # ── زمین / محیط ──
    "علوم", "علوم تجربی", "علوم یکپارچه", "علوم زمین",
    "جغرافیا", "جغرافیای طبیعی", "جغرافیای انسانی", "جغرافیای جهان",
    "زمین‌شناسی", "هواشناسی", "اقیانوس‌شناسی", "علوم محیط زیست",
    "نجوم", "اقلیم‌شناسی",
    # ── زبان و ادبیات ──
    "انگلیسی", "زبان انگلیسی", "ادبیات انگلیسی", "ادبیات",
    "خواندن", "نگارش", "نگارش خلاق", "نگارش دانشگاهی", "نگارش فنی",
    "دستور زبان", "انشا", "سخنوری", "فن بیان",
    "زبان تخصصی", "انگلیسی تجاری", "انگلیسی فنی",
    "فارسی", "ادبیات فارسی", "زبان فارسی", "آیین نگارش",
    "عربی", "ادبیات عربی", "صرف و نحو",
    "فرانسه", "آلمانی", "اسپانیایی", "چینی", "ژاپنی", "ترکی", "روسی",
    "زبان‌شناسی", "ترجمه", "تفسیر",
    # ── تاریخ / اجتماعی ──
    "تاریخ", "تاریخ جهان", "تاریخ باستان", "تاریخ معاصر", "تاریخ مدرن",
    "تاریخ ایران", "تاریخ اسلام", "تاریخ آمریکا", "تاریخ اروپا",
    "مطالعات اجتماعی", "مدنی", "شهروندی", "حکومت", "علوم سیاسی",
    "جامعه‌شناسی", "انسان‌شناسی", "روانشناسی", "روانشناسی رشد", "روانشناسی تربیتی",
    "فلسفه", "اخلاق", "منطق", "تفکر نقاد", "دینی", "معارف اسلامی",
    "تعلیمات دینی", "قرآن", "تفسیر قرآن", "تاریخ ادیان",
    "اقتصاد", "اقتصاد خرد", "اقتصاد کلان", "اقتصاد توسعه",
    "حقوق", "مقدمات حقوق", "حقوق اساسی", "حقوق تجارت", "حقوق بین‌الملل",
    # ── هنر / تربیت بدنی ──
    "هنر", "هنرهای تجسمی", "نقاشی", "طراحی", "مجسمه‌سازی",
    "گرافیک", "هنر دیجیتال", "تاریخ هنر", "عکاسی",
    "موسیقی", "تئوری موسیقی", "سرود",
    "نمایش", "تئاتر", "سینما", "مطالعات رسانه",
    "تربیت بدنی", "سلامت", "آموزش سلامت", "ورزش", "آمادگی جسمانی", "تغذیه",
    # ── کامپیوتر / فناوری ──
    "کامپیوتر", "علوم کامپیوتر", "رایانه", "فناوری اطلاعات", "ICT",
    "آشنایی با کامپیوتر", "سواد دیجیتال", "مبانی کامپیوتر",
    "برنامه‌نویسی", "برنامه‌نویسی ۱", "برنامه‌نویسی ۲", "مقدمات برنامه‌نویسی",
    "برنامه‌نویسی پایتون", "برنامه‌نویسی جاوا", "برنامه‌نویسی سی",
    "ساختمان داده", "الگوریتم", "طراحی الگوریتم",
    "پایگاه داده", "سیستم‌های پایگاه داده", "مدیریت پایگاه داده", "SQL",
    "سیستم عامل", "شبکه", "شبکه‌های کامپیوتری", "امنیت شبکه", "امنیت سایبری",
    "مهندسی نرم‌افزار", "طراحی نرم‌افزار", "برنامه‌نویسی شی‌گرا",
    "توسعه وب", "طراحی وب", "فرانت‌اند", "بک‌اند",
    "توسعه اپلیکیشن موبایل", "اندروید",
    "هوش مصنوعی", "یادگیری ماشین", "یادگیری عمیق", "علم داده",
    "داده‌کاوی", "کلان‌داده", "رایانش ابری",
    "معماری کامپیوتر", "تعامل انسان و کامپیوتر",
    "امنیت اطلاعات", "رمزنگاری", "اینترنت اشیا",
    "توسعه بازی", "گرافیک کامپیوتری", "چندرسانه‌ای",
    # ── مهندسی ──
    "مهندسی", "مقدمات مهندسی", "نقشه‌کشی فنی", "نقشه‌کشی صنعتی",
    "مهندسی عمران", "مهندسی مکانیک", "مهندسی برق", "الکترونیک",
    "مدارهای الکترونیکی", "منطق دیجیتال", "سیستم‌های کنترل", "سیگنال‌ها و سیستم‌ها",
    "مهندسی شیمی", "مهندسی صنایع", "علم مواد", "متالورژی",
    "معماری", "طراحی معماری", "شهرسازی", "نقشه‌برداری",
    "انتقال حرارت", "مقاومت مصالح", "تحلیل سازه‌ها", "مدیریت ساخت",
    "سیستم‌های قدرت", "ماشین‌های الکتریکی", "مخابرات", "رباتیک",
    "مکاترونیک", "مهندسی خودرو", "مهندسی هوافضا", "مهندسی پزشکی",
    "مهندسی نفت", "مهندسی معدن", "مهندسی محیط زیست",
    # ── بازرگانی / مدیریت ──
    "بازرگانی", "کسب‌وکار", "کارآفرینی", "مقدمات کسب‌وکار",
    "مدیریت", "اصول مدیریت", "مدیریت استراتژیک", "مدیریت پروژه",
    "مدیریت منابع انسانی", "رفتار سازمانی", "رهبری",
    "بازاریابی", "بازاریابی دیجیتال", "رفتار مصرف‌کننده", "تبلیغات",
    "حسابداری", "حسابداری مالی", "حسابداری مدیریت", "حسابداری صنعتی",
    "مالی", "مالیه شرکتی", "سرمایه‌گذاری", "بانکداری",
    "بازرگانی بین‌الملل", "مدیریت زنجیره تأمین", "مدیریت عملیات",
    "اخلاق کسب‌وکار", "تجارت الکترونیک",
    # ── علوم تربیتی ──
    "علوم تربیتی", "آموزش", "روش تدریس", "تکنولوژی آموزشی",
    "برنامه درسی", "مدیریت کلاس", "ارزشیابی آموزشی",
    "آموزش ابتدایی", "آموزش ویژه",
    # ── پزشکی / سلامت (عمومی) ──
    "پزشکی", "مقدمات پزشکی", "پرستاری", "بهداشت عمومی", "اپیدمیولوژی",
    "داروشناسی", "آسیب‌شناسی", "کمک‌های اولیه", "اصطلاحات پزشکی",
    "دندانپزشکی", "داروسازی", "فیزیوتراپی", "بهداشت حرفه‌ای",
    # ── کشاورزی و سایر ──
    "کشاورزی", "زراعت", "باغبانی", "علوم دامی", "علوم غذایی",
    "دامپزشکی", "جنگلداری", "شیلات",
    "کتابداری", "روزنامه‌نگاری", "ارتباطات", "ارتباطات جمعی",
    "گردشگری", "هتلداری", "هنرهای آشپزی",
    "اقتصاد خانگی", "مهارت‌های زندگی", "آمادگی شغلی",
    "آزمایشگاه", "کارگاه", "سمینار", "پایان‌نامه", "پروژه",
    "کارآموزی", "روش تحقیق", "پروژه تحقیقاتی",
    "انگلیسی ۱", "انگلیسی ۲", "انگلیسی ۳", "انگلیسی ۴",
    "تاریخ ۱", "تاریخ ۲", "علوم ۱", "علوم ۲",
    "کامپیوتر ۱", "کامپیوتر ۲",
]




# Common EN <-> FA display pairs for UI localization of class titles

_SUBJECT_PAIRS = [
    ("Mathematics", "ریاضی"), ("Math", "ریاضی"), ("Algebra", "جبر"), ("Geometry", "هندسه"),
    ("Calculus", "حسابان"), ("Statistics", "آمار"), ("Physics", "فیزیک"), ("Chemistry", "شیمی"),
    ("Biology", "زیست‌شناسی"), ("Science", "علوم"), ("English", "زبان انگلیسی"),
    ("History", "تاریخ"), ("Geography", "جغرافیا"), ("Art", "هنر"), ("Music", "موسیقی"),
    ("Physical Education", "تربیت بدنی"), ("Computer Science", "علوم کامپیوتر"),
    ("Programming", "برنامه‌نویسی"), ("Database", "پایگاه داده"), ("Database Systems", "پایگاه داده"),
    ("Operating Systems", "سیستم عامل"), ("Computer Networks", "شبکه"),
    ("Software Engineering", "مهندسی نرم‌افزار"), ("Web Development", "توسعه وب"),
    ("Artificial Intelligence", "هوش مصنوعی"), ("Machine Learning", "یادگیری ماشین"),
    ("Data Structures", "ساختمان داده"), ("Algorithms", "الگوریتم"),
    ("Linear Algebra", "جبر خطی"), ("Discrete Mathematics", "ریاضیات گسسته"),
    ("Differential Equations", "معادلات دیفرانسیل"), ("Engineering Mathematics", "ریاضیات مهندسی"),
    ("Organic Chemistry", "شیمی آلی"), ("General Physics", "فیزیک عمومی"),
    ("General Chemistry", "شیمی عمومی"), ("Persian", "فارسی"), ("Arabic", "عربی"),
    ("Philosophy", "فلسفه"), ("Psychology", "روانشناسی"), ("Sociology", "جامعه‌شناسی"),
    ("Economics", "اقتصاد"), ("Management", "مدیریت"), ("Accounting", "حسابداری"),
    ("Marketing", "بازاریابی"), ("Law", "حقوق"), ("Islamic Studies", "معارف اسلامی"),
    ("Religious Studies", "دینی"), ("Health", "سلامت"), ("Literature", "ادبیات"),
    ("Mathematics 1", "ریاضی ۱"), ("Mathematics 2", "ریاضی ۲"),
    ("Mathematics 3", "ریاضی ۳"), ("Mathematics 4", "ریاضی ۴"),
    ("Calculus 1", "حسابان ۱"), ("Calculus 2", "حسابان ۲"),
    ("Calculus 3", "حسابان ۳"), ("Calculus 4", "حسابان ۴"),
    ("Physics 1", "فیزیک ۱"), ("Physics 2", "فیزیک ۲"),
    ("Chemistry 1", "شیمی ۱"), ("Chemistry 2", "شیمی ۲"),
    ("English 1", "انگلیسی ۱"), ("English 2", "انگلیسی ۲"),
    ("Introduction to Programming", "مقدمات برنامه‌نویسی"),
    ("Data Science", "علم داده"), ("Cybersecurity", "امنیت سایبری"),
    ("Project Management", "مدیریت پروژه"), ("Research Methods", "روش تحقیق"),
    # Extra academic subjects
    ("Set Theory", "نظریه مجموعه‌ها"), ("Number Theory", "نظریه اعداد"),
    ("Graph Theory", "نظریه گراف"), ("Combinatorics", "ترکیبیات"),
    ("Topology", "توپولوژی"), ("Real Analysis", "آنالیز حقیقی"),
    ("Complex Analysis", "آنالیز مختلط"), ("Numerical Analysis", "آنالیز عددی"),
    ("Probability", "احتمال"), ("Probability and Statistics", "آمار و احتمال"),
    ("Trigonometry", "مثلثات"), ("Pre-Calculus", "پیش‌حسابان"),
    ("Abstract Algebra", "جبر مجرد"), ("Modern Algebra", "جبر مدرن"),
    ("Mechanics", "مکانیک"), ("Thermodynamics", "ترمودینامیک"),
    ("Electromagnetism", "الکترومغناطیس"), ("Optics", "اپتیک"),
    ("Quantum Mechanics", "مکانیک کوانتومی"), ("Modern Physics", "فیزیک مدرن"),
    ("Inorganic Chemistry", "شیمی معدنی"), ("Physical Chemistry", "شیمی فیزیک"),
    ("Analytical Chemistry", "شیمی تجزیه"), ("Biochemistry", "بیوشیمی"),
    ("Genetics", "ژنتیک"), ("Microbiology", "میکروبیولوژی"),
    ("Cell Biology", "زیست سلولی"), ("Molecular Biology", "زیست مولکولی"),
    ("Ecology", "بوم‌شناسی"), ("Anatomy", "آناتومی"), ("Physiology", "فیزیولوژی"),
    ("Earth Science", "علوم زمین"), ("Geology", "زمین‌شناسی"),
    ("Astronomy", "نجوم"), ("Environmental Science", "علوم محیط زیست"),
    ("World History", "تاریخ جهان"), ("Civics", "مدنی"),
    ("Political Science", "علوم سیاسی"), ("Ethics", "اخلاق"), ("Logic", "منطق"),
    ("Microeconomics", "اقتصاد خرد"), ("Macroeconomics", "اقتصاد کلان"),
    ("Financial Accounting", "حسابداری مالی"), ("Cost Accounting", "حسابداری صنعتی"),
    ("Human Resource Management", "مدیریت منابع انسانی"),
    ("Organizational Behavior", "رفتار سازمانی"), ("Strategic Management", "مدیریت استراتژیک"),
    ("Digital Marketing", "بازاریابی دیجیتال"), ("E-Commerce", "تجارت الکترونیک"),
    ("Object Oriented Programming", "برنامه‌نویسی شی‌گرا"),
    ("Compiler Design", "طراحی کامپایلر"), ("Computer Architecture", "معماری کامپیوتر"),
    ("Network Security", "امنیت شبکه"), ("Cloud Computing", "رایانش ابری"),
    ("Deep Learning", "یادگیری عمیق"), ("Data Mining", "داده‌کاوی"),
    ("Big Data", "کلان‌داده"), ("Internet of Things", "اینترنت اشیا"),
    ("Mobile App Development", "توسعه اپلیکیشن موبایل"),
    ("Frontend Development", "فرانت‌اند"), ("Backend Development", "بک‌اند"),
    ("Civil Engineering", "مهندسی عمران"), ("Mechanical Engineering", "مهندسی مکانیک"),
    ("Electrical Engineering", "مهندسی برق"), ("Electronics", "الکترونیک"),
    ("Chemical Engineering", "مهندسی شیمی"), ("Industrial Engineering", "مهندسی صنایع"),
    ("Architecture", "معماری"), ("Robotics", "رباتیک"),
    ("Signals and Systems", "سیگنال‌ها و سیستم‌ها"), ("Control Systems", "سیستم‌های کنترل"),
    ("Technical English", "زبان تخصصی"), ("Academic Writing", "نگارش دانشگاهی"),
    ("Persian Literature", "ادبیات فارسی"), ("English Literature", "ادبیات انگلیسی"),
    ("French", "فرانسه"), ("German", "آلمانی"), ("Spanish", "اسپانیایی"),
    ("Physical Education", "تربیت بدنی"), ("PE", "تربیت بدنی"),
    ("Information Technology", "فناوری اطلاعات"), ("ICT", "فناوری اطلاعات"),
    ("Operating System", "سیستم عامل"), ("Computer Network", "شبکه"),
    ("Discrete Math", "ریاضیات گسسته"), ("Diff Eq", "معادلات دیفرانسیل"),
]

_EN_TO_FA = {a.lower(): b for a, b in _SUBJECT_PAIRS}
_FA_TO_EN = {b: a for a, b in _SUBJECT_PAIRS}
# also reverse lookup by FA lower
for a, b in _SUBJECT_PAIRS:
    _FA_TO_EN[b] = a


def localize_subject(name: str, language: str = "English") -> str:
    """Return a display name for the subject in the requested UI language when known."""
    if not name:
        return name
    key = name.strip()
    low = key.lower()
    if language == "فارسی":
        if low in _EN_TO_FA:
            return _EN_TO_FA[low]
        return key
    # English UI
    if key in _FA_TO_EN:
        return _FA_TO_EN[key]
    return key


def suggest_subjects(query: str, language: str = "English", limit: int = 15) -> List[str]:
    q = (query or "").strip().lower()
    if not q:
        return []
    primary = SUBJECTS_FA if language == "فارسی" else SUBJECTS_EN
    secondary = SUBJECTS_EN if language == "فارسی" else SUBJECTS_FA
    starts = [s for s in primary if s.lower().startswith(q)]
    contains = [s for s in primary if q in s.lower() and s not in starts]
    other = [s for s in secondary if q in s.lower()]
    seen = set()
    out: List[str] = []
    for s in starts + contains + other:
        if s not in seen:
            seen.add(s)
            out.append(s)
        if len(out) >= limit:
            break
    return out
