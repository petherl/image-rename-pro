# ImageRename Pro 🖼️

[![GitHub](https://img.shields.io/badge/GitHub-petherl-lightgrey.svg)](https://github.com/petherl)

**Professional Batch Image Renaming Tool** - A powerful, user-friendly Python application for batch renaming image files with GUI folder selection, customizable naming patterns, and real-time progress tracking.

## Supported Formats

- **JPEG** (.jpg, .jpeg)
- **PNG** (.png)
- **BMP** (.bmp)
- **GIF** (.gif)
- **TIFF** (.tiff, .tif)
- **WebP** (.webp)

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/petherl/image-rename-pro.git
   cd image-rename-pro
   ```

2. **Install dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python3 image_rename_pro.py
   ```

### Usage

1. **Launch the program** - A beautiful banner will welcome you
2. **Select your folder** - GUI dialog opens automatically
3. **Customize naming** - Add prefixes/suffixes (optional)
4. **Watch the magic** - Real-time progress bar shows renaming status
5. **Done!** - Your images are now perfectly organized

## Example Naming Patterns

| Pattern | Input | Output |
|---------|-------|--------|
| Default | `IMG_001.jpg` | `1.jpg` |
| Prefix | `vacation.png` | `holiday_1.png` |
| Suffix | `photo.jpeg` | `1_edited.jpeg` |
| Both | `image.gif` | `vacation_1_edited.gif` |
