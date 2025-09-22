# Java Repository Inventory Scanner

A standalone Python script to scan a GitHub organization for Java repositories and collect detailed contributor information.

## Features

- Scans a GitHub organization for Java repositories (detects Maven and Gradle projects)
- Collects detailed contributor information including names, emails, and companies
- Identifies teams with access to each repository
- Extracts repository topics and metadata
- Generates comprehensive reports in both JSON and CSV formats
- Creates a summary markdown report

## Prerequisites

- Python 3.7 or higher
- A GitHub personal access token with the following scopes:
  - `repo` (for private repositories)
  - `read:org` (for organization team information)
  - `user:email` (for user email addresses)

## Installation

1. Clone or download this repository
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Basic Usage

```bash
python scan_java_inventory_standalone.py --org YOUR_ORG_NAME --token YOUR_GITHUB_TOKEN
```

### Command Line Options

```
usage: scan_java_inventory_standalone.py [-h] --org ORG [--token TOKEN] [--output-dir OUTPUT_DIR] [-v]

Scan a GitHub organization for Java repositories and collect contributor information.

options:
  -h, --help            show this help message and exit
  --org ORG             GitHub organization name
  --token TOKEN         GitHub personal access token (default: from GITHUB_TOKEN environment variable)
  --output-dir OUTPUT_DIR
                        Output directory for reports (default: 'reports')
  -v, --verbose         Enable verbose logging
```

### Environment Variables

- `GITHUB_TOKEN`: Your GitHub personal access token (alternative to --token)

## Output

The script generates the following files in the specified output directory (default: `reports/`):

1. `java_repositories_<TIMESTAMP>.json` - Complete repository and contributor data in JSON format
2. `java_repositories_<TIMESTAMP>.csv` - Flattened data in CSV format for easy analysis
3. `java_inventory_summary.md` - A markdown summary report

## Example

```bash
# Set your GitHub token as an environment variable
export GITHUB_TOKEN=your_github_token_here

# Run the scanner
python scan_java_inventory_standalone.py --org your-org-name --output-dir ./reports
```

## To Run
Run the setup script:
```
cd javarepoinv
./setup.sh
```

Follow the on-screen instructions to run the scanner

Running the Scanner:
### Activate the virtual environment
```
source venv/bin/activate
```

### Run the scanner
```
python scan_java_inventory_standalone.py --org ORGANIZATION_NAME --token YOUR_GITHUB_TOKEN
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- This tool uses the GitHub REST API to collect repository and contributor information.
