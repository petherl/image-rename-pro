#!/usr/bin/env python3
"""
ImageRename Pro - Professional Batch Image Renaming Tool
========================================================

A powerful, user-friendly tool for batch renaming image files with GUI folder selection,
customizable naming patterns, progress tracking, and comprehensive error handling.

Author: petherl@protonmail.com
GitHub: https://github.com/petherl/image-rename-pro
Version: 1.0.0
"""

import os
import sys
import re
import shutil
import time
import threading
from pathlib import Path
from typing import List, Tuple, Optional
import tkinter as tk
from tkinter import filedialog, messagebox
from tqdm import tqdm
import colorama
from colorama import Fore, Back, Style
import argparse
import logging
from datetime import datetime

# Initialize colorama for cross-platform colored output
colorama.init(autoreset=True)

if sys.platform.startswith("win"):
    # Set console to UTF-8 mode on Windows to handle Unicode characters properly
    os.system("chcp 65001 > nul")
    # Reconfigure stdout and stderr for UTF-8 encoding to prevent encoding errors
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


class SpinnerAnimation:
    """
    Custom spinner animation class using Unicode spinner characters.
    Provides visual feedback during long-running operations with fallback for problematic terminals.
    """

    def __init__(self, message: str = "Processing"):
        """
        Initialize spinner with custom Unicode characters as requested.

        Args:
            message (str): Message to display alongside the spinner
        """
        self.spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self.message = message
        self.spinning = False  # Flag to control spinner state
        self.thread = None  # Thread for non-blocking animation

    def _spin(self):
        """
        Internal method that runs the spinning animation in a separate thread.
        Handles Unicode encoding errors gracefully with ASCII fallback.
        """
        idx = 0
        while self.spinning:
            try:
                # Get current spinner character from the cycle
                spinner_char = self.spinner_chars[idx % len(self.spinner_chars)]

                # Display spinner with colored output
                print(
                    f"\r{Fore.CYAN}{spinner_char} {self.message}...{Style.RESET_ALL}",
                    end="",
                    flush=True,
                )
                time.sleep(0.1)  # Animation speed control
                idx += 1
            except UnicodeEncodeError:
                # Fallback to simple dots for terminals that can't handle Unicode
                dots = "." * ((idx % 3) + 1)
                print(
                    f"\r{Fore.CYAN}[{dots:<3}] {self.message}...{Style.RESET_ALL}",
                    end="",
                    flush=True,
                )
                time.sleep(0.3)  # Slower animation for fallback
                idx += 1

    def start(self):
        """
        Start the spinner animation in a separate daemon thread.
        Daemon thread ensures it doesn't prevent program exit.
        """
        self.spinning = True
        self.thread = threading.Thread(target=self._spin, daemon=True)
        self.thread.start()

    def stop(self, final_message: str = None):
        """
        Stop the spinner animation and optionally display a final message.

        Args:
            final_message (str): Optional message to display after stopping
        """
        self.spinning = False
        if self.thread:
            self.thread.join(timeout=0.5)  # Wait for thread to finish with timeout

        # Clear the spinner line by overwriting with spaces
        print(f"\r{' ' * (len(self.message) + 10)}", end="")
        if final_message:
            print(f"\r{final_message}")
        else:
            print()


class ImageRenamePro:
    """
    Professional Image Batch Renaming Tool

    This class handles all aspects of batch image renaming including:
    - GUI folder selection using tkinter
    - File discovery and validation
    - User preference collection
    - Conflict detection and resolution
    - Progress tracking during operations
    - Error handling and logging
    - Cross-platform compatibility
    """

    SUPPORTED_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".gif",
        ".tiff",
        ".tif",
        ".webp",
    }

    def __init__(self):
        """
        Initialize the ImageRename Pro application.
        Sets up logging and displays the welcome banner.
        """
        self.setup_logging()
        self.print_banner()

    def setup_logging(self):
        """
        Configure comprehensive logging system with UTF-8 encoding.
        Creates log directory and sets up both file and console logging.
        """
        # Create logs directory if it doesn't exist
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)

        # Generate timestamped log filename for unique log files
        log_filename = f"image_rename_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_path = log_dir / log_filename

        # Configure logging with both file and console handlers
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(
                    log_path, encoding="utf-8"
                ),  # File logging with UTF-8
                logging.StreamHandler(),  # Console logging
            ],
        )
        self.logger = logging.getLogger(__name__)

    def print_banner(self):
        """
        Display the application banner with Unicode symbols instead of emojis.
        Uses box drawing characters and Unicode symbols for professional appearance.
        """
        banner = f"""
{Fore.CYAN}{Style.BRIGHT}
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║                    {Fore.YELLOW}ImageRename Pro v1.0.0{Fore.CYAN}                    ║
║                                                              ║
║           {Fore.WHITE}Professional Batch Image Renaming Tool{Fore.CYAN}             ║
║                                                              ║
║  {Fore.GREEN}✓{Fore.CYAN} GUI Folder Selection    {Fore.GREEN}✓{Fore.CYAN} Progress Tracking               ║
║  {Fore.GREEN}✓{Fore.CYAN} Custom Naming Patterns  {Fore.GREEN}✓{Fore.CYAN} Error Recovery                  ║
║  {Fore.GREEN}✓{Fore.CYAN} Multiple Image Formats  {Fore.GREEN}✓{Fore.CYAN} Cross-Platform Ready            ║
║                                                              ║
║              {Fore.MAGENTA}Author: petherl@protonmail.com{Fore.CYAN}                  ║
║           {Fore.MAGENTA}GitHub: github.com/petherl/image-rename-pro{Fore.CYAN}        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
{Style.RESET_ALL}
        """
        print(banner)

    def select_folder_gui(self) -> Optional[Path]:
        """
        Open a GUI dialog for folder selection using tkinter.
        Handles cross-platform folder selection with proper error handling.

        Returns:
            Path: Selected folder path or None if user cancels or error occurs
        """
        print(f"{Fore.YELLOW}◉ Opening folder selection dialog...{Style.RESET_ALL}")

        # Create a hidden root window to prevent empty tkinter window
        root = tk.Tk()
        root.withdraw()  # Hide the main window completely
        root.attributes("-topmost", True)  # Bring dialog to front on all platforms

        try:
            # Open folder selection dialog with user-friendly title
            folder_path = filedialog.askdirectory(
                title="Select folder containing images to rename",
                mustexist=True,  # Ensure selected folder actually exists
            )

            # Process the selected folder path
            if folder_path:
                selected_path = Path(folder_path)
                print(
                    f"{Fore.GREEN}✓ Selected folder: {Fore.WHITE}{selected_path}{Style.RESET_ALL}"
                )
                self.logger.info(f"Folder selected: {selected_path}")
                return selected_path
            else:
                # User cancelled the dialog
                print(f"{Fore.RED}✗ No folder selected. Exiting...{Style.RESET_ALL}")
                return None

        except Exception as e:
            # Handle any GUI-related errors gracefully
            print(f"{Fore.RED}✗ Error opening folder dialog: {e}{Style.RESET_ALL}")
            self.logger.error(f"GUI folder selection error: {e}")
            return None
        finally:
            # Always clean up the tkinter root window
            root.destroy()

    def find_image_files(self, folder_path: Path) -> List[Path]:
        """
        Scan the specified folder for supported image files.
        Uses spinner animation to provide visual feedback during scanning.

        Args:
            folder_path (Path): Directory path to scan for image files

        Returns:
            List[Path]: Sorted list of image file paths found in the folder
        """
        # Start spinner animation for user feedback
        spinner = SpinnerAnimation("Scanning for image files")
        spinner.start()

        image_files = []

        try:
            # Iterate through all files in the directory
            for file_path in folder_path.iterdir():
                # Check if it's a file (not directory) and has supported extension
                if (
                    file_path.is_file()
                    and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS
                ):
                    image_files.append(file_path)

            # Sort files alphabetically for consistent ordering across platforms
            image_files.sort(key=lambda x: x.name.lower())

            # Stop spinner and show success message
            spinner.stop(
                f"{Fore.GREEN}✓ Found {len(image_files)} image files{Style.RESET_ALL}"
            )
            self.logger.info(f"Found {len(image_files)} image files in {folder_path}")

            return image_files

        except Exception as e:
            # Handle scanning errors and stop spinner
            spinner.stop(f"{Fore.RED}✗ Error scanning folder: {e}{Style.RESET_ALL}")
            self.logger.error(f"Error scanning folder {folder_path}: {e}")
            return []

    def get_naming_preferences(self) -> Tuple[str, str]:
        """
        Collect user preferences for file naming patterns.
        Provides examples and handles prefix/suffix formatting automatically.

        Returns:
            Tuple[str, str]: (prefix, suffix) - formatted with underscores as needed
        """
        print(f"\n{Fore.CYAN}◈ Customize your file naming pattern:{Style.RESET_ALL}")
        print(f"{Fore.WHITE}Examples:{Style.RESET_ALL}")
        print(f"  • Prefix 'vacation_' → vacation_1.jpg, vacation_2.jpg")
        print(f"  • Suffix '_edited' → 1_edited.jpg, 2_edited.jpg")
        print(f"  • Both → vacation_1_edited.jpg")

        # Get prefix from user with automatic underscore handling
        prefix = input(
            f"\n{Fore.YELLOW}Enter prefix (or press Enter for none): {Style.RESET_ALL}"
        ).strip()
        if prefix and not prefix.endswith("_"):
            prefix += "_"  # Automatically add underscore separator

        # Get suffix from user with automatic underscore handling
        suffix = input(
            f"{Fore.YELLOW}Enter suffix (or press Enter for none): {Style.RESET_ALL}"
        ).strip()
        if suffix and not suffix.startswith("_"):
            suffix = "_" + suffix  # Automatically add underscore separator

        # Show preview of the naming pattern to user
        example_name = f"{prefix}1{suffix}.jpg"
        print(
            f"{Fore.GREEN}✓ Naming pattern: {Fore.WHITE}{example_name}{Style.RESET_ALL}"
        )

        # Log the naming preferences for debugging
        self.logger.info(f"Naming pattern set - Prefix: '{prefix}', Suffix: '{suffix}'")
        return prefix, suffix

    def generate_new_filename(
        self, index: int, original_extension: str, prefix: str, suffix: str
    ) -> str:
        """
        Generate a new filename based on the user's naming pattern.
        Ensures consistent formatting with lowercase extensions.

        Args:
            index (int): Sequential number for the file (1, 2, 3, etc.)
            original_extension (str): Original file extension (.jpg, .PNG, etc.)
            prefix (str): User-defined prefix (already formatted with underscore)
            suffix (str): User-defined suffix (already formatted with underscore)

        Returns:
            str: Complete new filename following the pattern: prefix + number + suffix + extension
        """
        return f"{prefix}{index}{suffix}{original_extension.lower()}"

    def check_naming_conflicts(
        self, folder_path: Path, image_files: List[Path], prefix: str, suffix: str
    ) -> List[str]:
        """
        Check for potential naming conflicts before starting the rename operation.
        Identifies files that would be overwritten or create duplicate names.

        Args:
            folder_path (Path): Target directory for renamed files
            image_files (List[Path]): List of source image files
            prefix (str): Naming prefix to be used
            suffix (str): Naming suffix to be used

        Returns:
            List[str]: List of conflicting filenames that would cause problems
        """
        conflicts = []
        new_names = set()  # Track generated names to detect duplicates

        # Check each file for potential conflicts
        for i, file_path in enumerate(image_files, 1):
            new_name = self.generate_new_filename(i, file_path.suffix, prefix, suffix)
            new_path = folder_path / new_name

            # Check if new name already exists and isn't one of our source files
            if new_path.exists() and new_path not in image_files:
                conflicts.append(new_name)
            elif new_name in new_names:
                # This shouldn't happen with sequential numbering, but check anyway
                conflicts.append(f"{new_name} (duplicate)")
            else:
                new_names.add(new_name)

        return conflicts

    def create_backup_info(
        self, folder_path: Path, image_files: List[Path], prefix: str, suffix: str
    ) -> Path:
        """
        Create a backup information file for potential rollback operations.
        Records the original to new name mapping for recovery purposes.

        Args:
            folder_path (Path): Target directory
            image_files (List[Path]): List of files to be renamed
            prefix (str): Naming prefix being used
            suffix (str): Naming suffix being used

        Returns:
            Path: Path to the created backup file, or None if creation failed
        """
        # Generate timestamped backup filename
        backup_file = (
            folder_path
            / f"rename_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )

        try:
            # Create backup file with UTF-8 encoding
            with open(backup_file, "w", encoding="utf-8") as f:
                # Write header information
                f.write("ImageRename Pro - Backup Information\n")
                f.write(f"Timestamp: {datetime.now().isoformat()}\n")
                f.write(f"Folder: {folder_path}\n")
                f.write(f"Prefix: '{prefix}'\n")
                f.write(f"Suffix: '{suffix}'\n")
                f.write("=" * 50 + "\n")
                f.write(
                    "Original Name -> New Name\n"
                )  # Using ASCII arrow for compatibility
                f.write("=" * 50 + "\n")

                # Write mapping for each file
                for i, file_path in enumerate(image_files, 1):
                    new_name = self.generate_new_filename(
                        i, file_path.suffix, prefix, suffix
                    )
                    f.write(
                        f"{file_path.name} -> {new_name}\n"
                    )  # ASCII arrow for Windows compatibility

            print(
                f"{Fore.GREEN}✓ Backup info saved: {backup_file.name}{Style.RESET_ALL}"
            )
            return backup_file

        except Exception as e:
            # Log warning but don't fail the operation
            print(
                f"{Fore.YELLOW}⚠ Warning: Could not create backup file: {e}{Style.RESET_ALL}"
            )
            self.logger.warning(f"Could not create backup file: {e}")
            return None

    def rename_images(
        self, folder_path: Path, image_files: List[Path], prefix: str, suffix: str
    ) -> Tuple[int, int]:
        """
        Perform the actual batch image renaming operation with progress tracking.
        Uses tqdm progress bar for real-time feedback on operation status.

        Args:
            folder_path (Path): Directory containing the images
            image_files (List[Path]): List of image files to rename
            prefix (str): Naming prefix to apply
            suffix (str): Naming suffix to apply

        Returns:
            Tuple[int, int]: (successful_renames, failed_renames) count
        """
        print(f"\n{Fore.CYAN}▶ Starting batch rename operation...{Style.RESET_ALL}")

        successful = 0
        failed = 0

        # Create progress bar with ASCII characters for Windows compatibility
        with tqdm(
            total=len(image_files),
            desc=f"{Fore.GREEN}Renaming images{Style.RESET_ALL}",
            unit="file",
            bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]",
            ascii=True,  # Use ASCII characters for Windows compatibility
        ) as pbar:

            # Process each image file
            for i, file_path in enumerate(image_files, 1):
                try:
                    # Generate the new filename using the naming pattern
                    new_name = self.generate_new_filename(
                        i, file_path.suffix, prefix, suffix
                    )
                    new_path = folder_path / new_name

                    # Skip if source and destination are identical (no change needed)
                    if file_path == new_path:
                        pbar.set_postfix_str(f"Skipped: {file_path.name}")
                        successful += 1
                        pbar.update(1)
                        continue

                    # Perform the actual file rename operation
                    file_path.rename(new_path)

                    # Update progress bar with success status
                    pbar.set_postfix_str(f"OK: {new_name}")
                    successful += 1

                    # Log successful rename for audit trail
                    self.logger.info(f"Renamed: {file_path.name} -> {new_name}")

                except Exception as e:
                    # Handle individual file rename failures
                    pbar.set_postfix_str(f"FAIL: {file_path.name}")
                    failed += 1
                    self.logger.error(f"Failed to rename {file_path.name}: {e}")

                # Update progress bar regardless of success/failure
                pbar.update(1)

        return successful, failed

    def display_results(self, successful: int, failed: int, total: int):
        """
        Display comprehensive results of the batch rename operation.
        Shows success/failure counts, success rate, and next steps.

        Args:
            successful (int): Number of files successfully renamed
            failed (int): Number of files that failed to rename
            total (int): Total number of files processed
        """
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{Style.BRIGHT}BATCH RENAME RESULTS{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")

        # Show successful renames count
        print(
            f"{Fore.GREEN}✓ Successfully renamed: {successful}/{total} files{Style.RESET_ALL}"
        )

        # Show failure information if any failures occurred
        if failed > 0:
            print(
                f"{Fore.RED}✗ Failed to rename: {failed}/{total} files{Style.RESET_ALL}"
            )
            print(
                f"{Fore.YELLOW}⚠ Check the log file for detailed error information{Style.RESET_ALL}"
            )
        else:
            print(f"{Fore.GREEN}◉ All files renamed successfully!{Style.RESET_ALL}")

        # Calculate and display success rate percentage
        success_rate = (successful / total) * 100 if total > 0 else 0
        print(f"{Fore.CYAN}◈ Success rate: {success_rate:.1f}%{Style.RESET_ALL}")

    def run(self):
        """
        Main application workflow that orchestrates the entire rename process.
        Handles user interaction, validation, and error recovery throughout the operation.
        """
        try:
            # Step 1: Get target folder from user via GUI
            folder_path = self.select_folder_gui()
            if not folder_path:
                return  # User cancelled folder selection

            # Step 2: Scan folder for supported image files
            image_files = self.find_image_files(folder_path)
            if not image_files:
                print(
                    f"{Fore.RED}✗ No image files found in the selected folder.{Style.RESET_ALL}"
                )
                return

            # Step 3: Collect user preferences for naming pattern
            prefix, suffix = self.get_naming_preferences()

            # Step 4: Check for potential naming conflicts before proceeding
            print(f"\n{Fore.YELLOW}◉ Checking for naming conflicts...{Style.RESET_ALL}")
            conflicts = self.check_naming_conflicts(
                folder_path, image_files, prefix, suffix
            )

            # Handle conflicts if found
            if conflicts:
                print(
                    f"{Fore.RED}⚠ Warning: Found {len(conflicts)} potential conflicts:{Style.RESET_ALL}"
                )
                # Show first 5 conflicts to avoid overwhelming output
                for conflict in conflicts[:5]:
                    print(f"  • {conflict}")
                if len(conflicts) > 5:
                    print(f"  • ... and {len(conflicts) - 5} more")

                # Ask user if they want to continue despite conflicts
                response = (
                    input(f"\n{Fore.YELLOW}Continue anyway? (y/N): {Style.RESET_ALL}")
                    .strip()
                    .lower()
                )
                if response != "y":
                    print(f"{Fore.RED}✗ Operation cancelled by user.{Style.RESET_ALL}")
                    return

            # Step 5: Create backup information file for recovery
            self.create_backup_info(folder_path, image_files, prefix, suffix)

            # Step 6: Show operation summary and get final confirmation
            print(f"\n{Fore.CYAN}◈ OPERATION SUMMARY:{Style.RESET_ALL}")
            print(f"  • Folder: {folder_path}")
            print(f"  • Files to rename: {len(image_files)}")
            print(f"  • Naming pattern: {prefix}##{suffix}.ext")

            # Final confirmation before starting rename operation
            response = (
                input(f"\n{Fore.YELLOW}Proceed with renaming? (Y/n): {Style.RESET_ALL}")
                .strip()
                .lower()
            )
            if response == "n":
                print(f"{Fore.RED}✗ Operation cancelled by user.{Style.RESET_ALL}")
                return

            # Step 7: Execute the batch rename operation
            successful, failed = self.rename_images(
                folder_path, image_files, prefix, suffix
            )

            # Step 8: Display comprehensive results to user
            self.display_results(successful, failed, len(image_files))

        except KeyboardInterrupt:
            # Handle Ctrl+C gracefully
            print(f"\n{Fore.RED}✗ Operation interrupted by user.{Style.RESET_ALL}")
            self.logger.info("Operation interrupted by user")
        except Exception as e:
            # Handle any unexpected errors
            print(f"\n{Fore.RED}✗ Unexpected error: {e}{Style.RESET_ALL}")
            self.logger.error(f"Unexpected error: {e}")


def main():
    """
    Main entry point for the ImageRename Pro application.
    Handles command-line arguments and initializes the application.
    """
    if hasattr(sys.stdout, "reconfigure"):
        try:
            # Reconfigure stdout and stderr for UTF-8 on systems that support it
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except:
            pass  # Ignore if reconfigure is not available (older Python versions)

    # Set up command-line argument parser
    parser = argparse.ArgumentParser(
        description="ImageRename Pro - Professional Batch Image Renaming Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python image_rename_pro.py                    # Interactive mode with GUI
  python image_rename_pro.py --help             # Show this help message
  
Supported formats: JPG, JPEG, PNG, BMP, GIF, TIFF, TIF, WEBP
Cross-platform: Windows, Linux, Ubuntu

For support: petherl@protonmail.com
GitHub: https://github.com/petherl/image-rename-pro
        """,
    )

    # Add version argument
    parser.add_argument("--version", action="version", version="ImageRename Pro v1.0.0")

    # Parse command-line arguments (currently just --help and --version)
    args = parser.parse_args()

    # Initialize and run the application
    app = ImageRenamePro()
    app.run()


if __name__ == "__main__":
    main()
