# Contributing to Gauze Cut Validation Tool

Thank you for your interest in contributing to this project! This document provides guidelines for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Create a new branch for your feature or bug fix
4. Make your changes
5. Test your changes thoroughly
6. Submit a pull request

## Development Setup

```bash
# Clone the repository
git clone <your-fork-url>
cd pattern_yolo

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Code Style

- Follow PEP 8 guidelines for Python code
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions focused and concise
- Comment complex algorithms

## Testing

Before submitting a pull request:

1. Test the main GUI application
2. Verify synthetic sample generation works correctly
3. Test real image analysis
4. Ensure no errors in console output
5. Check that visualizations display correctly

## Types of Contributions

### Bug Fixes

- Clearly describe the bug and how to reproduce it
- Include screenshots if applicable
- Reference issue number in commit message

### New Features

- Discuss major features in an issue first
- Ensure features align with project goals
- Include documentation and examples
- Update README.md if necessary

### Documentation

- Fix typos and improve clarity
- Add examples and use cases
- Update installation instructions
- Improve code comments

### Model Improvements

- Document training procedures
- Include accuracy metrics
- Provide sample predictions
- Share training configurations

## Pull Request Process

1. Update README.md with details of changes if needed
2. Update the requirements.txt if you add dependencies
3. Ensure your code follows the project's coding style
4. Write clear commit messages
5. Reference any related issues

## Commit Message Guidelines

```
<type>: <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance tasks

Example:
```
feat: Add batch processing for multiple images

- Implement batch image loading
- Add progress bar for batch operations
- Generate combined report for batch analysis

Closes #123
```

## Code Review Process

- All submissions require review
- Maintainers will provide feedback
- Address feedback promptly
- Once approved, your PR will be merged

## Reporting Issues

When reporting issues, include:

1. Operating system and version
2. Python version
3. Full error message and traceback
4. Steps to reproduce
5. Expected vs actual behavior
6. Sample images (if applicable)

## Feature Requests

For feature requests:

1. Check if it already exists in issues
2. Clearly describe the use case
3. Explain why it would be valuable
4. Provide examples if possible

## Questions

For questions:

- Check existing documentation first
- Search closed issues
- Open a new issue with "Question:" prefix
- Be specific and provide context

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

## Recognition

Contributors will be recognized in the project documentation.

Thank you for contributing!
