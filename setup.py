from setuptools import setup, find_packages

setup(
    name="pygit",
    version="0.1.0",
    description="A small, educational re-implementation of git's core plumbing",
    packages=find_packages(exclude=["tests", "tests.*"]),
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "pygit=pygit.cli:main",
        ],
    },
)
