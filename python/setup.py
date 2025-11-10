"""
Setup script for ASPIS-MoE Python package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent.parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="aspis-moe",
    version="0.1.0",
    description="Sidecar-style control layer for CAR-MoE / MCU-like architectures",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="ASPIS-MoE Contributors",
    url="https://github.com/yourusername/aspis-moe",
    packages=find_packages(exclude=["tests", "examples"]),
    install_requires=[
        "pyyaml>=6.0",
        "requests>=2.31.0",
        "grpcio>=1.59.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "flake8>=6.0.0",
            "black>=23.0.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "aspis-moe=aspis_moe.sidecar:main",
        ]
    },
    python_requires=">=3.9",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="moe gate safety reliability deployment machine-learning",
)
