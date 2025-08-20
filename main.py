#!/usr/bin/env python3
"""
Simple Vectorizer - Experimental Model
A modular tool for comparing different vectorization strategies

This is the command-line interface for the experimental vectorizer.
It allows you to:
- Load an image
- Selectively enable/disable processing steps
- Choose vectorization strategies
- Compare different approaches
- Generate processing chain visualizations
"""

import argparse
import os
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from core.pipeline import Pipeline
from strategies.potrace_strategy import PotraceStrategy
from strategies.line_tracing_strategy import LineTracingStrategy
from strategies.contour_strategy import ContourStrategy

def get_available_strategies():
    """Get all available vectorization strategies"""
    return {
        'potrace': PotraceStrategy,
        'line_tracing': LineTracingStrategy,
        'contour': ContourStrategy
    }

def run_single_strategy(image_path: str, strategy_name: str, config_path: str = None,
                       steps_enabled: dict = None, sub_options_config: dict = None) -> dict:
    """
    Run a single vectorization strategy
    
    Args:
        image_path: Path to input image
        strategy_name: Name of strategy to run
        config_path: Path to custom config file
        steps_enabled: Dictionary of enabled processing steps
        sub_options_config: Configuration for sub-options within each step
        
    Returns:
        dict: Processing results
    """
    print(f"🔄 Running {strategy_name} strategy on {image_path}")
    
    # Create pipeline
    pipeline = Pipeline()
    
    # Set enabled steps if provided
    if steps_enabled:
        for step, enabled in steps_enabled.items():
            pipeline.set_step_enabled(step, enabled)
    
    # Update pipeline config with sub-options
    if sub_options_config:
        pipeline._update_config_with_sub_options(sub_options_config)
    
    # Get strategy class if vectorization is enabled
    strategy = None
    if steps_enabled and steps_enabled.get('vectorization', True):
        strategies = get_available_strategies()
        if strategy_name not in strategies:
            raise ValueError(f"Unknown strategy: {strategy_name}")
        
        strategy_class = strategies[strategy_name]
        strategy = strategy_class(config_path)
    
    # Process image
    results = pipeline.process_image(image_path, strategy)
    
    print(f"✅ {strategy_name} strategy completed successfully!")
    return results

def compare_strategies(image_path: str, config_paths: dict = None) -> dict:
    """
    Compare all available strategies on the same image
    
    Args:
        image_path: Path to input image
        config_paths: Dictionary mapping strategy names to config paths
        
    Returns:
        dict: Comparison results
    """
    print(f"🔄 Comparing all strategies on {image_path}")
    print("=" * 60)
    
    strategies = get_available_strategies()
    results = {}
    
    for strategy_name in strategies.keys():
        print(f"\n📊 Running {strategy_name} strategy...")
        
        config_path = config_paths.get(strategy_name) if config_paths else None
        
        try:
            strategy_results = run_single_strategy(
                image_path, strategy_name, config_path
            )
            results[strategy_name] = strategy_results
            print(f"✅ {strategy_name}: Success")
            
        except Exception as e:
            print(f"❌ {strategy_name}: Failed - {str(e)}")
            results[strategy_name] = None
    
    print("\n" + "=" * 60)
    print("📋 COMPARISON SUMMARY:")
    print("=" * 60)
    
    for strategy_name, result in results.items():
        status = "✅ Success" if result else "❌ Failed"
        print(f"{strategy_name:15} : {status}")
        
        if result and 'output_files' in result:
            for step, file_path in result['output_files'].items():
                if os.path.exists(file_path):
                    file_size = os.path.getsize(file_path) / 1024  # KB
                    print(f"{'':15}   {step}: {file_size:.1f} KB")
    
    return results

def create_experimental_interface():
    """Create an interactive experimental interface"""
    print("🔬 Simple Vectorizer - Experimental Interface")
    print("=" * 50)
    
    # Get image path
    image_path = input("Enter image path: ").strip()
    if not os.path.exists(image_path):
        print(f"❌ Error: Image file not found: {image_path}")
        return
    
    # Show available strategies
    strategies = get_available_strategies()
    print(f"\nAvailable strategies: {', '.join(strategies.keys())}")
    
    # Get strategy choice
    strategy_name = input("Enter strategy name: ").strip()
    if strategy_name not in strategies:
        print(f"❌ Error: Unknown strategy: {strategy_name}")
        return
    
    # Get processing step preferences
    print("\nProcessing steps (y/n for each):")
    steps_enabled = {}
    
    steps = ['preprocessing', 'binarization', 'vectorization']
    for step in steps:
        response = input(f"Enable {step}? (y/n): ").strip().lower()
        steps_enabled[step] = response in ['y', 'yes']
    
    # Run strategy
    try:
        results = run_single_strategy(image_path, strategy_name, 
                                    steps_enabled=steps_enabled)
        print(f"\n✅ Processing completed! Check output directory for results.")
        
        # Show visualization path
        if 'visualization_path' in results:
            print(f"📊 Visualization: {results['visualization_path']}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Simple Vectorizer - Experimental Model",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run single strategy
  python main.py image.jpg --strategy potrace
  
  # Compare all strategies
  python main.py image.jpg --compare-all
  
  # Run with custom config
  python main.py image.jpg --strategy line_tracing --config my_config.yaml
  
  # Interactive experimental interface
  python main.py --experimental
        """
    )
    
    parser.add_argument("image_path", nargs="?", 
                       help="Path to input image")
    parser.add_argument("--strategy", "-s", 
                       choices=['potrace', 'line_tracing', 'contour'],
                       help="Specific strategy to run")
    parser.add_argument("--compare-all", "-c", action="store_true",
                       help="Run all strategies for comparison")
    parser.add_argument("--config", help="Path to custom config file")
    parser.add_argument("--experimental", "-e", action="store_true",
                       help="Launch interactive experimental interface")
    
    args = parser.parse_args()
    
    # Handle experimental interface
    if args.experimental:
        create_experimental_interface()
        return
    
    # Validate image path
    if not args.image_path:
        print("❌ Error: Image path is required (unless using --experimental)")
        parser.print_help()
        return
    
    if not os.path.exists(args.image_path):
        print(f"❌ Error: Image file not found: {args.image_path}")
        return
    
    # Run comparison
    if args.compare_all:
        compare_strategies(args.image_path)
    
    # Run single strategy
    elif args.strategy:
        try:
            results = run_single_strategy(args.image_path, args.strategy, args.config)
            print(f"✅ Success! Check output directory for results.")
            
            # Show visualization path
            if 'visualization_path' in results:
                print(f"📊 Visualization: {results['visualization_path']}")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    # Show help
    else:
        print("❌ Error: Please specify either --strategy or --compare-all")
        parser.print_help()

if __name__ == "__main__":
    main()