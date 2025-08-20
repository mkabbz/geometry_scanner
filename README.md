# Simple Vectorizer - Experimental Model

A modular, educational image-to-SVG vectorizer that allows you to experiment with different processing steps and vectorization strategies.

## Overview

This tool converts photographs of geometric line drawings into SVG vector graphics. It's designed as an **experimental platform** where you can:

- **Selectively enable/disable processing steps** (preprocessing, binarization, vectorization)
- **Compare different vectorization strategies** side-by-side
- **Tune parameters** for each step independently
- **Visualize the complete processing chain** from original image to final SVG

## Key Features

### 🔬 Experimental Interface
- **Step-by-step control**: Enable/disable preprocessing, binarization, and vectorization independently
- **Real-time parameter adjustment**: Modify settings and see immediate effects
- **Processing chain visualization**: See how each step affects the image

### 🎯 Multiple Vectorization Strategies
- **Potrace**: Industry-standard vectorization with smooth curves
- **Line Tracing**: Detects individual line segments for technical drawings
- **Contour**: Finds shape outlines and boundaries

### 📊 Comparison Tools
- **Side-by-side strategy comparison**: Run all strategies on the same image
- **Performance metrics**: File sizes, processing times, quality indicators
- **HTML reports**: Detailed visual comparisons with intermediate results

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd simple-vectorizer
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Potrace** (optional, for Potrace strategy):
   ```bash
   # macOS
   brew install potrace
   
   # Ubuntu/Debian
   sudo apt-get install potrace
   
   # Windows: Download from http://potrace.sourceforge.net/
   ```

## Usage

### Command Line Interface

#### Run a Single Strategy
```bash
# Basic usage
python main.py image.jpg --strategy line_tracing

# With custom configuration
python main.py image.jpg --strategy potrace --config my_config.yaml

# Compare all strategies
python main.py image.jpg --compare-all

# Interactive experimental interface
python main.py --experimental
```

#### Examples
```bash
# Process with line tracing strategy
python main.py IMG_5019.JPG --strategy line_tracing

# Compare all strategies on the same image
python main.py IMG_5019.JPG --compare-all

# Use custom preprocessing settings
python main.py IMG_5019.JPG --strategy contour --config custom_config.yaml
```

### Graphical User Interface

Launch the experimental GUI:
```bash
python gui.py
```

The GUI provides:
- **Image loading and preview**
- **Strategy selection** with descriptions
- **Processing step controls** (checkboxes for each step)
- **Configuration file loading**
- **Real-time output logging**
- **Strategy comparison tools**

## Architecture

### Modular Design
```
simple_vectorizer/
├── main.py                 # CLI entry point
├── gui.py                  # GUI interface
├── core/                   # Core components
│   ├── image_loader.py     # Image loading and validation
│   ├── pipeline.py         # Main processing pipeline
│   └── svg_writer.py       # SVG output generation
├── strategies/             # Vectorization strategies
│   ├── base_strategy.py    # Abstract base class
│   ├── potrace_strategy.py # Potrace implementation
│   ├── line_tracing_strategy.py # Line detection
│   └── contour_strategy.py # Contour detection
├── processors/             # Image processing
│   ├── preprocessor.py     # Preprocessing (denoising, etc.)
│   └── binarizer.py        # Binarization methods
├── config/                 # Configuration files
│   ├── potrace_config.yaml
│   ├── line_tracing_config.yaml
│   └── contour_config.yaml
├── utils/                  # Utilities
│   ├── visualization.py    # Processing chain visualization
│   └── file_utils.py       # File operations
└── output/                 # Generated files
```

### Processing Pipeline

1. **Image Loading** (`core/image_loader.py`)
   - Load and validate image files
   - Convert to grayscale
   - Resize if needed

2. **Preprocessing** (`processors/preprocessor.py`)
   - Denoising (Gaussian, bilateral, median)
   - Contrast enhancement (CLAHE, histogram equalization)
   - Smoothing and sharpening

3. **Binarization** (`processors/binarizer.py`)
   - Simple thresholding
   - Adaptive thresholding
   - Otsu's method
   - Morphological cleanup

4. **Vectorization** (`strategies/`)
   - **Potrace**: Industry-standard bitmap to vector conversion
   - **Line Tracing**: Hough line transform for line detection
   - **Contour**: OpenCV contour detection and tracing

5. **Output Generation** (`core/svg_writer.py`)
   - SVG document creation
   - Path optimization
   - File validation

## Configuration

Each strategy has its own YAML configuration file:

### Potrace Strategy (`config/potrace_config.yaml`)
```yaml
preprocessing:
  morphological_cleanup: true
  kernel_size: [2, 2]

potrace:
  turdsize: 2          # Minimum area for paths
  alphamax: 0.8        # Corner threshold
  opttolerance: 0.15   # Optimization tolerance
  scale: 1.0           # Output scale

output:
  stroke_width: 1.0
  stroke_color: "black"
  fill_color: "none"
```

### Line Tracing Strategy (`config/line_tracing_config.yaml`)
```yaml
preprocessing:
  skeletonize: true
  morphological_cleanup: false

line_detection:
  min_line_length: 15
  max_gap_distance: 3
  threshold: 30

output:
  stroke_width: 1.2
  stroke_color: "black"
  line_cap: "round"
```

### Contour Strategy (`config/contour_config.yaml`)
```yaml
preprocessing:
  morphological_cleanup: true
  kernel_size: [2, 2]

contour_detection:
  min_area: 50
  min_perimeter: 20
  simplification_epsilon: 0.02

output:
  stroke_width: 1.0
  stroke_color: "black"
  line_cap: "round"
```

## Experimental Features

### Processing Step Control
You can selectively enable/disable processing steps:

```python
# Enable only preprocessing and vectorization
steps_enabled = {
    'preprocessing': True,
    'binarization': False,    # Skip binarization
    'vectorization': True
}
```

### Strategy Comparison
Compare all strategies on the same image:
```bash
python main.py image.jpg --compare-all
```

This generates:
- Individual SVG outputs for each strategy
- Side-by-side comparison visualization
- Performance metrics and file sizes

### Processing Chain Visualization
Create HTML reports showing the complete processing pipeline:
- Original image
- Preprocessed image
- Binary image
- Vectorization result
- Final SVG output

## Tips for Best Results

### For Technical Drawings
- Use **Line Tracing** strategy
- Enable **skeletonization** in preprocessing
- Disable **morphological cleanup** to preserve thin lines

### For Complex Shapes
- Use **Contour** strategy
- Enable **morphological cleanup** to connect gaps
- Adjust **min_area** and **min_perimeter** thresholds

### For Professional Quality
- Use **Potrace** strategy
- Apply **contrast enhancement** in preprocessing
- Use **adaptive thresholding** for varying lighting

### For Noisy Images
- Enable **denoising** in preprocessing
- Use **Gaussian blur** or **bilateral filter**
- Increase **threshold** values in binarization

## Troubleshooting

### Common Issues

**"Potrace not found"**
- Install Potrace: `brew install potrace` (macOS) or `sudo apt-get install potrace` (Ubuntu)

**"No module named 'cv2'"**
- Install OpenCV: `pip install opencv-python`

**"Image too large"**
- The tool automatically resizes large images, but you can adjust `max_size` in `ImageLoader`

**"Poor quality results"**
- Try different preprocessing combinations
- Adjust binarization thresholds
- Experiment with different strategies

### Performance Tips

- **Large images**: The tool automatically resizes images > 2000px
- **Batch processing**: Use the CLI for processing multiple images
- **Memory usage**: Close other applications when processing large images

## Contributing

This is an experimental platform designed for learning and research. Contributions are welcome:

1. **Add new strategies**: Implement the `BaseStrategy` interface
2. **Improve preprocessing**: Add new denoising or enhancement methods
3. **Enhance visualization**: Improve the processing chain reports
4. **Optimize performance**: Profile and optimize slow operations

## License

This project is provided as-is for educational and experimental purposes.

## Acknowledgments

- **Potrace**: Industry-standard bitmap to vector converter
- **OpenCV**: Computer vision library for image processing
- **scikit-image**: Scientific image processing library
