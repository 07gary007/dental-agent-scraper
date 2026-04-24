from pydantic import BaseModel, Field
from typing import Optional, TypedDict, List, Dict, Any
import operator
from typing_extensions import Annotated

# 1. Data model of a single variant
class ProductVariant(BaseModel):
    name: str = Field(description="The specific name of the product variant (e.g., Aquasoft Nitrile Exam Gloves - Small).")
    brand: Optional[str] = Field(None, description="Brand or manufacturer. Look carefully for small text ABOVE the main product title (e.g., 'Halyard').")
    sku: Optional[str] = Field(None, description="The specific 'Item #', SKU, or Product Code found in the variations table (e.g., 3021302).")
    category_hierarchy: Optional[str] = Field(None, description="Breadcrumbs or category path at the top of the page.")
    product_url: str = Field(description="The URL of the product page.")
    price: Optional[str] = Field(None, description="The exact price of this specific SKU row. Do NOT use 'As low as' prices.")
    unit_packaging: Optional[str] = Field(None, description="Unit or packaging size found in the table (e.g., 'Box of 300').")
    stock_status: Optional[str] = Field(None, description="Availability or stock status for this specific SKU.")
    description: Optional[str] = Field(None, description="General product description. (Usually the same for all variants on this page)")
    specifications: Optional[str] = Field(None, description="Technical specs or attributes. (Usually the same for all variants)")
    image_url: Optional[str] = Field(None, description="The primary image URL of the product.")
    alternative_products: Optional[str] = Field(None, description="Names of related or alternative products.")

# 2. Extract the model for the entire page (including a list of variations)
class ProductExtraction(BaseModel):
    variants: List[ProductVariant] = Field(description="A list of EVERY product variation/SKU found in the item table on this page.")


# 3. LangGraph ：LangGraph's state machine definition is passed between the various agents
class AgentWorkflowState(TypedDict):
    current_url: str
    markdown_content: str
    raw_links: List[str]
    page_type: str  # 'CATEGORY' or 'PRODUCT' or 'OTHER'
    
    # Annotated + operator.add 
    new_links_to_queue: Annotated[List[str], operator.add]
    extracted_products: Annotated[List[Dict[str, Any]], operator.add]
    
    error: Optional[str]