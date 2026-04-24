import logging
from utils.logger import logger
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from config.settings import llm
from agents.state import ProductExtraction  

logger = logging.getLogger('dental_scraper')

class PageClassification(BaseModel):
    page_type: str = Field(description="Must be exactly one of: 'CATEGORY', 'PRODUCT', or 'OTHER'")

class ProductExtractorAgent:
    def classify_page(self, url: str, markdown_content: str) -> str:
        """Determine only the page type"""
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an intelligent web scraper assistant. Classify the webpage based on its URL and content."),
            ("user", "URL: {url}\n\nContent snippet: {content}\n\nIs this a 'CATEGORY' (product listing), a 'PRODUCT' (detail page), or 'OTHER'?")
        ])
        
        chain = prompt | llm.with_structured_output(PageClassification)
        try:
            result = chain.invoke({"url": url, "content": markdown_content[:2000]})
            return result.page_type
        except Exception as e:
            return "OTHER"

    def extract_product(self, url: str, markdown_content: str) -> list | None:
        

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert e-commerce data extraction agent. Your goal is to extract EVERY product variant from the provided webpage Markdown.

            CRITICAL INSTRUCTIONS FOR SAFCO DENTAL:
            1. MULTIPLE VARIANTS (DO NOT SKIP ANY - DO NOT STOP EARLY): You MUST extract EVERY SINGLE ROW in the variations table. DO NOT skip the very first row. There are typically 4 to 6 rows (e.g., X-Small, Small, Medium, Large, X-Large). Extract them all. DO NOT stop extracting if you see "Promo", "Price Drop", or out-of-stock badges. Keep scanning the markdown until you have extracted all sizes listed.

            2. EXACT FIELD FORMATTING & MAPPING (CRITICAL):
               - 'name': Construct exactly as "[Base Product Name] - [Size] Size" (e.g., "Aquasoft - X-Small Size").
               - 'sku': **STRICT RULE**: You MUST extract the exact 7-digit numeric value from the "Item #" column for each specific row. 
                 * DO NOT extract alphabetical strings or letters (e.g., NEVER use "DRCBT", "DRCBO", or "CIABN").
                 * DO NOT auto-increment or guess numbers. If the page says 3021302 and the next is 3021304, extract exactly those.
                 * Look ONLY for the pure 7-digit number sequence.
               - 'price': MUST include the dollar sign (e.g., "$31.49").
               - 'unit_packaging': Extract packaging from the table description (e.g., "300/box").
               - 'stock_status': Read the exact text from the "Stock Availability" column (e.g., "In stock"). Do not leave this null if the text exists.
               
            3. DESCRIPTION vs SPECIFICATIONS (CRITICAL SPLIT):
               Look at the main Description section at the bottom.
               - 'description': ONLY the introductory plain text paragraphs. DO NOT include bullet points.
               - 'specifications': ONLY the bulleted list items. Combine them into a single string separated by semicolons.
               
            4. CATEGORY HIERARCHY: Extract the full breadcrumb path starting exactly from 'Home'.
            
            5. BRAND: The brand is the actual manufacturer. It is usually located in small text directly ABOVE the main product title. DO NOT default to "Safco" just because it is on the Safco website. Only use "Safco" if Safco is explicitly listed as the actual manufacturer.
            
            6. ALTERNATIVE PRODUCTS: If there are no explicitly listed "Related Products", you MUST explicitly return null.

            If a field is truly not present on the page, leave it as null."""),
            ("user", "Target URL: {url}\n\nMarkdown Content:\n{content}")
        ])
        
        chain = prompt | llm.with_structured_output(ProductExtraction)
        try:
            result = chain.invoke({"url": url, "content": markdown_content})
            extracted_variants = []
            for variant in result.variants:
                variant.product_url = url
                extracted_variants.append(variant.model_dump())
            return extracted_variants
        except Exception as e:
            logger.error(f"[Extractor Agent] Extraction failed for {url}: {e}")
            return None

extractor_agent = ProductExtractorAgent()





# 1. MULTIPLE VARIANTS (DO NOT SKIP ANY): You MUST extract EVERY SINGLE ROW in the variations table. DO NOT skip the very first row (e.g., X-small). There are typically 5 or more rows. Extract them all.


# - 'sku': **WARNING: READ CAREFULLY.** You MUST extract the exact value ONLY from the "Item #" column for THAT SPECIFIC ROW. DO NOT use the "Mfr #" column. DO NOT auto-increment, guess, invent numbers, or reuse numbers from other products. Look at the exact row data.
               