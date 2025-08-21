#!/bin/bash

echo "=== GitHub Push Helper for AI Quiz Generator ==="
echo

# Check if git is initialized
if [ ! -d .git ]; then
    echo "Error: Git is not initialized in this directory"
    exit 1
fi

# Get GitHub username and repo name
read -p "Enter your GitHub username: " username
read -p "Enter your repository name (e.g., ai-quiz-generator): " reponame

# Confirm details
echo
echo "Repository URL will be: https://github.com/$username/$reponame.git"
read -p "Is this correct? (y/n): " confirm

if [ "$confirm" != "y" ]; then
    echo "Aborted."
    exit 1
fi

# Add remote
echo
echo "Adding GitHub remote..."
git remote add origin https://github.com/$username/$reponame.git

# Rename branch to main
echo "Renaming branch to main..."
git branch -M main

# Push to GitHub
echo "Pushing to GitHub..."
git push -u origin main

echo
echo "✅ Done! Your project should now be available at:"
echo "   https://github.com/$username/$reponame"
echo
echo "Next steps:"
echo "1. Add your Google API key to the .env file"
echo "2. Install dependencies: pip install -r requirements.txt"
echo "3. Download spaCy model: python -m spacy download en_core_web_sm"
echo "4. Run the app: python app.py"