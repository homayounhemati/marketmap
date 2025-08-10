#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
from telegram import Bot

async def test_bot():
    try:
        # Test with a dummy token first
        bot = Bot(token="dummy_token")
        print("Bot instance created successfully")
        
        # Try to get bot info (this will fail with dummy token but should not hang)
        try:
            me = await bot.get_me()
            print(f"Bot info: {me}")
        except Exception as e:
            print(f"Expected error with dummy token: {e}")
            
        print("Test completed successfully")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_bot())
