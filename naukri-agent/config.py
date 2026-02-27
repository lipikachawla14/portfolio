"""Search criteria configuration for Naukri auto-apply agent."""

SEARCH_QUERIES = [
    "QA Automation Engineer",
    "Senior Test Engineer",
    "SDET",
    "Quality Assurance Lead",
    "QA Manager",
    "Test Automation Lead",
]

EXPERIENCE_MIN = 7  # years
EXPERIENCE_MAX = 10  # years

SALARY_MIN = 20  # LPA
SALARY_MAX = 30  # LPA

LOCATIONS = ["India"]

# Maximum jobs to apply per run (safety limit)
MAX_APPLICATIONS_PER_RUN = 50

# Delays (seconds) — human-like behavior
MIN_DELAY = 1.5
MAX_DELAY = 4.0
PAGE_LOAD_DELAY = 3.0

# Browser settings
HEADLESS = False  # Set True for background mode

# Applied jobs log file
APPLIED_JOBS_FILE = "applied_jobs.json"
