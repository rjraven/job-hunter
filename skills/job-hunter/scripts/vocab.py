"""Common tools and skills that job posts ask for.

Used to find the tools a post asks for that the user doesn't list yet (the
"tools to learn"). Each entry: canonical name, then other spellings.
Add to this list freely; matching ignores case.
"""

TOOLS = [
    # testing and QA
    ("Selenium",), ("Cypress",), ("Playwright",), ("Puppeteer",), ("Postman",), ("JMeter",),
    ("k6",), ("Appium",), ("TestRail",), ("Zephyr",), ("Xray",), ("BrowserStack",), ("Sauce Labs",),
    ("pytest",), ("Jest",), ("Mocha",), ("JUnit",), ("TestNG",), ("Cucumber", "Gherkin", "BDD"),
    ("Robot Framework",), ("SoapUI",), ("Charles Proxy",), ("axe-core",),
    # languages
    ("Python",), ("JavaScript", "JS"), ("TypeScript", "TS"), ("Java",), ("C#", "C sharp"), ("C++",),
    ("Go", "Golang"), ("Ruby",), ("PHP",), ("Kotlin",), ("Swift",), ("Rust",), ("Bash", "shell scripting"),
    ("PowerShell",), ("SQL",), ("R",), ("HTML",), ("CSS",),
    # data
    ("MySQL",), ("PostgreSQL", "Postgres"), ("MongoDB",), ("SQLite",), ("BigQuery",), ("Snowflake",),
    ("Redshift",), ("dbt",), ("Airflow",), ("Spark", "PySpark"), ("pandas",), ("NumPy",), ("Power BI",),
    ("Tableau",), ("Looker",), ("Looker Studio", "Data Studio"), ("Excel", "Microsoft Excel", "MS Excel"),
    ("Google Sheets",), ("VLOOKUP", "XLOOKUP"), ("Pivot tables", "pivot table"),
    # annotation / AI
    ("Label Studio",), ("Labelbox",), ("CVAT",), ("Scale AI",), ("prompt engineering",), ("LLM", "LLMs"),
    ("OpenAI API",), ("LangChain",), ("RAG",),
    # automation / no-code
    ("Zapier",), ("Make.com", "Integromat"), ("n8n",), ("Power Automate",), ("UiPath",),
    ("Airtable",), ("Notion",), ("Google Apps Script", "Apps Script"), ("Retool",), ("Bubble.io",),
    ("Webflow",), ("WordPress",), ("Shopify",), ("Wix",),
    # dev tools and cloud
    ("Git",), ("GitHub",), ("GitLab",), ("Bitbucket",), ("GitHub Actions",), ("Jenkins",), ("CircleCI",),
    ("Docker",), ("Kubernetes", "K8s"), ("Terraform",), ("AWS", "Amazon Web Services"), ("Azure",),
    ("GCP", "Google Cloud"), ("Firebase",), ("Supabase",), ("Vercel",), ("Linux",), ("REST API", "REST APIs",
    "RESTful"), ("GraphQL",), ("JSON",), ("React",), ("Next.js",), ("Vue", "Vue.js"), ("Angular",),
    ("Node.js", "NodeJS"), ("Django",), ("Flask",), ("FastAPI",), (".NET", "dotnet"), ("Spring Boot",),
    # work tools
    ("Jira",), ("Confluence",), ("Trello",), ("Asana",), ("ClickUp",), ("Monday.com",), ("Slack",),
    ("Microsoft Teams", "MS Teams"), ("Zoom",), ("Google Workspace", "G Suite"), ("Microsoft 365", "Office 365"),
    ("Figma",), ("Canva",), ("Photoshop", "Adobe Photoshop"), ("Illustrator",), ("Premiere Pro",),
    ("CapCut",), ("Loom",),
    # support / sales / marketing
    ("Zendesk",), ("Freshdesk",), ("Intercom",), ("HubSpot",), ("Salesforce",), ("Gorgias",), ("Help Scout",),
    ("Mailchimp",), ("Klaviyo",), ("Google Analytics", "GA4"), ("Google Ads",), ("Meta Ads", "Facebook Ads"),
    ("SEO",), ("Semrush",), ("Ahrefs",),
    # finance / admin
    ("QuickBooks",), ("Xero",), ("SAP",), ("NetSuite",),
]

# Short or everyday words: matched with exact upper/lower case, and "Go" only
# when it is clearly the language.
CASE_SENSITIVE = {"R", "Go", "JS", "TS", "SAP", "RAG", "LLM", "LLMs", "SQL", "PHP", "AWS", "GCP", "SEO",
                  "Rust", "Swift", "Loom", "Notion", "Git", "HTML", "CSS", "JSON", "BDD", "K8s", "GA4",
                  "Slack", "Zoom", "Spark", "React", "Angular", "Vue", "Jest", "Mocha", "Bash", "Excel",
                  "Xray", "Bubble.io", "Spring Boot", "Make.com", "Looker", "Zephyr", "Salesforce"}
NEEDS_CONTEXT = {
    "Go": r"\bGo\b(?=\s*(?:/|,|\)|and\b|or\b|developer|engineer|programming|language))|\bGolang\b",
    "PHP": r"\bPHP\b(?!\s?[\d₱]|\s?\d)(?<!\d\sPHP)(?<!\dPHP)",
    "Excel": r"\b(?:MS |Microsoft )?Excel\b(?!\s+(?:in|at|as)\b)",
    "R": r"\bR\b(?=\s*(?:/|,|\)|and\b|or\b|programming|language|studio|scripts?))(?!&)",
}
