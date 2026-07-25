from setuptools import setup, find_packages

setup(
    name="keeperhome",
    version="1.0.0",
    description="Хранитель дома — семейный помощник для ежедневных дел",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="KeeperHome Team",
    license="MIT",
    python_requires=">=3.10",
    packages=find_packages(include=["core*", "modules*", "agents*", "skills*", "config*", "web*"]),
    entry_points={
        "console_scripts": [
            "keeperhome=main:main_cli",
        ],
    },
    extras_require={
        "web": ["fastapi>=0.100", "uvicorn>=0.20"],
        "voice": ["speechrecognition>=3.10", "pyttsx3>=2.90"],
        "ai": ["ollama>=0.1"],
        "all": ["fastapi>=0.100", "uvicorn>=0.20", "speechrecognition>=3.10", "pyttsx3>=2.90", "ollama>=0.1"],
        "dev": ["pytest>=7.0"],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Natural Language :: Russian",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Office/Business :: Scheduling",
    ],
)
