from setuptools import setup, find_packages

setup(
    name="gimil",
    version="1.0.0",
    description="Gimil FDE SDK - Forward Deployed Engineer as a Service",
    author="Gimil",
    author_email="hello@gimil.dev",
    url="https://github.com/xenn0010/Gimil",
    py_modules=["gimil"],
    install_requires=[
        "requests>=2.25.0",
    ],
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
