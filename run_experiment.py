#!/usr/bin/env python3
"""Quick runner for experiments."""

import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from src.cli import app

if __name__ == "__main__":
    app()
