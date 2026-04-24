import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

# OpenAI setting
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini" 

# LLM initialization
llm = ChatOpenAI(
    api_key=OPENAI_API_KEY, 
    model=OPENAI_MODEL,
    temperature=0 
)


# TARGET_CATEGORIES 
START_URLS = [
    "https://www.safcodental.com/catalog/gloves",
    "https://www.safcodental.com/catalog/sutures-surgical-products"
]

MAX_PRODUCTS = 7
OUTPUT_FORMAT = os.getenv("OUTPUT_FORMAT", "csv")

# log configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")




# project path configuration
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")

# ensure the output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

# crawler delay configuration (to prevent being banned by the website
CRAWL_DELAY = 2  # means 2 seconds between each request
