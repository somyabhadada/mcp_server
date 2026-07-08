"""
Random Quotes Collection
=========================

WHY THIS FILE EXISTS:
    Separating data from logic keeps code clean.
    The quotes live here; the function to pick one lives in tools.py.
    If you want to add more quotes, you only edit this file.

EDUCATIONAL NOTE:
    In a production system these might come from a database or API.
    For learning purposes we use a simple Python list — no
    external dependencies, no network calls, always works.
"""

from __future__ import annotations

# ─────────────────────────────────────────────
# 25 curated quotes for the random_quote tool
# ─────────────────────────────────────────────

QUOTES: list[str] = [
    "Stay hungry, stay foolish. — Steve Jobs",
    "The only way to do great work is to love what you do. — Steve Jobs",
    "Innovation distinguishes between a leader and a follower. — Steve Jobs",
    "Life is what happens when you're busy making other plans. — John Lennon",
    "The future belongs to those who believe in the beauty of their dreams. — Eleanor Roosevelt",
    "It is during our darkest moments that we must focus to see the light. — Aristotle",
    "The best time to plant a tree was 20 years ago. The second best time is now. — Chinese Proverb",
    "An unexamined life is not worth living. — Socrates",
    "Spread love everywhere you go. Let no one ever come to you without leaving happier. — Mother Teresa",
    "Tell me and I forget. Teach me and I remember. Involve me and I learn. — Benjamin Franklin",
    "The greatest glory in living lies not in never falling, but in rising every time we fall. — Nelson Mandela",
    "In the middle of every difficulty lies opportunity. — Albert Einstein",
    "Imagination is more important than knowledge. — Albert Einstein",
    "You must be the change you wish to see in the world. — Mahatma Gandhi",
    "The only impossible journey is the one you never begin. — Tony Robbins",
    "Success is not final, failure is not fatal: it is the courage to continue that counts. — Winston Churchill",
    "Believe you can and you're halfway there. — Theodore Roosevelt",
    "Act as if what you do makes a difference. It does. — William James",
    "What you get by achieving your goals is not as important as what you become by achieving your goals. — Zig Ziglar",
    "The mind is everything. What you think you become. — Buddha",
    "Strive not to be a success, but rather to be of value. — Albert Einstein",
    "Two roads diverged in a wood, and I took the one less traveled by, and that has made all the difference. — Robert Frost",
    "The purpose of our lives is to be happy. — Dalai Lama",
    "Do what you can, with what you have, where you are. — Theodore Roosevelt",
    "Everything you've ever wanted is on the other side of fear. — George Addair",
]
