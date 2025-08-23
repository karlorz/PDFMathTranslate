"""
Document layout analysis result dumper for comparison with other tools like MinerU.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class LayoutDumper:
    """Dumps document layout analysis results to JSON format compatible with MinerU."""

    def __init__(self, output_dir: Path):
        """
        Initialize the layout dumper.
        
        Args:
            output_dir: Directory to save the layout dumps
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def dump_page_layout(
        self,
        page_idx: int,
        layout_elements: List[Dict[str, Any]],
        filename_prefix: str = "page"
    ) -> Path:
        """
        Dump layout analysis for a single page in MinerU-compatible format.
        
        Args:
            page_idx: Page index (0-based)
            layout_elements: List of layout elements detected on the page
            filename_prefix: Prefix for the output filename
            
        Returns:
            Path to the dumped JSON file
        """
        # Convert layout elements to MinerU-compatible format
        content_list = []
        
        for element in layout_elements:
            element_type = element.get("type", "text").lower()
            
            # Map element types to MinerU format
            if element_type in ["text", "title", "heading", "paragraph"]:
                content_item = {
                    "type": "text",
                    "text": element.get("text", ""),
                    "page_idx": page_idx
                }
                
                # Add text level if available (for headings)
                if element_type in ["title", "heading"]:
                    content_item["text_level"] = element.get("level", 1)
                    
            elif element_type == "table":
                content_item = {
                    "type": "table",
                    "page_idx": page_idx,
                    "table_caption": element.get("caption", []),
                    "table_footnote": element.get("footnote", []),
                    "table_body": element.get("html", ""),
                }
                
                # Add image path if table was extracted as image
                if "image_path" in element:
                    content_item["img_path"] = element["image_path"]
                    
            elif element_type in ["figure", "image"]:
                content_item = {
                    "type": "image",
                    "page_idx": page_idx,
                    "img_path": element.get("image_path", ""),
                    "image_caption": element.get("caption", []),
                }
                
            elif element_type == "formula":
                content_item = {
                    "type": "formula",
                    "page_idx": page_idx,
                    "latex": element.get("latex", ""),
                    "text": element.get("text", ""),
                }
                
            else:
                # Unknown element type, treat as text
                content_item = {
                    "type": "text",
                    "text": element.get("text", str(element)),
                    "page_idx": page_idx
                }
                
            # Add bounding box if available
            if "bbox" in element:
                content_item["bbox"] = element["bbox"]
                
            # Add confidence score if available
            if "confidence" in element:
                content_item["confidence"] = element["confidence"]
                
            content_list.append(content_item)

        # Save to JSON file
        output_file = self.output_dir / f"{filename_prefix}{page_idx}_content_list.json"
        
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(content_list, f, ensure_ascii=False, indent=4)
                
            logger.info(f"Layout dump saved to: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"Failed to save layout dump to {output_file}: {e}")
            raise

    def dump_full_document_layout(
        self,
        document_layout: Dict[str, Any],
        filename: str = "document_layout.json"
    ) -> Path:
        """
        Dump full document layout analysis results.
        
        Args:
            document_layout: Complete document layout analysis results
            filename: Output filename
            
        Returns:
            Path to the dumped JSON file
        """
        output_file = self.output_dir / filename
        
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(document_layout, f, ensure_ascii=False, indent=4)
                
            logger.info(f"Full document layout dump saved to: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"Failed to save document layout dump to {output_file}: {e}")
            raise

    def create_layout_comparison_report(
        self,
        mineru_file: Optional[Path] = None,
        doclayout_file: Optional[Path] = None,
        output_filename: str = "layout_comparison.json"
    ) -> Path:
        """
        Create a comparison report between different layout analysis tools.
        
        Args:
            mineru_file: Path to MinerU layout results
            doclayout_file: Path to DocLayout-YOLO results
            output_filename: Output filename for comparison report
            
        Returns:
            Path to the comparison report
        """
        comparison = {
            "comparison_timestamp": str(Path().resolve()),
            "tools_compared": [],
            "statistics": {},
            "differences": []
        }
        
        if mineru_file and mineru_file.exists():
            try:
                with open(mineru_file, "r", encoding="utf-8") as f:
                    mineru_data = json.load(f)
                comparison["mineru_results"] = {
                    "file_path": str(mineru_file),
                    "element_count": len(mineru_data) if isinstance(mineru_data, list) else 0,
                    "elements": mineru_data
                }
                comparison["tools_compared"].append("MinerU")
            except Exception as e:
                logger.warning(f"Failed to load MinerU file {mineru_file}: {e}")
        
        if doclayout_file and doclayout_file.exists():
            try:
                with open(doclayout_file, "r", encoding="utf-8") as f:
                    doclayout_data = json.load(f)
                comparison["doclayout_results"] = {
                    "file_path": str(doclayout_file),
                    "element_count": len(doclayout_data) if isinstance(doclayout_data, list) else 0,
                    "elements": doclayout_data
                }
                comparison["tools_compared"].append("DocLayout-YOLO")
            except Exception as e:
                logger.warning(f"Failed to load DocLayout file {doclayout_file}: {e}")
        
        # Calculate basic statistics
        if "mineru_results" in comparison and "doclayout_results" in comparison:
            mineru_count = comparison["mineru_results"]["element_count"]
            doclayout_count = comparison["doclayout_results"]["element_count"]
            
            comparison["statistics"] = {
                "mineru_element_count": mineru_count,
                "doclayout_element_count": doclayout_count,
                "count_difference": abs(mineru_count - doclayout_count),
                "count_difference_percentage": abs(mineru_count - doclayout_count) / max(mineru_count, doclayout_count) * 100 if max(mineru_count, doclayout_count) > 0 else 0
            }
        
        output_file = self.output_dir / output_filename
        
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(comparison, f, ensure_ascii=False, indent=4)
                
            logger.info(f"Layout comparison report saved to: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"Failed to save comparison report to {output_file}: {e}")
            raise