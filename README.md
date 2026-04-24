# Build an AI Agent for Product Scraping and Structured Catalog Extraction : Safco Dental (POC)
An autonomous, hybrid agent-based web scraping pipeline designed to intelligently discover, navigate, and extract highly irregular product variation data from modern e-commerce platforms(Safco Dental).

Built as a Proof-of-Concept (POC) for the Frontier Dental assessment.


# 🏗️ 1. Architecture Overview
This prototype does not employ the traditional monolithic script approach; instead, it implements a state machine workflow driven by LangGraph. It orchestrates multiple specialized and independent agents, effectively separating deterministic control flow (such as navigation, queue management, and data validation) from non-deterministic semantic operations (such as HTML classification and unstructured data parsing).

The system operates based on a BFS (Breadth-First Search) task queue, enabling it to simultaneously process category list pages and dynamic product detail pages within a single, highly robust pipeline.


# 🧠 2. Why I Chose This Approach
My choice of this implementation is based on the engineering trade-off principle: "Use AI where it can create value, not as decoration."

1) Deterministic Routing vs. LLM Routing: Using a Large Language Model (LLM) to decide "which link to click next" leads to unacceptable latency, high API costs, and the risk of illusions (e.g., looping through "Trending Products" links).
Trade-off: I decoupled the control flow. Native Python strictly manages the BFS queue, while LLM is used solely as an intelligent semantic router and extractor.

2) Hybrid Extraction Workflow: Relying solely on LLM to extract key primary keys (such as SKUs) from complex Markdown tables results in the "auto-incrementing illusion."
Trade-off: I implemented a hybrid strategy. The pipeline uses deterministic Python regular expressions to safely extract strictly 6/7-digit numeric SKUs, maximizing accuracy, and injects these precise keys into LLM's prompts. LLM then handles the "fuzzy" work: mapping sizes to prices and separating technical specifications from general descriptions.


# 🤖 3. Agent Responsibilities
In this task, the pipeline consists of four decoupled agents:

Navigator Agent (Playwright): A headless browser controller. Responsible for JS rendering, dynamic DOM loading, and converting complex HTML structures into clean Markdown, reducing token consumption by approximately 80%.

Classifier Agent (gpt-4o-mini): Intelligent routing. Analyzes Markdown content, classifying pages into "category pages" (requiring link collection) or "product pages" (requiring data extraction).

Extractor Agent (Hybrid Mode: Regex + gpt-4o-mini): The core processing unit. Combines deterministic regular expression extraction (for precise identifier extraction) with zero-shot semantic understanding of LLM to parse complex product variation tables and map them to a strict JSON schema.

Validator Agent (Python): Acts as a gatekeeper. Deduplication is performed in O(1) time using MD5 hash (URL + SKU), and the data is cleaned before being exported to utf-8-sig CSV format.


# ⚙️ 4. Setup & Execution Instructions
1) Prerequisites：
```bash
Python 3.10+: Ensure Python is installed and added to your PATH.
OpenAI API Key: A valid API key with access to gpt-4o-mini.
Playwright: Used for headless browser navigation and JS rendering.
```

2) Installation：
First, clone the repository and navigate to the project root:

```bash
# Clone the repo
git clone your-repo-link
cd dental_scraper

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install required dependencies
pip install -r requirements.txt

# Install Playwright Chromium browser
playwright install chromium
```

3) Configuration：
For security reasons, environment variables are managed via a .env file, which is excluded from version control.
Create a .env file in the project root:
```bash
touch .env  *# Or create manually in your editor*
```

Add the credentials to the .env file:
```bash
OPENAI_API_KEY=sk-your_api_key_here 
LOG_LEVEL=INFO
```

4) Execution：
Run the main orchestrator to start the agentic workflow. 
The system will sequentially process categories defined in config/settings.py.
```bash
python main.py
```
Results will be saved as timestamped or category-named CSV files in the output/ directory.

5) Output & Verification
Data: Upon successful completion, the extracted data will be saved in the output/ directory as:
```bash
dental_gloves.csv
dental_sutures-surgical-products.csv
```
Logs: Detailed execution logs can be monitored in logs/dental_scraper.log or directly in the terminal.


# 📋 5. Sample Output Schema
We use Pydantic models to ensure data integrity during the extraction process. Data is validated through a strict Pydantic schema (ProductVariant) before persistence. There are the following:

name (str): Configured as "[Base Product Name] - [Variant/Size]"

brand (str): Manufacturer name explicitly identified on the page

sku (str): The exact numeric Item ID / Product Code

category_hierarchy (str): Full breadcrumb path

product_url (str): Canonical URL of the source

price (str): Current listed price

unit_packaging (str): Box/Pack size (e.g., "300/box")

stock_status (str): Availability indicator

description (str): Introductory marketing/plain text

specifications (str): Technical bullet points (semicolon separated)

image_url (str): Primary product image source

alternative_products (str/null): Recommended/Related items


# ⚠️ 6. Limitations
1) Due to time constraints, insufficient debugging and training resulted in inaccurate attributes for some products, and a lack of understanding and positioning of certain attributes. For example, the SKU (which I understand in the code as the number corresponding to different sizes of the same product); the 'alternative product' attribute was also missing because no matching data was found on the product details page, so it's currently set to null in the code. However, I think it would be easier to obtain it from the website later if it can be clarified.

2) I also encountered a "Predictive Hallucination" problem in the large model (LLM) caused by "Spatial/Layout Information Loss" (meaning that if there is a lot of output data, the LLM will predict the SKU of each data point instead of crawling their actual SKU numbers). There is still room for improvement.

3) Flattened DOM/LLM attention issues: To save token context, HTML was converted to Markdown. However, modern e-commerce websites use Flexbox/Grid layout variants of tables. Converting to Markdown flattens the 2D visual layout, causing LLM to occasionally lose spatial relationships between columns. I mitigated this issue using a "regular expression blending approach," but complex grid tables remain challenging for the current zero-shot extraction.

4) Authentication/Rate Limiting: The current Playwright setup lacks a rotating residential proxy pool, which can be blocked by enterprise-grade WAFs (Web Application Firewalls) during large-scale crawls.


# 🛡️ 7. Failure Handling
This prototype architecture prioritizes system uptime and data integrity, implementing a multi-layered defense strategy:

Network and DOM Resilience: We leverage Playwright's asynchronous timeout management mechanism. If a page fails to render or the wait time for a specific element exceeds the `wait_until` threshold, the system triggers a non-blocking exception. The NavigatorAgent logs this event and returns an error status to the LangGraph orchestrator, allowing the pipeline to safely bypass faulty URLs and avoid process crashes.

Strict Pattern Enforcement: To mitigate the uncertainty of LLM, we use the `llm.with_structured_output()` method, mapped to a Pydantic model. This ensures that every fetch strictly adheres to our defined data contract. Any malformed JSON or pattern violations are caught at the application layer, preventing "dirty data" from entering the final dataset.

Idempotency and Infinite Loop Prevention: A hash set of `visited_urls` is maintained throughout the crawling process. This prevents the agent from getting trapped in "pagination traps" or recursive cross-reference cycles (A links to B, B links to A). This mechanism is crucial for controlling API token costs and ensuring that crawlers always operate within expected parameters.


# 🚀 8. Scaling to Full-Site Crawling in Production
To evolve this POC into an enterprise-grade crawler, I would architect the following:

1) Distributed Task Queue: Replace the in-memory array queue with RabbitMQ or Apache Kafka. This allows decoupling the crawl frontier from the worker nodes.

2) Horizontal Scaling: Deploy the LangGraph agents as containerized Celery or Temporal.io workers on Kubernetes to process thousands of URLs concurrently.

3) Anti-Bot Resilience: Integrate stealth plugins (e.g., playwright-stealth) and route traffic through a rotating residential proxy pool (e.g., BrightData / Oxylabs).

4) Data Sink: Replace local CSV exports with streaming inserts/upserts into a scalable data warehouse (e.g., Snowflake, BigQuery) or a document DB (MongoDB).



# 📊 9. Monitoring Data Quality
In a production environment, ensuring data fidelity is critical:

1) Anomaly Detection: Set up alerts (Datadog/Grafana) for significant deviations in extraction patterns, such as a sudden 20% drop in average price (indicating the crawler might be grabbing promotional elements instead of base prices) or a spike in null values.

2) Pipeline Constraints: Integrate Great Expectations or Pandera into the Validator Agent to enforce strict data constraints before database insertion (e.g., price must not be null, sku must be > 7 characters).

3) LLM-as-a-Judge Eval: Route a random 1% sample of daily extracted records to a stronger, dedicated LLM (e.g., GPT-4-Turbo) equipped with the raw HTML to perform an automated cross-validation QA check against the primary extractor's output.