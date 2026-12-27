from setuptools import setup

setup(
    name="mathcelebrity",
    version="1.2.0",
    packages=["mathcelebrity"],
    python_requires=">=3.8",
    author="MathCelebrity",
    description="Official MathCelebrity Python SDK: solve math problems with step-by-step solutions and generate quizzes",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/mathcelebrity/python-sdk",
    license="MIT",
    keywords="math, math-solver, math-api, step-by-step, algebra, calculus, statistics, quiz-generator, education, edtech, mathcelebrity",
    project_urls={
        "Documentation": "https://www.mathcelebrity.com/apidocs.php",
        "Release notes": "https://api.mathcelebrity.com/release-notes.php",
        "Issues": "https://github.com/mathcelebrity/python-sdk/issues",
    },
    classifiers=[
        "Intended Audience :: Developers",
        "Intended Audience :: Education",
        "Programming Language :: Python :: 3",
        "Topic :: Education",
        "Topic :: Scientific/Engineering :: Mathematics",
    ],
)
