#!/usr/bin/env python3
# -*- coding: utf-8 -*-

try:
    from telegram.ext import Application
    print("Successfully imported Application")
    
    # Check the Application class signature
    import inspect
    sig = inspect.signature(Application.__init__)
    print(f"Application.__init__ signature: {sig}")
    
    # Try to create an instance with bot parameter
    from telegram import Bot
    bot = Bot(token="test_token")
    print("Successfully created Bot instance")
    
    app = Application(bot=bot)
    print("Successfully created Application instance with bot parameter")
    
except Exception as e:
    print(f"Error: {e}")
    print(f"Error type: {type(e)}")
    
print("Test completed")
