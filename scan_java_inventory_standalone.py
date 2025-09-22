#!/usr/bin/env python3
"""
Standalone Java Repository Inventory Scanner

This script scans a GitHub organization for Java repositories and collects
information about contributors, teams, and repository details.
"""

import os
import sys
import json
import csv
import logging
import argparse
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
from urllib.parse import urljoin

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class GitHubAPI:
    """A simple GitHub API client with rate limiting."""
    
    BASE_URL = "https://api.github.com"
    
    def __init__(self, token: str):
        self.token = token
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with authentication and headers."""
        session = requests.Session()
        session.headers.update({
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "JavaRepoInventory/1.0"
        })
        return session
    
    def get(self, endpoint: str, **kwargs) -> Dict:
        """Make a GET request to the GitHub API."""
        url = urljoin(self.BASE_URL, endpoint)
        response = self.session.get(url, **kwargs)
        response.raise_for_status()
        return response.json()
    
    def get_paginated(self, endpoint: str, **kwargs) -> List[Dict]:
        """Handle paginated responses from the GitHub API."""
        results = []
        page = 1
        per_page = 100
        
        while True:
            response = self.session.get(
                urljoin(self.BASE_URL, endpoint),
                params={
                    **{"page": page, "per_page": per_page},
                    **{k: v for k, v in kwargs.items() if v is not None}
                }
            )
            response.raise_for_status()
            
            data = response.json()
            if not data:
                break
                
            results.extend(data)
            
            # Check if there are more pages
            if 'next' not in response.links:
                break
                
            page += 1
            
        return results

class JavaRepositoryScanner:
    """Scans a GitHub organization for Java repositories and collects contributor information."""
    
    def __init__(self, token: str, org: str, output_dir: str = "reports"):
        self.github = GitHubAPI(token)
        self.org = org
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def get_repositories(self) -> List[Dict]:
        """Get all repositories for the organization."""
        logger.info(f"Fetching repositories for organization: {self.org}")
        return self.github.get_paginated(f"/orgs/{self.org}/repos")
    
    def is_java_repository(self, repo: Dict) -> bool:
        """Check if a repository is a Java repository."""
        # Check if the repository has a pom.xml or build.gradle file
        try:
            contents = self.github.get(f"/repos/{self.org}/{repo['name']}/contents")
            return any(
                file['name'].lower() in ('pom.xml', 'build.gradle', 'build.gradle.kts')
                for file in contents
                if file['type'] == 'file'
            )
        except requests.HTTPError as e:
            if e.response.status_code == 404:
                return False
            raise
    
    def get_contributors(self, repo_name: str) -> List[Dict]:
        """Get contributors for a repository with additional user details."""
        logger.debug(f"Fetching contributors for repository: {repo_name}")
        try:
            contributors = self.github.get_paginated(
                f"/repos/{self.org}/{repo_name}/contributors"
            )
            
            # Get additional user details for each contributor
            for contributor in contributors:
                if 'login' in contributor:
                    try:
                        user = self.github.get(f"/users/{contributor['login']}")
                        contributor.update({
                            'name': user.get('name'),
                            'email': user.get('email'),
                            'company': user.get('company'),
                            'location': user.get('location'),
                            'bio': user.get('bio'),
                            'twitter_username': user.get('twitter_username'),
                            'blog': user.get('blog'),
                            'hireable': user.get('hireable'),
                            'created_at': user.get('created_at'),
                            'updated_at': user.get('updated_at')
                        })
                    except requests.HTTPError as e:
                        logger.warning(f"Error fetching user {contributor['login']}: {e}")
            
            return contributors
        except requests.HTTPError as e:
            logger.warning(f"Error fetching contributors for {repo_name}: {e}")
            return []
    
    def get_teams(self, repo_name: str) -> List[Dict]:
        """Get teams with access to a repository."""
        logger.debug(f"Fetching teams for repository: {repo_name}")
        try:
            return self.github.get_paginated(
                f"/repos/{self.org}/{repo_name}/teams"
            )
        except requests.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"No teams found for {repo_name} or insufficient permissions")
            else:
                logger.warning(f"Error fetching teams for {repo_name}: {e}")
            return []
    
    def get_topics(self, repo_name: str) -> List[str]:
        """Get topics for a repository."""
        logger.debug(f"Fetching topics for repository: {repo_name}")
        try:
            response = self.github.get(
                f"/repos/{self.org}/{repo_name}/topics",
                headers={"Accept": "application/vnd.github.mercy-preview+json"}
            )
            return response.get('names', [])
        except requests.HTTPError as e:
            logger.warning(f"Error fetching topics for {repo_name}: {e}")
            return []
    
    def scan(self) -> List[Dict]:
        """Scan the organization for Java repositories and collect data."""
        repositories = self.get_repositories()
        java_repos = []
        
        for repo in repositories:
            repo_name = repo['name']
            logger.info(f"Processing repository: {repo_name}")
            
            if not self.is_java_repository(repo):
                logger.debug(f"Skipping non-Java repository: {repo_name}")
                continue
            
            # Get additional repository details
            try:
                full_repo = self.github.get(f"/repos/{self.org}/{repo_name}")
                repo.update(full_repo)
            except requests.HTTPError as e:
                logger.warning(f"Error fetching details for {repo_name}: {e}")
            
            # Get contributors with details
            contributors = self.get_contributors(repo_name)
            
            # Get teams with access
            teams = self.get_teams(repo_name)
            
            # Get topics
            topics = self.get_topics(repo_name)
            
            # Add to results
            java_repos.append({
                'repository': repo,
                'contributors': contributors,
                'teams': teams,
                'topics': topics
            })
            
            logger.info(f"Processed Java repository: {repo_name} with {len(contributors)} contributors")
        
        return java_repos
    
    def save_reports(self, java_repos: List[Dict]) -> None:
        """Save the collected data to JSON and CSV files."""
        if not java_repos:
            logger.warning("No Java repositories found to generate reports")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save as JSON
        json_file = os.path.join(self.output_dir, f"java_repositories_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(java_repos, f, indent=2, default=str)
        logger.info(f"Saved JSON report to {os.path.abspath(json_file)}")
        
        # Save as CSV
        csv_file = os.path.join(self.output_dir, f"java_repositories_{timestamp}.csv")
        self._save_as_csv(java_repos, csv_file)
        logger.info(f"Saved CSV report to {os.path.abspath(csv_file)}")
        
        # Generate summary
        self._generate_summary(java_repos)
    
    def _save_as_csv(self, java_repos: List[Dict], output_file: str) -> None:
        """Save the data in CSV format."""
        rows = []
        
        for repo_data in java_repos:
            repo = repo_data['repository']
            
            if not repo_data['contributors']:
                # Add a row for repositories without contributors
                rows.append({
                    'repository_name': repo['name'],
                    'repository_url': repo['html_url'],
                    'description': repo.get('description', ''),
                    'is_archived': repo.get('archived', False),
                    'is_fork': repo.get('fork', False),
                    'created_at': repo.get('created_at', ''),
                    'updated_at': repo.get('updated_at', ''),
                    'pushed_at': repo.get('pushed_at', ''),
                    'default_branch': repo.get('default_branch', ''),
                    'topics': ', '.join(repo_data['topics']),
                    'teams': '',
                    'contributor_login': '',
                    'contributor_name': '',
                    'contributor_email': '',
                    'contributor_company': '',
                    'contributions': 0
                })
                continue
            
            # Add a row for each contributor
            for contributor in repo_data['contributors']:
                rows.append({
                    'repository_name': repo['name'],
                    'repository_url': repo['html_url'],
                    'description': repo.get('description', ''),
                    'is_archived': repo.get('archived', False),
                    'is_fork': repo.get('fork', False),
                    'created_at': repo.get('created_at', ''),
                    'updated_at': repo.get('updated_at', ''),
                    'pushed_at': repo.get('pushed_at', ''),
                    'default_branch': repo.get('default_branch', ''),
                    'topics': ', '.join(repo_data['topics']),
                    'teams': ', '.join([team['name'] for team in repo_data['teams']]),
                    'contributor_login': contributor.get('login', ''),
                    'contributor_name': contributor.get('name', ''),
                    'contributor_email': contributor.get('email', ''),
                    'contributor_company': contributor.get('company', ''),
                    'contributions': contributor.get('contributions', 0)
                })
        
        # Write to CSV
        if rows:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def _generate_summary(self, java_repos: List[Dict]) -> None:
        """Generate a summary markdown report."""
        if not java_repos:
            return
        
        summary_file = os.path.join(self.output_dir, "java_inventory_summary.md")
        total_repos = len(java_repos)
        total_contributors = sum(
            len(repo['contributors']) 
            for repo in java_repos 
            if repo['contributors']
        )
        
        # Count unique contributors
        unique_contributors = set()
        for repo in java_repos:
            for contributor in repo['contributors']:
                if 'login' in contributor:
                    unique_contributors.add(contributor['login'])
        
        # Get top repositories by contributor count
        repos_by_contributors = sorted(
            java_repos,
            key=lambda x: len(x['contributors']),
            reverse=True
        )
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("# Java Repository Inventory Summary\n\n")
            f.write(f"**Organization:** {self.org}\n\n")
            f.write(f"**Total Java Repositories:** {total_repos}\n")
            f.write(f"**Total Contributors:** {len(unique_contributors)}\n")
            f.write(f"**Total Contributions:** {total_contributors}\n\n")
            
            f.write("## Top Repositories by Number of Contributors\n\n")
            f.write("| Repository | Contributors | URL |\n")
            f.write("|------------|--------------|-----|\n")
            
            for repo in repos_by_contributors[:10]:  # Top 10
                repo_name = repo['repository']['name']
                contributor_count = len(repo['contributors'])
                repo_url = repo['repository']['html_url']
                f.write(f"| {repo_name} | {contributor_count} | [{repo_url}]({repo_url}) |\n")
            
            # List all repositories
            f.write("\n## All Java Repositories\n\n")
            f.write("| Repository | Description | Contributors | Teams | Topics |\n")
            f.write("|------------|-------------|--------------|--------|---------|\n")
            
            for repo in sorted(java_repos, key=lambda x: x['repository']['name'].lower()):
                repo_data = repo['repository']
                name = repo_data['name']
                description = repo_data.get('description', '').replace('|', '\\|')
                contributors = len(repo['contributors'])
                teams = ', '.join([team['name'] for team in repo['teams']])
                topics = ', '.join(repo['topics'])
                
                f.write(f"| {name} | {description} | {contributors} | {teams} | {topics} |\n")
        
        logger.info(f"Generated summary report at {os.path.abspath(summary_file)}")

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Scan a GitHub organization for Java repositories and collect contributor information.')
    parser.add_argument('--org', help='GitHub organization name', required=True)
    parser.add_argument('--token', help='GitHub personal access token', default=os.environ.get('GITHUB_TOKEN'))
    parser.add_argument('--output-dir', help='Output directory for reports', default='reports')
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable verbose logging')
    return parser.parse_args()

def main():
    """Main function."""
    args = parse_arguments()
    
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    if not args.token:
        logger.error("GitHub token is required. Set GITHUB_TOKEN environment variable or use --token")
        sys.exit(1)
    
    try:
        scanner = JavaRepositoryScanner(
            token=args.token,
            org=args.org,
            output_dir=args.output_dir
        )
        
        logger.info(f"Starting Java repository scan for organization: {args.org}")
        java_repos = scanner.scan()
        
        if java_repos:
            logger.info(f"Found {len(java_repos)} Java repositories with contributors")
            scanner.save_reports(java_repos)
            logger.info(f"Reports saved to: {os.path.abspath(args.output_dir)}")
        else:
            logger.warning("No Java repositories found in the organization")
    
    except KeyboardInterrupt:
        logger.info("Scan interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error during scan: {str(e)}", exc_info=args.verbose)
        sys.exit(1)

if __name__ == "__main__":
    main()
