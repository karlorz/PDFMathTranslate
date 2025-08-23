"""
Layout analysis result capture for BabelDOC integration.
This module intercepts layout analysis results and exports them in JSON format.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class LayoutAnalysisCapture:
    """Captures and processes layout analysis results from BabelDOC."""

    def __init__(self, dumper=None):
        """
        Initialize the layout capture.
        
        Args:
            dumper: LayoutDumper instance for saving results
        """
        self.dumper = dumper
        self.page_layouts = {}
        self.document_info = {}

    def capture_page_layout(self, page_idx: int, layout_results: List[Dict[str, Any]]):
        """
        Capture layout analysis results for a single page.
        
        Args:
            page_idx: Page index (0-based)
            layout_results: List of layout elements detected on the page
        """
        if not self.dumper:
            return

        try:
            # Store the results
            self.page_layouts[page_idx] = layout_results
            
            # Convert layout results to a format compatible with MinerU
            converted_elements = []
            
            for element in layout_results:
                element_type = element.get('type', 'unknown').lower()
                
                # Extract common properties
                text_content = element.get('text', element.get('content', ''))
                bbox = element.get('bbox', element.get('bounding_box', None))
                confidence = element.get('confidence', element.get('score', None))
                
                if element_type in ['text', 'paragraph', 'heading', 'title']:
                    converted_element = {
                        "type": "text",
                        "text": text_content,
                        "page_idx": page_idx
                    }
                    
                    # Add text level for headings/titles
                    if element_type in ['heading', 'title']:
                        level = element.get('level', element.get('heading_level', 1))
                        converted_element["text_level"] = level
                        
                elif element_type == 'table':
                    converted_element = {
                        "type": "table",
                        "page_idx": page_idx,
                        "table_caption": element.get('caption', []),
                        "table_footnote": element.get('footnote', []),
                        "table_body": element.get('html', element.get('table_html', '')),
                    }
                    
                    # Add image path if table was extracted as image
                    if 'image_path' in element or 'img_path' in element:
                        converted_element["img_path"] = element.get('image_path', element.get('img_path', ''))
                        
                elif element_type in ['figure', 'image']:
                    converted_element = {
                        "type": "image",
                        "page_idx": page_idx,
                        "img_path": element.get('image_path', element.get('img_path', '')),
                        "image_caption": element.get('caption', []),
                    }
                    
                elif element_type in ['formula', 'equation', 'math']:
                    converted_element = {
                        "type": "formula",
                        "page_idx": page_idx,
                        "latex": element.get('latex', element.get('formula', '')),
                        "text": text_content,
                    }
                    
                else:
                    # Unknown element type, treat as text
                    converted_element = {
                        "type": "text",
                        "text": text_content or str(element),
                        "page_idx": page_idx
                    }
                
                # Add bounding box if available
                if bbox:
                    converted_element["bbox"] = bbox
                    
                # Add confidence score if available
                if confidence is not None:
                    converted_element["confidence"] = confidence
                    
                converted_elements.append(converted_element)
            
            # Save the page layout
            output_file = self.dumper.dump_page_layout(page_idx, converted_elements)
            logger.info(f"Captured layout for page {page_idx + 1}, saved to: {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to capture layout for page {page_idx}: {e}")

    def capture_document_info(self, doc_info: Dict[str, Any]):
        """
        Capture document-level information.
        
        Args:
            doc_info: Document metadata and analysis results
        """
        self.document_info = doc_info
        
        if self.dumper:
            try:
                output_file = self.dumper.dump_full_document_layout(doc_info)
                logger.info(f"Captured document info, saved to: {output_file}")
            except Exception as e:
                logger.error(f"Failed to capture document info: {e}")

    def finalize_capture(self, input_file: Path, mineru_reference: Optional[Path] = None):
        """
        Finalize the capture process and generate comparison reports.
        
        Args:
            input_file: Original PDF file that was processed
            mineru_reference: Optional path to MinerU results for comparison
        """
        if not self.dumper:
            return

        try:
            # Create a summary of all captured pages
            summary = {
                "input_file": str(input_file),
                "total_pages": len(self.page_layouts),
                "pages_analyzed": list(self.page_layouts.keys()),
                "document_info": self.document_info,
                "page_layouts": self.page_layouts
            }
            
            summary_file = self.dumper.dump_full_document_layout(summary, "doclayout_summary.json")
            logger.info(f"Generated layout analysis summary: {summary_file}")
            
            # If MinerU reference is provided, create comparison
            if mineru_reference and mineru_reference.exists():
                # Find our equivalent files for comparison
                for page_idx in self.page_layouts.keys():
                    doclayout_file = self.dumper.output_dir / f"page{page_idx}_content_list.json"
                    if doclayout_file.exists():
                        comparison_file = self.dumper.create_layout_comparison_report(
                            mineru_file=mineru_reference,
                            doclayout_file=doclayout_file,
                            output_filename=f"comparison_page{page_idx}.json"
                        )
                        logger.info(f"Generated comparison report: {comparison_file}")
                        
        except Exception as e:
            logger.error(f"Failed to finalize capture: {e}")


def create_layout_capture_hook(layout_dumper=None):
    """
    Create a layout capture hook that can be integrated with BabelDOC.
    
    Args:
        layout_dumper: LayoutDumper instance for saving results
        
    Returns:
        LayoutAnalysisCapture instance configured for use
    """
    return LayoutAnalysisCapture(layout_dumper)


def monkey_patch_babeldoc_for_layout_capture(capture_instance):
    """
    Monkey patch BabelDOC to capture layout analysis results.
    This is a temporary solution until BabelDOC provides official hooks.
    
    Args:
        capture_instance: LayoutAnalysisCapture instance
    """
    try:
        # Try to import and patch BabelDOC components
        from babeldoc.format.pdf.high_level import ParagraphFinder
        
        logger.info("Attempting to monkey patch BabelDOC ParagraphFinder for layout capture...")
        
        # Store the original process method
        original_process = ParagraphFinder.process
        
        def patched_process(self, docs):
            """Patched process method that captures layout data after paragraph parsing."""
            # Call the original process method
            result = original_process(self, docs)
            
            # Extract layout data for each page and pass to capture instance
            # This runs after paragraph parsing, so text content should be available
            try:
                if not hasattr(docs, 'page') or not docs.page:
                    logger.debug("No pages found in docs")
                    return result
                    
                for page in docs.page:
                    if not hasattr(page, 'page_layout') or not page.page_layout:
                        logger.debug(f"No page_layout found for page")
                        continue
                        
                    page_idx = getattr(page, 'page_number', 0)
                    layout_elements = []
                    
                    # Create a mapping of layout_id to text content from paragraphs
                    text_mapping = {}
                    if hasattr(page, 'pdf_paragraph') and page.pdf_paragraph:
                        logger.debug(f"Found {len(page.pdf_paragraph)} paragraphs on page {page_idx}")
                        for paragraph in page.pdf_paragraph:
                            if (hasattr(paragraph, 'layout_id') and 
                                hasattr(paragraph, 'unicode') and 
                                paragraph.layout_id is not None and 
                                paragraph.unicode is not None):
                                text_mapping[paragraph.layout_id] = paragraph.unicode
                                logger.debug(f"Mapped layout_id {paragraph.layout_id} to text: '{paragraph.unicode[:50]}...'")
                    else:
                        logger.debug(f"No pdf_paragraph found on page {page_idx}")
                    
                    logger.debug(f"Found {len(page.page_layout)} layout elements on page {page_idx}")
                    for layout in page.page_layout:
                        if not layout:
                            continue
                            
                        # Safely get layout properties with defaults
                        layout_id = getattr(layout, 'id', None)
                        class_name = getattr(layout, 'class_name', 'unknown')
                        conf = getattr(layout, 'conf', 0.0)
                        
                        # Get actual text content if available
                        text_content = text_mapping.get(layout_id, '') if layout_id else ''
                        
                        # Safely get bounding box
                        bbox = [0, 0, 0, 0]  # default bbox
                        if hasattr(layout, 'box') and layout.box:
                            try:
                                bbox = [
                                    getattr(layout.box, 'x', 0),
                                    getattr(layout.box, 'y', 0), 
                                    getattr(layout.box, 'x2', 0),
                                    getattr(layout.box, 'y2', 0)
                                ]
                            except Exception as e:
                                logger.debug(f"Error getting bbox for layout {layout_id}: {e}")
                        
                        logger.debug(f"Layout {layout_id} ({class_name}): mapped to text '{text_content[:30]}...' (bbox: {bbox})")
                        
                        element = {
                            'type': class_name,
                            'text': text_content,
                            'bbox': bbox,
                            'confidence': conf,
                            'id': layout_id,
                            'page_number': page_idx
                        }
                        layout_elements.append(element)
                    
                    # Capture the layout for this page
                    if layout_elements:
                        capture_instance.capture_page_layout(page_idx, layout_elements)
                        
            except Exception as e:
                logger.error(f"Error capturing layout data during monkey patch: {e}")
            
            return result
        
        # Apply the monkey patch
        ParagraphFinder.process = patched_process
        logger.info("Successfully monkey patched BabelDOC ParagraphFinder for layout capture")
        
    except ImportError as e:
        logger.warning(f"Cannot monkey patch BabelDOC: {e}")
    except Exception as e:
        logger.error(f"Failed to monkey patch BabelDOC: {e}")