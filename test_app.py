#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from telegram.ext import Application
from telegram import Bot
import asyncio

async def test_app():
    try:
        bot = Bot(token="dummy_token")
        print("Bot created successfully")
        
        # Try to create Application with minimal parameters
        app = Application.builder().bot(bot).build()
        print("Application created successfully with builder pattern")
        
        print("Test completed successfully")
        
    except Exception as e:
        print(f"Error: {e}")
        print(f"Error type: {type(e)}")

if __name__ == "__main__":
    asyncio.run(test_app())
