#!/bin/bash

# Get today's habits from jodo_habit CLI
HABITS=$(jodo_habit list --today 2>/dev/null)

# Fallback message if CLI fails or returns nothing
if [ -z "$HABITS" ]; then
    HABITS="Remember to check your habits in jodo_habit!"
fi

# Linux notification
if command -v notify-send >/dev/null 2>&1; then
    notify-send "Jodo Habit Reminder" "$HABITS"
    exit 0
fi

# macOS notification
if [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "display notification \"$HABITS\" with title \"Jodo Habit Reminder\""
    exit 0
fi

# If notifications not supported, print to terminal
echo "Jodo Habit Reminder:"
echo "$HABITS"
