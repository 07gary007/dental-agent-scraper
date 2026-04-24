import os
import hashlib
import pandas as pd
from typing import List, Dict
from utils.logger import logger
from config.settings import OUTPUT_FORMAT, OUTPUT_DIR

class ValidatorAgent:
    """
    Validator & Deduplicator Agent: Responsible for data cleaning, hash deduplication, and file export.
    """
    def __init__(self):
        # Maintain the processed hash set to achieve deduplication in O(1) time complexity
        self.processed_hashes = set()
    
    def validate_and_deduplicate(self, products: List[Dict]) -> List[Dict]:
        """
        Verify data validity and deduplicatize using hashing.
        """
        valid_products = []
        
        for product in products:
            
            if not product.get('name'):
                logger.warning(f"[Validator] Discarding invalid product (missing name): {product.get('product_url')}")
                continue
                
            # Deduplication
            product_hash = self._generate_hash(product)
            if product_hash not in self.processed_hashes:
                valid_products.append(product)
                self.processed_hashes.add(product_hash)
            else:
                logger.debug(f"[Validator] Duplicate detected and skipped: {product.get('name')}")
                
        return valid_products
    
    def _generate_hash(self, product: Dict) -> str:
        """
        Generate a unique hash value for the product. Remove duplicates.
        """
        hash_input = f"{product.get('product_url', '')}{product.get('sku', '')}"
        return hashlib.md5(hash_input.encode('utf-8')).hexdigest()
    
    def export_products(self, products: List[Dict], filename_prefix="dental_products"):
        """
        Persist structured data to local files
        """
        if not products:
            logger.warning("[Validator] No products available to export.")
            return
            
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        df = pd.DataFrame(products)
        
        if OUTPUT_FORMAT.lower() == 'csv':
            output_path = os.path.join(OUTPUT_DIR, f'{filename_prefix}.csv')
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            logger.info(f"[Validator] Successfully exported data to CSV: {output_path}")
            
        elif OUTPUT_FORMAT.lower() == 'json':
            output_path = os.path.join(OUTPUT_DIR, f'{filename_prefix}.json')
            df.to_json(output_path, orient='records', force_ascii=False, indent=2)
            logger.info(f"[Validator] Successfully exported data to JSON: {output_path}")
            
        else:
            logger.error(f"[Validator] Unsupported output format configured: {OUTPUT_FORMAT}")


validator_agent = ValidatorAgent()