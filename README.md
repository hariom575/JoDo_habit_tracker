# 🧠 JoDo Habit CLI + Mood Tracker  
A lightweight terminal-based habit and mood tracker built in pure Python (no external dependencies).  
Data is stored locally in `~/.jodo_habits/habits.db` using SQLite — fully offline, private, and fast.

---

## 🚀 Features
✅ Add and track daily habits  
✅ Mark habits done for any date  
✅ Auto-calculated streaks & 30-day completion stats  
✅ Export history to CSV (`export`)  
✅ Simple mood tracker (`mood` + `mood-stats`)  
✅ No internet, no account, no analytics  
✅ Works on Linux, macOS, WSL, Termux (Android)

---

## 📦 Installation

```bash
git clone https://github.com/hariom575/jodo_habit_cli.git
cd jodo_habit_cli

python3 jodo_habit_cli.py add "Watch ACA Lecture 1"

#help
python3 jodo_habit_cli.py --help


# list habits
python3 jodo_habit_cli.py list

# mark today done
python3 jodo_habit_cli.py done "Watch ACA Lecture 1"

# mark done for a past date
python3 jodo_habit_cli.py done "Watch ACA Lecture 1" --date 2025-11-02

# record mood
python3 jodo_habit_cli.py mood 4 --note "Focused and calm"

# show stats (30-day window default)
python3 jodo_habit_cli.py stats --window 14

# export CSV
python3 jodo_habit_cli.py export --path ~/Desktop/habits.csv

# recent checkins (7 days)
python3 jodo_habit_cli.py recent --days 7

