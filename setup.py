"""
Setup script for BhaashikPyAlign package.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="bhaashik-py-align",
    version="0.5.0",
    author="Bhaashik Team",
    description="Python API library for alignment of linguistic units based on parallel data",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/bhaashik/BhaashikPyAlign",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Text Processing :: Linguistic",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.12",
    install_requires=[
        "sortedcontainers>=2.4.0",
    ],
    extras_require={
        "neural": [
            "awesome-align>=0.1.7",
            "transformers>=4.30.0",
            "torch>=2.0.0",
        ],
        "indic": [
            "indic-nlp-library>=0.92",
        ],
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "pylint>=2.17.0",
            "mypy>=1.4.0",
        ],
        "docs": [
            "sphinx>=7.0.0",
            "sphinx-rtd-theme>=2.0.0",
            "sphinx-argparse>=0.4.0",
        ],
        "all": [
            "awesome-align>=0.1.7",
            "transformers>=4.30.0",
            "torch>=2.0.0",
            "indic-nlp-library>=0.92",
        ],
    },
    entry_points={
        "console_scripts": [
            "bhaashik-align=bhaashik.align.word.cli:main",
        ],
    },
)
