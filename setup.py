from setuptools import setup, find_packages

setup(
    name="arc-manager",
    version="0.1.0",
    description="Manage Advance Reader Copy distribution and track reviewer performance",
    author="Randy Pellegrini",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "click",
        "rich",
    ],
    extras_require={
        "dev": [
            "pytest",
            "pytest-cov",
        ],
    },
    entry_points={
        "console_scripts": [
            "arc-manager=arc_manager.cli:cli",
        ],
    },
)
