#!/usr/bin/env python3
"""
Example usage of the layout dump feature in PDFMathTranslate.
This demonstrates how to translate a PDF while capturing layout analysis results.
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from pdf2zh_next.config.model import SettingsModel, PDFSettings, TranslationSettings, BasicSettings
from pdf2zh_next.high_level import do_translate_async_stream


async def translate_with_layout_dump(pdf_file: str, output_dir: str = "./output"):
    """
    Example function showing how to translate a PDF with layout dump enabled.
    
    Args:
        pdf_file: Path to input PDF file
        output_dir: Directory for output files and layout dumps
    """
    
    # Create settings with layout dump enabled
    settings = SettingsModel(
        basic=BasicSettings(
            input_files={pdf_file},
            debug=True  # Enable debug mode for more verbose output
        ),
        translation=TranslationSettings(
            lang_in="en",
            lang_out="zh",
            output=output_dir,
            # You would set up your translation service here
            # For this example, we'll skip actual translation
        ),
        pdf=PDFSettings(
            # Enable layout dump functionality
            dump_layout_analysis=True,
            layout_dump_dir=f"{output_dir}/layout_analysis",
            
            # Other PDF processing options
            pages="1-3",  # Only process first 3 pages for demo
            no_mono=True,  # Skip monolingual output for demo
            skip_clean=True,  # Skip cleaning for faster processing
        )
    )
    
    print(f"Translating {pdf_file} with layout analysis dump...")
    print(f"Output directory: {output_dir}")
    print(f"Layout dumps will be saved to: {output_dir}/layout_analysis")
    
    try:
        async for event in do_translate_async_stream(settings, pdf_file):
            event_type = event.get("type", "unknown")
            
            if event_type == "progress":
                progress = event.get("progress", {})
                print(f"Progress: {progress.get('percentage', 0):.1f}% - {progress.get('description', '')}")
                
            elif event_type == "layout_analysis":
                # This is where layout analysis results would be captured
                page_idx = event.get("page_idx", 0)
                element_count = len(event.get("elements", []))
                print(f"  Layout analysis for page {page_idx + 1}: {element_count} elements detected")
                
            elif event_type == "finish":
                result = event.get("translate_result")
                print(f"\nTranslation completed!")
                print(f"  Processing time: {result.total_seconds:.2f}s")
                print(f"  Output files:")
                if result.mono_pdf_path:
                    print(f"    Mono PDF: {result.mono_pdf_path}")
                if result.dual_pdf_path:
                    print(f"    Dual PDF: {result.dual_pdf_path}")
                    
                # Check for layout dump files
                layout_dir = Path(f"{output_dir}/layout_analysis")
                if layout_dir.exists():
                    dump_files = list(layout_dir.glob("*.json"))
                    print(f"  Layout dumps: {len(dump_files)} files created")
                    for dump_file in sorted(dump_files):
                        print(f"    {dump_file}")
                break
                
            elif event_type == "error":
                error_msg = event.get("error", "Unknown error")
                print(f"Error: {error_msg}")
                break
                
    except Exception as e:
        print(f"Translation failed: {e}")
        return False
        
    return True


def demonstrate_layout_comparison():
    """
    Demonstrate how to compare layout analysis results with MinerU.
    """
    print("\n" + "="*60)
    print("Layout Analysis Comparison Example")
    print("="*60)
    
    from pdf2zh_next.utils.layout_dumper import LayoutDumper
    
    # Paths to comparison files
    mineru_file = Path("/Users/karlchow/Desktop/code/PDFMathTranslate/pdf2zh_files/mineru-dump/page5_content_list.json")
    output_dir = Path("./output/layout_analysis")
    
    if output_dir.exists():
        # Look for generated layout dumps
        dump_files = list(output_dir.glob("*page*_content_list.json"))
        
        if dump_files and mineru_file.exists():
            dumper = LayoutDumper(output_dir)
            
            for dump_file in dump_files:
                comparison_file = dumper.create_layout_comparison_report(
                    mineru_file=mineru_file,
                    doclayout_file=dump_file,
                    output_filename=f"comparison_{dump_file.stem}.json"
                )
                print(f"Comparison report: {comparison_file}")
        else:
            print("No layout dump files found or MinerU reference file missing")
            print(f"  Expected MinerU file: {mineru_file}")
            print(f"  Expected dump files in: {output_dir}")
    else:
        print("No layout analysis output directory found")


async def main():
    """Main demonstration function."""
    print("PDFMathTranslate Layout Analysis Dump Example")
    print("=" * 60)
    
    # Example PDF file (you would replace this with your actual PDF)
    pdf_file = "example.pdf"
    output_dir = "./output"
    
    if not Path(pdf_file).exists():
        print(f"⚠ Example PDF file '{pdf_file}' not found.")
        print("To use this example:")
        print("1. Place a PDF file named 'example.pdf' in the current directory, or")
        print("2. Modify the pdf_file variable to point to your PDF")
        print("\nAlternatively, you can use the command line:")
        print("  pdf2zh your_file.pdf --dump-layout-analysis --layout-dump-dir ./dumps")
        print("Or the web UI with 'Export document layout analysis (JSON)' checked")
        return 1
    
    # Perform translation with layout dump
    success = await translate_with_layout_dump(pdf_file, output_dir)
    
    if success:
        # Demonstrate comparison functionality
        demonstrate_layout_comparison()
        
        print("\n" + "="*60)
        print("Example completed successfully!")
        print("="*60)
        return 0
    else:
        print("Example failed!")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))