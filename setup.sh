#!/bin/bash

# Create a virtual environment
echo "Creating Python virtual environment..."
python3 -m venv venv

# Activate the virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo """
Setup complete!

To run the Java repository inventory scanner:

1. Make sure the virtual environment is activated:
   source venv/bin/activate

2. Run the scanner with your GitHub organization:
   python scan_java_inventory_standalone.py --org YOUR_ORG_NAME --token YOUR_GITHUB_TOKEN

For more options, see the README.md file.
"""
