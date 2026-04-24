import asyncio
from langgraph.graph import StateGraph, END
from config.settings import START_URLS, MAX_PRODUCTS
from utils.logger import logger

from agents.state import AgentWorkflowState
from agents.navigator import navigator_agent
from agents.extractor import extractor_agent
from agents.validator import validator_agent

async def navigator_node(state: AgentWorkflowState):
    result = await navigator_agent.navigate_and_fetch(state['current_url'])
    return {"markdown_content": result["markdown_content"], "raw_links": result["raw_links"], "error": result["error"]}

async def classifier_node(state: AgentWorkflowState):
    if state.get("error"): return {"page_type": "ERROR"}
    page_type = extractor_agent.classify_page(state['current_url'], state['markdown_content'])
    return {"page_type": page_type}

async def extractor_node(state: AgentWorkflowState):
    if state["page_type"] == "CATEGORY":
        raw_links = state.get('raw_links', [])
        unique_links = []
        for l in raw_links:
            if "/product/" in l and l not in unique_links and l != state['current_url']:
                # Filter common non-product links
                bad_words = ['clearance', 'gift', 'free', 'brands', 'instruments', 'elevators']
                if not any(bad in l.lower() for bad in bad_words):
                    unique_links.append(l)
        return {"new_links_to_queue": unique_links}
    elif state["page_type"] == "PRODUCT":
        extracted_list = extractor_agent.extract_product(state['current_url'], state['markdown_content'])
        if extracted_list: return {"extracted_products": extracted_list}
    return {}

def build_workflow():
    workflow = StateGraph(AgentWorkflowState)
    workflow.add_node("navigator", navigator_node)
    workflow.add_node("classifier", classifier_node)
    workflow.add_node("extractor", extractor_node)
    workflow.set_entry_point("navigator")
    workflow.add_edge("navigator", "classifier")
    workflow.add_edge("classifier", "extractor")
    workflow.add_edge("extractor", END)
    return workflow.compile()

async def run_scraper():
    logger.info("Starting Multi-Category Scraper Pipeline...")
    app = build_workflow()
    
    # Process each category URL separately
    for start_url in START_URLS:
        # Extract category name from URL (e.g., gloves or sutures-surgical-products)
        category_name = start_url.split('/')[-1]
        logger.info(f"\n--- Starting category: {category_name} ---")
        
        # Initialize queue and data container for the current category
        queue = [start_url]
        visited_urls = set()
        category_data = []
        
        # Limit to a reasonable number per category to capture variations during POC
        while queue and len(category_data) < 20:    # 20 is for testing and nomally we can write MAX_PRODUCTS
            current_url = queue.pop(0)
            if not current_url.startswith('http'): 
                current_url = f"https://www.safcodental.com{current_url}"
                
            if current_url in visited_urls: 
                continue
            visited_urls.add(current_url)
            
            logger.info(f"[{category_name}] Progress: {len(category_data)}/20 - Fetching: {current_url}")
            
            state = AgentWorkflowState(
                current_url=current_url, markdown_content="", raw_links=[], 
                page_type="", new_links_to_queue=[], extracted_products=[], error=None
            )
            
            try:
                final_state = await app.ainvoke(state)
                if final_state.get("new_links_to_queue"):
                    queue = final_state["new_links_to_queue"] + queue
                if final_state.get("extracted_products"):
                    category_data.extend(final_state["extracted_products"])
            except Exception as e:
                logger.error(f"Error on {current_url}: {e}")

        # Validate and export data for this specific category
        logger.info(f"Exporting data for {category_name}...")
        valid_data = validator_agent.validate_and_deduplicate(category_data)
        validator_agent.export_products(valid_data, filename_prefix=f"dental_{category_name}")

    logger.info("\nAll tasks completed successfully. Check the output directory for CSV files.")

if __name__ == "__main__":
    asyncio.run(run_scraper())